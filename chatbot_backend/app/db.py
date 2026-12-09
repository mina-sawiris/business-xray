"""Neon/Postgres access. Every query runs in a READ ONLY transaction with a statement timeout."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

_pool: Optional[ConnectionPool] = None
_timeout_ms = 8000


def init_pool(database_url: str, statement_timeout_ms: int = 8000, max_size: int = 5) -> None:
    global _pool, _timeout_ms
    _timeout_ms = int(statement_timeout_ms)
    _pool = ConnectionPool(
        conninfo=database_url,
        min_size=1,
        max_size=max_size,
        timeout=30,                                   # Neon may need a few seconds to wake up
        kwargs={"prepare_threshold": None},           # safe behind Neon's pooled (PgBouncer) endpoint
        check=ConnectionPool.check_connection,        # drop connections closed while Neon was idle
        open=True,
    )


def close_pool() -> None:
    if _pool is not None:
        _pool.close()


def fetch_all(sql: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    if _pool is None:
        raise RuntimeError("Database pool is not initialized")
    with _pool.connection() as conn:
        with conn.transaction():
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("SET TRANSACTION READ ONLY")
                cur.execute(f"SET LOCAL statement_timeout = {int(_timeout_ms)}")
                cur.execute(sql, params)
                return cur.fetchall()
