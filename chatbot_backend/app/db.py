"""Read-only reporting queries using the existing Neon pooled endpoint."""
from functools import lru_cache

import psycopg
from psycopg.rows import dict_row

from .config import load_settings
from .errors import ReportingError


@lru_cache(maxsize=1)
def _settings():
    return load_settings()


def fetch_all(sql, params=None):
    settings = _settings()
    try:
        with psycopg.connect(settings.database_url, connect_timeout=8, prepare_threshold=None,
                             row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY")
                cur.execute(f"SET LOCAL statement_timeout = {int(settings.sql_timeout_ms)}")
                cur.execute(sql, params)
                return cur.fetchall()
    except psycopg.Error as exc:
        detail = {
            "42P01": "A required reporting view or table is missing in the connected Neon database.",
            "42501": "The chatbot database role lacks access to a required reporting view or table.",
            "42703": "The reporting schema differs from the columns expected by this chatbot.",
            "57014": "The reporting query timed out. Try a narrower date range.",
            "28P01": "Neon rejected the configured database login.",
        }.get(exc.sqlstate)
        if detail is None:
            if isinstance(exc, psycopg.OperationalError):
                detail = "The chatbot could not connect to Neon. Check the preview database connection."
            else:
                detail = "The reporting query failed. Check the chatbot service logs."
        raise ReportingError(detail) from exc

