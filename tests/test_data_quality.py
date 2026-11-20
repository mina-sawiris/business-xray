import pytest

from src.data.validate_db import run_checks


@pytest.fixture(scope="module")
def results():
    try:
        return run_checks()
    except Exception as e:  # DB not running / not loaded
        pytest.skip(f"database not available: {e}")


def test_no_failed_checks(results):
    failed = [(n, d) for s, n, d in results if s == "FAIL"]
    assert not failed, failed
