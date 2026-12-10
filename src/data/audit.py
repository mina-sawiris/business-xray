#!/usr/bin/env python3
"""
audit.py - read-only data-quality audit of the 9 Olist CSV files.

Location in repo : src/data/audit.py
Reads            : data/raw/*.csv          (never modified)
Writes           : docs/stage1_data_preparation/audit_report.md    (plus the same text on screen)

Run from the repo root:
    python src/data/audit.py
    python src/data/audit.py --raw data/raw --out docs/stage1_data_preparation/audit_report.md

The report is meant to drive cleaning_rules.md: every number here is a
candidate rule (retain / correct / exclude / flag).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
FILES = {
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

# Expected key per table (None = no natural key; duplicates checked on full row)
KEYS = {
    "orders": ["order_id"],
    "items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_id"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
    "products": ["product_id"],
    "geolocation": None,
    "translation": ["product_category_name"],
}

TIMESTAMP_COLS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "items": ["shipping_limit_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}

# Zip prefixes must be read as text, otherwise leading zeros are lost (01001 -> 1001)
STRING_DTYPES = {
    "customers": {"customer_zip_code_prefix": str},
    "sellers": {"seller_zip_code_prefix": str},
    "geolocation": {"geolocation_zip_code_prefix": str},
}

# Rough bounding box of Brazil, used only to flag obviously wrong coordinates
BR_LAT = (-35.0, 6.0)
BR_LNG = (-75.0, -30.0)

REPORT = []


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
def out(line=""):
    REPORT.append(line)
    print(line)


def h(level, text):
    out()
    out("#" * level + " " + text)
    out()


def md_table(rows, header):
    out("| " + " | ".join(header) + " |")
    out("|" + "|".join(["---"] * len(header)) + "|")
    for r in rows:
        out("| " + " | ".join(str(x) for x in r) + " |")
    out()


def pct(n, total):
    return f"{(100 * n / total):.2f}%" if total else "n/a"


def finding(label, n, total=None):
    """One-line finding. Flags non-zero counts so they stand out."""
    mark = "  <-- check" if n else ""
    extra = f" ({pct(n, total)})" if total else ""
    out(f"- {label}: **{n:,}**{extra}{mark}")


# ----------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------
def load_all(raw_dir):
    tables = {}
    missing = []
    for name, fname in FILES.items():
        path = raw_dir / fname
        if not path.exists():
            missing.append(fname)
            continue
        tables[name] = pd.read_csv(path, dtype=STRING_DTYPES.get(name))
    if missing:
        print("ERROR: missing files in", raw_dir)
        for m in missing:
            print("  -", m)
        sys.exit(1)
    return tables


# ----------------------------------------------------------------------
# Per-table generic audit
# ----------------------------------------------------------------------
def audit_generic(name, df):
    h(2, f"Table: {name}  ({FILES[name]})")
    n = len(df)
    out(f"Rows: **{n:,}**   Columns: **{df.shape[1]}**")
    out()

    # Columns: dtype, nulls, distinct
    rows = []
    for c in df.columns:
        nulls = int(df[c].isna().sum())
        rows.append((c, str(df[c].dtype), f"{nulls:,}", pct(nulls, n), f"{df[c].nunique(dropna=True):,}"))
    md_table(rows, ["column", "dtype", "nulls", "null %", "distinct"])

    # Duplicates
    out("**Duplicates**")
    out()
    finding("Exact duplicate rows", int(df.duplicated().sum()), n)
    key = KEYS.get(name)
    if key:
        finding(f"Rows with a repeated key {key} (extra copies)", int(df.duplicated(subset=key).sum()), n)
        finding(f"Rows with a null in key {key}", int(df[key].isna().any(axis=1).sum()), n)

    # Whitespace in text columns
    ws_cols = []
    for c in df.select_dtypes(include="object").columns:
        s = df[c].dropna().astype(str)
        k = int((s != s.str.strip()).sum())
        if k:
            ws_cols.append((c, k))
    out()
    out("**Leading/trailing whitespace in text columns**")
    out()
    if ws_cols:
        for c, k in ws_cols:
            finding(c, k)
    else:
        out("- none found")

    # Column-name hygiene
    odd = [c for c in df.columns if "lenght" in c]
    if odd:
        out()
        out(f"**Misspelled column names** (consider renaming in clean.py, agree with Youssef): `{odd}`")


# ----------------------------------------------------------------------
# Timestamps
# ----------------------------------------------------------------------
def parse_ts(df, col):
    return pd.to_datetime(df[col], errors="coerce")


def audit_timestamps(t):
    h(2, "Timestamps")
    for name, cols in TIMESTAMP_COLS.items():
        df = t[name]
        h(3, f"{name}")
        rows = []
        for c in cols:
            raw_non_null = int(df[c].notna().sum())
            parsed = parse_ts(df, c)
            unparseable = int(raw_non_null - parsed.notna().sum())
            rows.append((c, f"{raw_non_null:,}", f"{unparseable:,}",
                         str(parsed.min()), str(parsed.max())))
        md_table(rows, ["column", "non-null", "unparseable", "min", "max"])

    # Order lifecycle logic
    h(3, "orders: lifecycle sequence")
    o = t["orders"].copy()
    for c in TIMESTAMP_COLS["orders"]:
        o[c] = parse_ts(o, c)
    n = len(o)
    checks = [
        ("approved BEFORE purchase", "order_approved_at", "order_purchase_timestamp"),
        ("carrier pickup BEFORE approval", "order_delivered_carrier_date", "order_approved_at"),
        ("customer delivery BEFORE carrier pickup", "order_delivered_customer_date", "order_delivered_carrier_date"),
        ("customer delivery BEFORE purchase", "order_delivered_customer_date", "order_purchase_timestamp"),
        ("estimated delivery BEFORE purchase", "order_estimated_delivery_date", "order_purchase_timestamp"),
    ]
    for label, early_should_be_later, later_should_be_earlier in checks:
        a, b = o[early_should_be_later], o[later_should_be_earlier]
        finding(label, int((a < b).sum()), n)

    out()
    out("**Order status vs delivery dates**")
    out()
    md_table(
        [(k, f"{v:,}", pct(v, n)) for k, v in o["order_status"].value_counts(dropna=False).items()],
        ["order_status", "orders", "share"],
    )
    delivered = o["order_status"] == "delivered"
    finding("status=delivered but no customer delivery date", int((delivered & o["order_delivered_customer_date"].isna()).sum()))
    finding("status=delivered but no carrier date", int((delivered & o["order_delivered_carrier_date"].isna()).sum()))
    finding("status<>delivered but HAS a customer delivery date", int((~delivered & o["order_delivered_customer_date"].notna()).sum()))
    finding("status<>delivered and no delivery date (expected, not errors)", int((~delivered & o["order_delivered_customer_date"].isna()).sum()))

    # Reviews sequence
    h(3, "reviews: sequence")
    r = t["reviews"].copy()
    for c in TIMESTAMP_COLS["reviews"]:
        r[c] = parse_ts(r, c)
    finding("review answered BEFORE it was created", int((r["review_answer_timestamp"] < r["review_creation_date"]).sum()), len(r))

    # Review vs order purchase
    m = r.merge(o[["order_id", "order_purchase_timestamp"]], on="order_id", how="left")
    finding("review created BEFORE order purchase", int((m["review_creation_date"] < m["order_purchase_timestamp"]).sum()), len(r))


# ----------------------------------------------------------------------
# Table-specific checks
# ----------------------------------------------------------------------
def audit_items(df):
    h(3, "items: values")
    n = len(df)
    finding("price <= 0", int((df["price"] <= 0).sum()), n)
    finding("freight_value < 0", int((df["freight_value"] < 0).sum()), n)
    finding("freight_value = 0", int((df["freight_value"] == 0).sum()), n)
    out(f"- price: min {df['price'].min():.2f}, median {df['price'].median():.2f}, p99 {df['price'].quantile(.99):.2f}, max {df['price'].max():.2f}")
    out(f"- freight_value: min {df['freight_value'].min():.2f}, median {df['freight_value'].median():.2f}, p99 {df['freight_value'].quantile(.99):.2f}, max {df['freight_value'].max():.2f}")
    per_order = df.groupby("order_id").size()
    out(f"- items per order: mean {per_order.mean():.2f}, max {per_order.max()}; orders with >1 item: {(per_order > 1).sum():,}")


def audit_payments(df):
    h(3, "payments: values")
    n = len(df)
    finding("payment_value <= 0", int((df["payment_value"] <= 0).sum()), n)
    finding("payment_installments = 0", int((df["payment_installments"] == 0).sum()), n)
    finding("payment_type = 'not_defined'", int((df["payment_type"] == "not_defined").sum()), n)
    out()
    md_table(
        [(k, f"{v:,}") for k, v in df["payment_type"].value_counts(dropna=False).items()],
        ["payment_type", "rows"],
    )
    per_order = df.groupby("order_id").size()
    out(f"- orders with >1 payment row: **{(per_order > 1).sum():,}** (joining payments to orders multiplies rows - aggregate first)")


def audit_reviews(df):
    h(3, "reviews: values")
    n = len(df)
    finding("review_score outside 1-5", int((~df["review_score"].between(1, 5)).sum()), n)
    out()
    md_table(
        [(k, f"{v:,}", pct(v, n)) for k, v in df["review_score"].value_counts(dropna=False).sort_index().items()],
        ["review_score", "reviews", "share"],
    )
    finding("empty review_comment_message", int(df["review_comment_message"].isna().sum()), n)
    finding("empty review_comment_title", int(df["review_comment_title"].isna().sum()), n)
    per_order = df.groupby("order_id").size()
    finding("orders with MORE THAN ONE review", int((per_order > 1).sum()), len(per_order))
    finding("review_ids that appear on more than one row", int((df["review_id"].value_counts() > 1).sum()))
    # Same review_id used on different orders?
    multi_order = df.groupby("review_id")["order_id"].nunique()
    finding("review_ids shared by DIFFERENT orders", int((multi_order > 1).sum()))
    # Comment text quality
    msg = df["review_comment_message"].dropna().astype(str)
    finding("comments with <= 2 characters (likely noise)", int((msg.str.strip().str.len() <= 2).sum()), len(msg))
    finding("comments containing line breaks / carriage returns", int(msg.str.contains(r"[\r\n]", regex=True).sum()), len(msg))


def audit_products(df, translation):
    h(3, "products: values")
    n = len(df)
    finding("missing product_category_name", int(df["product_category_name"].isna().sum()), n)
    finding("missing weight/length/height/width", int(df[["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]].isna().any(axis=1).sum()), n)
    finding("product_weight_g = 0", int((df["product_weight_g"] == 0).sum()), n)
    finding("any dimension <= 0", int((df[["product_length_cm", "product_height_cm", "product_width_cm"]] <= 0).any(axis=1).sum()), n)
    finding("product_photos_qty missing", int(df["product_photos_qty"].isna().sum()), n)
    known = set(translation["product_category_name"])
    cats = df["product_category_name"].dropna()
    missing_cats = sorted(set(cats) - known)
    finding("distinct categories with NO English translation", len(missing_cats))
    if missing_cats:
        out(f"  - {missing_cats}")


def audit_geolocation(df):
    h(3, "geolocation: values")
    n = len(df)
    zip_col = "geolocation_zip_code_prefix"
    out(f"- distinct zip prefixes: **{df[zip_col].nunique():,}** vs rows **{n:,}**  (avg {n / df[zip_col].nunique():.1f} rows per prefix)")
    bad = ~df["geolocation_lat"].between(*BR_LAT) | ~df["geolocation_lng"].between(*BR_LNG)
    finding("coordinates outside Brazil bounding box", int(bad.sum()), n)
    finding("zip prefixes not 5 digits", int((df[zip_col].astype(str).str.len() != 5).sum()), n)
    state_per_zip = df.groupby(zip_col)["geolocation_state"].nunique()
    finding("zip prefixes mapped to more than one state", int((state_per_zip > 1).sum()))
    city_per_zip = df.groupby(zip_col)["geolocation_city"].nunique()
    finding("zip prefixes mapped to more than one city spelling", int((city_per_zip > 1).sum()))


def audit_customers(df):
    h(3, "customers: values")
    n = len(df)
    out(f"- customer_id (one per order): {df['customer_id'].nunique():,}")
    out(f"- customer_unique_id (real person): {df['customer_unique_id'].nunique():,}")
    out(f"- customers placing repeat orders: {(df['customer_unique_id'].value_counts() > 1).sum():,}")
    finding("zip prefixes not 5 digits", int((df["customer_zip_code_prefix"].astype(str).str.len() != 5).sum()), n)
    finding("state codes not 2 letters", int((df["customer_state"].astype(str).str.len() != 2).sum()), n)


# ----------------------------------------------------------------------
# Cross-table integrity
# ----------------------------------------------------------------------
def audit_integrity(t):
    h(2, "Cross-table integrity (orphans and cardinality)")
    o, it, pay, rev = t["orders"], t["items"], t["payments"], t["reviews"]
    cust, sel, prod = t["customers"], t["sellers"], t["products"]

    def orphans(label, child_vals, parent_vals):
        n = int((~child_vals.isin(set(parent_vals))).sum())
        finding(label, n, len(child_vals))

    orphans("orders whose customer_id is not in customers", o["customer_id"], cust["customer_id"])
    orphans("items whose order_id is not in orders", it["order_id"], o["order_id"])
    orphans("items whose product_id is not in products", it["product_id"], prod["product_id"])
    orphans("items whose seller_id is not in sellers", it["seller_id"], sel["seller_id"])
    orphans("payments whose order_id is not in orders", pay["order_id"], o["order_id"])
    orphans("reviews whose order_id is not in orders", rev["order_id"], o["order_id"])

    out()
    n_orders = len(o)
    finding("orders with NO items", int((~o["order_id"].isin(set(it["order_id"]))).sum()), n_orders)
    finding("orders with NO payment", int((~o["order_id"].isin(set(pay["order_id"]))).sum()), n_orders)
    finding("orders with NO review", int((~o["order_id"].isin(set(rev["order_id"]))).sum()), n_orders)

    # Orders with no items - what status do they have?
    no_items = o[~o["order_id"].isin(set(it["order_id"]))]
    if len(no_items):
        out()
        out("Status of orders with no items:")
        out()
        md_table([(k, f"{v:,}") for k, v in no_items["order_status"].value_counts().items()], ["order_status", "orders"])

    # Payments vs items value
    out()
    out("**Payments vs items value (price + freight)**")
    out()
    items_total = it.groupby("order_id").apply(lambda g: (g["price"] + g["freight_value"]).sum(), include_groups=False).rename("items_total")
    pay_total = pay.groupby("order_id")["payment_value"].sum().rename("payment_total")
    both = pd.concat([items_total, pay_total], axis=1, join="inner")
    diff = (both["items_total"] - both["payment_total"]).abs()
    finding("orders where |items total - payments total| > 0.01", int((diff > 0.01).sum()), len(both))
    finding("orders where |items total - payments total| > 1.00", int((diff > 1.0).sum()), len(both))
    out("  (small differences are normal: installment interest, vouchers. Do not treat payment_value as item revenue.)")

    # Join-explosion warning
    out()
    out("**Join cardinality (why aggregate before joining)**")
    out()
    rows = [
        ("orders", len(o)),
        ("orders JOIN items", len(o.merge(it[["order_id"]], on="order_id"))),
        ("orders JOIN payments", len(o.merge(pay[["order_id"]], on="order_id"))),
        ("orders JOIN reviews", len(o.merge(rev[["order_id"]], on="order_id"))),
        ("orders JOIN items JOIN payments (naive)", len(o.merge(it[["order_id"]], on="order_id").merge(pay[["order_id"]], on="order_id"))),
    ]
    md_table([(a, f"{b:,}") for a, b in rows], ["join", "rows"])


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Audit the raw Olist CSVs (read-only).")
    ap.add_argument("--raw", default="data/raw", help="folder with the 9 raw CSVs")
    ap.add_argument("--out", default="docs/stage1_data_preparation/audit_report.md", help="markdown report path")
    args = ap.parse_args()

    raw_dir = Path(args.raw)
    t = load_all(raw_dir)

    h(1, "Olist raw data audit")
    out(f"Source folder: `{raw_dir}`  |  pandas {pd.__version__}")

    for name, df in t.items():
        audit_generic(name, df)

    audit_timestamps(t)

    h(2, "Table-specific value checks")
    audit_items(t["items"])
    audit_payments(t["payments"])
    audit_reviews(t["reviews"])
    audit_products(t["products"], t["translation"])
    audit_geolocation(t["geolocation"])
    audit_customers(t["customers"])

    audit_integrity(t)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(REPORT), encoding="utf-8")
    print(f"\nReport written to {out_path}")


if __name__ == "__main__":
    main()