"""Customer Complaints API (Stage 3, Heba).

Scope of every number served here: reviews rated 1 or 2 stars. Of those, only reviews with a usable
written comment were analysed by BERTopic (analysis_status = 'analyzed'). problem_id = -1 means the
model could not assign a topic ("Unclassified"). Counts are approximate (machine translation + topic model).
Read-only: SELECT statements only.
"""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

if __package__:
    from .db.connection import run_query
else:  # Vercel starts app:app from the src service root.
    from db.connection import run_query

router = APIRouter(prefix="/api/complaints")

# Categories that are not a named complaint (see docs/stage3_dashboard_chatbot/complaints_domain_guidelines.md).
NOT_NAMED = ("Unclassified", "Needs splitting", "No specific issue")
NAMED_SQL = "t.category NOT IN ('Unclassified', 'Needs splitting', 'No specific issue')"

Year = Annotated[int | None, Query(ge=2016, le=2018)]
Score = Annotated[int | None, Query(ge=1, le=2)]
Delivery = Annotated[str | None, Query(pattern="^(late|on_time|unknown)$")]
State = Annotated[str | None, Query(pattern="^[A-Za-z]{2}$")]

FROM = """
    FROM public.order_reviews r
    JOIN public.orders o USING (order_id)
    JOIN public.customers c USING (customer_id)
    LEFT JOIN public.order_delivery d USING (order_id)
    LEFT JOIN public.complaint_topics t USING (problem_id)
"""


def where(year, score, delivery, state, extra=""):
    """Always 1-2 stars. Filters map to fixed SQL fragments; values are bound parameters."""
    parts, params = ["r.review_score IN (1, 2)"], {}
    if year is not None:
        parts.append("o.order_purchase_timestamp >= :start AND o.order_purchase_timestamp < :stop")
        params.update(start=date(year, 1, 1), stop=date(year + 1, 1, 1))
    if score is not None:
        parts.append("r.review_score = :score")
        params["score"] = score
    if delivery is not None:
        parts.append("d.delivery_outcome = :delivery")
        params["delivery"] = delivery
    if state is not None:
        parts.append("c.customer_state = :state")
        params["state"] = state.upper()
    if extra:
        parts.append(extra)
    return " AND ".join(parts), params


def clean(frame):
    return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")


@router.get("/filters")
def filters():
    years = run_query("""SELECT DISTINCT EXTRACT(YEAR FROM order_purchase_timestamp)::int AS year
                         FROM public.orders WHERE order_purchase_timestamp IS NOT NULL ORDER BY year DESC""")
    states = run_query("SELECT DISTINCT customer_state FROM public.customers ORDER BY 1")
    return {"years": years["year"].tolist(), "states": states["customer_state"].tolist()}


@router.get("/summary")
def summary(year: Year = None, score: Score = None, delivery: Delivery = None, state: State = None):
    """Funnel from all 1-2 star reviews down to named complaints, plus rating and delivery context."""
    condition, params = where(year, score, delivery, state)
    row = run_query(f"""
        SELECT COUNT(*) AS low_star_reviews,
               COUNT(*) FILTER (WHERE r.analysis_status = 'analyzed') AS analyzed,
               COUNT(*) FILTER (WHERE r.analysis_status = 'excluded_empty') AS no_comment,
               COUNT(*) FILTER (WHERE r.analysis_status = 'excluded_too_short') AS too_short,
               COUNT(*) FILTER (WHERE r.problem_id = -1) AS unclassified,
               COUNT(*) FILTER (WHERE t.category IN ('Needs splitting', 'No specific issue')) AS mixed_or_unspecific,
               COUNT(*) FILTER (WHERE {NAMED_SQL}) AS named,
               AVG(r.review_score) FILTER (WHERE r.analysis_status = 'analyzed') AS avg_score,
               COUNT(*) FILTER (WHERE r.analysis_status = 'analyzed' AND r.review_score = 1) AS one_star,
               COUNT(*) FILTER (WHERE {NAMED_SQL} AND d.delivery_outcome = 'late') AS named_late,
               COUNT(*) FILTER (WHERE {NAMED_SQL} AND d.delivery_outcome IN ('late', 'on_time')) AS named_known_delivery
        {FROM} WHERE {condition}
    """, params)
    data = clean(row)[0]
    data = {k: (float(v) if k == "avg_score" and v is not None else int(v) if v is not None else None)
            for k, v in data.items()}
    analyzed = data["analyzed"]
    data["named_share_of_analyzed"] = data["named"] / analyzed if analyzed else None
    data["unclassified_share_of_analyzed"] = data["unclassified"] / analyzed if analyzed else None
    data["one_star_share"] = data["one_star"] / analyzed if analyzed else None
    known = data["named_known_delivery"]
    data["named_late_share"] = data["named_late"] / known if known else None
    return data


@router.get("/categories")
def categories(year: Year = None, score: Score = None, delivery: Delivery = None, state: State = None):
    """Named complaint categories ranked by orders, with rating and late-delivery context."""
    condition, params = where(year, score, delivery, state, NAMED_SQL)
    rows = run_query(f"""
        SELECT t.category, COUNT(*) AS orders, COUNT(DISTINCT t.problem_name) AS topics,
               AVG(r.review_score) AS avg_score,
               AVG((r.review_score = 1)::int) AS one_star_share,
               COUNT(*) FILTER (WHERE d.delivery_outcome = 'late') AS late_orders,
               COUNT(*) FILTER (WHERE d.delivery_outcome IN ('late', 'on_time')) AS known_delivery_orders
        {FROM} WHERE {condition}
        GROUP BY t.category ORDER BY orders DESC, t.category
    """, params)
    return clean(rows)


@router.get("/topics")
def topics(category: str, year: Year = None, score: Score = None, delivery: Delivery = None, state: State = None):
    """Topics (problem_name) of one category. Several problem_ids can share a name; they are merged."""
    condition, params = where(year, score, delivery, state, NAMED_SQL + " AND t.category = :category")
    params["category"] = category
    rows = run_query(f"""
        SELECT t.problem_name, COUNT(*) AS orders, AVG(r.review_score) AS avg_score,
               COUNT(*) FILTER (WHERE d.delivery_outcome = 'late') AS late_orders,
               COUNT(*) FILTER (WHERE d.delivery_outcome IN ('late', 'on_time')) AS known_delivery_orders
        {FROM} WHERE {condition}
        GROUP BY t.problem_name ORDER BY orders DESC, t.problem_name
    """, params)
    return clean(rows)


@router.get("/trend")
def trend(category: str | None = None, year: Year = None, score: Score = None,
          delivery: Delivery = None, state: State = None):
    """Named complaints per review-creation month; optionally for one category."""
    extra = NAMED_SQL + (" AND t.category = :category" if category else "")
    condition, params = where(year, score, delivery, state, extra)
    if category:
        params["category"] = category
    rows = run_query(f"""
        SELECT TO_CHAR(r.review_creation_date, 'YYYY-MM') AS month, COUNT(*) AS orders
        {FROM} WHERE {condition} AND r.review_creation_date IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """, params)
    return clean(rows)


@router.get("/reviews")
def reviews(category: str, problem: str | None = None, after: str = "", strong_only: bool = False,
            year: Year = None, score: Score = None, delivery: Delivery = None, state: State = None):
    """Review evidence for a category (or one topic). Keyset pagination on order_id, 10 per page."""
    extra = NAMED_SQL + " AND t.category = :category AND r.order_id > :after"
    if problem:
        extra += " AND t.problem_name = :problem"
    if strong_only:
        extra += " AND r.topic_probability >= 0.5"
    condition, params = where(year, score, delivery, state, extra)
    params.update(category=category, after=after)
    if problem:
        params["problem"] = problem
    rows = clean(run_query(f"""
        SELECT r.order_id, r.review_score, r.review_comment_title_en AS title,
               r.review_comment_message_en AS comment, r.review_comment_message AS original,
               r.topic_probability, t.problem_name,
               to_char(r.review_creation_date, 'YYYY-MM-DD') AS reviewed,
               to_char(o.order_purchase_timestamp, 'YYYY-MM-DD') AS purchased,
               to_char(o.order_estimated_delivery_date, 'YYYY-MM-DD') AS promised,
               to_char(o.order_delivered_customer_date, 'YYYY-MM-DD') AS delivered,
               d.delivery_outcome, d.delay_days
        {FROM} WHERE {condition} ORDER BY r.order_id LIMIT 11
    """, params))
    return {"reviews": rows[:10], "next": rows[9]["order_id"] if len(rows) > 10 else None}
