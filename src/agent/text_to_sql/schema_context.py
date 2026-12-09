"""What the LLM is told about the database. Columns come from the live database."""
from .db import connect

ALLOWED_TABLES = {
    "orders", "order_items", "order_payments", "order_reviews", "customers", "sellers",
    "products", "product_category_translation", "geolocation", "order_delivery",
    "delivery_summary", "complaint_topics",
}

NOTES = """
JOINS AND GRAIN
- orders: one row per order. customers joins on customer_id. Count people with customer_unique_id.
- order_items: one row per unit. order_payments: one row per payment.
  Aggregate each to one row per order_id in a CTE before combining them with each other or with reviews.
- order_reviews: at most one row per order. Join on order_id, never on review_id.
- order_delivery: one row per order. Join on order_id.
- geolocation joins on zip prefix with LEFT JOIN.

METRICS
- Total orders: all statuses.
- Sales order: has items and order_status NOT IN ('canceled','unavailable').
- Gross item value: SUM(price) over sales orders. Excludes freight. Not profit.
- Average order value: gross item value / number of sales orders.
- Late rate: late / (late + on_time) from order_delivery.delivery_outcome. 'unknown' is excluded.
- delay_days > 0 means late.
- Average delivery days: delivered orders with a customer delivery date and
  orders.has_timestamp_issue = FALSE; (delivered - purchase) in days.
- Complete months for trends: 2017-01 to 2018-08.
- Seller delay questions: show late count AND late rate. Count each order once per seller.
  For seller responsibility use order_delivery.n_sellers = 1 and handoff_status.
- delivery_summary holds precomputed totals; it cannot be filtered by seller, state, etc.

COMPLAINTS (1 and 2 star reviews only, approximate, one topic per review)
- order_reviews.problem_id joins complaint_topics.problem_id.
- problem_id IS NULL: review never entered the model. problem_id = -1: unclassified.
- Complaint rankings exclude problem_id = -1 and the categories
  'Needs splitting', 'No specific issue', 'Unclassified'.
- Categories: Delivery, Order fulfillment, Product quality, Cancellations & returns,
  Refunds & billing, Customer support, Product listing, Stock availability,
  Product condition, Product authenticity, Size & fit.
- English text: review_comment_message_en.
"""


def live_columns() -> dict:
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT table_name, column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = 'public' ORDER BY table_name, ordinal_position"
            )
            result = {}
            for table, column, dtype in cur.fetchall():
                if table in ALLOWED_TABLES:
                    result.setdefault(table, []).append(f"{column} {dtype}")
            return result
    finally:
        conn.close()


def build_context() -> str:
    tables = "\n".join(f"{t}({', '.join(c)})" for t, c in live_columns().items())
    return f"PostgreSQL tables:\n{tables}\n{NOTES}"
