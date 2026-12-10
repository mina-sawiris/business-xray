"""FastAPI app: POST /chat runs the agent and returns the answer + the tool calls used as evidence."""
from __future__ import annotations

import json
import logging
import threading
import time
from contextlib import asynccontextmanager
from datetime import date
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:                                    # optional: loads a local .env file during development
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from . import db
from .agent import run_agent
from .config import load_settings
from .prompts import build_system_prompt
from .safety import RateLimiter, sanitize_history
from .schema import load_schema, schema_prompt
from .tools import Toolbox

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("xray")
settings = load_settings()
limiter = RateLimiter(settings.rate_limit_per_minute)

_cat_lock = threading.Lock()
_cat_cache: Dict[str, Any] = {"at": 0.0, "value": []}


def get_categories() -> List[str]:
    """Category names for the system prompt, refreshed every 5 minutes."""
    with _cat_lock:
        if time.time() - _cat_cache["at"] > 300:
            try:
                _cat_cache["value"] = Toolbox(db.fetch_all).list_categories()
                _cat_cache["at"] = time.time()
            except Exception:
                log.exception("Could not load categories")
        return list(_cat_cache["value"])


_schema_lock = threading.Lock()
_schema_cache: Dict[str, Any] = {"at": 0.0, "value": {}}


def get_schema() -> Dict[str, List[str]]:
    """Tables and columns query_database may use, refreshed every 5 minutes. Empty (tool off) on failure."""
    with _schema_lock:
        if time.time() - _schema_cache["at"] > 300:
            try:
                _schema_cache["value"] = load_schema(db.fetch_all)
                _schema_cache["at"] = time.time()
            except Exception:
                log.exception("Could not load the database schema")
        return dict(_schema_cache["value"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    from openai import OpenAI           # works with any OpenAI-compatible provider via LLM_BASE_URL

    app.state.client = OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url,
                              timeout=60, max_retries=2)
    yield
    app.state.client.close()


app = FastAPI(title="Business X-Ray chatbot", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class PageFilters(BaseModel):
    year: Optional[int] = Field(default=None, ge=2016, le=2018)
    score: Optional[int] = Field(default=None, ge=1, le=2)
    delivery: Optional[Literal["on_time", "late", "unknown"]] = None
    state: Optional[str] = Field(default=None, pattern=r"^[A-Z]{2}$")
    category: Optional[str] = Field(default=None, max_length=150)
    problem: Optional[str] = Field(default=None, max_length=250)


def page_reader(filters):
    conditions, values, joins = [], {}, []
    if filters.year or filters.state:
        joins.append("JOIN public.orders o USING (order_id)")
    if filters.year:
        conditions.append("o.order_purchase_timestamp >= %(page_start)s AND o.order_purchase_timestamp < %(page_end)s")
        values.update(page_start=date(filters.year, 1, 1), page_end=date(filters.year + 1, 1, 1))
    if filters.state:
        joins.append("JOIN public.customers c USING (customer_id)")
    if filters.delivery:
        joins.append("JOIN public.order_delivery d USING (order_id)")
    for key, column in (("state", "c.customer_state"), ("delivery", "d.delivery_outcome"),
                        ("score", "r.score"), ("category", "r.category"), ("problem", "r.problem_name")):
        value = getattr(filters, key)
        if value is not None:
            conditions.append(f"{column} = %(page_{key})s")
            values["page_" + key] = value
    if not conditions:
        return db.fetch_all

    prefix = ("WITH v_review_problems AS (SELECT r.* FROM public.v_review_problems r "
              + " ".join(joins) + " WHERE " + " AND ".join(conditions) + ") ")
    def fetch_scoped(sql, params=None):
        if "FROM v_review_problems" in sql:
            return db.fetch_all(prefix + sql, {**values, **(params or {})})
        return db.fetch_all(sql, params)
    return fetch_scoped


class ChatRequest(BaseModel):
    page: Literal["complaints", "delivery"] = "complaints"
    filters: Optional[PageFilters] = None
    message: str = Field(min_length=1, max_length=2000)
    history: List[ChatMessage] = Field(default_factory=list, max_length=20)
    seller_id: Optional[str] = Field(default=None, pattern=r"^[A-Za-z0-9_\-]{1,64}$")


def _client_ip(request: Request) -> str:
    # Behind a proxy the real IP is in X-Forwarded-For (spoofable if the proxy does not overwrite it).
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/chat")
def check_reporting():
    """Exercise both views and the actual overview tool without an Azure model call."""
    try:
        toolbox = Toolbox(db.fetch_all)
        toolbox.list_categories()
        toolbox.get_problem_summary(top_n=1)
    except db.ReportingError as exc:
        raise HTTPException(503, detail=str(exc)) from None
    return {"reporting": "ready"}


@app.post("/api/chat")
@app.post("/chat")
def chat(req: ChatRequest, request: Request) -> Dict[str, Any]:
    ip = _client_ip(request)
    if not limiter.allow(ip):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute.")

    reader = page_reader(req.filters) if req.filters else db.fetch_all
    schema = {} if req.seller_id else get_schema()
    year = req.filters.year if req.filters else None
    toolbox = Toolbox(reader, max_rows=settings.max_rows, forced_seller_id=req.seller_id,
                      run_sql=db.run_model_sql, sql_tables=schema, delivery_year=year)
    page_filters = req.filters.model_dump_json(exclude_none=True) if req.filters else "{}"
    filter_note = ""
    if page_filters != "{}":
        filter_note = ("\nDashboard filters: " + page_filters + ". The fixed reporting tools already apply them "
                       "(the delivery tools use the year unless you pass another year or 'all'). "
                       "query_database does NOT: add them to your SQL yourself (see DASHBOARD FILTERS), unless "
                       "the user asks about the whole dataset.")
    try:
        result = run_agent(
            request.app.state.client,
            model=settings.llm_model,
            system_prompt=build_system_prompt(get_categories(), req.seller_id,
                                              schema_prompt(schema) if toolbox.allow_custom_sql else None,
                                              page=req.page)
            + filter_note,
            history=sanitize_history(req.history),
            user_message=req.message,
            registry=toolbox.registry(),
            schemas=toolbox.schemas(),
            max_steps=settings.max_steps,
            temperature=settings.llm_temperature,
        )
    except db.ReportingError as exc:
        raise HTTPException(503, detail=str(exc)) from None
    except Exception:
        log.exception("Agent failed")
        raise HTTPException(status_code=502, detail="The assistant is temporarily unavailable.")

    if settings.trace_file:
        try:
            with open(settings.trace_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.time(), "page": req.page, "question": req.message,
                                    "seller_id": req.seller_id,
                                    "answer": result.answer, "tool_calls": result.tool_calls},
                                   ensure_ascii=False) + "\n")
        except OSError:
            log.exception("Could not write trace file")

    return {"answer": result.answer, "tool_calls": result.tool_calls, "steps": result.steps}
