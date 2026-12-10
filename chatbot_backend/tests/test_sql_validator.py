import unittest

from app.errors import ToolError
from app.prompts import build_system_prompt
from app.schema import ALLOWED_TABLES, load_schema, schema_prompt
from app.sql_validator import UnsafeSQL, validate_sql

GOOD = [
    "SELECT COUNT(*) FROM orders",
    "SELECT COUNT(*) FROM orders;",
    "WITH i AS (SELECT order_id, SUM(price) v FROM order_items GROUP BY 1) SELECT AVG(v) FROM i",
    "SELECT DATE_TRUNC('month', order_purchase_timestamp), COUNT(*) FILTER (WHERE order_status = 'delivered') "
    "FROM public.orders GROUP BY 1",
    "SELECT order_id FROM orders UNION SELECT order_id FROM order_reviews",
    "SELECT ROUND(AVG(review_score), 2) FROM order_reviews WHERE review_comment_message_en ILIKE '%late%'",
    "SELECT seller_id, COUNT(*) FROM v_review_problems WHERE problem_name = 'Wrong color' GROUP BY seller_id",
    "SELECT EXTRACT(YEAR FROM order_purchase_timestamp) AS y, COUNT(*) FROM orders GROUP BY 1",
    "SELECT review_id FROM order_reviews WHERE review_comment_message_en ILIKE '%don''t update%'",
]
BAD = [
    "",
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
    "SET statement_timeout = 0",
    "SELECT * FROM secret_table",
    "SELECT * FROM other_schema.orders",
]


class ValidatorTests(unittest.TestCase):
    def test_allowed(self):
        for sql in GOOD:
            with self.subTest(sql=sql):
                self.assertTrue(validate_sql(sql, ALLOWED_TABLES))

    def test_blocked(self):
        for sql in BAD:
            with self.subTest(sql=sql), self.assertRaises(UnsafeSQL):
                validate_sql(sql, ALLOWED_TABLES)

    def test_rejections_are_tool_errors_the_model_can_read(self):
        self.assertTrue(issubclass(UnsafeSQL, ToolError))
        with self.assertRaisesRegex(UnsafeSQL, "Use only: v_problem_catalog"):
            validate_sql("SELECT * FROM orders", {"v_problem_catalog"})

    def test_comments_are_removed(self):
        self.assertNotIn("hidden", validate_sql("SELECT 1 AS x FROM orders /* hidden */", ALLOWED_TABLES))


class SchemaTests(unittest.TestCase):
    def test_schema_keeps_only_approved_tables_and_reaches_the_prompt(self):
        rows = [{"table_name": "orders", "column_name": "order_id", "data_type": "text"},
                {"table_name": "orders", "column_name": "order_status", "data_type": "text"},
                {"table_name": "secret_table", "column_name": "password", "data_type": "text"},
                {"table_name": "sellers", "column_name": "seller_id", "data_type": "text"}]
        schema = load_schema(lambda sql, params=None: rows)
        self.assertEqual(schema, {"orders": ["order_id text", "order_status text"], "sellers": ["seller_id text"]})
        prompt = build_system_prompt(["Delivery"], None, schema_prompt(schema))
        self.assertIn("- orders(order_id text, order_status text)", prompt)
        self.assertIn("DATABASE (for query_database)", prompt)
        self.assertNotIn("secret_table", prompt)
        self.assertNotIn("DATABASE (for query_database)", build_system_prompt(["Delivery"]))

    def test_external_context_is_always_in_the_prompt_and_labelled(self):
        prompt = build_system_prompt(["Delivery"])
        self.assertIn("EXTERNAL CONTEXT (background, not data)", prompt)
        self.assertIn("truck drivers' strike: 21 May", prompt)
        self.assertIn("You have no web access.", prompt)


if __name__ == "__main__":
    unittest.main()
