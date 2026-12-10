#!/usr/bin/env python3
"""
translate_reviews.py - Business X-Ray, Stage 2 (Heba)

Reads the cleaned Olist reviews, translates the review title and comment from
Brazilian Portuguese to English using Azure AI Translator, and writes a NEW CSV
containing every original column unchanged plus three added columns:

    <title_col>_en       English translation of the title
    <comment_col>_en     English translation of the comment
    translation_status   translated | empty | unresolved

Status meaning per row:

    empty        Title and comment are both blank.
    translated   Every non-blank field was translated.
    unresolved   At least one non-blank field could not be translated.

The input file is never modified.

Required package:

    pip install pandas requests

Required environment variable:

    AZURE_TRANSLATOR_KEY

Optional environment variables:

    AZURE_TRANSLATOR_REGION
    AZURE_TRANSLATOR_ENDPOINT

For a single-service Global Translator resource, the region is normally not
required. The default endpoint is:

    https://api.cognitive.microsofttranslator.com

Examples
--------

Windows PowerShell:

    $env:AZURE_TRANSLATOR_KEY="YOUR_KEY"
    python src/analytics/stage2/translate_reviews_azure.py --limit 20

Windows Command Prompt:

    set AZURE_TRANSLATOR_KEY=YOUR_KEY
    python src/analytics/stage2/translate_reviews_azure.py --limit 20

Linux/macOS:

    export AZURE_TRANSLATOR_KEY="YOUR_KEY"
    python src/analytics/stage2/translate_reviews_azure.py --limit 20

After confirming that the test works, run without --limit:

    python src/analytics/stage2/translate_reviews_azure.py

Safe to stop and rerun: completed translations are saved in a cache file next
to the output and are not submitted to the API twice.
"""

import argparse
import json
import os
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests


DEFAULT_INPUT = "data/processed/order_reviews.csv"
DEFAULT_OUTPUT = "data/stage2/reviews/translated_reviews.csv"

DEFAULT_ENDPOINT = "https://api.cognitive.microsofttranslator.com"

SOURCE_LANGUAGE = "pt"
TARGET_LANGUAGE = "en"

_cache_lock = threading.Lock()
_thread_local = threading.local()


# ---------------------------------------------------------------------------
# Azure Translator
# ---------------------------------------------------------------------------

def get_session():
    """
    Return one requests session per worker thread.

    A requests.Session should not be shared by multiple threads, so each worker
    gets its own session through thread-local storage.
    """
    if not hasattr(_thread_local, "session"):
        _thread_local.session = requests.Session()
    return _thread_local.session


def build_translate_url(endpoint):
    """
    Build the Azure Translator REST API URL.

    Supports both:
        https://api.cognitive.microsofttranslator.com

    and:
        https://api.cognitive.microsofttranslator.com/translate
    """
    endpoint = endpoint.rstrip("/")

    if endpoint.lower().endswith("/translate"):
        return endpoint

    return f"{endpoint}/translate"


def call_azure_translator(texts, cfg):
    """
    Translate one batch using Azure AI Translator.

    Returns:
        {original_text: translated_text}

    Texts with missing or unusable translations are omitted from the result.
    """
    if not texts:
        return {}

    url = build_translate_url(cfg.endpoint)

    params = {
        "api-version": "3.0",
        "from": cfg.source_language,
        "to": cfg.target_language,
    }

    headers = {
        "Ocp-Apim-Subscription-Key": cfg.key,
        "Content-Type": "application/json; charset=UTF-8",
        "X-ClientTraceId": str(uuid.uuid4()),
    }

    # Regional and multi-service Translator resources require this header.
    # A single-service Global Translator resource normally does not.
    if cfg.region:
        headers["Ocp-Apim-Subscription-Region"] = cfg.region

    body = [{"text": text} for text in texts]

    session = get_session()

    response = session.post(
        url,
        params=params,
        headers=headers,
        json=body,
        timeout=cfg.timeout,
    )

    if not response.ok:
        try:
            error_details = response.json()
        except ValueError:
            error_details = response.text

        raise RuntimeError(
            f"Azure Translator returned HTTP {response.status_code}: "
            f"{error_details}"
        )

    try:
        reply = response.json()
    except ValueError as exc:
        raise RuntimeError(
            f"Azure Translator returned invalid JSON: {response.text[:500]}"
        ) from exc

    if not isinstance(reply, list):
        raise RuntimeError(
            f"Unexpected Azure Translator response type: {type(reply).__name__}"
        )

    if len(reply) != len(texts):
        raise RuntimeError(
            "Azure Translator returned a different number of results than "
            f"requested: sent {len(texts)}, received {len(reply)}."
        )

    translated = {}

    for original_text, item in zip(texts, reply):
        if not isinstance(item, dict):
            continue

        translations = item.get("translations")

        if not isinstance(translations, list) or not translations:
            continue

        value = translations[0].get("text")

        if isinstance(value, str) and value.strip():
            translated[original_text] = value.strip()

    return translated


def call_batch(texts, cfg):
    """
    Translate one list of texts.

    The return format remains compatible with the original script:
        {original_text: translated_text}
    """
    return call_azure_translator(texts, cfg)


def retry_delay(attempt, exc):
    """
    Return the delay before another API attempt.

    If Azure sends Retry-After information in a future implementation, that can
    be handled here. For now, exponential backoff is used.
    """
    return min(2 ** attempt, 30)


def translate_group(texts, cfg):
    """
    Retry a batch.

    If a batch continues failing, split it into smaller batches so that one
    problematic request or text does not prevent neighboring texts from being
    translated.

    Texts that never succeed are not returned and will later be marked as
    unresolved.
    """
    done = {}
    remaining = list(texts)

    for attempt in range(cfg.retries):
        if not remaining:
            break

        try:
            done.update(call_batch(remaining, cfg))

        except Exception as exc:
            delay = retry_delay(attempt, exc)

            print(
                f"  Batch of {len(remaining)} text(s) failed "
                f"(attempt {attempt + 1}/{cfg.retries}): {exc}",
                file=sys.stderr,
            )

            if attempt < cfg.retries - 1:
                time.sleep(30*delay)

        remaining = [text for text in remaining if text not in done]

    # Split failed batches recursively. A single text that still fails remains
    # unresolved rather than causing infinite recursion.
    if len(remaining) > 1:
        mid = len(remaining) // 2

        for part in (remaining[:mid], remaining[mid:]):
            done.update(translate_group(part, cfg))

    return done


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

def load_cache(path):
    """
    Load the translation cache.

    If the cache is missing, return an empty dictionary. If it is invalid JSON,
    stop instead of silently discarding previously completed work.
    """
    if not path.exists():
        return {}

    try:
        with open(path, encoding="utf-8") as file:
            cache = json.load(file)
    except json.JSONDecodeError as exc:
        sys.exit(
            f"Cache file is not valid JSON: {path}\n"
            f"Delete or repair the cache before rerunning.\n"
            f"Details: {exc}"
        )

    if not isinstance(cache, dict):
        sys.exit(f"Cache file must contain a JSON object: {path}")

    return cache


def save_cache(cache, path):
    """
    Save the cache atomically.

    The temporary file is replaced only after the JSON has been written
    successfully.
    """
    tmp = path.with_suffix(".tmp")

    with open(tmp, "w", encoding="utf-8") as file:
        json.dump(cache, file, ensure_ascii=False)

    tmp.replace(path)


# ---------------------------------------------------------------------------
# Command-line arguments
# ---------------------------------------------------------------------------

def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Translate Olist review titles/comments using Azure Translator."
    )

    parser.add_argument(
        "--input",
        default=DEFAULT_INPUT,
        help=f"Input CSV. Default: {DEFAULT_INPUT}",
    )

    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Output CSV. Default: {DEFAULT_OUTPUT}",
    )

    parser.add_argument(
        "--title-col",
        default="review_comment_title",
        help="Column containing the Portuguese review title.",
    )

    parser.add_argument(
        "--comment-col",
        default="review_comment_message",
        help="Column containing the Portuguese review comment.",
    )

    parser.add_argument(
        "--source-language",
        default=SOURCE_LANGUAGE,
        help="Azure source-language code. Default: pt",
    )

    parser.add_argument(
        "--target-language",
        default=TARGET_LANGUAGE,
        help="Azure target-language code. Default: en",
    )

    parser.add_argument(
        "--endpoint",
        default=os.getenv("AZURE_TRANSLATOR_ENDPOINT", DEFAULT_ENDPOINT),
        help=(
            "Azure Translator endpoint. Defaults to AZURE_TRANSLATOR_ENDPOINT "
            f"or {DEFAULT_ENDPOINT}"
        ),
    )

    parser.add_argument(
        "--region",
        default=os.getenv("AZURE_TRANSLATOR_REGION", ""),
        help=(
            "Azure resource region. Usually unnecessary for a single-service "
            "Global Translator resource. Defaults to AZURE_TRANSLATOR_REGION."
        ),
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=30,
        help="Number of texts submitted in each API request. Default: 30.",
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of parallel API calls. Default: 4.",
    )

    parser.add_argument(
        "--retries",
        type=int,
        default=5,
        help="Maximum attempts for each batch before splitting it. Default: 3.",
    )

    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="API request timeout in seconds. Default: 60.",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Process only the first N rows. Use this for testing.",
    )

    cfg = parser.parse_args(argv)

    cfg.key = os.getenv("AZURE_TRANSLATOR_KEY", "").strip()
    cfg.endpoint = cfg.endpoint.strip()
    cfg.region = cfg.region.strip()
    cfg.source_language = cfg.source_language.strip()
    cfg.target_language = cfg.target_language.strip()

    if not cfg.key:
        parser.error(
            "AZURE_TRANSLATOR_KEY is not set. Add your Azure Translator key "
            "to this environment variable before running the script."
        )

    if not cfg.endpoint:
        parser.error("The Azure Translator endpoint cannot be blank.")

    if cfg.batch_size < 1:
        parser.error("--batch-size must be at least 1.")

    if cfg.batch_size > 100:
        parser.error("--batch-size cannot be greater than 100.")

    if cfg.workers < 1:
        parser.error("--workers must be at least 1.")

    if cfg.retries < 1:
        parser.error("--retries must be at least 1.")

    if cfg.timeout < 1:
        parser.error("--timeout must be at least 1 second.")

    if cfg.limit is not None and cfg.limit < 1:
        parser.error("--limit must be at least 1.")

    return cfg


# ---------------------------------------------------------------------------
# Validation and helper functions
# ---------------------------------------------------------------------------

def is_blank(value):
    return value is None or str(value).strip() == ""


def validate_batch_character_count(texts, max_characters=10000):
    """
    Split texts so that one batch does not exceed the configured total character
    count.

    The initial list is already constrained by --batch-size. This adds a second
    safety boundary based on the total amount of text submitted.
    """
    batches = []
    current_batch = []
    current_characters = 0

    for text in texts:
        text_length = len(text)

        if text_length > max_characters:
            # Put the oversized text in its own batch. If Azure refuses it, the
            # retry logic leaves that individual text unresolved.
            if current_batch:
                batches.append(current_batch)
                current_batch = []
                current_characters = 0

            batches.append([text])
            continue

        if (
            current_batch
            and current_characters + text_length > max_characters
        ):
            batches.append(current_batch)
            current_batch = []
            current_characters = 0

        current_batch.append(text)
        current_characters += text_length

    if current_batch:
        batches.append(current_batch)

    return batches


def create_batches(texts, batch_size):
    """
    Create request batches constrained by both item count and character count.
    """
    batches = []

    for start in range(0, len(texts), batch_size):
        item_batch = texts[start:start + batch_size]
        batches.extend(validate_batch_character_count(item_batch))

    return batches


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv=None):
    cfg = parse_args(argv)

    in_path = Path(cfg.input)
    out_path = Path(cfg.output)

    if in_path.resolve() == out_path.resolve():
        sys.exit(
            "Refusing to overwrite the input file. "
            "Choose a different --output."
        )

    if not in_path.exists():
        sys.exit(
            f"Input not found: {in_path}\n"
            "Run the command from the repository root or provide --input."
        )

    # Read every column as text. keep_default_na=False preserves blank fields as
    # empty strings instead of converting them to NaN.
    try:
        df = pd.read_csv(
            in_path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8",
        )
    except UnicodeDecodeError:
        sys.exit(
            f"Could not read {in_path} as UTF-8. "
            "Check the CSV encoding."
        )

    for col in (cfg.title_col, cfg.comment_col):
        if col not in df.columns:
            sys.exit(
                f"Column '{col}' was not found.\n"
                f"Available columns: {list(df.columns)}"
            )

    if cfg.limit is not None:
        df = df.head(cfg.limit).copy()

        print(
            f"--limit set: only the first {len(df):,} rows will be processed.\n"
            "Use a separate --output for testing so the test result is not "
            "mistaken for the complete translated dataset."
        )

    title_en = f"{cfg.title_col}_en"
    comment_en = f"{cfg.comment_col}_en"

    for new_col in (title_en, comment_en, "translation_status"):
        if new_col in df.columns:
            sys.exit(
                f"Column '{new_col}' already exists in the input file."
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)

    cache_path = out_path.parent / ".azure_translation_cache.json"
    cache = load_cache(cache_path)

    # Collect unique non-blank text from the title and comment columns.
    wanted = set()

    for col in (cfg.title_col, cfg.comment_col):
        wanted.update(
            value.strip()
            for value in df[col]
            if not is_blank(value)
        )

    todo = sorted(text for text in wanted if text not in cache)

    print(
        f"{len(df):,} rows | "
        f"{len(wanted):,} unique non-blank texts | "
        f"{len(wanted) - len(todo):,} cached | "
        f"{len(todo):,} to translate"
    )

    print(
        f"Translation: {cfg.source_language} -> {cfg.target_language}\n"
        f"Endpoint: {cfg.endpoint}\n"
        f"Region header: {cfg.region or 'not supplied'}"
    )

    if todo:
        # Fail fast before starting the complete dataset.
        try:
            probe = call_batch(["Muito bom, recomendo!"], cfg)

            probe_result = probe.get("Muito bom, recomendo!", "").strip()

            if not probe_result:
                raise RuntimeError(
                    "Azure returned no usable translation for the test text."
                )

            print(f"API check successful: {probe_result}")

        except Exception as exc:
            sys.exit(
                "Azure Translator API check failed.\n"
                f"{exc}\n\n"
                "Check the following:\n"
                "1. AZURE_TRANSLATOR_KEY contains Key 1 or Key 2.\n"
                "2. AZURE_TRANSLATOR_ENDPOINT is correct.\n"
                "3. AZURE_TRANSLATOR_REGION is set if your resource requires it.\n"
                "4. The Azure resource is active and has an appropriate pricing tier."
            )

        batches = create_batches(todo, cfg.batch_size)

        print(
            f"{len(batches):,} API batches | "
            f"batch size up to {cfg.batch_size} | "
            f"{cfg.workers} worker(s)"
        )

        completed = 0
        translated_this_run = 0

        try:
            with ThreadPoolExecutor(max_workers=cfg.workers) as pool:
                future_to_number = {
                    pool.submit(translate_group, batch, cfg): batch_number
                    for batch_number, batch in enumerate(batches, start=1)
                }

                for future in as_completed(future_to_number):
                    batch_number = future_to_number[future]

                    try:
                        result = future.result()
                    except Exception as exc:
                        print(
                            f"  Batch {batch_number} failed unexpectedly: {exc}",
                            file=sys.stderr,
                        )
                        result = {}

                    with _cache_lock:
                        cache.update(result)
                        completed += 1
                        translated_this_run += len(result)

                        if completed % 10 == 0:
                            save_cache(cache, cache_path)

                            print(
                                f"  {completed:,}/{len(batches):,} batches done | "
                                f"{translated_this_run:,} translations received"
                            )

        except KeyboardInterrupt:
            print(
                "\nTranslation interrupted. Saving completed translations...",
                file=sys.stderr,
            )
            raise

        finally:
            # Save completed work on success, exceptions, or Ctrl+C.
            with _cache_lock:
                save_cache(cache, cache_path)

    # Build the output while retaining the original columns and values.
    def translated(value):
        if is_blank(value):
            return ""

        return cache.get(value.strip(), "")

    df[title_en] = df[cfg.title_col].map(translated)
    df[comment_en] = df[cfg.comment_col].map(translated)

    def status(row):
        fields = [
            (row[cfg.title_col], row[title_en]),
            (row[cfg.comment_col], row[comment_en]),
        ]

        needed = [
            (source, translation)
            for source, translation in fields
            if not is_blank(source)
        ]

        if not needed:
            return "empty"

        if all(not is_blank(translation) for _, translation in needed):
            return "translated"

        return "unresolved"

    df["translation_status"] = df.apply(status, axis=1)

    df.to_csv(
        out_path,
        index=False,
        encoding="utf-8",
    )

    counts = df["translation_status"].value_counts()

    print(f"\nSaved {len(df):,} rows to {out_path}")
    print(f"Translation cache: {cache_path}")
    print("\nCoverage for the handoff message:")

    for name in ("translated", "empty", "unresolved"):
        print(f"  {name:<11} {int(counts.get(name, 0)):>8,}")

    unresolved_count = int(counts.get("unresolved", 0))

    if unresolved_count:
        print(
            "\nSome rows are unresolved. You can rerun the same command. "
            "Cached translations will be retained and only missing texts will "
            "be submitted again."
        )


if __name__ == "__main__":
    main()