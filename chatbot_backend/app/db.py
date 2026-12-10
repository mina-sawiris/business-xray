"""Read-only reporting queries using the existing Neon pooled endpoint."""
from contextlib import closing
from functools import lru_cache

import psycopg2
from psycopg2.extras import RealDictCursor

from .config import load_settings
from .errors import ReportingError, ToolError


@lru_cache(maxsize=1)
def _settings():
    return load_settings()


def connection_error(exc, key):
    # Connection establishment can fail before libpq receives a SQLSTATE.
    message = str(exc).lower()
    if "authentication failed" in message or "no password supplied" in message:
        return f"Neon rejected the login in {key}. Copy the role's current pooled URL to Preview and redeploy."
    if "translate host name" in message or "name resolution" in message:
        return f"The host in {key} could not be resolved. Check the pooled hostname in Preview."
    if "does not exist" in message and "database" in message:
        return f"Neon could not find the database selected in {key}."
    if "timeout" in message or "timed out" in message:
        return "The connection to Neon timed out. Check the endpoint status and network access."
    if "ssl" in message or "channel binding" in message:
        return f"The secure connection failed. Copy the complete Neon connection URL, including its SSL options, to {key}."
    if "invalid dsn" in message or "invalid uri" in message:
        return f"The connection string in {key} has an invalid format."
    return f"Neon connection failed using {key}. Verify that the endpoint is active and accepts this deployment."


def run_model_sql(sql):
    """Run model-written SQL. Query errors go back to the model as ToolError so it can fix the query;
    connection problems still raise ReportingError."""
    return fetch_all(sql, None, model_sql=True)


def fetch_all(sql, params=None, *, model_sql=False):
    settings = _settings()
    key = "CHATBOT_DATABASE_URL" if settings.allow_custom_sql else "AGENT_DATABASE_URL"
    url = settings.database_url.strip()
    if url.startswith("postgresql+psycopg2://"):
        url = "postgresql://" + url.split("://", 1)[1]
    try:
        conn = psycopg2.connect(url, connect_timeout=10)
    except psycopg2.Error as exc:
        raise ReportingError(connection_error(exc, key)) from None

    with closing(conn):
        try:
            conn.set_session(readonly=True)
            with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SET LOCAL statement_timeout = %s", (settings.sql_timeout_ms,))
                cur.execute(sql, params)
                return cur.fetchall()
        except psycopg2.Error as exc:
            if model_sql and exc.pgcode:
                if exc.pgcode == "57014":
                    raise ToolError("The query timed out. Simplify it or filter it more.") from None
                first_line = (getattr(exc.diag, "message_primary", None) or str(exc)).strip().splitlines()[0]
                raise ToolError(f"Database error: {first_line}") from None
            detail = {
                "42P01": "A required reporting view or table is missing in the connected Neon database.",
                "42501": "The chatbot database role lacks access to a required reporting view or table.",
                "42703": "The reporting schema differs from the columns expected by this chatbot.",
                "57014": "The reporting query timed out. Try a narrower date range.",
            }.get(exc.pgcode, "The database connection opened, but the reporting query failed.")
            raise ReportingError(detail) from None
