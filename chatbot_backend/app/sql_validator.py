"""Validation for model-written SQL (the query_database tool).

Ported from src/agent/text_to_sql/validator.py (Shahd), because Vercel deploys chatbot_backend on its
own and cannot import src/. It parses the query with sqlglot instead of matching keywords.

This is defense in depth. The real boundary is the database role: read-only, SELECT on the
approved tables only, with a statement timeout.
"""
from __future__ import annotations

from typing import Iterable

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from .errors import ToolError

MAX_SQL_CHARS = 6000
FORBIDDEN_NODES = (exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Alter,
                   exp.Merge, exp.Command, exp.Into, exp.Lock)
# Functions sqlglot does not recognise are rejected unless listed here (blocks pg_sleep, set_config, dblink, ...).
EXTRA_FUNCTIONS = {"age", "date_part", "make_date", "percentile_cont", "width_bucket"}


class UnsafeSQL(ToolError):
    pass


def validate_sql(sql: str, allowed_tables: Iterable[str]) -> str:
    """Return the query re-written by sqlglot (one statement, no comments), or raise UnsafeSQL."""
    if not isinstance(sql, str) or not sql.strip():
        raise UnsafeSQL("Empty query.")
    if len(sql) > MAX_SQL_CHARS:
        raise UnsafeSQL(f"Query too long (max {MAX_SQL_CHARS} characters).")
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except SqlglotError as exc:
        raise UnsafeSQL(f"Could not parse SQL: {str(exc).splitlines()[0]}") from None
    if len(statements) != 1:
        raise UnsafeSQL("Exactly one statement is allowed.")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.SetOperation)):
        raise UnsafeSQL("Only SELECT queries are allowed.")

    allowed = {t.lower() for t in allowed_tables}
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeSQL(f"Forbidden operation: {type(node).__name__}.")
        if isinstance(node, exp.Anonymous) and node.name.lower() not in EXTRA_FUNCTIONS:
            raise UnsafeSQL(f"Function not allowed: {node.name}.")
        if isinstance(node, exp.Table):
            if not isinstance(node.this, exp.Identifier):
                continue  # table function, already checked as a function
            name, schema = node.name.lower(), node.db.lower()
            if node.catalog or schema not in ("", "public") or name.startswith("pg_"):
                raise UnsafeSQL(f"Table not allowed: {node.sql()}.")
            if name not in allowed and not (name in ctes and not schema):
                raise UnsafeSQL(f"Table not allowed: {name}. Use only: {', '.join(sorted(allowed))}.")
    return tree.sql(dialect="postgres", comments=False)
