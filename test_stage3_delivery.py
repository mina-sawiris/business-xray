from stage3.delivery_service import get_delivery_breakdowns, get_delivery_kpis
from stage3.web_search_tool import sanitize_query


def test_delivery_kpis_denominators():
    kpis = get_delivery_kpis()
    assert kpis["total_orders"] == 99441
    assert kpis["known_orders"] == kpis["on_time_orders"] + kpis["late_orders"]
    assert kpis["total_orders"] == kpis["known_orders"] + kpis["unknown_orders"]
    assert 0 < kpis["late_rate"] < 1


def test_delivery_breakdowns_structure():
    breakdowns = get_delivery_breakdowns()
    assert len(breakdowns["delay_buckets"]) > 0
    assert len(breakdowns["handoff_status"]) > 0
    assert len(breakdowns["late_by_handoff"]) > 0


def test_sanitize_query_removes_sensitive_tokens():
    raw = "late delivery for e481f51cbdc54678b7cc49136f2d6af7 password=secret123"
    cleaned = sanitize_query(raw)
    assert "e481f51cbdc54678b7cc49136f2d6af7" not in cleaned
    assert "password=secret123" not in cleaned