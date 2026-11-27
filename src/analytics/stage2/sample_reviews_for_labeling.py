#!/usr/bin/env python3
"""
sample_reviews_for_labeling.py  -  Business X-Ray, Stage 2 (Heba)

Picks 100 varied, written reviews from translated_reviews.csv for hand labeling
and splits them 50 development / 50 test.

How the sample is chosen
  * Eligible rows: translation_status == "translated", a written comment (not
    title-only), at least --min-words words, and no duplicate comment text.
  * Star ratings are balanced on purpose (see --quotas) instead of following the
    natural distribution, where about 57% of Olist reviews are 5 stars. That
    gives the sentiment test enough negative, mixed and unclear cases.
  * Inside each star rating the sample is spread over short, medium and long
    comments.
  * Reviews are NOT picked because they look like mismatches. A random draw per
    star is what keeps the later mismatch analysis honest.
  * The development/test split is stratified by star, so both halves look alike.

Outputs (data/stage2/reviews/_labeling/)
  labeling_sheet.csv / .xlsx     what you label. No stars, no split, shuffled.
                                 The .xlsx has a dropdown on the label column.
  sample_manifest_PRIVATE.csv    review_id, order_id, stars, split, length bucket.
                                 Do not open it while labeling. Do not share it.

Run from the repository root:
    python src/analytics/stage2/sample_reviews_for_labeling.py
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

DEFAULT_INPUT = "data/stage2/reviews/translated_reviews.csv"
DEFAULT_OUTDIR = "data/stage2/reviews/_labeling"
DEFAULT_QUOTAS = "1:22,2:14,3:20,4:20,5:24"
DEFAULT_LABELS = "positive,negative,mixed,neutral"
BUCKET_ORDER = ["medium", "long", "short"]  # leftovers go to medium, then long


def parse_quotas(text):
    return {int(k): int(v) for k, v in (pair.split(":") for pair in text.split(","))}


def normalize(text):
    return re.sub(r"[^\w\s]", "", text.lower()).strip()


def sample_stratum(group, quota, seed):
    """Take `quota` rows from one star rating, spread evenly over length buckets."""
    targets = {b: quota // 3 + (1 if i < quota % 3 else 0) for i, b in enumerate(BUCKET_ORDER)}
    parts = []
    for bucket, target in targets.items():
        sub = group[group["len_bucket"] == bucket]
        parts.append(sub.sample(n=min(target, len(sub)), random_state=seed))
    picked = pd.concat(parts)
    missing = quota - len(picked)
    if missing > 0:  # a bucket ran short, fill from the rest of this star rating
        rest = group.drop(picked.index)
        picked = pd.concat([picked, rest.sample(n=min(missing, len(rest)), random_state=seed)])
    return picked


def assign_split(sample, seed):
    """Stratified dev/test split: each star rating is divided as evenly as possible."""
    sample = sample.copy()
    sample["split"] = ""
    counts = {"development": 0, "test": 0}
    for star, group in sample.groupby("stars"):
        idx = group.sample(frac=1, random_state=seed).index.tolist()
        n_dev = len(idx) // 2
        if len(idx) % 2:  # odd group: the extra row goes to the smaller side
            n_dev += 1 if counts["development"] <= counts["test"] else 0
        sample.loc[idx[:n_dev], "split"] = "development"
        sample.loc[idx[n_dev:], "split"] = "test"
        counts["development"] += n_dev
        counts["test"] += len(idx) - n_dev
    return sample


def write_xlsx(sheet, path, labels):
    try:
        from openpyxl.styles import Alignment
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError:
        print("openpyxl not installed, skipped the .xlsx (pip install openpyxl). The .csv is ready.")
        return
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        sheet.to_excel(writer, index=False, sheet_name="labeling")
        ws = writer.sheets["labeling"]
        widths = {"sample_id": 10, "review_id": 14, "order_id": 14, "title_en": 24,
                  "comment_en": 70, "label": 14, "notes": 30, "comment_pt": 50}
        for i, col in enumerate(sheet.columns, start=1):
            ws.column_dimensions[get_column_letter(i)].width = widths.get(col, 16)
            for cell in ws[get_column_letter(i)]:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
        label_col = get_column_letter(list(sheet.columns).index("label") + 1)
        dv = DataValidation(type="list", formula1='"' + ",".join(labels) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{label_col}2:{label_col}{len(sheet) + 1}")


def main(argv=None):
    p = argparse.ArgumentParser(description="Sample reviews for hand labeling.")
    p.add_argument("--input", default=DEFAULT_INPUT)
    p.add_argument("--outdir", default=DEFAULT_OUTDIR)
    p.add_argument("--quotas", default=DEFAULT_QUOTAS, help="stars:count pairs, e.g. 1:22,2:14,...")
    p.add_argument("--labels", default=DEFAULT_LABELS, help="Allowed labels, comma separated.")
    p.add_argument("--min-words", type=int, default=3)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--score-col", default="review_score")
    p.add_argument("--title-col", default="review_comment_title_en")
    p.add_argument("--comment-col", default="review_comment_message_en")
    p.add_argument("--comment-pt-col", default="review_comment_message")
    p.add_argument("--force", action="store_true", help="Overwrite an existing labeling sheet.")
    cfg = p.parse_args(argv)

    quotas = parse_quotas(cfg.quotas)
    labels = [x.strip() for x in cfg.labels.split(",")]
    outdir = Path(cfg.outdir)
    sheet_csv = outdir / "labeling_sheet.csv"
    if sheet_csv.exists() and not cfg.force:
        sys.exit(f"{sheet_csv} already exists. Rerunning could replace labels you already entered. "
                 f"Use --force only if you really want a fresh sample.")

    df = pd.read_csv(cfg.input, dtype=str, keep_default_na=False, encoding="utf-8")
    needed = [cfg.score_col, cfg.title_col, cfg.comment_col, cfg.comment_pt_col,
              "review_id", "order_id", "translation_status"]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        sys.exit(f"Missing columns {missing}. Available: {list(df.columns)}")

    # Eligible pool: translated, written comment, long enough, no copy-paste duplicates.
    pool = df[(df["translation_status"] == "translated") & (df[cfg.comment_col].str.strip() != "")].copy()
    pool["words"] = pool[cfg.comment_col].str.split().str.len()
    pool = pool[pool["words"] >= cfg.min_words]
    pool = pool.sample(frac=1, random_state=cfg.seed)  # shuffle so dedupe keeps a random copy
    pool["_norm"] = pool[cfg.comment_col].map(normalize)
    pool = pool.drop_duplicates("_norm")
    pool["stars"] = pool[cfg.score_col].astype(int)
    pool["len_bucket"] = pd.qcut(pool["words"].rank(method="first"), 3, labels=["short", "medium", "long"]).astype(str)
    print(f"Eligible pool: {len(pool):,} reviews (of {len(df):,} rows)")

    picks = []
    for star, quota in sorted(quotas.items()):
        group = pool[pool["stars"] == star]
        if len(group) < quota:
            print(f"WARNING: only {len(group)} eligible {star}-star reviews, wanted {quota}.")
        picks.append(sample_stratum(group, quota, cfg.seed + star))
    sample = assign_split(pd.concat(picks), cfg.seed)

    # Labeling sheet: shuffled, no stars, no split, no hints.
    sample = sample.sample(frac=1, random_state=cfg.seed + 99).reset_index(drop=True)
    sample.insert(0, "sample_id", [f"S{i:03d}" for i in range(1, len(sample) + 1)])
    sheet = pd.DataFrame({
        "sample_id": sample["sample_id"],
        "review_id": sample["review_id"],
        "order_id": sample["order_id"],
        "title_en": sample[cfg.title_col],
        "comment_en": sample[cfg.comment_col],
        "label": "",
        "notes": "",
        "comment_pt": sample[cfg.comment_pt_col],
    })
    manifest = sample[["sample_id", "review_id", "order_id", "stars", "split", "len_bucket", "words"]]

    outdir.mkdir(parents=True, exist_ok=True)
    sheet.to_csv(sheet_csv, index=False, encoding="utf-8")
    write_xlsx(sheet, outdir / "labeling_sheet.xlsx", labels)
    manifest.to_csv(outdir / "sample_manifest_PRIVATE.csv", index=False, encoding="utf-8")

    print(f"\nSaved {len(sheet)} reviews to {outdir}/")
    print("Allowed labels:", ", ".join(labels))
    print("Split:", manifest["split"].value_counts().to_dict())
    print("Stars x split:\n", pd.crosstab(manifest["stars"], manifest["split"]).to_string())
    print("Length buckets:", manifest["len_bucket"].value_counts().to_dict())
    print("\nLabel without opening sample_manifest_PRIVATE.csv.")


if __name__ == "__main__":
    main()