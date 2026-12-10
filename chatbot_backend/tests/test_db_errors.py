"""Model-written SQL errors must reach the model (ToolError); fixed-tool errors stay ReportingError."""
import types
import unittest
from unittest import mock

import psycopg2

from app import db
from app.errors import ReportingError, ToolError


def pg_error(code, message):
    class FakePgError(psycopg2.Error):
        pgcode = code
        diag = types.SimpleNamespace(message_primary=message)
    return FakePgError(message + "\nLINE 1: ...")


def fake_connect(error):
    cursor = mock.MagicMock()
    cursor.__enter__.return_value = cursor
    cursor.execute.side_effect = [None, error]          # SET LOCAL statement_timeout, then the query
    conn = mock.MagicMock()
    conn.__enter__.return_value = conn
    conn.cursor.return_value = cursor
    return mock.patch.object(db.psycopg2, "connect", return_value=conn)


SETTINGS = types.SimpleNamespace(allow_custom_sql=False, database_url="postgresql://u:p@h/d", sql_timeout_ms=8000)


@mock.patch.object(db, "_settings", return_value=SETTINGS)
class DbErrorTests(unittest.TestCase):
    def test_model_sql_error_is_returned_to_the_model(self, _):
        with fake_connect(pg_error("42703", 'column "sellerid" does not exist')):
            with self.assertRaisesRegex(ToolError, 'Database error: column "sellerid" does not exist$'):
                db.run_model_sql("SELECT sellerid FROM sellers")

    def test_model_sql_timeout(self, _):
        with fake_connect(pg_error("57014", "canceling statement due to statement timeout")):
            with self.assertRaisesRegex(ToolError, "timed out"):
                db.run_model_sql("SELECT 1")

    def test_fixed_tool_error_stays_a_reporting_error(self, _):
        with fake_connect(pg_error("42703", 'column "x" does not exist')):
            with self.assertRaises(ReportingError):
                db.fetch_all("SELECT x FROM v_review_problems")


if __name__ == "__main__":
    unittest.main()
