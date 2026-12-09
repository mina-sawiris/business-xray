"""Read-only access for the SQL agent. Never falls back to the admin connection."""
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[3] / ".env")


def connect():
    url = os.getenv("AGENT_DATABASE_URL")
    if not url:
        raise RuntimeError("AGENT_DATABASE_URL is not set in .env")
    conn = psycopg2.connect(url.replace("postgresql+psycopg2://", "postgresql://"), connect_timeout=10)
    conn.set_session(readonly=True)
    return conn
