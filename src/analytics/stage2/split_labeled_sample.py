
"""Split 100 labeled reviews into development + test.

Run once before model comparison or tuning:
    python src/analytics/stage2/split_labeled_sample.py

If the labeled Excel file is not in the default location:
    python src/analytics/stage2/split_labeled_sample.py --sheet PATH_TO_FILE

Outputs:
    development_labels.csv          order_id, label
    test_texts.csv               order_id
    _labeling/test_labels_PRIVATE.csv  order_id, label
"""

from __future__ import annotations

import argparse

import pandas as pd

from score_sentiment import LABELS, REVIEWS_DIR, load_reviews, norm_label


LABEL_DIR = REVIEWS_DIR / "_labeling"

CSV_SHEET = LABEL_DIR / "labeling_sheet.csv"
EXCEL_SHEET = LABEL_DIR / "labeling_sheet.xlsx"

DEV = REVIEWS_DIR / "development_labels.csv"
TEST_TEXTS = REVIEWS_DIR / "test_texts.csv"
TEST_LABELS = LABEL_DIR / "test_labels_PRIVATE.csv"


def get_default_sheet():
    """Prefer Excel if it exists, otherwise use CSV."""
    if EXCEL_SHEET.exists():
        return EXCEL_SHEET
    return CSV_SHEET


def main(argv=None):
    ap = argparse.ArgumentParser()

    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing split only before tuning."
    )
    ap.add_argument(
        "--sheet",
        default=None,
        help="Path to labeled CSV or Excel file."
    )

    args = ap.parse_args(argv)

    # Prevent accidental re-splitting after tuning.
    if (
        DEV.exists()
        or TEST_TEXTS.exists()
        or TEST_LABELS.exists()
    ) and not args.force:
        raise SystemExit(
            "A split already exists. Do not re-split after tuning.\n"
            "Use --force only if you have NOT started comparing/tuning models."
        )

    # Choose the labeling file.
    sheet_path = args.sheet if args.sheet else get_default_sheet()

    # Read CSV or Excel.
    if str(sheet_path).lower().endswith((".xlsx", ".xls")):
        sheet = pd.read_excel(sheet_path)
    else:
        sheet = pd.read_csv(sheet_path)

    print(f"Read {len(sheet)} rows from {sheet_path}")

    # Required columns.
    required = {"order_id", "label"}

    missing_columns = required - set(sheet.columns)

    if missing_columns:
        raise SystemExit(
            f"Missing required columns: {missing_columns}\n"
            f"Available columns: {list(sheet.columns)}"
        )

    # Check for empty labels.
    blank = (
        sheet["label"].isna()
        | (sheet["label"].astype(str).str.strip() == "")
    )

    if blank.any():
        sample_ids = (
            sheet.loc[blank, "sample_id"].tolist()
            if "sample_id" in sheet.columns
            else "n/a"
        )

        raise SystemExit(
            f"{int(blank.sum())} rows have empty labels.\n"
            f"Sample IDs: {sample_ids}\n"
            "Make sure you are using Heba's completed labeling file."
        )

    # Normalize labels.
    sheet = sheet.copy()
    sheet["label"] = sheet["label"].map(norm_label)

    # Validate labels against the four supported classes.
    invalid = ~sheet["label"].isin(LABELS)

    if invalid.any():
        raise SystemExit(
            "Invalid labels found:\n"
            f"{sheet.loc[invalid, 'label'].value_counts().to_string()}\n"
            f"Allowed labels: {LABELS}"
        )

    # Validate order IDs.
    if sheet["order_id"].isna().any():
        raise SystemExit("Some rows have missing order_id.")

    if not sheet["order_id"].is_unique:
        raise SystemExit("Duplicate order_id values in labeling sheet.")

    if len(sheet) != 100:
        print(f"WARNING: Expected 100 reviews, but found {len(sheet)}.")

    if len(sheet) % 2 != 0:
        raise SystemExit(
            f"{len(sheet)} rows: cannot create equal development/test sets."
        )

    # Confirm all order IDs exist in the original reviews data.
    rev = load_reviews().set_index("order_id")

    unknown = ~sheet["order_id"].isin(rev.index)

    if unknown.any():
        raise SystemExit(
            f"{int(unknown.sum())} order_id values "
            "are not present in translated_reviews.csv."
        )

    # Check translated text availability.
    no_text = ~sheet["order_id"].map(rev["has_text"]).astype(bool)

    if no_text.any():
        print(
            f"WARNING: {int(no_text.sum())} reviews have no translated text. "
            "They may be skipped during evaluation."
        )

    # Reproducible shuffle.
    shuffled = sheet.sample(
        frac=1,
        random_state=args.seed
    )

    # Stratified 50/50 split.
    dev_parts = []
    test_parts = []
    give_dev = True

    labels_sorted = sorted(
        shuffled["label"].unique(),
        key=lambda label: -(shuffled["label"] == label).sum()
    )

    for label in labels_sorted:
        group = shuffled[shuffled["label"] == label]

        half = len(group) // 2

        dev_group = group.iloc[:half]
        test_group = group.iloc[half:2 * half]

        # If a class has an odd count, alternate
        # which side receives the extra sample.
        if len(group) % 2 == 1:
            extra = group.iloc[2 * half:]

            if give_dev:
                dev_group = pd.concat([dev_group, extra])
            else:
                test_group = pd.concat([test_group, extra])

            give_dev = not give_dev

        dev_parts.append(dev_group)
        test_parts.append(test_group)

    dev = pd.concat(dev_parts).sample(frac=1, random_state=args.seed)
    test = pd.concat(test_parts).sample(frac=1, random_state=args.seed)

    # Safety checks.
    assert len(dev) == len(test) == len(sheet) // 2
    assert set(dev["order_id"]).isdisjoint(set(test["order_id"]))
    assert set(dev["order_id"]) | set(test["order_id"]) == set(sheet["order_id"])

    # Save output files.
    DEV.parent.mkdir(parents=True, exist_ok=True)
    LABEL_DIR.mkdir(parents=True, exist_ok=True)

    dev[["order_id", "label"]].to_csv(DEV, index=False)
    test[["order_id"]].to_csv(TEST_TEXTS, index=False)
    test[["order_id", "label"]].to_csv(TEST_LABELS, index=False)

    print("\nSplit completed successfully!")
    print(f"Development: {len(dev)} rows -> {DEV}")
    print(f"Test:       {len(test)} rows -> {TEST_TEXTS}")
    print(f"Private test labels -> {TEST_LABELS}")

    print("\nLabel distribution:")
    summary = pd.DataFrame({
        "All_100": sheet["label"].value_counts(),
        "Development": dev["label"].value_counts(),
        "Test": test["label"].value_counts(),
    }).reindex(LABELS).fillna(0).astype(int)

    print(summary.to_string())

    print(
        "\nIMPORTANT: Do not open test_labels_PRIVATE.csv "
        "until test_predictions.csv has been generated."
    )


if __name__ == "__main__":
    main()
