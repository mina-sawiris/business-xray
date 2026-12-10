"""What the model is told about the database for query_database.

Tables and notes come from src/agent/text_to_sql/schema_context.py (Shahd). Columns are read from the
live database, so the model only sees tables the connected role can actually read.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List

ALLOWED_TABLES = frozenset({
    "orders", "order_items", "order_payments", "order_reviews", "customers", "sellers",
    "products", "product_category_translation", "geolocation", "order_delivery",
    "delivery_summary", "complaint_topics", "v_review_problems", "v_problem_catalog",
})

NOTES = """JOINS AND GRAIN
- orders: one row per order. customers joins on customer_id. Count people with customer_unique_id.
- order_items: one row per unit. order_payments: one row per payment.
  Aggregate each to one row per order_id in a CTE before combining them with each other or with reviews.
- order_reviews: at most one row per order. Join on order_id, never on review_id.
- order_delivery: one row per order. Join on order_id.
- geolocation joins on zip prefix with LEFT JOIN. It is large: avoid it unless the question needs coordinates.
- sellers joins order_items on seller_id. products joins order_items on product_id; English category names
  come from product_category_translation.

METRICS
- Total orders: all statuses.
- Sales order: has items and order_status NOT IN ('canceled','unavailable').
- Gross item value: SUM(price) over sales orders. Excludes freight. Not profit. Amounts are Brazilian reais.
- Average order value: gross item value / number of sales orders.
- Late rate: late / (late + on_time) from order_delivery.delivery_outcome. 'unknown' is excluded.
- delay_days > 0 means late.
- Average delivery days: delivered orders with a customer delivery date and
  orders.has_timestamp_issue = FALSE; (delivered - purchase) in days.
- Complete months for trends: 2017-01 to 2018-08.
- Seller delay questions: show late count AND late rate. Count each order once per seller.
  For seller responsibility use order_delivery.n_sellers = 1 and handoff_status.
- delivery_summary holds precomputed totals; it cannot be filtered by seller, state, etc.

COMPLAINTS (1 and 2 star reviews with written text only, approximate, one topic per review)
- v_review_problems is the easiest source: one row per analysed review with seller_id (single-seller
  orders only), score, English text, problem_id, problem_name and category. Join orders on order_id.
- Or: order_reviews.problem_id joins complaint_topics.problem_id.
- problem_id IS NULL: review never entered the model. problem_id = -1: unclassified.
- Complaint rankings exclude problem_id = -1 and the categories
  'Needs splitting', 'No specific issue', 'Unclassified'. Apply this in every complaint count,
  including counts per seller, product or state.
- v_review_problems.seller_id IS NULL is not a seller: the order had several sellers or no items.
  Ranking or counting by seller: add seller_id IS NOT NULL. If useful, say how many complaints
  could not be tied to one seller.
- English review text: order_reviews.review_comment_message_en (v_review_problems.text).

DASHBOARD FILTERS (apply them yourself in query_database when the conversation has them)
- year: orders.order_purchase_timestamp in that calendar year.
- state: customers.customer_state.
- delivery: order_delivery.delivery_outcome ('late', 'on_time', 'unknown').
- score: order_reviews.review_score (v_review_problems.score).
- category / problem: complaint_topics.category / problem_name (same names in v_review_problems)."""

_COLUMNS_SQL = ("SELECT table_name, column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = 'public' ORDER BY table_name, ordinal_position")


def load_schema(fetch_all: Callable[..., List[Dict[str, Any]]]) -> Dict[str, List[str]]:
    """{table: ["column type", ...]} for the approved tables the connected role can see."""
    schema: Dict[str, List[str]] = {}
    for row in fetch_all(_COLUMNS_SQL, None):
        if row["table_name"] in ALLOWED_TABLES:
            schema.setdefault(row["table_name"], []).append(f"{row['column_name']} {row['data_type']}")
    return schema


def schema_prompt(schema: Dict[str, List[str]]) -> str:
    tables = "\n".join(f"- {table}({', '.join(columns)})" for table, columns in sorted(schema.items()))
    return f"PostgreSQL tables you can query:\n{tables}\n\n{NOTES}"
