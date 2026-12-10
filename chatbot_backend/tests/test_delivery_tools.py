"""Delivery tools.

The unit tests use a fake fetch_all that records the SQL and returns fixed rows, so they check the Python
logic (filters, parameters, rates, sorting, sample rules) without a database. The SQL itself uses Postgres
features (PERCENTILE_CONT, FILTER), so the last test runs it against a real database when
XRAY_TEST_DATABASE_URL points at one loaded with the project data; it is skipped otherwise.
"""
import os
import unittest

from app.delivery import DIMENSIONS, DeliveryTools, delivery_tool_schemas
from app.errors import ToolError
from app.prompts import build_system_prompt
from app.tools import Toolbox


def metrics(delivered, late, **extra):
    row = {"delivered": delivered, "late": late, "median_days_to_deliver": 10.27, "median_promised_days": 23.2,
           "median_days_before_promise": 11.9, "avg_days_late": 10.62, "handoff_late": 10, "handoff_checked": 100,
           "avg_review_score": 4.0912}
    row.update(extra)
    return row


GROUPS = [
    {"grp": "AL", **metrics(397, 85)},
    {"grp": "SP", **metrics(40000, 2400, median_days_before_promise=3.0)},
    {"grp": "RR", **metrics(41, 5)},
    {"grp": "MA", **metrics(717, 125, median_days_before_promise=-1.5)},
]


class FakeDb:
    def __init__(self, groups=GROUPS):
        self.groups = groups
        self.calls = []

    def __call__(self, sql, params=None):
        self.calls.append((sql, dict(params or {})))
        if " AS grp" in sql:
            return [dict(g) for g in self.groups]
        if "FROM public.sellers WHERE" in sql:
            return [{"seller_city": "sao paulo", "seller_state": "SP"}] if params["seller_id"] != "nobody" else []
        if "AS avg_late_by" in sql:
            return [{"avg_late_by": 2.345, "max_late_by": 9.5}]
        if "HAVING COUNT(*)" in sql:
            return [{"seller_id": f"s{n}", "delivered": 100, "late": n} for n in range(10)]
        if "AS in_progress" in sql:
            return [{"orders": 99441, "unknown": 2971, "in_progress": 1729, "canceled": 1228,
                     "late_after_late_handoff": 1812, "delivered_after_late_handoff": 8659,
                     "late_after_on_time_handoff": 4708, "delivered_after_on_time_handoff": 86532}]
        return [metrics(96470, 6534)]


class DeliveryToolTests(unittest.TestCase):
    def setUp(self):
        self.db = FakeDb()
        self.tools = DeliveryTools(self.db)

    def test_overview_rates_and_unknown_breakdown(self):
        res = self.tools.delivery_overview()
        self.assertEqual(res["scope"], "all orders")
        self.assertEqual((res["delivered"], res["late"], res["late_rate_pct"]), (96470, 6534, 6.8))
        self.assertEqual(res["unknown_outcome"], {"total": 2971, "in_progress": 1729, "canceled_or_unavailable": 1228,
                                                  "missing_or_conflicting_dates": 14})
        h = res["handoff"]
        self.assertEqual((h["late_rate_pct_after_late_handoff"], h["late_rate_pct_after_on_time_handoff"]), (20.9, 5.4))
        self.assertEqual((h["pct_of_late_with_late_handoff"], h["pct_of_late_with_on_time_handoff"]), (27.7, 72.1))
        self.assertEqual(res["avg_review_score"], 4.09)

    def test_rates_only_count_known_outcomes(self):
        self.tools.delivery_overview()
        metrics_sql = self.db.calls[1][0]
        self.assertIn("d.delivery_outcome IN ('on_time', 'late')", metrics_sql)
        self.assertNotIn("v_review_problems", " ".join(sql for sql, _ in self.db.calls))

    def test_page_year_is_the_default_and_can_be_overridden(self):
        tools = DeliveryTools(self.db, default_year=2018)
        self.assertEqual(tools.delivery_overview()["scope"], {"year": 2018})
        self.assertEqual(self.db.calls[-1][1]["year_start"], "2018-01-01")
        self.assertEqual(tools.delivery_overview(year="all")["scope"], "all orders")
        self.assertNotIn("year_start", self.db.calls[-1][1])
        self.assertEqual(tools.delivery_overview(year=2017)["scope"], {"year": 2017})

    def test_breakdown_sorts_hides_small_groups_and_compares_with_overall(self):
        res = self.tools.late_rate_by("customer_state", min_orders=100)
        self.assertEqual([r["group"] for r in res["rows"]], ["AL", "MA", "SP"])
        self.assertEqual(res["rows"][0]["late_rate_pct"], 21.4)
        self.assertEqual((res["groups_total"], res["groups_below_min_orders"]), (4, 1))
        self.assertEqual(res["overall"]["late_rate_pct"], 6.8)
        self.assertEqual(res["overall"]["late_handoff_pct"], 10.0)

    def test_small_sample_flag_and_other_sorts(self):
        res = self.tools.late_rate_by("customer_state", min_orders=1, sort="delivered", limit=2)
        self.assertEqual([r["group"] for r in res["rows"]], ["SP", "MA"])
        self.assertEqual(res["more_rows"], 2)
        rows = {r["group"]: r for r in self.tools.late_rate_by("customer_state", min_orders=1)["rows"]}
        self.assertTrue(rows["RR"]["small_sample"])
        self.assertFalse(rows["AL"]["small_sample"])
        tight = self.tools.late_rate_by("customer_state", min_orders=1, sort="tightest_promise")
        self.assertEqual(tight["rows"][0]["group"], "MA")

    def test_months_are_complete_and_chronological(self):
        db = FakeDb([{"grp": "2018-03", **metrics(7003, 1328)}, {"grp": "2017-01", **metrics(750, 22)}])
        res = DeliveryTools(db).late_rate_by("month")
        self.assertEqual([r["group"] for r in res["rows"]], ["2017-01", "2018-03"])
        self.assertEqual(res["sort"], "chronological")
        self.assertEqual((db.calls[0][1]["first_month"], db.calls[0][1]["last_month"]), ("2017-01", "2018-08"))
        worst = DeliveryTools(db).late_rate_by("month", sort="late_rate")
        self.assertEqual(worst["rows"][0]["group"], "2018-03")
        DeliveryTools(db).late_rate_by("customer_state", month="2018-03")
        self.assertNotIn("first_month", db.calls[-1][1])

    def test_item_dimensions_count_orders_once_per_group(self):
        for dimension in ("seller", "seller_state", "route", "category"):
            res = self.tools.late_rate_by(dimension, category="health_beauty", seller_state="sp")
            sql, params = self.db.calls[-2]
            self.assertIn("SELECT DISTINCT i.order_id", sql)
            self.assertEqual((params["category"], params["seller_state"]), ("health_beauty", "SP"))
            self.assertTrue(any("once per seller" in note for note in res["notes"]))
        self.assertIn("' -> ' || c.customer_state", self.db.calls[-4][0])

    def test_item_filters_on_order_dimensions_use_exists(self):
        self.tools.late_rate_by("month", seller_id="abc123")
        sql, params = self.db.calls[0]
        self.assertIn("EXISTS (SELECT 1 FROM public.order_items", sql)
        self.assertEqual(params["seller_id"], "abc123")

    def test_forced_seller_cannot_be_changed(self):
        tools = DeliveryTools(self.db, forced_seller_id="mine")
        tools.late_rate_by("customer_state", seller_id="someone_else")
        self.assertEqual(self.db.calls[0][1]["seller_id"], "mine")
        names = [p for s in delivery_tool_schemas(seller_scoped=True) for p in s["function"]["parameters"]["properties"]]
        self.assertNotIn("seller_id", names)

    def test_bad_inputs(self):
        bad = [
            dict(dimension="carrier"), dict(dimension="month", sort="random"),
            dict(dimension="seller", sort="chronological"), dict(dimension="month", year=2019),
            dict(dimension="month", year="last year"), dict(dimension="month", month="2018-13"),
            dict(dimension="month", customer_state="Sao Paulo"), dict(dimension="month", seller_id="x'; drop"),
            dict(dimension="month", handoff_status="early"), dict(dimension="month", min_orders="many"),
            dict(dimension="month", category="x" * 101),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ToolError):
                self.tools.late_rate_by(**args)

    def test_values_never_go_into_sql_text(self):
        self.tools.late_rate_by("route", year=2018, month="2018-03", customer_state="AL", seller_state="SP",
                                seller_id="abc123", category="toys", handoff_status="late")
        for sql, _ in self.db.calls:
            for value in ("2018-03", "'AL'", "abc123", "toys"):
                self.assertNotIn(value, sql)

    def test_missing_access_is_told_to_the_model(self):
        from app.errors import ReportingError

        def no_access(sql, params=None):
            raise ReportingError("The chatbot database role lacks access to a required reporting view or table.")
        with self.assertRaisesRegex(ToolError, "Delivery data could not be read: The chatbot database role"):
            DeliveryTools(no_access).late_rate_by("month")

    def test_results_stay_under_the_agent_tool_limit(self):
        db = FakeDb([{"grp": f"{n:032x}", "extra": "SP", **metrics(100 + n, n)} for n in range(60)])
        import json
        res = DeliveryTools(db).late_rate_by("seller", min_orders=1, limit=99)
        self.assertEqual(len(res["rows"]), 20)
        self.assertLess(len(json.dumps(res)), 12000)

    def test_seller_profile_compares_ranks_and_lists_states(self):
        res = self.tools.seller_delivery_profile("abc123", year=2018)
        self.assertEqual((res["seller_id"], res["seller_state"], res["scope"]), ("abc123", "SP", {"year": 2018}))
        self.assertEqual((res["delivered"], res["late_rate_pct"]), (96470, 6.8))
        self.assertEqual(res["late_handoff_days"], {"average": 2.3, "max": 9.5})
        self.assertEqual(res["marketplace"]["late_rate_pct"], 6.8)
        self.assertNotIn("seller_id", self.db.calls[3][1])           # [0] seller, [1-2] seller overview, [3] marketplace numbers are not filtered by seller
        # 6.8% late: sellers with 7, 8 or 9 late of 100 rank above it
        self.assertEqual(res["rank"]["position_by_late_rate"], 4)
        self.assertEqual(res["rank"]["sellers_ranked"], 10)
        self.assertEqual(res["rank"]["pct_of_ranked_sellers_with_lower_late_rate"], 70.0)
        self.assertEqual([r["group"] for r in res["top_customer_states"]], ["SP", "MA", "AL", "RR"])
        self.assertEqual(res["handoff"]["late_rate_pct_after_late_handoff"], 20.9)

    def test_seller_profile_needs_a_known_seller(self):
        with self.assertRaises(ToolError):
            self.tools.seller_delivery_profile()
        with self.assertRaisesRegex(ToolError, "No seller"):
            self.tools.seller_delivery_profile("nobody")
        with self.assertRaises(ToolError):
            self.tools.seller_delivery_profile("x'; drop table sellers")

    def test_seller_profile_is_locked_in_a_seller_chat(self):
        tools = DeliveryTools(self.db, forced_seller_id="mine")
        self.assertEqual(tools.seller_delivery_profile("someone_else")["seller_id"], "mine")
        schema = [s for s in delivery_tool_schemas(seller_scoped=True) if s["function"]["name"] == "seller_delivery_profile"][0]
        self.assertEqual(list(schema["function"]["parameters"]["properties"]), ["year"])
        self.assertEqual(schema["function"]["parameters"]["required"], [])

    def test_toolbox_exposes_delivery_tools_everywhere(self):
        box = Toolbox(self.db, delivery_year=2017)
        self.assertIn("late_rate_by", box.registry())
        self.assertIn("delivery_overview", [s["function"]["name"] for s in box.schemas()])
        self.assertEqual(box.registry()["delivery_overview"]()["scope"], {"year": 2017})
        self.assertEqual(set(DIMENSIONS), set(delivery_tool_schemas()[1]["function"]["parameters"]["properties"]
                                              ["dimension"]["enum"]))

    def test_prompt_decides_lateness_from_dates_and_names_the_page(self):
        prompt = build_system_prompt(["Delivery"], page="delivery")
        self.assertIn("Delivery analytics page", prompt)
        self.assertIn("decided ONLY from its dates", prompt)
        self.assertIn("never use complaints", prompt)
        self.assertIn("Customer complaints page", build_system_prompt([]))


@unittest.skipUnless(os.environ.get("XRAY_TEST_DATABASE_URL"), "needs a Postgres loaded with the project data")
class DeliveryDatabaseTests(unittest.TestCase):
    """Numbers checked against Stage 2's delivery_summary.csv and the Delivery page."""

    @classmethod
    def setUpClass(cls):
        import psycopg2
        from psycopg2.extras import RealDictCursor
        cls.conn = psycopg2.connect(os.environ["XRAY_TEST_DATABASE_URL"])

        def fetch(sql, params=None):
            with cls.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params)
                return cur.fetchall()
        cls.tools = DeliveryTools(fetch)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def test_overview_matches_stage2(self):
        res = self.tools.delivery_overview()
        self.assertEqual((res["late"], res["delivered"], res["orders"]), (6534, 96470, 99441))
        self.assertEqual(res["handoff"]["late_rate_pct_after_late_handoff"], 20.9)
        self.assertEqual(res["unknown_outcome"]["in_progress"], 1729)
        self.assertEqual(self.tools.delivery_overview(year=2018)["late"], 4078)

    def test_breakdowns(self):
        states = {r["group"]: r for r in self.tools.late_rate_by("customer_state", min_orders=1, limit=20)["rows"]}
        self.assertEqual(states["AL"]["late_rate_pct"], 21.4)
        self.assertTrue(states["RR"]["small_sample"])                # 41 delivered orders
        routes = {r["group"]: r for r in self.tools.late_rate_by("route", min_orders=300, limit=20)["rows"]}
        self.assertEqual((routes["SP -> MA"]["delivered"], routes["SP -> MA"]["late_rate_pct"]), (493, 19.1))   # orders counted once per seller
        months = self.tools.late_rate_by("month")["rows"]
        self.assertEqual((months[0]["group"], months[-1]["group"], len(months)), ("2017-01", "2018-08", 20))
        sellers = self.tools.late_rate_by("seller", min_orders=50, limit=1)
        self.assertEqual(sellers["rows"][0]["group"], "54965bbe3e4f07ae045b90b0b8541f52")
        self.assertEqual(sellers["rows"][0]["late_rate_pct"], 30.1)
        for dimension in DIMENSIONS:
            self.assertTrue(self.tools.late_rate_by(dimension, year=2017, min_orders=1)["rows"], dimension)

    def test_seller_profile(self):
        seller = "54965bbe3e4f07ae045b90b0b8541f52"
        res = self.tools.seller_delivery_profile(seller)
        top = self.tools.late_rate_by("seller", min_orders=50, limit=1)["rows"][0]
        self.assertEqual((res["delivered"], res["late_rate_pct"]), (top["delivered"], top["late_rate_pct"]))
        self.assertEqual(res["rank"]["position_by_late_rate"], 1)
        self.assertEqual(res["marketplace"]["late_rate_pct"], 6.8)
        self.assertTrue(res["top_customer_states"])
        self.assertGreater(res["late_handoff_days"]["average"], 0)


if __name__ == "__main__":
    unittest.main()
