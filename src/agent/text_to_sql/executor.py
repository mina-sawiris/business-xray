"""Validate, then run with a timeout and a row limit."""
import psycopg2

from .db import connect
from .validator import UnsafeSQL, validate

MAX_ROWS = 200
TIMEOUT_MS = 10_000


def execute(sql: str) -> dict:
    result = {"ok": False, "sql": sql, "columns": [], "rows": [], "truncated": False, "error": None}
    try:
        safe = validate(sql)
    except UnsafeSQL as e:
        return {**result, "error": str(e)}

    conn = None
    try:
        conn = connect()
        with conn.cursor() as cur:
            cur.execute(f"SET LOCAL statement_timeout = {TIMEOUT_MS}")
            cur.execute(f"SELECT * FROM ({safe}) AS agent_query LIMIT {MAX_ROWS + 1}")
            columns = [d[0] for d in cur.description]
            rows = cur.fetchall()
        return {**result, "ok": True, "sql": safe, "columns": columns,
                "rows": [list(r) for r in rows[:MAX_ROWS]], "truncated": len(rows) > MAX_ROWS}
    except psycopg2.errors.QueryCanceled:
        return {**result, "error": "Query timed out"}
    except (psycopg2.Error, RuntimeError) as e:
        return {**result, "error": str(e).strip().split("\n")[0]}
    finally:
        if conn is not None:
            conn.close()
