import os
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Annotated

import psycopg2
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

if __package__:
    from .db.connection import run_query
else:  # Vercel starts app:app from the src service root.
    from db.connection import run_query

app = FastAPI(title="Business X-Ray")
PurchaseYear = Annotated[int | None, Query(ge=1, le=9998)]


def purchase_filter(year):
    if year is None:
        return "TRUE", {}
    return (
        "order_purchase_timestamp >= :start AND order_purchase_timestamp < :stop",
        {"start": date(year, 1, 1), "stop": date(year + 1, 1, 1)},
    )


@app.get("/api/agent/health")
def agent_health():
    url = os.getenv("AGENT_DATABASE_URL")
    if not url:
        raise HTTPException(503, "Agent connection is not configured.")
    try:
        with closing(psycopg2.connect(url, connect_timeout=5)) as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT current_user = 'xray_agent'
                   AND has_schema_privilege('public', 'USAGE')
                   AND bool_and(has_table_privilege(relid, 'SELECT'))
                   AND NOT bool_or(has_table_privilege(relid, 'INSERT, UPDATE, DELETE, TRUNCATE'))
                FROM (VALUES ('public.order_items'::regclass),
                             ('public.sellers'::regclass),
                             ('public.order_delivery'::regclass)) AS required(relid)
            """)
            ready = cur.fetchone()[0]
    except psycopg2.Error:
        raise HTTPException(503, "Agent database connection or table check failed.") from None
    if not ready:
        raise HTTPException(503, "Check the agent role and its table permissions.")
    return {"status": "ready"}


@app.get("/api/years")
def get_years():
    years = run_query("""
        SELECT DISTINCT TO_CHAR(order_purchase_timestamp, 'YYYY') AS year
        FROM orders WHERE order_purchase_timestamp IS NOT NULL
        ORDER BY year DESC
    """)
    return years["year"].tolist()


@app.get("/api/overview")
def get_overview(year: PurchaseYear = None):
    condition, params = purchase_filter(year)
    result = run_query(f"""
        SELECT COUNT(*) AS total_orders, AVG(review_score) AS avg_review_score,
               COUNT(delay_days) AS eligible_orders,
               COUNT(*) FILTER (WHERE delay_days <= 0) AS on_time_orders
        FROM order_metrics WHERE {condition}
    """, params)
    summary = result.to_dict(orient="records")[0]
    eligible = summary["eligible_orders"]
    summary["on_time_rate"] = summary["on_time_orders"] / eligible if eligible else None
    return summary



@app.get("/api/commerce")
def commerce(year: PurchaseYear = None):
    condition, params = purchase_filter(year)
    result = run_query(f"""
        WITH period AS (
            SELECT order_id, is_sale, item_value, review_score
            FROM order_metrics WHERE {condition}
        ), reach AS (
            SELECT COUNT(DISTINCT c.customer_unique_id) AS customers
            FROM period JOIN orders USING (order_id) JOIN customers c USING (customer_id)
        ), catalog AS (
            SELECT COUNT(DISTINCT i.product_id) AS products,
                   COUNT(DISTINCT i.seller_id) AS sellers
            FROM period JOIN order_items i USING (order_id)
        )
        SELECT COUNT(*) AS orders,
               COALESCE(SUM(item_value) FILTER (WHERE is_sale), 0) AS sales,
               AVG(item_value) FILTER (WHERE is_sale) AS average_order_value,
               COUNT(review_score) AS rated_orders,
               (SELECT customers FROM reach) AS customers,
               (SELECT products FROM catalog) AS products,
               (SELECT sellers FROM catalog) AS sellers
        FROM period
    """, params)
    return result.astype(object).where(result.notna(), None).to_dict(orient="records")[0]


@app.get("/api/orders/monthly")
def get_monthly_orders(year: PurchaseYear = None):
    condition, params = purchase_filter(year)
    result = run_query(f"""
        SELECT TO_CHAR(order_purchase_timestamp, 'YYYY-MM') AS month,
               COUNT(*) AS total_orders
        FROM orders
        WHERE order_purchase_timestamp IS NOT NULL AND {condition}
        GROUP BY 1 ORDER BY 1
    """, params)
    return result.to_dict(orient="records")


@app.get("/api/reviews/by-delivery")
def reviews_by_delivery(year: PurchaseYear = None):
    condition, params = purchase_filter(year)
    result = run_query(f"""
        SELECT CASE WHEN delay_days <= 0 THEN 'on_time' ELSE 'late' END AS delivery,
               AVG(review_score) AS avg_score, COUNT(*) AS reviewed_orders
        FROM order_metrics
        WHERE delay_days IS NOT NULL AND review_score IS NOT NULL AND {condition}
        GROUP BY 1 ORDER BY 1 DESC
    """, params)
    return result.to_dict(orient="records")


@app.get("/api/categories/performance")
def category_performance(year: PurchaseYear = None):
    condition, params = purchase_filter(year)
    result = run_query(f"""
        WITH category_orders AS (
            SELECT DISTINCT i.order_id,
                   COALESCE(p.product_category_name_english, p.product_category_name) AS category
            FROM order_items i JOIN products p USING (product_id)
        )
        SELECT category, COUNT(*) AS orders, COUNT(delay_days) AS eligible_orders,
               COUNT(*) FILTER (WHERE delay_days > 0) AS late_orders,
               AVG(review_score) AS avg_score
        FROM category_orders JOIN order_metrics USING (order_id)
        WHERE {condition}
        GROUP BY category ORDER BY orders DESC, category LIMIT 10
    """, params)
    return result.astype(object).where(result.notna(), None).to_dict(orient="records")


@app.get("/api/reviews/examples")
def review_examples(year: PurchaseYear = None):
    condition, params = purchase_filter(year)
    result = run_query(f"""
        SELECT TO_CHAR(order_purchase_timestamp, 'YYYY-MM') AS month,
               m.review_score, delay_days, SUBSTR(TRIM(r.review_comment_message_en), 1, 240) AS excerpt
        FROM order_metrics m JOIN order_reviews r USING (order_id)
        WHERE delay_days > 0 AND m.review_score IS NOT NULL
              AND r.translation_status = 'translated'
              AND TRIM(r.review_comment_message_en) <> '' AND {condition}
        ORDER BY order_purchase_timestamp DESC, m.order_id LIMIT 3
    """, params)
    return result.to_dict(orient="records")



@app.get("/api/complaints")
def complaints():
    groups = run_query("""
        SELECT t.category, t.problem_name, COUNT(DISTINCT r.order_id) AS orders
        FROM public.order_reviews r
        JOIN public.complaint_topics t USING (problem_id)
        WHERE r.review_score IN (1, 2)
        GROUP BY t.category, t.problem_name
        ORDER BY orders DESC, t.category, t.problem_name
    """).to_dict(orient="records")
    analyzed = sum(row["orders"] for row in groups)
    unclassified = sum(row["orders"] for row in groups if row["category"] == "Unclassified")
    named = [row for row in groups if row["category"] not in
             ("Unclassified", "Needs splitting", "No specific issue")]
    return {"analyzed": analyzed, "unclassified": unclassified, "groups": named,
            "unresolved": analyzed - unclassified - sum(row["orders"] for row in named)}


@app.get("/api/complaints/reviews")
def complaint_reviews(category: str, problem: str, after: str = ""):
    rows = run_query("""
        SELECT r.order_id, r.review_score, r.review_comment_title_en AS title,
               r.review_comment_message_en AS comment,
               to_char(o.order_estimated_delivery_date, 'YYYY-MM-DD') AS promised,
               to_char(o.order_delivered_customer_date, 'YYYY-MM-DD') AS delivered
        FROM public.order_reviews r
        JOIN public.complaint_topics t USING (problem_id)
        JOIN public.orders o USING (order_id)
        WHERE r.review_score IN (1, 2) AND r.problem_id >= 0
          AND t.category NOT IN ('Needs splitting', 'No specific issue', 'Unclassified')
          AND t.category = :category AND t.problem_name = :problem AND r.order_id > :after
        ORDER BY r.order_id LIMIT 11
    """, {"category": category, "problem": problem, "after": after}).to_dict(orient="records")
    return {"reviews": rows[:10], "next": rows[9]["order_id"] if len(rows) > 10 else None}


# Vite serves the UI during development. Render serves its production build here.
frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="dashboard")
