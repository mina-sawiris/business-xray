"""Runs the real tool code against an in-memory SQLite copy of the two views.

SQLite is only a stand-in: the queries use portable SQL, so this checks the logic (filters, percentages,
ordering, limits). It does NOT test the Postgres view definitions in sql/02_views.sql.
"""
import re
import sqlite3
import unittest
import warnings

from app.errors import ToolError
from app.tools import Toolbox

warnings.simplefilter("ignore")

# (review_id, seller, date, month, score, text, prob, problem_id, problem_name, category, unclassified)
ROWS = [
    ("r1", "S1", "2017-01-10", "2017-01-01", 1, "never arrived", 0.9, 0, "Not received", "Late / not received", 0),
    ("r2", "S1", "2017-01-20", "2017-01-01", 1, "still waiting", 0.5, 0, "Not received", "Late / not received", 0),
    ("r3", "S1", "2017-02-05", "2017-02-01", 2, "very late", None, 0, "Not received", "Late / not received", 0),
    ("r4", "S1", "2017-02-06", "2017-02-01", 1, "came broken", 0.8, 1, "Broken", "Damaged", 0),
    ("r5", "S2", "2017-02-07", "2017-02-01", 2, "damaged box", 0.7, 1, "Broken", "Damaged", 0),
    ("r6", "S2", "2017-02-08", "2017-02-01", 1, "bought 2 got 1", 0.6, 2, "Partial", "Partial delivery", 0),
    ("r7", "S2", "2017-03-01", "2017-03-01", 1, "meh", 0.0, -1, "Unclassified", "Unclassified", 1),
    ("r8", "S2", "2017-03-02", "2017-03-01", 2, "bad", 0.0, -1, "Unclassified", "Unclassified", 1),
    ("r9", "S2", "2017-03-03", "2017-03-01", 1, "never came", 0.95, 0, "Not received", "Late / not received", 0),
    ("r10", None, "2017-03-04", "2017-03-01", 1, "no seller known", 0.4, 0, "Not received", "Late / not received", 0),
]
CATALOG = [(0, "Not received", "Late / not received"), (1, "Broken", "Damaged"), (2, "Partial", "Partial delivery")]


def make_fetch(extra_rows=()):
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE v_review_problems (review_id, seller_id, review_date, review_month, score, text,"
                " topic_probability, problem_id, problem_name, category, is_unclassified)")
    con.executemany("INSERT INTO v_review_problems VALUES (?,?,?,?,?,?,?,?,?,?,?)", [*ROWS, *extra_rows])
    con.execute("CREATE TABLE v_problem_catalog (problem_id, problem_name, category)")
    con.executemany("INSERT INTO v_problem_catalog VALUES (?,?,?)", CATALOG)
    seen = []

    def fetch_all(sql, params=None):
        seen.append((sql, params))
        sql = re.sub(r"%\((\w+)\)s", r":\1", sql)
        return [dict(r) for r in con.execute(sql, params or {}).fetchall()]

    return fetch_all, seen


SCHEMA = {"v_review_problems": ["review_id text", "seller_id text", "score integer", "text text"],
          "v_problem_catalog": ["problem_id integer", "problem_name text", "category text"]}


class ToolsTests(unittest.TestCase):
    def setUp(self):
        self.fetch, self.seen = make_fetch()
        self.tb = Toolbox(self.fetch, max_rows=5, run_sql=lambda sql: self.fetch(sql, None), sql_tables=SCHEMA)

    def test_summary_by_category_counts_and_percentages(self):
        res = self.tb.get_problem_summary()
        self.assertEqual((res["total_analyzed_comments"], res["unclassified_comments"], res["classified_comments"]), (10, 2, 8))
        self.assertEqual(res["unclassified_pct_of_analyzed"], 20.0)
        rows = {r["name"]: r for r in res["rows"]}
        self.assertEqual(list(rows), ["Late / not received", "Damaged", "Partial delivery"])   # sorted by n desc
        late = rows["Late / not received"]
        self.assertEqual((late["n"], late["pct_of_analyzed"], late["pct_of_classified"]), (5, 50.0, 62.5))
        self.assertEqual((late["avg_score"], late["pct_1_star"]), (1.2, 80.0))
        self.assertNotIn("Unclassified", rows)
        self.assertTrue(res["low_sample_warning"])                  # 10 < 30 -> warning on

    def test_internal_categories_preserve_totals_but_do_not_rank(self):
        extra = [
            ("r11", "S1", "2017-01-10", "2017-01-01", 1, "mixed", 0.7, 3, "Mixed", "Needs splitting", 0),
            ("r12", "S1", "2017-01-10", "2017-01-01", 2, "vague", 0.6, 4, "Vague", "No specific issue", 0),
        ]
        tool = Toolbox(make_fetch(extra)[0])
        for group_by in ("category", "problem"):
            summary = tool.get_problem_summary(group_by=group_by)
            self.assertEqual(summary["total_analyzed_comments"], 12)
            self.assertEqual(summary["unclassified_comments"], 2)
            self.assertEqual(summary["classified_comments"], 10)
            self.assertEqual(summary["named_comments"], 8)
            self.assertEqual(sum(r["n"] for r in summary["rows"]), 8)
            self.assertEqual(summary["rows"][0]["pct_of_named"], 62.5)
        self.assertEqual(tool.get_examples(problem_id=3)["examples"], [])
        self.assertEqual(tool.get_trend(category="Needs splitting")["series"], [])

    def test_summary_by_problem_inside_a_category(self):
        res = self.tb.get_problem_summary(group_by="problem", category="damaged")   # case-insensitive
        self.assertEqual([(r["problem_id"], r["n"]) for r in res["rows"]], [(1, 2)])
        self.assertEqual(res["rows"][0]["pct_of_analyzed"], 20.0)   # share of ALL analyzed comments in scope

    def test_seller_and_date_filters(self):
        res = self.tb.get_problem_summary(seller_id="S1")
        self.assertEqual(res["total_analyzed_comments"], 4)
        res = self.tb.get_problem_summary(date_from="2017-02-01", date_to="2017-02-06")   # date_to inclusive
        self.assertEqual(res["total_analyzed_comments"], 2)

    def test_forced_seller_overrides_model_choice_and_disables_free_sql(self):
        tb = Toolbox(self.fetch, forced_seller_id="S1")
        self.assertEqual(tb.get_problem_summary(seller_id="S2")["total_analyzed_comments"], 4)
        tb = Toolbox(self.fetch, forced_seller_id="S1", run_sql=lambda sql: [], sql_tables=SCHEMA)
        self.assertNotIn("query_database", tb.registry())
        names = [s["function"]["name"] for s in tb.schemas()]
        self.assertNotIn("query_database", names)
        for s in tb.schemas():
            self.assertNotIn("seller_id", s["function"]["parameters"]["properties"])
        self.assertIn("query_database", self.tb.registry())
        self.assertIn("query_database", [s["function"]["name"] for s in self.tb.schemas()])

    def test_query_database_needs_a_runner_and_a_schema(self):
        self.assertNotIn("query_database", Toolbox(self.fetch).registry())
        self.assertNotIn("query_database", Toolbox(self.fetch, run_sql=lambda sql: []).registry())
        with self.assertRaises(ToolError):
            Toolbox(self.fetch).query_database("SELECT 1")

    def test_examples_most_typical_order_nulls_last_and_clamp(self):
        res = self.tb.get_examples(category="Late / not received", n=99)
        ids = [e["review_id"] for e in res["examples"]]
        self.assertEqual(ids, ["r9", "r1", "r2", "r10", "r3"])      # prob desc, NULL last
        self.assertEqual(res["total_matching_comments"], 5)
        self.assertEqual(self.tb.get_examples(category="Damaged", n=1)["examples"][0]["review_id"], "r4")
        self.assertEqual(len(self.tb.get_examples(category="Late / not received", order="random", n=3)["examples"]), 3)

    def test_examples_unclassified_only_by_id_and_requires_target(self):
        self.assertEqual(len(self.tb.get_examples(problem_id=-1)["examples"]), 2)
        self.assertEqual(self.tb.get_examples(category="Unclassified")["examples"], [])
        with self.assertRaises(ToolError):
            self.tb.get_examples()

    def test_trend_merges_monthly_totals(self):
        res = self.tb.get_trend(category="Late / not received")
        self.assertEqual(res["series"], [
            {"month": "2017-01", "n": 2, "month_total_analyzed": 2, "pct_of_month": 100.0},
            {"month": "2017-02", "n": 1, "month_total_analyzed": 4, "pct_of_month": 25.0},
            {"month": "2017-03", "n": 2, "month_total_analyzed": 4, "pct_of_month": 50.0}])

    def test_lists(self):
        self.assertEqual(self.tb.list_categories(), ["Damaged", "Late / not received", "Partial delivery"])
        self.assertEqual([p["problem_id"] for p in self.tb.list_problems(category="damaged")["problems"]], [1])
        self.assertEqual(len(self.tb.list_problems()["problems"]), 3)

    def test_query_database_ok_truncation_and_rejection(self):
        res = self.tb.query_database("SELECT review_id FROM v_review_problems ORDER BY review_id;")
        self.assertEqual((res["columns"], res["row_count"], res["truncated"]), (["review_id"], 5, True))
        self.assertEqual(res["rows"][0], ["r1"])
        res = self.tb.query_database("SELECT COUNT(*) AS c FROM v_review_problems WHERE text LIKE '%never%'")
        self.assertEqual((res["columns"], res["rows"], res["truncated"]), (["c"], [[2]], False))
        for bad in ["DELETE FROM v_review_problems", "SELECT * FROM sqlite_master", "SELECT 1; SELECT 2",
                    "SELECT * FROM orders"]:                    # orders is not in this role's schema
            with self.assertRaises(ToolError):
                self.tb.query_database(bad)

    def test_query_database_answers_seller_questions(self):
        res = self.tb.query_database(
            "SELECT seller_id, COUNT(*) AS complaints FROM v_review_problems "
            "WHERE problem_name = 'Not received' AND seller_id IS NOT NULL "
            "GROUP BY seller_id ORDER BY complaints DESC, seller_id")
        self.assertEqual(res["rows"], [["S1", 3], ["S2", 1]])

    def test_bad_inputs(self):
        for call in (lambda: self.tb.get_problem_summary(group_by="seller"),
                     lambda: self.tb.get_problem_summary(date_from="01/02/2017"),
                     lambda: self.tb.get_problem_summary(seller_id="x'; DROP TABLE t;--"),
                     lambda: self.tb.get_examples(problem_id="abc")):
            with self.assertRaises(ToolError):
                call()

    def test_values_never_go_into_sql_text(self):
        self.tb.get_problem_summary(seller_id="S1", category="Damaged", date_from="2017-01-01")
        for sql, _ in self.seen:
            self.assertNotIn("S1", sql)
            self.assertNotIn("Damaged", sql)
            self.assertNotIn("2017", sql)


if __name__ == "__main__":
    unittest.main()
