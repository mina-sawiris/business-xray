#!/usr/bin/env python3
"""
clean.py - repeatable cleaning pipeline for the Olist dataset (Business X-Ray, Stage 1).

Location in repo : src/data/clean.py
Reads            : data/raw/*.csv                      (never modified)
Writes           : data/processed/*.csv                (prepared files for Youssef's loader)
                   data/processed/excluded/*.csv       (rows removed, kept for traceability)
                   docs/stage1_data_preparation/cleaning_log.md                (rows affected by every rule + sanity checks)

Run from anywhere:
    python src/data/clean.py
    python src/data/clean.py --raw data/raw --out data/processed --log docs/stage1_data_preparation/cleaning_log.md

Rules are documented in docs/stage1_data_preparation/cleaning_rules.md. Rule IDs below (ORD-03, REV-01 ...)
match that document. The script is idempotent: same raw input -> same output.

Principles
  * Raw files are only ever read.
  * Rows are never silently lost: removed rows go to data/processed/excluded/.
  * Suspicious-but-possible values are FLAGGED (boolean flag_* columns), not deleted.
  * Review text is kept as written (only leading/trailing spaces are trimmed).
"""
import argparse
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------
# Configuration  (agree names/types with Youssef's schema.sql)
# ----------------------------------------------------------------------
try:
    REPO_ROOT = Path(__file__).resolve().parents[2]
except IndexError:  # script not inside src/data/
    REPO_ROOT = Path.cwd()

RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "translation": "product_category_name_translation.csv",
}

OUT_FILES = {
    "orders": "orders.csv",
    "items": "order_items.csv",
    "payments": "order_payments.csv",
    "reviews": "order_reviews.csv",
    "customers": "customers.csv",
    "sellers": "sellers.csv",
    "products": "products.csv",
    "geolocation": "geolocation.csv",
    "translation": "product_category_translation.csv",
}

# Zip prefixes must stay text, otherwise leading zeros are lost (01001 -> 1001)
ZIP_DTYPES = {
    "customers": {"customer_zip_code_prefix": str},
    "sellers": {"seller_zip_code_prefix": str},
    "geolocation": {"geolocation_zip_code_prefix": str},
}

TS_FORMAT = "%Y-%m-%d %H:%M:%S"
CSV_KW = dict(index=False, date_format=TS_FORMAT, lineterminator="\n", encoding="utf-8")

# Rough bounding box of Brazil (lat, lng) used to drop impossible coordinates
BR_LAT = (-35.0, 6.0)
BR_LNG = (-75.0, -30.0)

# shipping_limit_date more than this many days after purchase is flagged (provisional threshold)
SHIPPING_LIMIT_MAX_DAYS = 90

# Misspelled raw column names -> corrected names (confirm with Youssef before changing)
PRODUCT_RENAMES = {
    "product_name_lenght": "product_name_length",
    "product_description_lenght": "product_description_length",
}

# Categories used by products but absent from Kaggle's translation file, plus the
# placeholder for products without a category. These English names are team-supplied
# and should be confirmed (see cleaning_rules.md, TRN-01).
EXTRA_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
    "unknown": "unknown",
}
UNKNOWN_CATEGORY = "unknown"


# ----------------------------------------------------------------------
# Logging helper
# ----------------------------------------------------------------------
class Log:
    def __init__(self):
        self.rules = []   # (rule_id, table, description, rows_affected)
        self.checks = []  # (name, passed, detail)

    def rule(self, rid, table, text, n):
        n = int(n)
        self.rules.append((rid, table, text, n))
        print(f"  [{rid}] {table}: {text} -> {n:,}")

    def check(self, name, passed, detail=""):
        self.checks.append((name, bool(passed), detail))
        print(f"  [{'PASS' if passed else 'FAIL'}] {name} {detail}")


# ----------------------------------------------------------------------
# Generic helpers
# ----------------------------------------------------------------------
def clean_text(s):
    """Trim leading/trailing whitespace; empty strings become NULL. Inner text untouched."""
    s = s.astype("string").str.strip()
    return s.mask(s.fillna("x") == "")


def trimmed_count(raw):
    nn = raw.dropna().astype("string")
    return int((nn != nn.str.strip()).sum())


def parse_ts(s):
    return pd.to_datetime(s, format="ISO8601", errors="coerce")


def parse_ts_logged(df, cols):
    """Parse timestamp columns in place; return how many non-null values failed to parse."""
    bad = 0
    for c in cols:
        before = df[c].notna().sum()
        df[c] = parse_ts(df[c])
        bad += int(before - df[c].notna().sum())
    return bad


def to_int_if_whole(s):
    nn = s.dropna()
    if len(nn) and (nn % 1 == 0).all():
        return s.astype("Int64")
    return s


def strip_accents(text):
    return "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))


def modal_value(df, key, col):
    """Most frequent value of `col` per `key` (ties broken alphabetically)."""
    counts = df.groupby([key, col]).size().reset_index(name="n")
    counts = counts.sort_values([key, "n", col], ascending=[True, False, True])
    return counts.drop_duplicates(key).set_index(key)[col]


# ----------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------
def load_raw(raw_dir):
    missing = [f for f in RAW_FILES.values() if not (raw_dir / f).exists()]
    if missing:
        sys.exit("ERROR: missing raw files in %s:\n  - %s" % (raw_dir, "\n  - ".join(missing)))
    return {
        name: pd.read_csv(raw_dir / fname, dtype=ZIP_DTYPES.get(name))
        for name, fname in RAW_FILES.items()
    }


# ----------------------------------------------------------------------
# Table cleaners
# ----------------------------------------------------------------------
ORDER_TS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


def clean_orders(raw, log):
    df = raw.copy()
    for c in ["order_id", "customer_id", "order_status"]:
        df[c] = clean_text(df[c])
    df["order_status"] = df["order_status"].str.lower()

    log.rule("ORD-01", "orders", "all orders and all statuses retained (rows removed)", len(raw) - len(df))
    log.rule("ORD-02", "orders", "timestamp values that could not be parsed (set to NULL)", parse_ts_logged(df, ORDER_TS))

    delivered = df["order_status"] == "delivered"
    df["flag_carrier_before_approval"] = df["order_delivered_carrier_date"] < df["order_approved_at"]
    df["flag_delivery_before_carrier"] = df["order_delivered_customer_date"] < df["order_delivered_carrier_date"]
    df["flag_delivered_missing_customer_date"] = delivered & df["order_delivered_customer_date"].isna()
    df["flag_delivered_missing_carrier_date"] = delivered & df["order_delivered_carrier_date"].isna()
    df["flag_undelivered_has_customer_date"] = ~delivered & df["order_delivered_customer_date"].notna()
    flags = [c for c in df.columns if c.startswith("flag_")]
    df["has_timestamp_issue"] = df[flags].any(axis=1)

    log.rule("ORD-03", "orders", "flag: carrier pickup before approval", df["flag_carrier_before_approval"].sum())
    log.rule("ORD-04", "orders", "flag: customer delivery before carrier pickup", df["flag_delivery_before_carrier"].sum())
    log.rule("ORD-05", "orders", "flag: delivered but no customer delivery date", df["flag_delivered_missing_customer_date"].sum())
    log.rule("ORD-06", "orders", "flag: delivered but no carrier date", df["flag_delivered_missing_carrier_date"].sum())
    log.rule("ORD-07", "orders", "flag: not delivered but has customer delivery date", df["flag_undelivered_has_customer_date"].sum())
    log.rule("ORD-08", "orders", "orders with any timestamp flag (retained)", df["has_timestamp_issue"].sum())
    log.rule("ORD-09", "orders", "not delivered and no delivery date (expected, kept as NULL)",
             (~delivered & df["order_delivered_customer_date"].isna()).sum())
    log.rule("ORD-10", "orders", "order_approved_at is NULL (kept as NULL)", df["order_approved_at"].isna().sum())

    cols = ["order_id", "customer_id", "order_status"] + ORDER_TS + flags + ["has_timestamp_issue"]
    return df[cols]


def clean_items(raw, orders, log):
    df = raw.copy()
    for c in ["order_id", "product_id", "seller_id"]:
        df[c] = clean_text(df[c])
    df["order_item_id"] = df["order_item_id"].astype("int64")
    df["price"] = df["price"].astype("float64")
    df["freight_value"] = df["freight_value"].astype("float64")
    bad = parse_ts_logged(df, ["shipping_limit_date"])

    purchase = df["order_id"].map(orders.set_index("order_id")["order_purchase_timestamp"])
    gap = df["shipping_limit_date"] - purchase
    df["flag_shipping_limit_outlier"] = gap > pd.Timedelta(days=SHIPPING_LIMIT_MAX_DAYS)

    log.rule("ITM-01", "items", "all order items retained (rows removed)", len(raw) - len(df))
    log.rule("ITM-02", "items", "shipping_limit_date values that could not be parsed", bad)
    log.rule("ITM-03", "items", f"flag: shipping_limit_date > {SHIPPING_LIMIT_MAX_DAYS} days after purchase", df["flag_shipping_limit_outlier"].sum())
    log.rule("ITM-04", "items", "freight_value = 0 (retained, may be free shipping)", (df["freight_value"] == 0).sum())
    log.rule("ITM-05", "items", "price <= 0 (none expected)", (df["price"] <= 0).sum())
    return df


def clean_payments(raw, log):
    df = raw.copy()
    for c in ["order_id", "payment_type"]:
        df[c] = clean_text(df[c])
    df["payment_type"] = df["payment_type"].str.lower()
    df["payment_sequential"] = df["payment_sequential"].astype("int64")
    df["payment_installments"] = df["payment_installments"].astype("int64")
    df["payment_value"] = df["payment_value"].astype("float64")

    df["flag_invalid_payment"] = (
        (df["payment_value"] <= 0)
        | (df["payment_type"] == "not_defined")
        | (df["payment_installments"] == 0)
    )
    log.rule("PAY-01", "payments", "all payment rows retained (rows removed)", len(raw) - len(df))
    log.rule("PAY-02", "payments", "flag: payment_value <= 0, type 'not_defined' or 0 installments", df["flag_invalid_payment"].sum())
    log.rule("PAY-03", "payments", "orders with more than one payment row (aggregate before joining)",
             (df.groupby("order_id").size() > 1).sum())
    return df


def clean_reviews(raw, orders, log):
    df = raw.copy()
    for c in ["review_id", "order_id"]:
        df[c] = clean_text(df[c])
    log.rule("REV-03a", "reviews", "review_comment_title trimmed of leading/trailing spaces", trimmed_count(raw["review_comment_title"]))
    log.rule("REV-03b", "reviews", "review_comment_message trimmed of leading/trailing spaces", trimmed_count(raw["review_comment_message"]))
    df["review_comment_title"] = clean_text(df["review_comment_title"])
    df["review_comment_message"] = clean_text(df["review_comment_message"])
    df["review_score"] = df["review_score"].astype("int64")
    bad = parse_ts_logged(df, ["review_creation_date", "review_answer_timestamp"])
    log.rule("REV-02", "reviews", "review timestamps that could not be parsed", bad)

    # REV-01: keep ONE review per order = the most recently answered; ties -> later file position
    df["_pos"] = np.arange(len(df))
    df = df.sort_values(
        ["order_id", "review_answer_timestamp", "review_creation_date", "_pos"], kind="mergesort"
    )
    kept = df.drop_duplicates("order_id", keep="last")
    superseded = df.loc[~df.index.isin(kept.index)].drop(columns="_pos")
    kept = kept.drop(columns="_pos").sort_values("order_id").reset_index(drop=True)
    log.rule("REV-01", "reviews", "older reviews of the same order moved to excluded/ (one review per order kept)", len(superseded))
    log.rule("REV-01b", "reviews", "review_id still shared by several orders after REV-01 (so review_id is NOT a primary key)",
             kept.duplicated("review_id").sum())

    kept["has_comment"] = kept["review_comment_message"].notna()
    purchase = kept["order_id"].map(orders.set_index("order_id")["order_purchase_timestamp"])
    kept["flag_review_before_purchase"] = kept["review_creation_date"] < purchase
    log.rule("REV-04", "reviews", "reviews with a text comment (has_comment = true)", kept["has_comment"].sum())
    log.rule("REV-05", "reviews", "flag: review created before the order's purchase time", kept["flag_review_before_purchase"].sum())
    msg = kept["review_comment_message"].dropna()
    log.rule("REV-06", "reviews", "comments with <= 2 characters (retained, left for NLP stage)", (msg.str.len() <= 2).sum())
    log.rule("REV-07", "reviews", "comments containing line breaks (retained; loader must read quoted CSV)", msg.str.contains(r"[\r\n]", regex=True).sum())

    cols = [
        "order_id", "review_id", "review_score", "review_comment_title", "review_comment_message",
        "review_creation_date", "review_answer_timestamp", "has_comment", "flag_review_before_purchase",
    ]
    return kept[cols], superseded[[c for c in raw.columns]]


def clean_customers(raw, log):
    df = raw.copy()
    for c in ["customer_id", "customer_unique_id", "customer_city", "customer_state"]:
        df[c] = clean_text(df[c])
    df["customer_state"] = df["customer_state"].str.upper()
    df["customer_zip_code_prefix"] = clean_text(df["customer_zip_code_prefix"]).str.zfill(5)
    log.rule("CUS-01", "customers", "all customers retained (rows removed)", len(raw) - len(df))
    return df


def clean_sellers(raw, log):
    df = raw.copy()
    for c in ["seller_id", "seller_city", "seller_state"]:
        df[c] = clean_text(df[c])
    df["seller_state"] = df["seller_state"].str.upper()
    df["seller_zip_code_prefix"] = clean_text(df["seller_zip_code_prefix"]).str.zfill(5)
    log.rule("SEL-01", "sellers", "all sellers retained (rows removed)", len(raw) - len(df))
    return df


def clean_translation(raw, log):
    df = raw.copy()
    for c in df.columns:
        df[c] = clean_text(df[c])
    existing = set(df["product_category_name"])
    extra = [(k, v) for k, v in EXTRA_TRANSLATIONS.items() if k not in existing]
    if extra:
        df = pd.concat([df, pd.DataFrame(extra, columns=df.columns)], ignore_index=True)
    log.rule("TRN-01", "translation", "rows added for categories missing from Kaggle's file (+ 'unknown')", len(extra))
    return df


def clean_products(raw, translation, log):
    df = raw.rename(columns=PRODUCT_RENAMES).copy()
    log.rule("PRD-01", "products", "misspelled columns renamed (lenght -> length)", len(PRODUCT_RENAMES))
    df["product_id"] = clean_text(df["product_id"])
    df["product_category_name"] = clean_text(df["product_category_name"])

    n_missing_cat = df["product_category_name"].isna().sum()
    df["product_category_name"] = df["product_category_name"].fillna(UNKNOWN_CATEGORY)
    log.rule("PRD-02", "products", f"missing category set to '{UNKNOWN_CATEGORY}'", n_missing_cat)

    zero_w = df["product_weight_g"] == 0
    df.loc[zero_w, "product_weight_g"] = np.nan
    log.rule("PRD-03", "products", "product_weight_g = 0 is impossible -> set to NULL", zero_w.sum())

    dims = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    df["flag_missing_dimensions"] = df[dims].isna().any(axis=1)
    log.rule("PRD-04", "products", "flag: weight or any dimension is NULL (not imputed)", df["flag_missing_dimensions"].sum())

    for c in ["product_name_length", "product_description_length", "product_photos_qty"] + dims:
        df[c] = to_int_if_whole(df[c])
    log.rule("PRD-06", "products", "products with NULL name/description length and photo count (kept NULL)", df["product_photos_qty"].isna().sum())

    # Any category still missing from the translation table is added with its own name (expected: 0)
    unmapped = sorted(set(df["product_category_name"]) - set(translation["product_category_name"]))
    if unmapped:
        add = pd.DataFrame({"product_category_name": unmapped, "product_category_name_english": unmapped})
        translation = pd.concat([translation, add], ignore_index=True)
    log.rule("TRN-02", "translation", "extra categories found in products and added with identity name (expected 0)", len(unmapped))

    mapping = translation.set_index("product_category_name")["product_category_name_english"]
    df["product_category_name_english"] = df["product_category_name"].map(mapping)
    log.rule("PRD-05", "products", "English category name added", df["product_category_name_english"].notna().sum())

    cols = [
        "product_id", "product_category_name", "product_category_name_english",
        "product_name_length", "product_description_length", "product_photos_qty",
    ] + dims + ["flag_missing_dimensions"]
    return df[cols], translation


def clean_geolocation(raw, log):
    df = raw.copy()
    df.columns = ["zip_code_prefix", "lat", "lng", "city", "state"]
    df["zip_code_prefix"] = clean_text(df["zip_code_prefix"]).str.zfill(5)
    df["state"] = clean_text(df["state"]).str.upper()
    df["city"] = clean_text(df["city"]).str.lower()
    uniq = df["city"].dropna().unique()
    df["city"] = df["city"].map({u: strip_accents(u) for u in uniq})

    # How messy is it before we aggregate? (info only)
    log.rule("GEO-00a", "geolocation", "zip prefixes with more than one state (resolved by most frequent)",
             (df.groupby("zip_code_prefix")["state"].nunique() > 1).sum())

    n0 = len(df)
    df = df.drop_duplicates()
    log.rule("GEO-01", "geolocation", "exact duplicate rows dropped", n0 - len(df))

    n1 = len(df)
    inside = df["lat"].between(*BR_LAT) & df["lng"].between(*BR_LNG)
    df = df[inside]
    log.rule("GEO-02", "geolocation", "rows with coordinates outside Brazil dropped", n1 - len(df))

    log.rule("GEO-03", "geolocation", "zip prefixes with more than one city spelling (after accent/case normalisation)",
             (df.groupby("zip_code_prefix")["city"].nunique() > 1).sum())

    agg = df.groupby("zip_code_prefix").agg(
        lat=("lat", "median"), lng=("lng", "median"), n_points=("lat", "size")
    )
    agg["city"] = modal_value(df, "zip_code_prefix", "city")
    agg["state"] = modal_value(df, "zip_code_prefix", "state")
    agg = agg.reset_index()[["zip_code_prefix", "lat", "lng", "city", "state", "n_points"]]
    agg = agg.rename(columns={
        "zip_code_prefix": "geolocation_zip_code_prefix",
        "lat": "geolocation_lat", "lng": "geolocation_lng",
        "city": "geolocation_city", "state": "geolocation_state",
    })
    log.rule("GEO-04", "geolocation", "rows after aggregating to one row per zip prefix", len(agg))
    return agg


# ----------------------------------------------------------------------
# Integrity info + sanity checks
# ----------------------------------------------------------------------
def integrity_info(t, log):
    o, it, pay, rev = t["orders"], t["items"], t["payments"], t["reviews"]
    log.rule("INT-01", "orders", "orders with NO items (retained, flagged only by status)", (~o["order_id"].isin(set(it["order_id"]))).sum())
    log.rule("INT-02", "orders", "orders with NO payment (retained)", (~o["order_id"].isin(set(pay["order_id"]))).sum())
    log.rule("INT-03", "orders", "orders with NO review (retained)", (~o["order_id"].isin(set(rev["order_id"]))).sum())
    items_total = (it["price"] + it["freight_value"]).groupby(it["order_id"]).sum()
    pay_total = pay["payment_value"].groupby(pay["order_id"]).sum()
    both = pd.concat([items_total.rename("i"), pay_total.rename("p")], axis=1, join="inner")
    log.rule("INT-04", "orders", "orders where |items total - payments total| > 1.00 (not corrected)", ((both["i"] - both["p"]).abs() > 1.0).sum())
    cz = set(t["customers"]["customer_zip_code_prefix"])
    gz = set(t["geolocation"]["geolocation_zip_code_prefix"])
    log.rule("INT-05", "customers", "distinct customer zip prefixes with no geolocation row (no FK enforced)", len(cz - gz))


def sanity_checks(t, raw, log):
    def unique(table, cols):
        dup = int(t[table].duplicated(subset=cols).sum())
        nul = int(t[table][cols].isna().any(axis=1).sum())
        log.check(f"PK {table}{cols} unique and not null", dup == 0 and nul == 0, f"(duplicates={dup}, nulls={nul})")

    unique("orders", ["order_id"])
    unique("items", ["order_id", "order_item_id"])
    unique("payments", ["order_id", "payment_sequential"])
    unique("reviews", ["order_id"])
    unique("customers", ["customer_id"])
    unique("sellers", ["seller_id"])
    unique("products", ["product_id"])
    unique("geolocation", ["geolocation_zip_code_prefix"])
    unique("translation", ["product_category_name"])

    def fk(child, ccol, parent, pcol):
        orphans = int((~t[child][ccol].isin(set(t[parent][pcol]))).sum())
        log.check(f"FK {child}.{ccol} -> {parent}.{pcol}", orphans == 0, f"(orphans={orphans})")

    fk("orders", "customer_id", "customers", "customer_id")
    fk("items", "order_id", "orders", "order_id")
    fk("items", "product_id", "products", "product_id")
    fk("items", "seller_id", "sellers", "seller_id")
    fk("payments", "order_id", "orders", "order_id")
    fk("reviews", "order_id", "orders", "order_id")
    fk("products", "product_category_name", "translation", "product_category_name")

    # Tables that must not lose rows
    for name in ["orders", "items", "payments", "customers", "sellers", "products"]:
        log.check(f"row count {name} unchanged vs raw", len(t[name]) == len(raw[name]), f"(raw={len(raw[name]):,}, clean={len(t[name]):,})")
    log.check("reviews: one row per order", len(t["reviews"]) == raw["reviews"]["order_id"].nunique(),
              f"(distinct raw orders={raw['reviews']['order_id'].nunique():,}, clean={len(t['reviews']):,})")
    return all(ok for _, ok, _ in log.checks)


# ----------------------------------------------------------------------
# Writing outputs
# ----------------------------------------------------------------------
def write_outputs(t, excluded, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in t.items():
        df.to_csv(out_dir / OUT_FILES[name], **CSV_KW)
    if excluded:
        (out_dir / "excluded").mkdir(exist_ok=True)
        for fname, df in excluded.items():
            df.to_csv(out_dir / "excluded" / fname, **CSV_KW)


def write_log(t, raw, log, log_path, ok):
    L = ["# Cleaning log", "",
         "Generated by `src/data/clean.py`. Do not edit by hand: re-run the script. "
         "Rule meanings are in `docs/stage1_data_preparation/cleaning_rules.md`.", "",
         f"pandas {pd.__version__}", "", "## Rows affected per rule", "",
         "| rule | table | what | rows |", "|---|---|---|---|"]
    for rid, table, text, n in log.rules:
        L.append(f"| {rid} | {table} | {text} | {n:,} |")
    L += ["", "## Output files", "", "| file | rows (raw) | rows (clean) | columns |", "|---|---|---|---|"]
    for name, df in t.items():
        L.append(f"| {OUT_FILES[name]} | {len(raw[name]):,} | {len(df):,} | {df.shape[1]} |")
    L += ["", "## Sanity checks", "", f"Overall: **{'ALL PASSED' if ok else 'FAILURES - do not hand over'}**", "",
          "| check | result | detail |", "|---|---|---|"]
    for name, passed, detail in log.checks:
        L.append(f"| {name} | {'PASS' if passed else 'FAIL'} | {detail} |")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Clean the raw Olist CSVs (raw files are never modified).")
    ap.add_argument("--raw", default=str(REPO_ROOT / "data" / "raw"))
    ap.add_argument("--out", default=str(REPO_ROOT / "data" / "processed"))
    ap.add_argument("--log", default=str(REPO_ROOT / "docs" / "stage1_data_preparation" / "cleaning_log.md"))
    args = ap.parse_args()

    raw_dir, out_dir, log_path = Path(args.raw), Path(args.out), Path(args.log)
    if raw_dir.resolve() == out_dir.resolve():
        sys.exit("ERROR: --out must be different from --raw (raw files must never be overwritten).")

    log = Log()
    raw = load_raw(raw_dir)
    print("Cleaning ...")

    t = {}
    t["translation"] = clean_translation(raw["translation"], log)
    t["orders"] = clean_orders(raw["orders"], log)
    t["items"] = clean_items(raw["items"], t["orders"], log)
    t["payments"] = clean_payments(raw["payments"], log)
    t["reviews"], superseded = clean_reviews(raw["reviews"], t["orders"], log)
    t["customers"] = clean_customers(raw["customers"], log)
    t["sellers"] = clean_sellers(raw["sellers"], log)
    t["products"], t["translation"] = clean_products(raw["products"], t["translation"], log)
    t["geolocation"] = clean_geolocation(raw["geolocation"], log)

    print("Integrity information ...")
    integrity_info(t, log)

    print("Sanity checks ...")
    ok = sanity_checks(t, raw, log)

    write_log(t, raw, log, log_path, ok)
    if not ok:
        print(f"\nSanity checks FAILED - see {log_path}. Prepared files were NOT written.")
        sys.exit(1)

    write_outputs(t, {"order_reviews_superseded.csv": superseded}, out_dir)
    print(f"\nPrepared files written to {out_dir}")
    print(f"Log written to {log_path}")


if __name__ == "__main__":
    main()