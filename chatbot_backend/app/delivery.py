"""Delivery tools: computed from promised and actual dates in order_delivery, never from review text.

A delivery is late when the customer received it after order_estimated_delivery_date. Late rate is
late / (late + on_time); 'unknown' orders (in transit, canceled, missing or conflicting dates) are
counted separately and left out of every rate. The SQL is built from fixed fragments only; every
value from the model goes through parameters.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from .errors import ReportingError, ToolError

FetchAll = Callable[..., List[Dict[str, Any]]]

KNOWN = "d.delivery_outcome IN ('on_time', 'late')"
LATE = "d.delivery_outcome = 'late'"
TREND_MONTHS = ("2017-01", "2018-08")     # complete purchase months (20)
MAX_ROWS = 20                              # keeps a result under the agent's 12,000-character tool limit
RANK_MIN_ORDERS = 50                       # sellers ranked against others with at least this many delivered orders
SMALL_SAMPLE = 100
CATEGORY = "COALESCE(p.product_category_name_english, p.product_category_name, 'unknown')"
ITEMS = ("FROM public.order_items i JOIN public.sellers s USING (seller_id) "
         "LEFT JOIN public.products p USING (product_id)")
BASE = ("FROM public.order_delivery d JOIN public.orders o USING (order_id) "
        "JOIN public.customers c USING (customer_id)")

# Order-level groupings count each order once. Item-level ones count an order once per seller,
# seller state or category it contains, so one order can appear in more than one row.
ORDER_DIMENSIONS = {
    "month": "d.purchase_month",
    "customer_state": "c.customer_state",
    "n_sellers": "CASE WHEN d.n_sellers >= 2 THEN '2+ sellers' ELSE '1 seller' END",
    "handoff_status": "d.handoff_status",
}
ITEM_DIMENSIONS = {
    "seller": (["s.seller_id", "s.seller_state"], "g.g0", "g.g1"),
    "seller_state": (["s.seller_state"], "g.g0", None),
    "route": (["s.seller_state"], "g.g0 || ' -> ' || c.customer_state", None),
    "category": ([CATEGORY], "g.g0", None),
}
DIMENSIONS = tuple(ORDER_DIMENSIONS) + tuple(ITEM_DIMENSIONS)
SORTS = {   # key -> (row field, descending)
    "late_rate": ("late_rate_pct", True),
    "late_orders": ("late", True),
    "delivered": ("delivered", True),
    "median_days": ("median_days_to_deliver", True),
    "avg_days_late": ("avg_days_late", True),
    "late_handoff_rate": ("late_handoff_pct", True),
    "tightest_promise": ("median_days_before_promise", False),
}

METRICS = f"""COUNT(*) AS delivered,
    SUM(CASE WHEN {LATE} THEN 1 ELSE 0 END) AS late,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY d.days_to_deliver)
        FILTER (WHERE NOT d.has_date_issue) AS median_days_to_deliver,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM d.order_estimated_delivery_date
        - d.order_purchase_timestamp) / 86400.0) AS median_promised_days,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM d.order_estimated_delivery_date
        - d.order_delivered_customer_date) / 86400.0)
        FILTER (WHERE NOT d.has_date_issue) AS median_days_before_promise,
    AVG(d.delay_days) FILTER (WHERE {LATE}) AS avg_days_late,
    COUNT(*) FILTER (WHERE d.handoff_status = 'late') AS handoff_late,
    COUNT(*) FILTER (WHERE d.handoff_status <> 'unknown') AS handoff_checked,
    AVG(r.review_score) AS avg_review_score"""
RATINGS = "LEFT JOIN (SELECT order_id, AVG(review_score) AS review_score FROM public.order_reviews GROUP BY order_id) r USING (order_id)"

_STATE = re.compile(r"^[A-Za-z]{2}$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_SELLER = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


def _rate(part: Any, whole: Any) -> Optional[float]:
    return round(100.0 * float(part) / float(whole), 1) if whole else None


def _num(value: Any, digits: int = 1) -> Optional[float]:
    return None if value is None else round(float(value), digits)


def _row(raw: Dict[str, Any]) -> Dict[str, Any]:
    delivered, late = int(raw["delivered"]), int(raw["late"] or 0)
    return {
        "delivered": delivered,
        "late": late,
        "late_rate_pct": _rate(late, delivered),
        "median_days_to_deliver": _num(raw["median_days_to_deliver"]),
        "median_promised_days": _num(raw["median_promised_days"]),
        "median_days_before_promise": _num(raw["median_days_before_promise"]),
        "avg_days_late": _num(raw["avg_days_late"]),
        "late_handoff_pct": _rate(raw["handoff_late"], raw["handoff_checked"]),
        "handoff_checked": int(raw["handoff_checked"] or 0),
        "avg_review_score": _num(raw["avg_review_score"], 2),
        "small_sample": delivered < SMALL_SAMPLE,
    }


class DeliveryTools:
    def __init__(self, fetch_all: FetchAll, *, default_year: Optional[int] = None,
                 forced_seller_id: Optional[str] = None):
        """default_year is the page's year filter: used when the model passes no year."""
        self._fetch = fetch_all
        self.default_year = default_year
        self.forced_seller_id = forced_seller_id

    def _q(self, sql: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """A missing table or grant should not fail the whole chat: tell the model instead."""
        try:
            return self._fetch(sql, params)
        except ReportingError as exc:
            raise ToolError(f"Delivery data could not be read: {exc}") from None

    # ---------------------------------------------------------------- filters
    def _filters(self, year, month, customer_state, seller_state, seller_id, category, handoff_status
                 ) -> Tuple[List[str], List[str], Dict[str, Any], Dict[str, Any]]:
        """Returns (order conditions, item conditions, params, scope echoed back to the model)."""
        order: List[str] = []
        items: List[str] = []
        params: Dict[str, Any] = {}
        scope: Dict[str, Any] = {}

        if year in (None, ""):
            year = self.default_year
        if year not in (None, "", "all"):
            try:
                year = int(year)
            except (TypeError, ValueError):
                raise ToolError("year must be 2016, 2017, 2018 or 'all'.")
            if year not in (2016, 2017, 2018):
                raise ToolError("year must be 2016, 2017, 2018 or 'all'.")
            order.append("d.order_purchase_timestamp >= %(year_start)s AND d.order_purchase_timestamp < %(year_stop)s")
            params.update(year_start=f"{year}-01-01", year_stop=f"{year + 1}-01-01")
            scope["year"] = year
        if month not in (None, ""):
            if not _MONTH.match(str(month)):
                raise ToolError("month must look like 2018-03.")
            order.append("d.purchase_month = %(month)s")
            params["month"] = scope["month"] = str(month)
        if customer_state not in (None, ""):
            if not _STATE.match(str(customer_state)):
                raise ToolError("customer_state must be a two-letter state code such as SP.")
            order.append("c.customer_state = %(customer_state)s")
            params["customer_state"] = scope["customer_state"] = str(customer_state).upper()
        if handoff_status not in (None, ""):
            if handoff_status not in ("late", "on_time", "unknown"):
                raise ToolError("handoff_status must be 'late', 'on_time' or 'unknown'.")
            order.append("d.handoff_status = %(handoff_status)s")
            params["handoff_status"] = scope["handoff_status"] = handoff_status

        seller_id = self.forced_seller_id or seller_id
        if seller_id not in (None, ""):
            if not _SELLER.match(str(seller_id)):
                raise ToolError("seller_id has an invalid format.")
            items.append("s.seller_id = %(seller_id)s")
            params["seller_id"] = scope["seller_id"] = str(seller_id)
        if seller_state not in (None, ""):
            if not _STATE.match(str(seller_state)):
                raise ToolError("seller_state must be a two-letter state code such as SP.")
            items.append("s.seller_state = %(seller_state)s")
            params["seller_state"] = scope["seller_state"] = str(seller_state).upper()
        if category not in (None, ""):
            category = str(category).strip()
            if len(category) > 100:
                raise ToolError("category is too long.")
            items.append(f"LOWER({CATEGORY}) = LOWER(%(category)s)")
            params["category"] = scope["category"] = category
        return order, items, params, scope

    @staticmethod
    def _where(order: List[str], items: List[str], grouped_by_item: bool) -> str:
        parts = list(order)
        if items and not grouped_by_item:      # item filters on an order-level question
            parts.append(f"EXISTS (SELECT 1 {ITEMS} WHERE i.order_id = d.order_id AND {' AND '.join(items)})")
        return (" WHERE " + " AND ".join(parts)) if parts else ""

    # ------------------------------------------------------------------ tools
    def delivery_overview(self, year: Any = None, month: Optional[str] = None,
                          customer_state: Optional[str] = None, seller_state: Optional[str] = None,
                          seller_id: Optional[str] = None, category: Optional[str] = None) -> Dict[str, Any]:
        order, items, params, scope = self._filters(year, month, customer_state, seller_state,
                                                    seller_id, category, None)
        where = self._where(order, items, False)
        known_where = where + (" AND " if where else " WHERE ") + KNOWN
        totals = self._q(
            "SELECT COUNT(*) AS orders, "
            "COUNT(*) FILTER (WHERE d.delivery_outcome = 'unknown') AS unknown, "
            "COUNT(*) FILTER (WHERE d.delivery_unknown_reason = 'in_progress') AS in_progress, "
            "COUNT(*) FILTER (WHERE d.delivery_unknown_reason = 'canceled_or_unavailable') AS canceled, "
            "COUNT(*) FILTER (WHERE d.handoff_status = 'late' AND d.delivery_outcome = 'late') AS late_after_late_handoff, "
            "COUNT(*) FILTER (WHERE d.handoff_status = 'late' AND " + KNOWN + ") AS delivered_after_late_handoff, "
            "COUNT(*) FILTER (WHERE d.handoff_status = 'on_time' AND d.delivery_outcome = 'late') AS late_after_on_time_handoff, "
            "COUNT(*) FILTER (WHERE d.handoff_status = 'on_time' AND " + KNOWN + ") AS delivered_after_on_time_handoff "
            + BASE + where, dict(params))[0]
        metrics = _row(self._q(f"SELECT {METRICS} {BASE} {RATINGS}{known_where}", dict(params))[0])
        unknown = int(totals["unknown"])
        in_progress, canceled = int(totals["in_progress"]), int(totals["canceled"])
        late = metrics["late"]
        return {
            "scope": scope or "all orders",
            "orders": int(totals["orders"]),
            **metrics,
            "unknown_outcome": {"total": unknown, "in_progress": in_progress, "canceled_or_unavailable": canceled,
                                "missing_or_conflicting_dates": unknown - in_progress - canceled},
            "handoff": {
                "late_rate_pct_after_late_handoff": _rate(totals["late_after_late_handoff"], totals["delivered_after_late_handoff"]),
                "delivered_after_late_handoff": int(totals["delivered_after_late_handoff"]),
                "late_rate_pct_after_on_time_handoff": _rate(totals["late_after_on_time_handoff"], totals["delivered_after_on_time_handoff"]),
                "delivered_after_on_time_handoff": int(totals["delivered_after_on_time_handoff"]),
                "pct_of_late_with_late_handoff": _rate(totals["late_after_late_handoff"], late),
                "pct_of_late_with_on_time_handoff": _rate(totals["late_after_on_time_handoff"], late),
            },
            "definitions": "late = delivered after the promised (estimated) date; rates use delivered orders with "
                           "a known outcome; handoff is checked for single-seller orders only; days are calendar days.",
        }

    def late_rate_by(self, dimension: str, year: Any = None, month: Optional[str] = None,
                     customer_state: Optional[str] = None, seller_state: Optional[str] = None,
                     seller_id: Optional[str] = None, category: Optional[str] = None,
                     handoff_status: Optional[str] = None, min_orders: int = 30, sort: Optional[str] = None,
                     limit: Optional[int] = None) -> Dict[str, Any]:
        if dimension not in DIMENSIONS:
            raise ToolError("dimension must be one of: " + ", ".join(DIMENSIONS) + ".")
        if sort in (None, ""):
            sort = "chronological" if dimension == "month" else "late_rate"
        if sort not in SORTS and not (sort == "chronological" and dimension == "month"):
            raise ToolError("sort must be one of: " + ", ".join(SORTS) + " (or chronological for months).")
        try:
            min_orders = max(1, min(int(min_orders), 5000))
            limit = max(1, min(int(limit if limit not in (None, "") else (MAX_ROWS if dimension == "month" else 10)), MAX_ROWS))
        except (TypeError, ValueError):
            raise ToolError("min_orders and limit must be integers.")
        order, items, params, scope = self._filters(year, month, customer_state, seller_state,
                                                    seller_id, category, handoff_status)

        complete_months = dimension == "month" and "month" not in scope
        if complete_months:
            order = order + ["d.purchase_month BETWEEN %(first_month)s AND %(last_month)s"]
            params.update(first_month=TREND_MONTHS[0], last_month=TREND_MONTHS[1])

        extra = None
        if dimension in ORDER_DIMENSIONS:
            key, join = ORDER_DIMENSIONS[dimension], ""
            where = self._where(order, items, False)
        else:
            columns, key, extra = ITEM_DIMENSIONS[dimension]
            selected = ", ".join(f"{column} AS g{n}" for n, column in enumerate(columns))
            item_where = (" WHERE " + " AND ".join(items)) if items else ""
            join = f" JOIN (SELECT DISTINCT i.order_id, {selected} {ITEMS}{item_where}) g USING (order_id)"
            where = self._where(order, [], True)
        known_where = where + (" AND " if where else " WHERE ") + KNOWN
        group = key + (f", {extra}" if extra else "")
        raw = self._q(f"SELECT {key} AS grp{', ' + extra + ' AS extra' if extra else ''}, {METRICS} "
                      f"{BASE}{join} {RATINGS}{known_where} GROUP BY {group}", dict(params))
        baseline = self._q(f"SELECT {METRICS} {BASE} {RATINGS}"
                           + self._where(order, items, False) + (" AND " if order or items else " WHERE ") + KNOWN,
                           dict(params))[0]

        rows = []
        for r in raw:
            row = {"group": r["grp"], **_row(r)}
            if extra:
                row["seller_state"] = r.get("extra")
            rows.append(row)
        kept = [r for r in rows if r["delivered"] >= min_orders]
        if sort == "chronological":
            kept.sort(key=lambda r: r["group"] or "")
        else:
            field, descending = SORTS[sort]
            kept.sort(key=lambda r: (r[field] is None, -(r[field] or 0) if descending else (r[field] or 0)))
        return {
            "dimension": dimension,
            "scope": scope or "all orders",
            "overall": _row(baseline),
            "groups_total": len(rows),
            "groups_below_min_orders": len(rows) - len(kept),
            "min_orders": min_orders,
            "sort": sort,
            "rows": kept[:limit],
            "more_rows": max(0, len(kept) - limit),
            "notes": ([f"Only complete purchase months {TREND_MONTHS[0]} to {TREND_MONTHS[1]}."] if complete_months else [])
                     + (["An order is counted once per seller, seller state or category it contains, so rows can "
                         "add up to more than the overall total."] if dimension in ITEM_DIMENSIONS else [])
                     + (["late_handoff_pct covers single-seller orders only."] if dimension != "handoff_status" else []),
        }

    def seller_delivery_profile(self, seller_id: Optional[str] = None, year: Any = None) -> Dict[str, Any]:
        seller = self.forced_seller_id or seller_id
        if seller in (None, ""):
            raise ToolError("Provide seller_id.")
        order, _, params, scope = self._filters(year, None, None, None, seller, None, None)
        found = self._q("SELECT seller_city, seller_state FROM public.sellers WHERE seller_id = %(seller_id)s",
                        {"seller_id": params["seller_id"]})
        if not found:
            raise ToolError("No seller has this seller_id. Copy the full id from an earlier answer.")

        profile = self.delivery_overview(year=year, seller_id=seller)
        market = _row(self._q(f"SELECT {METRICS} {BASE} {RATINGS}"
                              + self._where(order, [], False) + (" AND " if order else " WHERE ") + KNOWN,
                              {k: v for k, v in params.items() if k != "seller_id"})[0])
        seller_where = self._where(order, ["s.seller_id = %(seller_id)s"], False)
        handoff = self._q("SELECT AVG(d.handoff_delay_days) FILTER (WHERE d.handoff_status = 'late') AS avg_late_by, "
                          "MAX(d.handoff_delay_days) FILTER (WHERE d.handoff_status = 'late') AS max_late_by "
                          + BASE + seller_where, dict(params))[0]

        year_where = (" AND " + " AND ".join(order)) if order else ""
        ranked = self._q(
            "SELECT g.seller_id, COUNT(*) AS delivered, SUM(CASE WHEN " + LATE + " THEN 1 ELSE 0 END) AS late "
            "FROM (SELECT DISTINCT order_id, seller_id FROM public.order_items) g "
            "JOIN public.order_delivery d USING (order_id) WHERE " + KNOWN + year_where +
            " GROUP BY g.seller_id HAVING COUNT(*) >= %(rank_min)s",
            {**{k: v for k, v in params.items() if k != "seller_id"}, "rank_min": RANK_MIN_ORDERS})
        rank = None
        if profile["delivered"] >= RANK_MIN_ORDERS and ranked:
            mine = profile["late"] / profile["delivered"]
            worse = sum(1 for r in ranked if int(r["late"] or 0) / int(r["delivered"]) > mine)
            better = sum(1 for r in ranked if int(r["late"] or 0) / int(r["delivered"]) < mine)
            rank = {"position_by_late_rate": worse + 1, "sellers_ranked": len(ranked),
                    "pct_of_ranked_sellers_with_lower_late_rate": _rate(better, len(ranked)),
                    "note": f"1 = highest late rate among sellers with {RANK_MIN_ORDERS}+ delivered orders."}

        states = self.late_rate_by("customer_state", year=year, seller_id=seller, min_orders=1,
                                   sort="delivered", limit=5)["rows"] if profile["delivered"] else []
        keep = ("orders", "delivered", "late", "late_rate_pct", "median_days_to_deliver", "median_promised_days",
                "median_days_before_promise", "avg_days_late", "late_handoff_pct", "handoff_checked",
                "avg_review_score", "small_sample", "unknown_outcome", "handoff")
        return {
            "seller_id": params["seller_id"],
            "seller_city": found[0]["seller_city"],
            "seller_state": found[0]["seller_state"],
            "scope": {k: v for k, v in scope.items() if k != "seller_id"} or "all orders",
            **{k: profile[k] for k in keep},
            "late_handoff_days": {"average": _num(handoff["avg_late_by"]), "max": _num(handoff["max_late_by"])},
            "marketplace": {k: market[k] for k in ("late_rate_pct", "median_days_to_deliver", "late_handoff_pct",
                                                   "avg_days_late", "avg_review_score")},
            "rank": rank or f"Not ranked: fewer than {RANK_MIN_ORDERS} delivered orders.",
            "top_customer_states": [{k: r[k] for k in ("group", "delivered", "late_rate_pct", "median_days_to_deliver")}
                                    for r in states],
            "reading": "Orders are those containing this seller's items. Handoff numbers cover their single-seller "
                       "orders. Late deliveries after an on-time handoff happened on the carrier leg.",
        }


def delivery_tool_schemas(seller_scoped: bool = False) -> List[Dict[str, Any]]:
    def fn(name: str, description: str, properties: Dict[str, Any], required: Optional[List[str]] = None):
        return {"type": "function", "function": {
            "name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required or []}}}

    filters = {
        "year": {"type": "string", "description": "Purchase year 2016-2018, or 'all'. Omit to use "
                 "the page's year filter."},
        "month": {"type": "string", "description": "One purchase month, YYYY-MM."},
        "customer_state": {"type": "string", "description": "Customer's state code, e.g. SP."},
        "seller_state": {"type": "string", "description": "Seller's state code, e.g. SP."},
        "category": {"type": "string", "description": "English product category, e.g. health_beauty."},
    }
    if not seller_scoped:
        filters["seller_id"] = {"type": "string", "description": "Only orders containing this seller's items."}
    return [
        fn("delivery_overview",
           "Headline delivery numbers, the same ones the Delivery page shows: late rate, median days to deliver, "
           "promised days, average delay when late, late seller handoff and how late rates differ after a late "
           "or on-time handoff, and how many orders have no outcome. Optional filters narrow it.",
           filters),
        fn("late_rate_by",
           "Late delivery rate broken down by one dimension, computed from promised vs actual dates. Each row has "
           "delivered orders, late orders, late rate, median days to deliver, median promised days, median days "
           "delivered before the promise, average delay when late, late seller handoff rate and average review "
           "score. Also returns the overall numbers for the same filters, to compare against.",
           {"dimension": {"type": "string", "enum": list(DIMENSIONS),
                          "description": "month = purchase month (complete months only unless month is set); route "
                                         "= seller state -> customer state; n_sellers = one vs several sellers."},
            **filters,
            "handoff_status": {"type": "string", "enum": ["late", "on_time", "unknown"]},
            "min_orders": {"type": "integer", "description": "Hide groups with fewer delivered orders. Default 30; "
                           "use 50+ for sellers."},
            "sort": {"type": "string", "enum": list(SORTS) + ["chronological"],
                     "description": "Default: chronological for month, late_rate otherwise. tightest_promise = "
                                    "fewest days delivered before the promised date."},
            "limit": {"type": "integer", "description": "Rows to return (1-20). Default 20 for month, 10 otherwise."}},
           ["dimension"]),
        fn("seller_delivery_profile",
           "One seller's delivery record from dates: late rate, delivery times, how often and by how many days they "
           "handed orders to the carrier late, how their late deliveries split between late handoffs and the "
           "carrier leg, their rank among sellers with 50+ delivered orders, the marketplace numbers to compare "
           "with, and their main customer states.",
           {**({} if seller_scoped else {"seller_id": {"type": "string", "description": "Full seller_id."}}),
            "year": filters["year"]},
           [] if seller_scoped else ["seller_id"]),
    ]
