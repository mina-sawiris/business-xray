"""Reusable KPI calculations for Business X-Ray (Stage 1).

Design
------
* ``load_tables``      -> reads the prepared CSVs from data/processed/ (swap for PostgreSQL later).
* ``build_order_base`` -> ONE ROW PER ORDER (items, payments and reviews aggregated first,
                          so joins never double-count).
* KPI / chart functions take the base table (or tables) and return numbers or DataFrames.
  The Streamlit app should only call these functions.

Metric definitions (see also docs/stage1_data_preparation/stage1_findings.md)
-----------------------------------------------------
Total Orders        : COUNT(DISTINCT order_id), every status.
Sales order         : order with >= 1 item and status NOT in ('canceled', 'unavailable').
Gross Item Value    : SUM(price) over sales orders. NOT profit, NOT net revenue, freight excluded.
Average Order Value : Gross Item Value / number of sales orders.
Average Review Score: AVG(review_score) over orders that have a review (1 review per order).
Late Delivery Rate  : delivered orders whose customer delivery DATE is after the estimated
                      delivery DATE / delivered orders with a customer delivery date.
Avg Delivery Days   : mean(delivered_customer - purchase) in days, delivered orders only,
                      excluding rows with has_timestamp_issue = True.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
NON_SALES_STATUSES = ("canceled", "unavailable")
TREND_START, TREND_END = "2017-01-01", "2018-08-31"   # months with complete data

ORDER_TS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


# --------------------------------------------------------------------------- loading
def load_tables(processed_dir: str | Path = PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Read the prepared CSVs (output of src/data/clean.py)."""
    d = Path(processed_dir)
    return {
        "orders": pd.read_csv(d / "orders.csv", parse_dates=ORDER_TS),
        "items": pd.read_csv(d / "order_items.csv", parse_dates=["shipping_limit_date"]),
        "payments": pd.read_csv(d / "order_payments.csv"),
        "reviews": pd.read_csv(
            d / "order_reviews.csv",
            parse_dates=["review_creation_date", "review_answer_timestamp"],
        ),
        "customers": pd.read_csv(d / "customers.csv", dtype={"customer_zip_code_prefix": str}),
        "products": pd.read_csv(d / "products.csv"),
        "sellers": pd.read_csv(d / "sellers.csv", dtype={"seller_zip_code_prefix": str}),
    }


# --------------------------------------------------------------------------- base table
def build_order_base(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per order with item, payment, review and customer facts attached."""
    orders = tables["orders"]

    items_agg = tables["items"].groupby("order_id").agg(
        n_items=("order_item_id", "count"),
        gross_item_value=("price", "sum"),
        freight_total=("freight_value", "sum"),
        n_sellers=("seller_id", "nunique"),
    )

    pay = tables["payments"]
    pay_agg = pay.groupby("order_id").agg(
        payment_total=("payment_value", "sum"),
        n_payment_rows=("payment_sequential", "count"),
    )
    main_type = (
        pay.sort_values(["order_id", "payment_value"], ascending=[True, False])
        .drop_duplicates("order_id")
        .set_index("order_id")["payment_type"]
        .rename("main_payment_type")
    )

    reviews = tables["reviews"].set_index("order_id")[["review_score", "has_comment"]]
    customers = tables["customers"].set_index("customer_id")[
        ["customer_unique_id", "customer_state", "customer_city"]
    ]

    base = (
        orders.merge(items_agg, left_on="order_id", right_index=True, how="left")
        .merge(pay_agg, left_on="order_id", right_index=True, how="left")
        .merge(main_type, left_on="order_id", right_index=True, how="left")
        .merge(reviews, left_on="order_id", right_index=True, how="left")
        .merge(customers, left_on="customer_id", right_index=True, how="left")
    )
    assert len(base) == len(orders), "join changed the number of orders (double counting!)"
    assert base["order_id"].is_unique

    for c in ("n_items", "gross_item_value", "freight_total", "n_sellers"):
        base[c] = base[c].fillna(0)

    # --- derived columns
    base["purchase_month"] = base["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    base["is_sales_order"] = (base["n_items"] > 0) & ~base["order_status"].isin(NON_SALES_STATUSES)
    base["sales_item_value"] = base["gross_item_value"].where(base["is_sales_order"], 0.0)

    delivered = (base["order_status"] == "delivered") & base["order_delivered_customer_date"].notna()
    base["is_delivered_valid"] = delivered
    days = (base["order_delivered_customer_date"] - base["order_purchase_timestamp"]).dt.total_seconds() / 86400
    base["delivery_days"] = days.where(delivered)
    delay = (
        base["order_delivered_customer_date"].dt.normalize()
        - base["order_estimated_delivery_date"].dt.normalize()
    ).dt.days
    base["delay_days"] = delay.where(delivered)          # > 0 means late
    base["is_late"] = (base["delay_days"] > 0).where(delivered)   # NaN for non-delivered
    base["delay_bucket"] = pd.cut(
        base["delay_days"],
        bins=[-float("inf"), 0, 3, 7, float("inf")],
        labels=["On time / early", "1-3 days late", "4-7 days late", "8+ days late"],
    )
    return base


# --------------------------------------------------------------------------- headline KPIs
def total_orders(base: pd.DataFrame) -> int:
    return int(base["order_id"].nunique())


def sales_orders(base: pd.DataFrame) -> int:
    return int(base["is_sales_order"].sum())


def gross_item_value(base: pd.DataFrame) -> float:
    return float(base["sales_item_value"].sum())


def average_order_value(base: pd.DataFrame) -> float:
    n = sales_orders(base)
    return gross_item_value(base) / n if n else float("nan")


def average_review_score(base: pd.DataFrame) -> float:
    return float(base["review_score"].mean())


def late_delivery_rate(base: pd.DataFrame) -> float:
    d = base[base["is_delivered_valid"]]
    return float((d["delay_days"] > 0).mean()) if len(d) else float("nan")


def average_delivery_days(base: pd.DataFrame) -> float:
    d = base[base["is_delivered_valid"] & ~base["has_timestamp_issue"]]
    return float(d["delivery_days"].mean()) if len(d) else float("nan")


def get_kpis(base: pd.DataFrame) -> dict[str, float]:
    """All headline KPIs in one dict (for the dashboard KPI cards)."""
    return {
        "Total Orders": total_orders(base),
        "Gross Item Value (BRL)": gross_item_value(base),
        "Average Order Value (BRL)": average_order_value(base),
        "Average Review Score": average_review_score(base),
        "Late Delivery Rate": late_delivery_rate(base),
        "Avg Delivery Days": average_delivery_days(base),
    }


# --------------------------------------------------------------------------- chart data
def monthly_trend(base: pd.DataFrame, start: str = TREND_START, end: str = TREND_END) -> pd.DataFrame:
    """Orders, sales value, AOV and review score per purchase month."""
    ts = base["order_purchase_timestamp"]
    b = base[(ts >= pd.Timestamp(start)) & (ts < pd.Timestamp(end) + pd.Timedelta(days=1))]
    out = b.groupby("purchase_month").agg(
        orders=("order_id", "count"),
        sales_orders=("is_sales_order", "sum"),
        gross_item_value=("sales_item_value", "sum"),
        avg_review_score=("review_score", "mean"),
    )
    out["avg_order_value"] = out["gross_item_value"] / out["sales_orders"].where(out["sales_orders"] > 0)
    return out.reset_index()


def top_categories(tables: dict[str, pd.DataFrame], base: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Gross Item Value and items sold per English category (sales orders only)."""
    sales_ids = base.loc[base["is_sales_order"], "order_id"]
    it = tables["items"][tables["items"]["order_id"].isin(sales_ids)]
    it = it.merge(
        tables["products"][["product_id", "product_category_name_english"]], on="product_id", how="left"
    )
    out = (
        it.groupby("product_category_name_english", dropna=False)
        .agg(gross_item_value=("price", "sum"), items_sold=("order_item_id", "count"),
             orders=("order_id", "nunique"))
        .sort_values("gross_item_value", ascending=False)
        .head(top_n)
        .reset_index()
    )
    return out


def review_distribution(base: pd.DataFrame) -> pd.DataFrame:
    """Number and share of orders per review score (1-5)."""
    s = base["review_score"].dropna().astype(int).value_counts().sort_index()
    out = s.rename_axis("review_score").reset_index(name="orders")
    out["share"] = out["orders"] / out["orders"].sum()
    return out


def revenue_by_state(base: pd.DataFrame) -> pd.DataFrame:
    """Customer state: sales orders, Gross Item Value, review score."""
    b = base[base["is_sales_order"]]
    out = (
        b.groupby("customer_state")
        .agg(orders=("order_id", "count"), gross_item_value=("sales_item_value", "sum"),
             avg_review_score=("review_score", "mean"))
        .sort_values("gross_item_value", ascending=False)
        .reset_index()
    )
    out["share_of_value"] = out["gross_item_value"] / out["gross_item_value"].sum()
    return out


def delay_vs_review(base: pd.DataFrame) -> pd.DataFrame:
    """Average review score and 1-star share by delivery-delay bucket (delivered orders with a review)."""
    d = base[base["is_delivered_valid"] & base["review_score"].notna()]
    out = (
        d.groupby("delay_bucket", observed=True)
        .agg(orders=("order_id", "count"), avg_review_score=("review_score", "mean"),
             share_1_star=("review_score", lambda s: (s == 1).mean()))
        .reset_index()
    )
    return out


def payment_mix(base: pd.DataFrame) -> pd.DataFrame:
    """Share of orders by main payment type."""
    s = base["main_payment_type"].value_counts(dropna=False)
    out = s.rename_axis("main_payment_type").reset_index(name="orders")
    out["share"] = out["orders"] / out["orders"].sum()
    return out


def status_breakdown(base: pd.DataFrame) -> pd.DataFrame:
    s = base["order_status"].value_counts()
    out = s.rename_axis("order_status").reset_index(name="orders")
    out["share"] = out["orders"] / out["orders"].sum()
    return out