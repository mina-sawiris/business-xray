"""Shared DB helpers. Reads settings from .env (see .env.example)."""
import os
from functools import lru_cache
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _cfg() -> dict:
    return {
        "user": os.getenv("POSTGRES_USER", "xray"),
        "password": os.getenv("POSTGRES_PASSWORD", "change_me"),
        "dbname": os.getenv("POSTGRES_DB", "business_xray"),
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
    }


def get_psycopg_connection():
    """Raw psycopg2 connection (used by the loader for COPY)."""
    return psycopg2.connect(**_cfg())


@lru_cache(maxsize=1)
def get_engine():
    """SQLAlchemy engine (used by pandas / Streamlit)."""
    url = os.getenv("DATABASE_URL")
    if url:
        url = make_url(url).set(drivername="postgresql+psycopg2")
    else:
        c = _cfg()
        url = URL.create("postgresql+psycopg2", username=c["user"], password=c["password"],
                         host=c["host"], port=int(c["port"]), database=c["dbname"])
    return create_engine(url, pool_pre_ping=True)


def run_query(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run a SELECT and return a DataFrame. Use :name placeholders in params."""
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def run_sql_file(path: Path) -> None:
    """Execute a whole .sql file (e.g. schema.sql)."""
    sql = Path(path).read_text(encoding="utf-8")
    conn = get_psycopg_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql)
    finally:
        conn.close()


if __name__ == "__main__":
    print(run_query("SELECT version() AS version").iloc[0, 0])
