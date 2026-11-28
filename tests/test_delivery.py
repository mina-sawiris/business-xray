import pandas as pd
import pytest

from src.analytics.stage2.analyze_delivery import (
    PROCESSED,
    build_order_delivery,
    build_summary,
    load_inputs,
    run_checks,
)

TS = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
      "order_delivered_customer_date", "order_estimated_delivery_date"]


def make_orders(rows):
    df = pd.DataFrame(rows)
    for c in TS:
        df[c] = pd.to_datetime(df[c])
    return df


def make_items(rows):
    df = pd.DataFrame(rows)
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"])
    return df


def order(oid, status="delivered", purchase="2018-01-01 10:00", approved="2018-01-01 11:00",
          carrier="2018-01-03 10:00", customer="2018-01-08 12:00", estimated="2018-01-10"):
    return {"order_id": oid, "order_status": status, "order_purchase_timestamp": purchase,
            "order_approved_at": approved, "order_delivered_carrier_date": carrier,
            "order_delivered_customer_date": customer, "order_estimated_delivery_date": estimated}


def item(oid, seller="s1", limit="2018-01-05 10:00", outlier=False):
    return {"order_id": oid, "seller_id": seller, "shipping_limit_date": limit,
            "flag_shipping_limit_outlier": outlier}


@pytest.fixture(scope="module")
def result():
    orders = make_orders([
        order("on_time_same_day", customer="2018-01-10 23:30"),
        order("late_1_day", customer="2018-01-11 08:00"),
        order("late_10_days", customer="2018-01-20 08:00"),
        order("early", customer="2018-01-05 08:00"),
        order("delivered_no_date", customer=None),
        order("shipped", status="shipped", customer=None),
        order("canceled", status="canceled", carrier=None, customer=None),
        order("canceled_with_date", status="canceled"),
        order("handoff_late", carrier="2018-01-06 09:00"),
        order("multi_seller"),
        order("no_items"),
        order("no_carrier", carrier=None),
        order("bad_deadline"),
        order("carrier_before_approval", carrier="2018-01-01 10:30"),
    ])
    items = make_items(
        [item(o) for o in ["on_time_same_day", "late_1_day", "late_10_days", "early", "delivered_no_date",
                           "shipped", "canceled", "canceled_with_date", "handoff_late", "no_carrier",
                           "carrier_before_approval"]]
        + [item("multi_seller", "s1"), item("multi_seller", "s2")]
        + [item("bad_deadline", limit="2020-04-09 10:00", outlier=True)]
    )
    return build_order_delivery(orders, items).set_index("order_id"), orders


def test_one_row_per_order(result):
    od, orders = result
    assert len(od) == len(orders) and od.index.is_unique


@pytest.mark.parametrize("oid, outcome, delay", [
    ("on_time_same_day", "on_time", 0),
    ("late_1_day", "late", 1),
    ("late_10_days", "late", 10),
    ("early", "on_time", -5),
])
def test_outcome_compares_dates_not_times(result, oid, outcome, delay):
    od, _ = result
    assert od.loc[oid, "delivery_outcome"] == outcome
    assert od.loc[oid, "delay_days"] == delay


def test_delay_buckets(result):
    od, _ = result
    assert od.loc["late_1_day", "delay_bucket"] == "1-3 days late"
    assert od.loc["late_10_days", "delay_bucket"] == "8+ days late"
    assert od.loc["early", "delay_bucket"] == "On time / early"
    assert pd.isna(od.loc["shipped", "delay_bucket"])


@pytest.mark.parametrize("oid, reason", [
    ("delivered_no_date", "delivered_missing_date"),
    ("shipped", "in_progress"),
    ("canceled", "canceled_or_unavailable"),
    ("canceled_with_date", "status_conflict"),
])
def test_unknown_outcomes_have_a_reason(result, oid, reason):
    od, _ = result
    assert od.loc[oid, "delivery_outcome"] == "unknown"
    assert od.loc[oid, "delivery_unknown_reason"] == reason
    assert pd.isna(od.loc[oid, "delay_days"])


def test_handoff_checked_only_when_attribution_is_clear(result):
    od, _ = result
    assert od.loc["early", "handoff_status"] == "on_time"
    assert od.loc["handoff_late", "handoff_status"] == "late"
    assert od.loc["handoff_late", "handoff_delay_days"] == pytest.approx(1 / 24 * 23, abs=0.01)
    for oid, reason in [("multi_seller", "multiple_sellers"), ("no_items", "no_items"),
                        ("no_carrier", "no_carrier_date"), ("bad_deadline", "deadline_outlier")]:
        assert od.loc[oid, "handoff_status"] == "unknown"
        assert od.loc[oid, "handoff_unknown_reason"] == reason
        assert pd.isna(od.loc[oid, "handoff_delay_days"])


def test_date_flags(result):
    od, _ = result
    assert od.loc["delivered_no_date", "flag_delivered_no_customer_date"]
    assert od.loc["canceled_with_date", "flag_not_delivered_has_customer_date"]
    assert od.loc["carrier_before_approval", "flag_carrier_before_approval"]
    assert od.loc["bad_deadline", "flag_deadline_outlier"]
    assert not od.loc["early", "has_date_issue"]
    assert od.loc["carrier_before_approval", "date_issues"] == "carrier_before_approval"


def test_summary_reconciles(result):
    od, _ = result
    s = build_summary(od).set_index(["section", "metric"])
    assert s.loc[("orders", "total_orders"), "orders"] == len(od)
    outcomes = s.loc["delivery_outcome", "orders"].sum()
    assert outcomes == len(od)
    assert s.loc[("delivery_rate", "late_rate"), "denominator"] == (od["delivery_outcome"] != "unknown").sum()


@pytest.mark.skipif(not (PROCESSED / "orders.csv").exists(), reason="data/processed is not available")
def test_real_data_passes_all_checks():
    orders, items = load_inputs()
    od = build_order_delivery(orders, items)
    failed = [(n, d) for s, n, d in run_checks(od, orders) if s == "FAIL"]
    assert not failed, failed
    assert len(od) == 99441
