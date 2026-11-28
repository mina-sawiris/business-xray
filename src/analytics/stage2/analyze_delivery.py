from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
PROCESSED = ROOT / "data" / "processed"
OUT_DIR = ROOT / "data" / "stage2" / "delivery"

ORDER_TS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
DELAY_LABELS = ["On time / early", "1-3 days late", "4-7 days late", "8+ days late"]
DELAY_BINS = [-np.inf, 0, 3, 7, np.inf]

UNKNOWN_REASONS = ["canceled_or_unavailable", "in_progress", "delivered_missing_date", "status_conflict"]
HANDOFF_REASONS = ["no_items", "multiple_sellers", "multiple_deadlines", "deadline_outlier", "no_carrier_date"]

FLAG_COLUMNS = [
    "flag_delivered_no_customer_date",
    "flag_delivered_no_carrier_date",
    "flag_not_delivered_has_customer_date",
    "flag_delivery_before_carrier",
    "flag_carrier_before_approval",
    "flag_carrier_before_purchase",
    "flag_delivery_before_approval",
    "flag_deadline_outlier",
]
STAGE1_FLAGS = {
    "flag_delivered_no_customer_date": "flag_delivered_missing_customer_date",
    "flag_delivered_no_carrier_date": "flag_delivered_missing_carrier_date",
    "flag_not_delivered_has_customer_date": "flag_undelivered_has_customer_date",
    "flag_delivery_before_carrier": "flag_delivery_before_carrier",
    "flag_carrier_before_approval": "flag_carrier_before_approval",
}

OUTPUT_COLUMNS = [
    "order_id",
    "order_status",
    "purchase_month",
    "order_purchase_timestamp",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
    "delivery_outcome",
    "delivery_unknown_reason",
    "delay_days",
    "delay_bucket",
    "days_to_deliver",
    "n_sellers",
    "shipping_limit_date",
    "handoff_status",
    "handoff_unknown_reason",
    "handoff_delay_days",
    *FLAG_COLUMNS,
    "has_date_issue",
    "date_issues",
]


def load_inputs(processed_dir: str | Path = PROCESSED) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = Path(processed_dir)
    orders = pd.read_csv(d / "orders.csv", parse_dates=ORDER_TS)
    items = pd.read_csv(
        d / "order_items.csv",
        usecols=["order_id", "seller_id", "shipping_limit_date", "flag_shipping_limit_outlier"],
        parse_dates=["shipping_limit_date"],
    )
    return orders, items


def item_deadlines(items: pd.DataFrame) -> pd.DataFrame:
    """One row per order with seller count and the shipping deadline facts."""
    g = items.groupby("order_id")
    out = pd.DataFrame(
        {
            "n_sellers": g["seller_id"].nunique(),
            "n_deadlines": g["shipping_limit_date"].nunique(),
            "deadline": g["shipping_limit_date"].max(),
            "deadline_outlier": g["flag_shipping_limit_outlier"].any(),
        }
    )
    return out.reset_index()


def build_order_delivery(orders: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """One row per order with delivery outcome, handoff check and date flags."""
    o = orders.merge(item_deadlines(items), on="order_id", how="left")
    o["n_sellers"] = o["n_sellers"].fillna(0).astype(int)
    o["n_deadlines"] = o["n_deadlines"].fillna(0).astype(int)
    o["deadline_outlier"] = o["deadline_outlier"].eq(True)

    purchase = o["order_purchase_timestamp"]
    approved = o["order_approved_at"]
    carrier = o["order_delivered_carrier_date"]
    customer = o["order_delivered_customer_date"]
    estimated = o["order_estimated_delivery_date"]
    status = o["order_status"]

    delivered = status.eq("delivered")
    known = delivered & customer.notna()

    delay = (customer.dt.normalize() - estimated.dt.normalize()).dt.days
    o["delay_days"] = delay.where(known).astype("Int64")
    o["delivery_outcome"] = np.select([known & (delay <= 0), known & (delay > 0)], ["on_time", "late"], "unknown")
    o["delay_bucket"] = pd.cut(delay.where(known), bins=DELAY_BINS, labels=DELAY_LABELS).astype("object")
    o["days_to_deliver"] = ((customer - purchase).dt.total_seconds() / 86400).where(known).round(2)

    reason = np.select(
        [delivered & customer.isna(), ~delivered & customer.notna(), status.isin(["canceled", "unavailable"])],
        ["delivered_missing_date", "status_conflict", "canceled_or_unavailable"],
        "in_progress",
    )
    o["delivery_unknown_reason"] = pd.Series(reason, index=o.index).where(o["delivery_outcome"] == "unknown")

    single_deadline = (o["n_sellers"] == 1) & (o["n_deadlines"] == 1)
    o["shipping_limit_date"] = o["deadline"].where(single_deadline)

    h_reason = pd.Series(pd.NA, index=o.index, dtype="object")
    h_reason = h_reason.mask(carrier.isna(), "no_carrier_date")
    h_reason = h_reason.mask(o["deadline_outlier"], "deadline_outlier")
    h_reason = h_reason.mask(o["n_deadlines"] > 1, "multiple_deadlines")
    h_reason = h_reason.mask(o["n_sellers"] > 1, "multiple_sellers")
    h_reason = h_reason.mask(o["n_sellers"] == 0, "no_items")
    clear = h_reason.isna()

    gap_days = (carrier - o["deadline"]).dt.total_seconds() / 86400
    o["handoff_delay_days"] = gap_days.where(clear).round(2) + 0.0
    o["handoff_status"] = np.select([clear & (gap_days <= 0), clear & (gap_days > 0)], ["on_time", "late"], "unknown")
    o["handoff_unknown_reason"] = h_reason.where(~clear)

    o["flag_delivered_no_customer_date"] = delivered & customer.isna()
    o["flag_delivered_no_carrier_date"] = delivered & carrier.isna()
    o["flag_not_delivered_has_customer_date"] = ~delivered & customer.notna()
    o["flag_delivery_before_carrier"] = customer.notna() & carrier.notna() & (customer < carrier)
    o["flag_carrier_before_approval"] = carrier.notna() & approved.notna() & (carrier < approved)
    o["flag_carrier_before_purchase"] = carrier.notna() & (carrier < purchase)
    o["flag_delivery_before_approval"] = customer.notna() & approved.notna() & (customer < approved)
    o["flag_deadline_outlier"] = o["deadline_outlier"]
    o["has_date_issue"] = o[FLAG_COLUMNS].any(axis=1)

    issues = pd.Series("", index=o.index)
    for col in FLAG_COLUMNS:
        issues = issues + np.where(o[col], col.removeprefix("flag_") + ";", "")
    o["date_issues"] = issues.str.rstrip(";").replace("", pd.NA)

    o["purchase_month"] = purchase.dt.strftime("%Y-%m")
    return o[OUTPUT_COLUMNS]


def build_summary(od: pd.DataFrame) -> pd.DataFrame:
    """Counts with denominators, one row per (section, metric)."""
    rows = []

    def add(section: str, metric: str, orders: int, denominator: int, definition: str) -> None:
        share = orders / denominator if denominator else np.nan
        rows.append((section, metric, int(orders), int(denominator), share, definition))

    total = len(od)
    outcome = od["delivery_outcome"]
    known = outcome.isin(["on_time", "late"])
    n_known = int(known.sum())

    add("orders", "total_orders", total, total, "All orders, every status")

    for name in ["on_time", "late", "unknown"]:
        add("delivery_outcome", name, (outcome == name).sum(), total, "Share of all orders")
    add("delivery_rate", "late_rate", (outcome == "late").sum(), n_known,
        "Late / (on_time + late); delivered orders with a customer delivery date")
    add("delivery_rate", "on_time_rate", (outcome == "on_time").sum(), n_known,
        "On time / (on_time + late)")
    clean = known & ~od["has_date_issue"]
    add("delivery_rate", "late_rate_excl_date_issues", ((outcome == "late") & clean).sum(), int(clean.sum()),
        "Late rate after removing orders with any date flag")

    n_unknown = int((outcome == "unknown").sum())
    for name in UNKNOWN_REASONS:
        add("delivery_unknown_reason", name, (od["delivery_unknown_reason"] == name).sum(), n_unknown,
            "Share of unknown outcomes")

    for label in DELAY_LABELS:
        add("delay_bucket", label, (od["delay_bucket"] == label).sum(), n_known,
            "Share of orders with a known outcome")

    handoff = od["handoff_status"]
    n_h_known = int(handoff.isin(["on_time", "late"]).sum())
    for name in ["on_time", "late", "unknown"]:
        add("handoff_status", name, (handoff == name).sum(), total, "Share of all orders")
    add("handoff_rate", "late_rate", (handoff == "late").sum(), n_h_known,
        "Late handoffs / orders with a clear handoff check")

    n_h_unknown = int((handoff == "unknown").sum())
    for name in HANDOFF_REASONS:
        add("handoff_unknown_reason", name, (od["handoff_unknown_reason"] == name).sum(), n_h_unknown,
            "Share of orders where the handoff could not be checked")

    for name in ["on_time", "late", "unknown"]:
        group = known & (handoff == name)
        add("late_by_handoff", name, ((outcome == "late") & group).sum(), int(group.sum()),
            "Late deliveries / orders with a known outcome, by handoff status")

    for col in FLAG_COLUMNS:
        add("date_flags", col.removeprefix("flag_"), od[col].sum(), total, "Share of all orders")
    add("date_flags", "any_date_issue", od["has_date_issue"].sum(), total, "Orders with at least one flag")

    return pd.DataFrame(rows, columns=["section", "metric", "orders", "denominator", "share", "definition"])


def run_checks(od: pd.DataFrame, orders: pd.DataFrame) -> list[tuple[str, str, str]]:
    """Return (status, name, detail) tuples; status is PASS or FAIL."""
    out = []

    def add(ok: bool, name: str, detail: str = "") -> None:
        out.append(("PASS" if ok else "FAIL", name, detail))

    add(len(od) == len(orders) and od["order_id"].is_unique, "one row per order",
        f"{len(od):,} rows, {len(orders):,} orders")
    add(set(od["order_id"]) == set(orders["order_id"]), "same order_id set as orders.csv")

    delivered_with_date = (orders["order_status"] == "delivered") & orders["order_delivered_customer_date"].notna()
    known = od["delivery_outcome"].isin(["on_time", "late"])
    add(int(known.sum()) == int(delivered_with_date.sum()), "known outcomes = delivered with a customer date",
        f"{int(known.sum()):,} vs {int(delivered_with_date.sum()):,}")
    add(od["delay_days"].notna().equals(known), "delay_days present only when outcome is known")
    add(od["delivery_unknown_reason"].notna().equals(od["delivery_outcome"].eq("unknown")),
        "unknown reason present only for unknown outcomes")
    add(od["handoff_delay_days"].notna().equals(od["handoff_status"].isin(["on_time", "late"])),
        "handoff_delay_days present only when handoff is checked")
    add(od["handoff_unknown_reason"].notna().equals(od["handoff_status"].eq("unknown")),
        "handoff reason present only for unchecked handoffs")
    add(od["has_date_issue"].equals(od["date_issues"].notna()), "has_date_issue matches date_issues")

    aligned = orders.set_index("order_id").loc[od["order_id"]].reset_index(drop=True)
    for mine, theirs in STAGE1_FLAGS.items():
        add(od[mine].reset_index(drop=True).equals(aligned[theirs].astype(bool)), f"{mine} equals Stage 1 {theirs}")
    return out


def write_outputs(od: pd.DataFrame, summary: pd.DataFrame, out_dir: str | Path = OUT_DIR) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    od.to_csv(out / "order_delivery.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    summary.to_csv(out / "delivery_summary.csv", index=False, float_format="%.6f")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--processed", default=str(PROCESSED), help="folder with the cleaned Stage 1 CSVs")
    ap.add_argument("--out", default=str(OUT_DIR), help="folder for the Stage 2 delivery outputs")
    args = ap.parse_args(argv)

    orders, items = load_inputs(args.processed)
    od = build_order_delivery(orders, items)
    summary = build_summary(od)
    checks = run_checks(od, orders)

    for status, name, detail in checks:
        print(f"[{status}] {name} {detail}".rstrip())
    failed = sum(1 for s, _, _ in checks if s == "FAIL")
    if failed:
        print(f"\n{failed} check(s) failed; nothing written")
        return 1

    write_outputs(od, summary, args.out)
    print(f"\nWrote {len(od):,} orders and {len(summary)} summary rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
