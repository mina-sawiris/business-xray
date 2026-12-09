"""Small, dependency-free helpers: history sanitizing, rate limiting, JSON conversion."""
from __future__ import annotations

import datetime as dt
import decimal
import threading
import time
from collections import defaultdict, deque
from typing import Any, Dict, Iterable, List, Optional


def sanitize_history(history: Iterable[Any], max_turns: int = 10, max_chars: int = 2000) -> List[Dict[str, str]]:
    """Keep only plain user/assistant text turns from the client.

    The browser is untrusted: it must not be able to inject 'system' or 'tool' messages.
    """
    clean: List[Dict[str, str]] = []
    for item in history or []:
        role = item.get("role") if isinstance(item, dict) else getattr(item, "role", None)
        content = item.get("content") if isinstance(item, dict) else getattr(item, "content", None)
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        content = content.strip()[:max_chars]
        if content:
            clean.append({"role": role, "content": content})
    return clean[-max_turns:]


class RateLimiter:
    """Sliding-window limiter, in memory (per process; use Redis if you run several instances)."""

    def __init__(self, max_per_minute: int, window_seconds: float = 60.0, max_keys: int = 10000):
        self.max = max_per_minute
        self.window = window_seconds
        self.max_keys = max_keys
        self._hits: Dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.max:
                return False
            q.append(now)
            if len(self._hits) > self.max_keys:  # drop idle keys so memory cannot grow forever
                for k in [k for k, v in self._hits.items() if not v]:
                    del self._hits[k]
            return True


def to_jsonable(obj: Any) -> Any:
    """json.dumps(default=...) helper for values coming from the database."""
    if isinstance(obj, decimal.Decimal):
        return float(obj)
    if isinstance(obj, (dt.datetime, dt.date)):
        return obj.isoformat()
    if isinstance(obj, (bytes, bytearray)):
        return obj.decode("utf-8", "replace")
    return str(obj)
