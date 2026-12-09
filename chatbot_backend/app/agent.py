"""The agent loop: model -> tool calls -> results -> model ... until it answers.

Written by hand on purpose (no framework) so it is easy to read and debug. It talks to any
OpenAI-compatible Chat Completions client; the client is injected, which keeps it testable.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .errors import ReportingError, ToolError
from .safety import to_jsonable

log = logging.getLogger("xray.agent")

FALLBACK_ANSWER = "I could not produce an answer. Please rephrase your question."
FINAL_NOTE = ("[system note] Tool budget is used up. Answer now with the data you already have. "
              "Say clearly what you could not check.")


@dataclass
class AgentResult:
    answer: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    steps: int = 0


def _summary(result: Any) -> Dict[str, Any]:
    if not isinstance(result, dict):
        return {}
    out: Dict[str, Any] = {}
    for key in ("row_count", "total_analyzed_comments", "total_matching_comments"):
        if key in result:
            out[key] = result[key]
    for key in ("rows", "examples", "series", "problems"):
        if isinstance(result.get(key), list):
            out["items"] = len(result[key])
    return out


def _assistant_message(msg: Any, calls: List[Any]) -> Dict[str, Any]:
    # Built explicitly: some providers reject unknown fields returned by the SDK objects.
    return {
        "role": "assistant",
        "content": msg.content or "",
        "tool_calls": [{"id": c.id, "type": "function",
                        "function": {"name": c.function.name, "arguments": c.function.arguments or "{}"}}
                       for c in calls],
    }


def _run_tool_call(call: Any, registry: Dict[str, Callable[..., Any]], trace: List[Dict[str, Any]],
                   max_chars: int) -> Dict[str, Any]:
    name = call.function.name
    started = time.monotonic()
    args: Dict[str, Any] = {}
    entry: Dict[str, Any] = {"name": name, "arguments": args, "ok": False}
    try:
        try:
            parsed = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError:
            raise ToolError("Tool arguments were not valid JSON.")
        if not isinstance(parsed, dict):
            raise ToolError("Tool arguments must be a JSON object.")
        args.update(parsed)
        if name not in registry:
            raise ToolError(f"Unknown tool: {name}. Available: {', '.join(sorted(registry))}.")
        try:
            result = registry[name](**args)
        except TypeError as exc:                       # wrong/unexpected argument names
            raise ToolError(f"Invalid arguments for {name}: {exc}")
        entry["ok"] = True
        entry["summary"] = _summary(result)
        payload = json.dumps(result, ensure_ascii=False, default=to_jsonable)
    except ReportingError:
        raise
    except ToolError as exc:
        entry["error"] = str(exc)
        payload = json.dumps({"error": str(exc)}, ensure_ascii=False)
    except Exception:                                  # DB down, bug, ...: log, hide details from the model
        log.exception("Tool %s failed", name)
        entry["error"] = "internal error"
        payload = json.dumps({"error": "The tool failed internally. Do not retry the same call."})
    if len(payload) > max_chars:
        payload = payload[:max_chars] + " ...[truncated]"
    entry["duration_ms"] = int((time.monotonic() - started) * 1000)
    trace.append(entry)
    return {"role": "tool", "tool_call_id": call.id, "content": payload}


def _chat(client: Any, model: str, messages: List[Dict[str, Any]], schemas: Optional[List[Dict[str, Any]]],
          temperature: Optional[float], tool_choice: Optional[str] = None) -> Any:
    kwargs: Dict[str, Any] = {"model": model, "messages": messages}
    if schemas:
        kwargs["tools"] = schemas
        if tool_choice:
            kwargs["tool_choice"] = tool_choice
    if temperature is not None:                        # some models only accept their default
        kwargs["temperature"] = temperature
    return client.chat.completions.create(**kwargs).choices[0].message


def run_agent(client: Any, *, model: str, system_prompt: str, history: List[Dict[str, str]],
              user_message: str, registry: Dict[str, Callable[..., Any]],
              schemas: List[Dict[str, Any]], max_steps: int = 6,
              temperature: Optional[float] = None, max_tool_chars: int = 12000) -> AgentResult:
    messages: List[Dict[str, Any]] = (
        [{"role": "system", "content": system_prompt}] + list(history)
        + [{"role": "user", "content": user_message}]
    )
    trace: List[Dict[str, Any]] = []

    for step in range(1, max_steps + 1):
        msg = _chat(client, model, messages, schemas, temperature)
        calls = list(getattr(msg, "tool_calls", None) or [])
        if not calls:
            return AgentResult((msg.content or "").strip() or FALLBACK_ANSWER, trace, step)
        messages.append(_assistant_message(msg, calls))
        for call in calls:
            messages.append(_run_tool_call(call, registry, trace, max_tool_chars))

    # Step budget exhausted: force a final answer without more tool calls.
    messages.append({"role": "user", "content": FINAL_NOTE})
    msg = _chat(client, model, messages, schemas, temperature, tool_choice="none")
    return AgentResult((msg.content or "").strip() or FALLBACK_ANSWER, trace, max_steps + 1)
