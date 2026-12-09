"""FastAPI app: POST /chat runs the agent and returns the answer + the tool calls used as evidence."""
from __future__ import annotations

import json
import logging
import threading
import time
from contextlib import asynccontextmanager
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    from openai import OpenAI           # works with any OpenAI-compatible provider via LLM_BASE_URL

    db.init_pool(settings.database_url, settings.sql_timeout_ms)
    app.state.client = OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url,
                              timeout=60, max_retries=2)
    yield
    db.close_pool()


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


class ChatRequest(BaseModel):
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


@app.post("/chat")
def chat(req: ChatRequest, request: Request) -> Dict[str, Any]:
    ip = _client_ip(request)
    if not limiter.allow(ip):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait a minute.")

    toolbox = Toolbox(db.fetch_all, max_rows=settings.max_rows, forced_seller_id=req.seller_id,
                      allow_custom_sql=settings.allow_custom_sql)
    try:
        result = run_agent(
            request.app.state.client,
            model=settings.llm_model,
            system_prompt=build_system_prompt(get_categories(), req.seller_id),
            history=sanitize_history(req.history),
            user_message=req.message,
            registry=toolbox.registry(),
            schemas=toolbox.schemas(),
            max_steps=settings.max_steps,
            temperature=settings.llm_temperature,
        )
    except Exception:
        log.exception("Agent failed")
        raise HTTPException(status_code=502, detail="The assistant is temporarily unavailable.")

    if settings.trace_file:
        try:
            with open(settings.trace_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.time(), "question": req.message, "seller_id": req.seller_id,
                                    "answer": result.answer, "tool_calls": result.tool_calls},
                                   ensure_ascii=False) + "\n")
        except OSError:
            log.exception("Could not write trace file")

    return {"answer": result.answer, "tool_calls": result.tool_calls, "steps": result.steps}
