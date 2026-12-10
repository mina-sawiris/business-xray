#!/usr/bin/env python3
"""
validate.py - independent validation of the PREPARED Olist files (Business X-Ray, Stage 1).

Location in repo : src/data/validate.py
Reads            : data/processed/*.csv   (the files Youssef loads, read back from disk)
                   data/raw/*.csv         (only to reconcile counts and totals; never modified)
Writes           : docs/stage1_data_preparation/validation_summary.md
Exit code        : 0 = no blocking errors, 1 = at least one ERROR check failed

Run from anywhere:
    python src/data/validate.py
    python src/data/validate.py --raw data/raw --processed data/processed --report docs/stage1_data_preparation/validation_summary.md

Why a separate script from clean.py?
  clean.py checks its own work in memory. This script re-reads the files from disk the way a
  database loader would (everything as text first), so it catches problems clean.py cannot see:
  lost leading zeros, bad timestamp formats, broken quoting, wrong flag values, lost rows,
  and changes to totals that should not have changed.

Severity
  ERROR = blocks handover (data would load wrongly or numbers would be wrong)
  WARN  = worth knowing, does not block
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

try:
    REPO_ROOT = Path(__file__).resolve().parents[2]
except IndexError:
    REPO_ROOT = Path.cwd()

# ----------------------------------------------------------------------
# The contract (must match clean.py and docs/stage1_data_preparation/cleaning_rules.md section 3)
# ----------------------------------------------------------------------
PROCESSED_FILES = {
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
EXCLUDED_REVIEWS = "excluded/order_reviews_superseded.csv"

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

ORDER_TS = [
    "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date",
]
ORDER_FLAGS = [
    "flag_carrier_before_approval", "flag_delivery_before_carrier",
    "flag_delivered_missing_customer_date", "flag_delivered_missing_carrier_date",
    "flag_undelivered_has_customer_date",
]

COLUMNS = {
    "orders": ["order_id", "customer_id", "order_status"] + ORDER_TS + ORDER_FLAGS + ["has_timestamp_issue"],
    "items": ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date",
              "price", "freight_value", "flag_shipping_limit_outlier"],
    "payments": ["order_id", "payment_sequential", "payment_type", "payment_installments",
                 "payment_value", "flag_invalid_payment"],
    "reviews": ["order_id", "review_id", "review_score", "review_comment_title", "review_comment_message",
                "review_creation_date", "review_answer_timestamp", "has_comment", "flag_review_before_purchase"],
    "customers": ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
    "sellers": ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"],
    "products": ["product_id", "product_category_name", "product_category_name_english",
                 "product_name_length", "product_description_length", "product_photos_qty",
                 "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
                 "flag_missing_dimensions"],
    "geolocation": ["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng",
                    "geolocation_city", "geolocation_state", "n_points"],
    "translation": ["product_category_name", "product_category_name_english"],
}

PRIMARY_KEYS = {
    "orders": ["order_id"],
    "items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["order_id"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
    "products": ["product_id"],
    "geolocation": ["geolocation_zip_code_prefix"],
    "translation": ["product_category_name"],
}

FOREIGN_KEYS = [
    ("orders", "customer_id", "customers", "customer_id"),
    ("items", "order_id", "orders", "order_id"),
    ("items", "product_id", "products", "product_id"),
    ("items", "seller_id", "sellers", "seller_id"),
    ("payments", "order_id", "orders", "order_id"),
    ("reviews", "order_id", "orders", "order_id"),
    ("products", "product_category_name", "translation", "product_category_name"),
]

BOOL_COLS = {
    "orders": ORDER_FLAGS + ["has_timestamp_issue"],
    "items": ["flag_shipping_limit_outlier"],
    "payments": ["flag_invalid_payment"],
    "reviews": ["has_comment", "flag_review_before_purchase"],
    "products": ["flag_missing_dimensions"],
}

TS_COLS = {
    "orders": ORDER_TS,
    "items": ["shipping_limit_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}

NUMERIC_COLS = {
    "items": ["order_item_id", "price", "freight_value"],
    "payments": ["payment_sequential", "payment_installments", "payment_value"],
    "reviews": ["review_score"],
    "products": ["product_name_length", "product_description_length", "product_photos_qty",
                 "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"],
    "geolocation": ["geolocation_lat", "geolocation_lng", "n_points"],
}

ZIP_COLS = {
    "customers": "customer_zip_code_prefix",
    "sellers": "seller_zip_code_prefix",
    "geolocation": "geolocation_zip_code_prefix",
}
STATE_COLS = {"customers": "customer_state", "sellers": "seller_state", "geolocation": "geolocation_state"}

# Row counts of the standard Kaggle release (from the audit). Only a WARN if different.
EXPECTED_RAW_ROWS = {
    "orders": 99441, "items": 112650, "payments": 103886, "reviews": 99224, "customers": 99441,
    "sellers": 3095, "products": 32951, "geolocation": 1000163, "translation": 71,
}

ORDER_STATUSES = {"delivered", "shipped", "canceled", "unavailable", "invoiced", "processing", "created", "approved"}
PAYMENT_TYPES = {"credit_card", "boleto", "voucher", "debit_card", "not_defined"}

BR_LAT = (-35.0, 6.0)
BR_LNG = (-75.0, -30.0)
TS_FMT = "%Y-%m-%d %H:%M:%S"
TS_RE = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}"
TOL = 0.01  # money tolerance for totals


# ----------------------------------------------------------------------
# Result collector
# ----------------------------------------------------------------------
class Checks:
    def __init__(self):
        self.rows = []      # (area, name, ok, detail, severity)
        self.metrics = []   # (metric, raw, processed, same, note)

    def add(self, area, name, ok, detail="", severity="ERROR"):
        ok = bool(ok)
        self.rows.append((area, name, ok, detail, severity))
        status = "PASS" if ok else ("FAIL" if severity == "ERROR" else "WARN")
        print(f"  [{status}] {area}: {name} {detail}")

    def metric(self, name, raw, proc, note=""):
        same = abs(float(raw) - float(proc)) <= TOL
        self.metrics.append((name, raw, proc, same, note))
        print(f"  [{'SAME' if same else 'DIFF'}] {name}: raw={raw:,.2f} processed={proc:,.2f} {note}")

    @property
    def n_errors(self):
        return sum(1 for r in self.rows if not r[2] and r[4] == "ERROR")

    @property
    def n_warnings(self):
        return sum(1 for r in self.rows if not r[2] and r[4] == "WARN")


# ----------------------------------------------------------------------
# Loading (processed files read as TEXT, like a loader would see them)
# ----------------------------------------------------------------------
def read_text_csv(path):
    # keep_default_na=False: only an EMPTY field is NULL; a review saying "NA" stays text
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8")


def num(s):
    return pd.to_numeric(s, errors="coerce")


def ts(s):
    return pd.to_datetime(s, format=TS_FMT, errors="coerce")


def as_bool(s):
    return s == "True"


# ----------------------------------------------------------------------
# Checks
# ----------------------------------------------------------------------
def check_files_and_structure(C, P, proc_dir):
    for name, fname in PROCESSED_FILES.items():
        C.add("Files", f"{fname} exists", (proc_dir / fname).exists())
    C.add("Files", f"{EXCLUDED_REVIEWS} exists (rows removed are kept)", (proc_dir / EXCLUDED_REVIEWS).exists())
    for name, cols in COLUMNS.items():
        got = list(P[name].columns)
        missing = [c for c in cols if c not in got]
        extra = [c for c in got if c not in cols]
        C.add("Structure", f"{name}: columns match the contract", not missing and not extra,
              f"(missing={missing}, unexpected={extra})")
        C.add("Structure", f"{name}: column order matches the contract", got == cols)
    misspelled = [c for df in P.values() for c in df.columns if "lenght" in c]
    C.add("Structure", "no misspelled 'lenght' columns left", not misspelled, f"({misspelled})")


def check_row_counts(C, P, R, excluded):
    for name, exp in EXPECTED_RAW_ROWS.items():
        C.add("Raw", f"raw {name} row count equals the standard Kaggle release", len(R[name]) == exp,
              f"(expected={exp:,}, found={len(R[name]):,})", severity="WARN")
    for name in ["orders", "items", "payments", "customers", "sellers", "products"]:
        C.add("Reconciliation", f"{name}: processed rows = raw rows", len(P[name]) == len(R[name]),
              f"(raw={len(R[name]):,}, processed={len(P[name]):,})")
    C.add("Reconciliation", "reviews: one row per distinct raw order_id", len(P["reviews"]) == R["reviews"]["order_id"].nunique(),
          f"(distinct raw orders={R['reviews']['order_id'].nunique():,}, processed={len(P['reviews']):,})")
    C.add("Reconciliation", "reviews: processed + excluded = raw rows", len(P["reviews"]) + len(excluded) == len(R["reviews"]),
          f"(processed={len(P['reviews']):,} + excluded={len(excluded):,} vs raw={len(R['reviews']):,})")
    raw_zips = R["geolocation"]["geolocation_zip_code_prefix"].astype(str).str.zfill(5).nunique()
    n = len(P["geolocation"])
    C.add("Reconciliation", "geolocation: one row per zip prefix, close to the raw distinct count",
          n <= raw_zips and n >= 0.99 * raw_zips, f"(raw distinct zips={raw_zips:,}, processed={n:,})")
    C.add("Reconciliation", "translation: Kaggle's rows are all still present",
          set(R["translation"]["product_category_name"]).issubset(set(P["translation"]["product_category_name"])))


def check_keys(C, P):
    for name, pk in PRIMARY_KEYS.items():
        df = P[name]
        dup = int(df.duplicated(subset=pk).sum())
        nul = int(df[pk].isna().any(axis=1).sum())
        C.add("Keys", f"PK {name}{pk} unique and not null", dup == 0 and nul == 0, f"(duplicates={dup}, nulls={nul})")
    for child, ccol, parent, pcol in FOREIGN_KEYS:
        orphans = int((~P[child][ccol].isin(set(P[parent][pcol]))).sum())
        C.add("Keys", f"FK {child}.{ccol} -> {parent}.{pcol}", orphans == 0, f"(orphans={orphans})")


def check_formats(C, P):
    for name, cols in TS_COLS.items():
        for c in cols:
            nn = P[name][c].dropna()
            fmt_bad = int((~nn.str.fullmatch(TS_RE)).sum())
            parse_bad = int(ts(nn).isna().sum())
            C.add("Format", f"{name}.{c}: timestamps are 'YYYY-MM-DD HH:MM:SS' and valid", fmt_bad == 0 and parse_bad == 0,
                  f"(bad format={fmt_bad}, unparseable={parse_bad})")
    for name, cols in BOOL_COLS.items():
        for c in cols:
            bad = int((~P[name][c].isin(["True", "False"])).sum())
            C.add("Format", f"{name}.{c}: only True/False, no NULL", bad == 0, f"(bad={bad})")
    for name, cols in NUMERIC_COLS.items():
        for c in cols:
            s = P[name][c]
            bad = int((s.notna() & num(s).isna()).sum())
            C.add("Format", f"{name}.{c}: numeric", bad == 0, f"(not numeric={bad})")
    for name, c in ZIP_COLS.items():
        bad = int((~P[name][c].fillna("").str.fullmatch(r"\d{5}")).sum())
        C.add("Format", f"{name}.{c}: exactly 5 digits as text (leading zeros kept)", bad == 0, f"(bad={bad})")
        zero_lead = int(P[name][c].str.startswith("0").sum())
        C.add("Format", f"{name}.{c}: zip codes starting with 0 are present (not turned into numbers)",
              zero_lead > 0, f"({zero_lead:,} start with 0)", severity="WARN")
    for name, c in STATE_COLS.items():
        bad = int((~P[name][c].fillna("").str.fullmatch(r"[A-Z]{2}")).sum())
        C.add("Format", f"{name}.{c}: 2 upper-case letters", bad == 0, f"(bad={bad})")
    # whitespace / empty strings in key text columns
    for name in P:
        for c in P[name].columns:
            s = P[name][c].dropna()
            ws = int((s != s.str.strip()).sum())
            if ws:
                C.add("Format", f"{name}.{c}: no leading/trailing whitespace", False, f"({ws:,} values)")
    C.add("Format", "no leading/trailing whitespace anywhere in prepared files",
          not any(r[0] == "Format" and "whitespace" in r[1] and not r[2] for r in C.rows))


def check_orders(C, P):
    o = P["orders"].copy()
    C.add("Orders", "order_status values are the 8 known statuses", set(o["order_status"].dropna()) <= ORDER_STATUSES,
          f"(unexpected={sorted(set(o['order_status'].dropna()) - ORDER_STATUSES)})")
    for c in ORDER_TS:
        o[c] = ts(o[c])
    delivered = o["order_status"] == "delivered"
    expected = {
        "flag_carrier_before_approval": o["order_delivered_carrier_date"] < o["order_approved_at"],
        "flag_delivery_before_carrier": o["order_delivered_customer_date"] < o["order_delivered_carrier_date"],
        "flag_delivered_missing_customer_date": delivered & o["order_delivered_customer_date"].isna(),
        "flag_delivered_missing_carrier_date": delivered & o["order_delivered_carrier_date"].isna(),
        "flag_undelivered_has_customer_date": ~delivered & o["order_delivered_customer_date"].notna(),
    }
    for flag, exp in expected.items():
        mism = int((as_bool(P["orders"][flag]) != exp).sum())
        C.add("Orders", f"{flag} agrees with the timestamps", mism == 0, f"(mismatches={mism}, flagged={int(exp.sum()):,})")
    any_flag = pd.concat(list(expected.values()), axis=1).any(axis=1)
    mism = int((as_bool(P["orders"]["has_timestamp_issue"]) != any_flag).sum())
    C.add("Orders", "has_timestamp_issue = any of the five flags", mism == 0, f"(mismatches={mism}, orders flagged={int(any_flag.sum()):,})")
    C.add("Orders", "purchase timestamp never NULL", int(o["order_purchase_timestamp"].isna().sum()) == 0)
    for later, label in [("order_approved_at", "approval"), ("order_delivered_customer_date", "customer delivery"),
                         ("order_estimated_delivery_date", "estimated delivery")]:
        bad = int((o[later] < o["order_purchase_timestamp"]).sum())
        C.add("Orders", f"no {label} before purchase", bad == 0, f"(rows={bad})")


def check_items_payments(C, P):
    i = P["items"]
    price, fr = num(i["price"]), num(i["freight_value"])
    C.add("Items", "price > 0 for every row", int((price <= 0).sum()) == 0 and int(price.isna().sum()) == 0)
    C.add("Items", "freight_value >= 0 for every row", int((fr < 0).sum()) == 0 and int(fr.isna().sum()) == 0)
    n_items = num(i["order_item_id"]).groupby(i["order_id"]).max()
    cnt = i.groupby("order_id").size()
    gaps = int((n_items != cnt).sum())
    C.add("Items", "order_item_id runs 1..n within each order", gaps == 0, f"(orders with gaps={gaps})", severity="WARN")

    p = P["payments"]
    val, inst = num(p["payment_value"]), num(p["payment_installments"])
    C.add("Payments", "payment_type values are the 5 known types", set(p["payment_type"].dropna()) <= PAYMENT_TYPES,
          f"(unexpected={sorted(set(p['payment_type'].dropna()) - PAYMENT_TYPES)})")
    exp = (val <= 0) | (p["payment_type"] == "not_defined") | (inst == 0)
    mism = int((as_bool(p["flag_invalid_payment"]) != exp).sum())
    C.add("Payments", "flag_invalid_payment agrees with the rule", mism == 0, f"(mismatches={mism}, flagged={int(exp.sum()):,})")
    C.add("Payments", "payment_value never negative", int((val < 0).sum()) == 0, f"(rows={int((val < 0).sum())})")


def check_reviews(C, P, excluded):
    r = P["reviews"]
    score = num(r["review_score"])
    C.add("Reviews", "review_score is an integer 1-5", int((~score.isin([1, 2, 3, 4, 5])).sum()) == 0)
    C.add("Reviews", "one review per order (order_id unique)", not r["order_id"].duplicated().any())
    msg_empty = int((r["review_comment_message"].fillna("x").str.strip() == "").sum())
    C.add("Reviews", "no empty-string comments (empty means NULL)", msg_empty == 0, f"(rows={msg_empty})")
    mism = int((as_bool(r["has_comment"]) != r["review_comment_message"].notna()).sum())
    C.add("Reviews", "has_comment = message is not NULL", mism == 0, f"(mismatches={mism})")
    C.add("Reviews", "review_id repeats across orders are expected (not a key)", True,
          f"({int(r['review_id'].duplicated().sum()):,} rows share a review_id with another order)", severity="WARN")
    created, answered = ts(r["review_creation_date"]), ts(r["review_answer_timestamp"])
    C.add("Reviews", "answer never before creation", int((answered < created).sum()) == 0)
    purchase = r["order_id"].map(P["orders"].set_index("order_id")["order_purchase_timestamp"])
    exp = created < ts(purchase)
    mism = int((as_bool(r["flag_review_before_purchase"]) != exp).sum())
    C.add("Reviews", "flag_review_before_purchase agrees with the timestamps", mism == 0, f"(mismatches={mism}, flagged={int(exp.sum()):,})")
    C.add("Reviews", "excluded reviews all belong to an order that kept a review",
          excluded["order_id"].isin(set(r["order_id"])).all() if len(excluded) else True)


def check_products_geo(C, P):
    p = P["products"]
    C.add("Products", "no NULL product_category_name", int(p["product_category_name"].isna().sum()) == 0)
    C.add("Products", "no NULL product_category_name_english", int(p["product_category_name_english"].isna().sum()) == 0)
    unk = p["product_category_name"] == "unknown"
    C.add("Products", "'unknown' category has English name 'unknown'", (p.loc[unk, "product_category_name_english"] == "unknown").all())
    w = num(p["product_weight_g"])
    C.add("Products", "no product weighs 0 g (set to NULL)", int((w == 0).sum()) == 0)
    dims = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    exp = p[dims].isna().any(axis=1)
    mism = int((as_bool(p["flag_missing_dimensions"]) != exp).sum())
    C.add("Products", "flag_missing_dimensions agrees with the NULLs", mism == 0, f"(mismatches={mism}, flagged={int(exp.sum()):,})")
    for c in dims[1:]:
        C.add("Products", f"{c} > 0 where present", int((num(p[c]) <= 0).sum()) == 0)

    g = P["geolocation"]
    lat, lng = num(g["geolocation_lat"]), num(g["geolocation_lng"])
    bad = int((~lat.between(*BR_LAT) | ~lng.between(*BR_LNG)).sum())
    C.add("Geolocation", "all coordinates inside Brazil", bad == 0, f"(rows outside={bad})")
    C.add("Geolocation", "n_points >= 1", int((num(g["n_points"]) < 1).sum()) == 0)
    cz = set(P["customers"]["customer_zip_code_prefix"])
    gz = set(g["geolocation_zip_code_prefix"])
    C.add("Geolocation", "customer zip prefixes without a geolocation row (info; no FK enforced)",
          len(cz - gz) == 0, f"({len(cz - gz):,} prefixes)", severity="WARN")


def check_join_safety_and_parity(C, P, R):
    o, it, pay, rev = P["orders"], P["items"], P["payments"], P["reviews"]
    n_orders = len(o)

    # Safe join pattern: aggregate items and payments first, then left join everything
    items_agg = it.assign(_p=num(it["price"]), _f=num(it["freight_value"])).groupby("order_id").agg(
        n_items=("order_item_id", "size"), item_value=("_p", "sum"), freight=("_f", "sum")).reset_index()
    pay_agg = pay.assign(_v=num(pay["payment_value"])).groupby("order_id").agg(
        n_pay=("payment_sequential", "size"), pay_value=("_v", "sum")).reset_index()
    joined = o[["order_id"]].merge(items_agg, on="order_id", how="left") \
        .merge(pay_agg, on="order_id", how="left").merge(rev[["order_id"]], on="order_id", how="left")
    C.add("Join safety", "orders + aggregated items + aggregated payments + reviews keeps exactly one row per order",
          len(joined) == n_orders, f"(orders={n_orders:,}, joined={len(joined):,})")
    C.add("Join safety", "orders JOIN reviews does not multiply rows",
          len(o[["order_id"]].merge(rev[["order_id"]], on="order_id")) <= n_orders)
    naive = len(o[["order_id"]].merge(it[["order_id"]], on="order_id").merge(pay[["order_id"]], on="order_id"))
    C.add("Join safety", "naive orders JOIN items JOIN payments multiplies rows (expected; reason to aggregate first)",
          True, f"({naive:,} rows from {n_orders:,} orders)", severity="WARN")

    # KPI parity: numbers that cleaning must NOT change
    ro, ri, rp = R["orders"], R["items"], R["payments"]
    C.metric("Total orders", len(ro), n_orders)
    C.metric("Delivered orders", (ro["order_status"] == "delivered").sum(), (o["order_status"] == "delivered").sum())
    C.metric("Canceled orders", (ro["order_status"] == "canceled").sum(), (o["order_status"] == "canceled").sum())
    C.metric("Distinct unique customers", R["customers"]["customer_unique_id"].nunique(), P["customers"]["customer_unique_id"].nunique())
    C.metric("Total item price (Gross Item Value)", ri["price"].sum(), num(it["price"]).sum())
    C.metric("Total freight value", ri["freight_value"].sum(), num(it["freight_value"]).sum())
    C.metric("Total payment value", rp["payment_value"].sum(), num(pay["payment_value"]).sum())

    def late(df):
        d = pd.to_datetime(df["order_delivered_customer_date"], format="ISO8601", errors="coerce")
        e = pd.to_datetime(df["order_estimated_delivery_date"], format="ISO8601", errors="coerce")
        return ((df["order_status"] == "delivered") & d.notna() & (d > e)).sum()
    C.metric("Late delivered orders", late(ro), late(o))
    C.metric("Average review score (changes slightly: one review per order)", R["reviews"]["review_score"].mean(),
             num(rev["review_score"]).mean(), "difference is expected, see REV-01")
    for name, raw, proc, same, note in C.metrics:
        if name.startswith("Average review score"):
            continue
        C.add("KPI parity", f"{name} unchanged by cleaning", same, f"(raw={raw:,.2f}, processed={proc:,.2f})")


# ----------------------------------------------------------------------
# Report
# ----------------------------------------------------------------------
def write_report(C, path, raw_dir, proc_dir):
    ok = C.n_errors == 0
    L = ["# Validation summary", "",
         "Generated by `src/data/validate.py`. Do not edit by hand: re-run the script.", "",
         f"- Prepared files checked: `{proc_dir}`",
         f"- Raw files used for reconciliation: `{raw_dir}`",
         f"- pandas {pd.__version__}", "",
         f"## Overall result: {'PASSED - ready for loading' if ok else 'FAILED - do not hand over'}", "",
         f"- Checks run: **{len(C.rows)}**",
         f"- Passed: **{sum(1 for r in C.rows if r[2])}**",
         f"- Blocking errors: **{C.n_errors}**",
         f"- Warnings (informational): **{C.n_warnings}**", ""]

    problems = [r for r in C.rows if not r[2]]
    if problems:
        L += ["## Problems found", "", "| severity | area | check | detail |", "|---|---|---|---|"]
        for area, name, _, detail, sev in problems:
            L.append(f"| {sev} | {area} | {name} | {detail} |")
        L.append("")

    L += ["## KPI parity: raw data vs prepared data", "",
          "These totals should not change because of cleaning (except the average review score, which changes slightly by design).", "",
          "| metric | raw | prepared | same? | note |", "|---|---|---|---|---|"]
    for name, raw, proc, same, note in C.metrics:
        L.append(f"| {name} | {raw:,.2f} | {proc:,.2f} | {'yes' if same else 'NO'} | {note} |")
    L.append("")

    L += ["## All checks", ""]
    areas = []
    for r in C.rows:
        if r[0] not in areas:
            areas.append(r[0])
    for area in areas:
        L += [f"### {area}", "", "| result | check | detail |", "|---|---|---|"]
        for a, name, passed, detail, sev in C.rows:
            if a == area:
                res = "PASS" if passed else ("FAIL" if sev == "ERROR" else "WARN")
                L.append(f"| {res} | {name} | {detail} |")
        L.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Validate the prepared Olist files (read-only).")
    ap.add_argument("--raw", default=str(REPO_ROOT / "data" / "raw"))
    ap.add_argument("--processed", default=str(REPO_ROOT / "data" / "processed"))
    ap.add_argument("--report", default=str(REPO_ROOT / "docs" / "stage1_data_preparation" / "validation_summary.md"))
    args = ap.parse_args()
    raw_dir, proc_dir, report = Path(args.raw), Path(args.processed), Path(args.report)

    missing = [str(proc_dir / f) for f in list(PROCESSED_FILES.values()) + [EXCLUDED_REVIEWS] if not (proc_dir / f).exists()]
    missing += [str(raw_dir / f) for f in RAW_FILES.values() if not (raw_dir / f).exists()]
    if missing:
        sys.exit("ERROR: missing files (run clean.py first?):\n  - " + "\n  - ".join(missing))

    P = {n: read_text_csv(proc_dir / f) for n, f in PROCESSED_FILES.items()}
    excluded = read_text_csv(proc_dir / EXCLUDED_REVIEWS)
    R = {n: pd.read_csv(raw_dir / f, dtype={"geolocation_zip_code_prefix": str}) for n, f in RAW_FILES.items()}

    C = Checks()
    print("Validating ...")
    check_files_and_structure(C, P, proc_dir)
    check_row_counts(C, P, R, excluded)
    check_keys(C, P)
    check_formats(C, P)
    check_orders(C, P)
    check_items_payments(C, P)
    check_reviews(C, P, excluded)
    check_products_geo(C, P)
    check_join_safety_and_parity(C, P, R)

    write_report(C, report, raw_dir, proc_dir)
    print(f"\nErrors: {C.n_errors}   Warnings: {C.n_warnings}   Report: {report}")
    sys.exit(0 if C.n_errors == 0 else 1)


if __name__ == "__main__":
    main()