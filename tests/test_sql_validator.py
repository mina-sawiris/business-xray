import pytest

from src.agent.text_to_sql.validator import UnsafeSQL, validate

GOOD = [
    "SELECT COUNT(*) FROM orders",
    "WITH i AS (SELECT order_id, SUM(price) v FROM order_items GROUP BY 1) SELECT AVG(v) FROM i",
    "SELECT DATE_TRUNC('month', order_purchase_timestamp), COUNT(*) FILTER (WHERE order_status = 'delivered') FROM public.orders GROUP BY 1",
    "SELECT order_id FROM orders UNION SELECT order_id FROM order_reviews",
    "SELECT ROUND(AVG(review_score), 2) FROM order_reviews WHERE review_comment_message_en ILIKE '%late%'",
]
BAD = [
    "DELETE FROM orders",
    "DROP TABLE orders",
    "UPDATE orders SET order_status = 'x'",
    "INSERT INTO orders (order_id) VALUES ('x')",
    "CREATE TABLE t AS SELECT * FROM orders",
    "SELECT * INTO t FROM orders",
    "SELECT 1; DROP TABLE orders",
    "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d",
    "SELECT * FROM orders FOR UPDATE",
    "SELECT * FROM pg_user",
    "SELECT * FROM information_schema.tables",
    "SELECT pg_sleep(100)",
    "SELECT set_config('statement_timeout', '0', false)",
    "SELECT * FROM dblink('x', 'y') AS t(a int)",
    "GRANT SELECT ON orders TO public",
    "COPY orders TO STDOUT",
]


@pytest.mark.parametrize("sql", GOOD)
def test_allowed(sql):
    assert validate(sql)


@pytest.mark.parametrize("sql", BAD)
def test_blocked(sql):
    with pytest.raises(UnsafeSQL):
        validate(sql)
