"""Validation for LLM-written SQL (the run_sql tool).

IMPORTANT: this is defense in depth. The real security boundary is the database role
(sql/01_readonly_role.sql): SELECT-only, on two views, with a statement timeout.
"""
from __future__ import annotations

import re
from typing import Iterable

from .errors import ToolError

ALLOWED_RELATIONS = frozenset({"v_review_problems", "v_problem_catalog"})
MAX_SQL_CHARS = 4000


class SqlRejected(ToolError):
    pass


_LITERAL = re.compile(r"'(?:[^']|'')*'")
_PREFIXED_STRING = re.compile(r"(?<!\w)[eEuUbBxXnN]&?'")
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|call|execute|do|"
    r"vacuum|analyze|merge|lock|listen|notify|unlisten|set|reset|show|explain|prepare|"
    r"deallocate|declare|fetch|move|close|begin|commit|rollback|savepoint|into|"
    r"set_config|current_setting|information_schema)\b|\bpg_\w*|\bdblink\w*|\blo_\w+",
    re.I,
)
_LOCKING = re.compile(r"\bfor\s+(update|share|no\s+key)\b", re.I)
_FUNC_FROM = re.compile(r"\b(extract|substring|trim|overlay|position)\s*\((?:[^()]|\([^()]*\))*\)", re.I)
_RELATION = re.compile(r"\b(?:from|join)\s+([a-z_][a-z0-9_.]*)", re.I)
_CTE = re.compile(r"\b([a-z_][a-z0-9_]*)\s+as\s*\(", re.I)


def validate_select(sql: str, allowed_relations: Iterable[str] = ALLOWED_RELATIONS) -> str:
    """Return the cleaned SQL (no trailing ';') or raise SqlRejected."""
    if not isinstance(sql, str) or not sql.strip():
        raise SqlRejected("Empty query.")
    if len(sql) > MAX_SQL_CHARS:
        raise SqlRejected(f"Query too long (max {MAX_SQL_CHARS} characters).")

    cleaned = sql.strip().rstrip(";").strip()
    if "\\" in cleaned or "$" in cleaned or '"' in cleaned:
        raise SqlRejected("Backslashes, '$' and double quotes are not allowed.")
    if _PREFIXED_STRING.search(cleaned):
        raise SqlRejected("Prefixed string literals (E'', U&'', B'', X'', N'') are not allowed.")

    stripped = _LITERAL.sub(" 0 ", cleaned)      # ignore the content of string literals
    if "'" in stripped:
        raise SqlRejected("Unbalanced quotes.")
    if "--" in stripped or "/*" in stripped or "*/" in stripped:
        raise SqlRejected("SQL comments are not allowed.")
    if ";" in stripped:
        raise SqlRejected("Only one statement is allowed.")
    if not re.match(r"\s*(select|with)\b", stripped, re.I):
        raise SqlRejected("Only SELECT queries are allowed.")
    bad = _FORBIDDEN.search(stripped)
    if bad:
        raise SqlRejected(f"Keyword/function not allowed: {bad.group(0)}")
    if _LOCKING.search(stripped):
        raise SqlRejected("Locking clauses are not allowed.")

    allowed = {r.lower() for r in allowed_relations}
    ctes = {c.lower() for c in _CTE.findall(stripped)}
    for rel in _RELATION.findall(_FUNC_FROM.sub("()", stripped)):
        name = rel.lower()
        if name.startswith("public."):
            name = name[len("public."):]
        if name not in allowed and name not in ctes:
            raise SqlRejected(
                "Relation not allowed: " + rel + ". Only these views can be queried: "
                + ", ".join(sorted(allowed)) + "."
            )
    return cleaned
