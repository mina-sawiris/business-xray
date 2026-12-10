from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DELIVERY_DIR = PROJECT_ROOT / "data" / "stage2" / "delivery"


def load_delivery_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load order-level delivery data and precomputed delivery summary."""
    orders_path = DELIVERY_DIR / "order_delivery.csv"
    if not orders_path.exists():
        orders_path = PROJECT_ROOT / "order_delivery.csv"

    summary_path = DELIVERY_DIR / "delivery_summary.csv"
    if not summary_path.exists():
        summary_path = PROJECT_ROOT / "delivery_summary.csv"

    orders_df = pd.read_csv(orders_path)
    summary_df = pd.read_csv(summary_path) if summary_path.exists() else pd.DataFrame()
    return orders_df, summary_df


def get_delivery_kpis(
    outcome: str | None = None,
    delay_bucket: str | None = None,
    handoff_status: str | None = None,
    exclude_date_issues: bool = False,
) -> dict:
    """Calculate delivery KPIs using clear denominators (known = on_time + late)."""
    orders_df, _ = load_delivery_data()
    df = orders_df.copy()

    if exclude_date_issues and "has_date_issue" in df.columns:
        df = df[~df["has_date_issue"].fillna(False)]
    if outcome and "delivery_outcome" in df.columns:
        df = df[df["delivery_outcome"] == outcome]
    if delay_bucket and "delay_bucket" in df.columns:
        df = df[df["delay_bucket"] == delay_bucket]
    if handoff_status and "handoff_status" in df.columns:
        df = df[df["handoff_status"] == handoff_status]

    on_time_count = int((df["delivery_outcome"] == "on_time").sum()) if "delivery_outcome" in df.columns else 0
    late_count = int((df["delivery_outcome"] == "late").sum()) if "delivery_outcome" in df.columns else 0
    unknown_count = int((df["delivery_outcome"] == "unknown").sum()) if "delivery_outcome" in df.columns else 0
    known_total = on_time_count + late_count

    avg_delay = (
        round(float(df.loc[df["delivery_outcome"].isin(["on_time", "late"]), "delay_days"].mean()), 2)
        if known_total and "delay_days" in df.columns
        else None
    )
    avg_days_to_deliver = (
        round(float(df.loc[df["delivery_outcome"].isin(["on_time", "late"]), "days_to_deliver"].mean()), 2)
        if known_total and "days_to_deliver" in df.columns
        else None
    )

    return {
        "total_orders": int(len(df)),
        "known_orders": int(known_total),
        "on_time_orders": on_time_count,
        "late_orders": late_count,
        "unknown_orders": unknown_count,
        "late_rate": round(late_count / known_total, 4) if known_total else None,
        "on_time_rate": round(on_time_count / known_total, 4) if known_total else None,
        "avg_delay_days": avg_delay,
        "avg_days_to_deliver": avg_days_to_deliver,
    }


def get_delivery_breakdowns(exclude_date_issues: bool = False) -> dict:
    """Return delay buckets, handoff status counts, and late rate by handoff status."""
    orders_df, _ = load_delivery_data()
    df = orders_df.copy()

    if exclude_date_issues and "has_date_issue" in df.columns:
        df = df[~df["has_date_issue"].fillna(False)]

    known = df[df["delivery_outcome"].isin(["on_time", "late"])]

    buckets = (
        known["delay_bucket"]
        .fillna("Unspecified")
        .value_counts()
        .reset_index()
        .rename(columns={"delay_bucket": "bucket", "count": "orders"})
        .to_dict(orient="records")
        if "delay_bucket" in known.columns
        else []
    )

    handoffs = (
        df["handoff_status"]
        .fillna("unknown")
        .value_counts()
        .reset_index()
        .rename(columns={"handoff_status": "status", "count": "orders"})
        .to_dict(orient="records")
        if "handoff_status" in df.columns
        else []
    )

    late_by_handoff = []
    if "handoff_status" in known.columns:
        for status, grp in known.groupby(known["handoff_status"].fillna("unknown")):
            total_grp = int(len(grp))
            late_grp = int((grp["delivery_outcome"] == "late").sum())
            late_by_handoff.append({
                "handoff_status": status,
                "known_orders": total_grp,
                "late_orders": late_grp,
                "late_rate": round(late_grp / total_grp, 4) if total_grp else None,
            })

    return {
        "delay_buckets": buckets,
        "handoff_status": handoffs,
        "late_by_handoff": late_by_handoff,
    }