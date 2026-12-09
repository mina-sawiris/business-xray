"""Settings read from environment variables (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional, Tuple


def _csv(name: str, default: str = "") -> Tuple[str, ...]:
    return tuple(x.strip() for x in os.environ.get(name, default).split(",") if x.strip())


def _opt_float(name: str) -> Optional[float]:
    raw = os.environ.get(name, "").strip()
    return float(raw) if raw else None


@dataclass(frozen=True)
class Settings:
    database_url: str
    llm_api_key: str
    llm_model: str
    allow_custom_sql: bool = False
    llm_base_url: Optional[str] = None
    llm_temperature: Optional[float] = None
    allowed_origins: Tuple[str, ...] = ("http://localhost:3000", "http://localhost:5173")
    max_steps: int = 6
    sql_timeout_ms: int = 8000
    max_rows: int = 200
    rate_limit_per_minute: int = 20
    trace_file: Optional[str] = None


def load_settings() -> Settings:
    database_key = "CHATBOT_DATABASE_URL" if os.getenv("CHATBOT_DATABASE_URL") else "AGENT_DATABASE_URL"
    required = (database_key, "LLM_API_KEY", "LLM_MODEL")
    missing = [n for n in required if not os.environ.get(n)]
    if missing:
        raise RuntimeError("Missing environment variables: " + ", ".join(missing))
    return Settings(
        database_url=os.environ[database_key],
        allow_custom_sql=database_key == "CHATBOT_DATABASE_URL",
        llm_api_key=os.environ["LLM_API_KEY"],
        llm_model=os.environ["LLM_MODEL"],
        llm_base_url=os.environ.get("LLM_BASE_URL") or None,
        llm_temperature=_opt_float("LLM_TEMPERATURE"),
        allowed_origins=_csv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173"),
        max_steps=int(os.environ.get("MAX_STEPS", "6")),
        sql_timeout_ms=int(os.environ.get("SQL_TIMEOUT_MS", "8000")),
        max_rows=int(os.environ.get("MAX_ROWS", "200")),
        rate_limit_per_minute=int(os.environ.get("RATE_LIMIT_PER_MINUTE", "20")),
        trace_file=os.environ.get("TRACE_FILE") or None,
    )
