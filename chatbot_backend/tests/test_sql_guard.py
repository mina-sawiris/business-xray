import unittest

from app.sql_guard import SqlRejected, validate_select


class SqlGuardTests(unittest.TestCase):
    def ok(self, sql):
        return validate_select(sql)

    def bad(self, sql):
        with self.assertRaises(SqlRejected, msg=sql):
            validate_select(sql)

    def test_allows_plain_select_and_trailing_semicolon(self):
        self.assertEqual(self.ok("SELECT category, COUNT(*) FROM v_review_problems GROUP BY category;"),
                         "SELECT category, COUNT(*) FROM v_review_problems GROUP BY category")

    def test_allows_cte_join_and_schema_prefix(self):
        self.ok("WITH x AS (SELECT * FROM public.v_review_problems) SELECT * FROM x")
        self.ok("SELECT a.review_id FROM v_review_problems a JOIN v_problem_catalog c ON c.problem_id = a.problem_id")

    def test_allows_keywords_inside_string_literals(self):
        self.ok("SELECT review_id FROM v_review_problems WHERE text ILIKE '%set of sheets%' AND text <> 'don''t update'")

    def test_allows_extract_and_substring(self):
        self.ok("SELECT SUBSTRING(text FROM 1 FOR 20) FROM v_review_problems")
        self.ok("SELECT EXTRACT(YEAR FROM review_date) FROM v_review_problems")

    def test_rejects_non_select(self):
        for s in ["DROP TABLE reviews", "DELETE FROM v_review_problems", "UPDATE x SET a=1",
                  "INSERT INTO x VALUES (1)", "TRUNCATE reviews", "CREATE TABLE t(a int)"]:
            self.bad(s)

    def test_rejects_stacked_statements(self):
        self.bad("SELECT 1; DROP TABLE reviews")
        self.bad("SELECT 1; SELECT 2")

    def test_rejects_select_into_and_locking(self):
        self.bad("SELECT * INTO newtable FROM v_review_problems")
        self.bad("SELECT * FROM v_review_problems FOR UPDATE")

    def test_rejects_writes_hidden_in_cte(self):
        self.bad("WITH d AS (DELETE FROM reviews RETURNING *) SELECT * FROM d")

    def test_rejects_dangerous_functions(self):
        for s in ["SELECT pg_sleep(10)", "SELECT pg_read_file('/etc/passwd')",
                  "SELECT set_config('a','b',false)", "SELECT current_setting('x')",
                  "SELECT lo_import('/x')", "SELECT * FROM dblink('x','y') AS t(a int)"]:
            self.bad(s)

    def test_rejects_comments_and_tricks(self):
        for s in ["SELECT 1 -- hi", "SELECT /* x */ 1", 'SELECT "reviews".* FROM v_review_problems',
                  "SELECT $$x$$", "SELECT E'\\x41'", "SELECT 1 FROM v_review_problems WHERE a = 'x"]:
            self.bad(s)

    def test_rejects_other_tables_and_catalogs(self):
        for s in ["SELECT * FROM reviews", "SELECT * FROM information_schema.tables",
                  "SELECT * FROM pg_catalog.pg_tables", "SELECT * FROM orders"]:
            self.bad(s)

    def test_rejects_empty_and_too_long(self):
        self.bad("")
        self.bad("   ;  ")
        self.bad("SELECT " + "1," * 3000 + "1")


if __name__ == "__main__":
    unittest.main()
