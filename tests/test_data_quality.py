import pytest

from src.data.validate_db import run_checks


@pytest.fixture(scope="module")
def results():
    return run_checks()


def test_no_failed_checks(results):
    failed = [(n, d) for s, n, d in results if s == "FAIL"]
    assert not failed, failed


def test_dashboard_cards_match_prepared_data():
    from src.analytics import metrics
    from src.db.connection import run_query

    base = metrics.build_order_base(metrics.load_tables())
    expected = metrics.get_kpis(base)
    actual = run_query("SELECT * FROM dashboard_kpis").iloc[0]
    columns = {
        "total_orders": "Total Orders",
        "gross_item_value": "Gross Item Value (BRL)",
        "average_order_value": "Average Order Value (BRL)",
        "average_review_score": "Average Review Score",
        "late_delivery_rate": "Late Delivery Rate",
        "average_delivery_days": "Avg Delivery Days",
    }
    for column, label in columns.items():
        assert actual[column] == pytest.approx(expected[label], rel=1e-10), label
