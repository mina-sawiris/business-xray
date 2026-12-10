"""Tools the agent can call.

The fixed reporting tools read from two VIEWS only (see sql/02_views.sql):
  v_review_problems : one row per analyzed review (written comment, rating <= 2)
  v_problem_catalog : one row per problem (id, name, category)
Their SQL text is built only from fixed fragments; user/LLM values always go through parameters.

query_database runs one model-written SELECT on the approved tables (see schema.py), after
sql_validator.validate_sql, for questions the fixed tools cannot answer (sellers, sales, delivery...).
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from .delivery import DeliveryTools, delivery_tool_schemas
from .errors import ToolError
from .sql_validator import validate_sql

NAMED = "problem_id >= 0 AND category NOT IN ('Unclassified', 'Needs splitting', 'No specific issue')"
LOW_TOTAL = 30          # below this many comments, warn that percentages are unstable
LOW_GROUP = 10          # same, per group
MAX_TEXT_CHARS = 400
_SELLER_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")

FetchAll = Callable[..., List[Dict[str, Any]]]
RunSql = Callable[[str], List[Dict[str, Any]]]


def _date(value: Any, name: str) -> Optional[dt.date]:
    if value in (None, ""):
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise ToolError(f"{name} must be a date in YYYY-MM-DD format.")


def _pct(n: Any, d: Any) -> Optional[float]:
    return round(100.0 * float(n) / float(d), 1) if d else None


def _clean_str(value: Any, name: str, max_len: int = 100) -> Optional[str]:
    if value in (None, ""):
        return None
    value = str(value).strip()
    if len(value) > max_len:
        raise ToolError(f"{name} is too long.")
    return value


def _where(parts: List[str]) -> str:
    return (" WHERE " + " AND ".join(parts)) if parts else ""


class Toolbox:
    def __init__(self, fetch_all: FetchAll, *, max_rows: int = 200, forced_seller_id: Optional[str] = None,
                 run_sql: Optional[RunSql] = None, sql_tables: Optional[Dict[str, List[str]]] = None,
                 delivery_year: Optional[int] = None):
        """run_sql + sql_tables enable query_database. It stays off in seller-scoped chats, because a
        free query could read other sellers' data. delivery_year is the page's year filter, the default
        for the delivery tools."""
        if forced_seller_id is not None and not _SELLER_RE.match(forced_seller_id):
            raise ValueError("invalid forced_seller_id")
        self._q = fetch_all
        self._run_sql = run_sql
        self.sql_tables = dict(sql_tables or {})
        self.allow_custom_sql = bool(run_sql and self.sql_tables and not forced_seller_id)
        self.max_rows = max_rows
        self.forced_seller_id = forced_seller_id
        self.delivery = DeliveryTools(fetch_all, default_year=delivery_year, forced_seller_id=forced_seller_id)

    # ---------------------------------------------------------------- filters
    def _seller(self, seller_id: Any) -> Optional[str]:
        if self.forced_seller_id:                      # enforced in code, not in the prompt
            return self.forced_seller_id
        seller_id = _clean_str(seller_id, "seller_id", 64)
        if seller_id and not _SELLER_RE.match(seller_id):
            raise ToolError("seller_id has an invalid format.")
        return seller_id

    def _scope(self, seller_id, date_from, date_to) -> Tuple[List[str], Dict[str, Any]]:
        parts: List[str] = []
        params: Dict[str, Any] = {}
        seller = self._seller(seller_id)
        d_from, d_to = _date(date_from, "date_from"), _date(date_to, "date_to")
        if seller:
            parts.append("seller_id = %(seller_id)s")
            params["seller_id"] = seller
        if d_from:
            parts.append("review_date >= %(date_from)s")
            params["date_from"] = d_from
        if d_to:                                       # date_to is inclusive for the user
            parts.append("review_date < %(date_to_excl)s")
            params["date_to_excl"] = d_to + dt.timedelta(days=1)
        return parts, params

    @staticmethod
    def _target(category, problem_id) -> Tuple[List[str], Dict[str, Any]]:
        parts: List[str] = []
        params: Dict[str, Any] = {}
        category = _clean_str(category, "category")
        if category:
            parts.append("LOWER(category) = LOWER(%(category)s)")
            params["category"] = category
        if problem_id not in (None, ""):
            try:
                params["problem_id"] = int(problem_id)
            except (TypeError, ValueError):
                raise ToolError("problem_id must be an integer.")
            parts.append("problem_id = %(problem_id)s")
        return parts, params

    # ------------------------------------------------------------------ tools
    def get_problem_summary(self, group_by: str = "category", category: Optional[str] = None,
                            seller_id: Optional[str] = None, date_from: Optional[str] = None,
                            date_to: Optional[str] = None, top_n: int = 10) -> Dict[str, Any]:
        if group_by not in ("category", "problem"):
            raise ToolError("group_by must be 'category' or 'problem'.")
        top_n = max(1, min(int(top_n), 30))

        scope, scope_params = self._scope(seller_id, date_from, date_to)
        totals = self._q(
            "SELECT COUNT(*) AS total, "
            "COALESCE(SUM(CASE WHEN is_unclassified THEN 1 ELSE 0 END), 0) AS unclassified, "
            f"COUNT(CASE WHEN {NAMED} THEN 1 END) AS named "
            "FROM v_review_problems" + _where(scope),
            dict(scope_params),
        )[0]
        total, unclassified = int(totals["total"]), int(totals["unclassified"])
        named = int(totals["named"])
        classified = total - unclassified

        target, target_params = self._target(category, None)
        parts = scope + target + [NAMED]
        params = {**scope_params, **target_params, "top_n": top_n}
        if group_by == "category":
            sql = ("SELECT category AS name, COUNT(*) AS n, AVG(score) AS avg_score, "
                   "SUM(CASE WHEN score = 1 THEN 1 ELSE 0 END) AS n_1_star "
                   "FROM v_review_problems" + _where(parts) +
                   " GROUP BY category ORDER BY n DESC LIMIT %(top_n)s")
        else:
            sql = ("SELECT problem_id, problem_name AS name, category, COUNT(*) AS n, "
                   "AVG(score) AS avg_score, SUM(CASE WHEN score = 1 THEN 1 ELSE 0 END) AS n_1_star "
                   "FROM v_review_problems" + _where(parts) +
                   " GROUP BY problem_id, problem_name, category ORDER BY n DESC LIMIT %(top_n)s")
        rows = []
        for r in self._q(sql, params):
            n = int(r["n"])
            row = {"name": r["name"], "n": n,
                   "pct_of_analyzed": _pct(n, total),
                   "pct_of_classified": _pct(n, classified),
                   "pct_of_named": _pct(n, named),
                   "avg_score": round(float(r["avg_score"]), 2),
                   "pct_1_star": _pct(r["n_1_star"], n),
                   "small_sample": n < LOW_GROUP}
            if group_by == "problem":
                row["problem_id"] = r["problem_id"]
                row["category"] = r["category"]
            rows.append(row)
        return {
            "base": "analyzed comments = written customer comments with rating 1-2",
            "total_analyzed_comments": total,
            "unclassified_comments": unclassified,
            "unclassified_pct_of_analyzed": _pct(unclassified, total),
            "classified_comments": classified,
            "named_comments": named,
            "group_by": group_by,
            "rows": rows,
            "low_sample_warning": total < LOW_TOTAL,
        }

    def get_examples(self, problem_id: Optional[int] = None, category: Optional[str] = None, n: int = 5,
                     order: str = "most_typical", seller_id: Optional[str] = None,
                     date_from: Optional[str] = None, date_to: Optional[str] = None) -> Dict[str, Any]:
        target, target_params = self._target(category, problem_id)
        if not target:
            raise ToolError("Provide problem_id or category.")
        if order not in ("most_typical", "random"):
            raise ToolError("order must be 'most_typical' or 'random'.")
        n = max(1, min(int(n), 10))
        scope, scope_params = self._scope(seller_id, date_from, date_to)
        parts = scope + target
        if target_params.get("problem_id") != -1:
            parts = parts + [NAMED]    # -1 (Unclassified) only when asked by id
        params = {**scope_params, **target_params}
        where = _where(parts)

        total = int(self._q("SELECT COUNT(*) AS c FROM v_review_problems" + where, dict(params))[0]["c"])
        order_sql = ("ORDER BY CASE WHEN topic_probability IS NULL THEN 1 ELSE 0 END, topic_probability DESC, review_id"
                     if order == "most_typical" else "ORDER BY random()")
        rows = self._q(
            "SELECT review_id, score, review_date, problem_id, problem_name, category, text "
            "FROM v_review_problems" + where + " " + order_sql + " LIMIT %(n)s",
            {**params, "n": n},
        )
        return {
            "total_matching_comments": total,
            "order": order,
            "examples": [{
                "review_id": r["review_id"], "score": r["score"], "date": str(r["review_date"])[:10],
                "problem_id": r["problem_id"], "problem": r["problem_name"], "category": r["category"],
                "text": (r["text"] or "")[:MAX_TEXT_CHARS],
            } for r in rows],
        }

    def get_trend(self, problem_id: Optional[int] = None, category: Optional[str] = None,
                  seller_id: Optional[str] = None, date_from: Optional[str] = None,
                  date_to: Optional[str] = None) -> Dict[str, Any]:
        scope, scope_params = self._scope(seller_id, date_from, date_to)
        target, target_params = self._target(category, problem_id)
        if target_params.get("problem_id") != -1:
            target = target + [NAMED]
        month_totals = {
            str(r["review_month"])[:7]: int(r["c"])
            for r in self._q("SELECT review_month, COUNT(*) AS c FROM v_review_problems" + _where(scope)
                             + " GROUP BY review_month ORDER BY review_month", dict(scope_params))
        }
        rows = self._q("SELECT review_month, COUNT(*) AS c FROM v_review_problems" + _where(scope + target)
                       + " GROUP BY review_month ORDER BY review_month", {**scope_params, **target_params})
        series = []
        for r in rows:
            month, c = str(r["review_month"])[:7], int(r["c"])
            series.append({"month": month, "n": c, "month_total_analyzed": month_totals.get(month, 0),
                           "pct_of_month": _pct(c, month_totals.get(month, 0))})
        return {"series": series, "note": "Months with no matching comments are omitted (count = 0)."}

    def list_problems(self, category: Optional[str] = None) -> Dict[str, Any]:
        category = _clean_str(category, "category")
        sql = "SELECT problem_id, problem_name, category FROM v_problem_catalog"
        params: Dict[str, Any] = {}
        if category:
            sql += " WHERE LOWER(category) = LOWER(%(category)s)"
            params["category"] = category
        sql += (" AND " if category else " WHERE ") + NAMED
        sql += " ORDER BY category, problem_id LIMIT 300"
        return {"problems": self._q(sql, params)}

    def list_categories(self) -> List[str]:
        rows = self._q("SELECT DISTINCT category FROM v_problem_catalog "
                       f"WHERE {NAMED} ORDER BY category", {})
        return [r["category"] for r in rows]

    def query_database(self, query: str) -> Dict[str, Any]:
        if not self.allow_custom_sql:
            raise ToolError("query_database is not available in this chat.")
        cleaned = validate_sql(query, self.sql_tables)
        rows = self._run_sql(f"SELECT * FROM ({cleaned}) AS agent_query LIMIT {int(self.max_rows) + 1}")
        columns = list(rows[0].keys()) if rows else []
        kept = rows[: self.max_rows]
        return {"columns": columns, "row_count": len(kept), "truncated": len(rows) > self.max_rows,
                "rows": [[row[c] for c in columns] for row in kept]}

    # --------------------------------------------------------------- registry
    def registry(self) -> Dict[str, Callable[..., Any]]:
        tools: Dict[str, Callable[..., Any]] = {
            "get_problem_summary": self.get_problem_summary,
            "get_examples": self.get_examples,
            "get_trend": self.get_trend,
            "list_problems": self.list_problems,
            "delivery_overview": self.delivery.delivery_overview,
            "late_rate_by": self.delivery.late_rate_by,
            "seller_delivery_profile": self.delivery.seller_delivery_profile,
        }
        if self.allow_custom_sql:
            tools["query_database"] = self.query_database
        return tools

    def schemas(self) -> List[Dict[str, Any]]:
        return (tool_schemas(include_run_sql=self.allow_custom_sql,
                             seller_scoped=bool(self.forced_seller_id), max_rows=self.max_rows)
                + delivery_tool_schemas(seller_scoped=bool(self.forced_seller_id)))


_SCOPE_PROPS = {
    "seller_id": {"type": "string", "description": "Only this seller's comments. Omit for all sellers."},
    "date_from": {"type": "string", "description": "Start date YYYY-MM-DD (inclusive), by review date."},
    "date_to": {"type": "string", "description": "End date YYYY-MM-DD (inclusive)."},
}


def tool_schemas(include_run_sql: bool = True, seller_scoped: bool = False,
                 max_rows: int = 200) -> List[Dict[str, Any]]:
    scope = {} if seller_scoped else dict(_SCOPE_PROPS)
    date_only = {k: v for k, v in _SCOPE_PROPS.items() if k != "seller_id"} if seller_scoped else scope

    def fn(name: str, description: str, properties: Dict[str, Any], required: Optional[List[str]] = None):
        return {"type": "function", "function": {
            "name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required or []}}}

    schemas = [
        fn("get_problem_summary",
           "Ranking of customer problems (or categories) with counts and percentages, plus how many "
           "analyzed comments were Unclassified. Use for 'what are my problems?' questions.",
           {"group_by": {"type": "string", "enum": ["category", "problem"],
                         "description": "'category' for the big picture, 'problem' for specific problems."},
            "category": {"type": "string", "description": "Restrict to one category name."},
            "top_n": {"type": "integer", "description": "How many rows (1-30). Default 10."},
            **date_only}),
        fn("get_examples",
           "Real customer comments for a problem or category, with review_id. Use as evidence.",
           {"problem_id": {"type": "integer", "description": "Problem id (from get_problem_summary/list_problems). -1 = Unclassified."},
            "category": {"type": "string"},
            "n": {"type": "integer", "description": "Number of comments (1-10). Default 5."},
            "order": {"type": "string", "enum": ["most_typical", "random"]},
            **date_only}),
        fn("get_trend",
           "Monthly count and share of a problem or category over time. Use for 'is it getting worse?'.",
           {"problem_id": {"type": "integer"}, "category": {"type": "string"}, **date_only}),
        fn("list_problems",
           "List problem ids, names and categories (optionally for one category).",
           {"category": {"type": "string"}}),
    ]
    if include_run_sql:
        schemas.append(fn(
            "query_database",
            "Run ONE read-only PostgreSQL SELECT (CTEs allowed) on the tables listed under DATABASE in the "
            "system prompt. Use it for questions the other tools cannot answer: sellers, products, sales, "
            "payments, customers, or complaints combined with any of these. For delivery, prefer "
            "delivery_overview and late_rate_by. "
            f"At most {max_rows} rows are returned. If it fails, read the error, fix the query and retry.",
            {"query": {"type": "string", "description": "One PostgreSQL SELECT statement."}}, ["query"]))
    return schemas
