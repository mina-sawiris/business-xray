from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

if __package__:
    from .complaints import router as complaints_router
    from .db.connection import run_query
    from .complaints import router as complaints_router
else:  # Vercel starts app:app from the src service root.
    from complaints import router as complaints_router
    from db.connection import run_query
    from complaints import router as complaints_router

app = FastAPI(title="Business X-Ray")
PurchaseYear = Annotated[int | None, Query(ge=1, le=9998)]


def purchase_filter(year, column="order_purchase_timestamp"):
    if year is None:
        return "TRUE", {}
    return (
        f"{column} >= :start AND {column} < :stop",
        {"start": date(year, 1, 1), "stop": date(year + 1, 1, 1)},
    )


@app.get("/api/years")
def get_years():
    years = run_query("""
        SELECT DISTINCT TO_CHAR(order_purchase_timestamp, 'YYYY') AS year
        FROM orders WHERE order_purchase_timestamp IS NOT NULL
        ORDER BY year DESC
    """)
    return years["year"].tolist()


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


# Complete purchase months for trends (earlier and later months have too few orders or unfinished deliveries).
TREND_MONTHS = ("2017-01", "2018-08")


def records(frame):
    return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")


@app.get("/api/delivery")
def delivery(year: PurchaseYear = None):
    """Delivery outcomes from the Stage 2 order_delivery table. Rates use on_time + late as the denominator."""
    condition, params = purchase_filter(year, "d.order_purchase_timestamp")
    known = "d.delivery_outcome IN ('on_time', 'late')"
    summary = run_query(f"""
        SELECT COUNT(*) AS orders,
               COUNT(*) FILTER (WHERE d.delivery_outcome = 'late') AS late,
               COUNT(*) FILTER (WHERE {known}) AS known,
               COUNT(*) FILTER (WHERE d.delivery_unknown_reason = 'in_progress') AS in_progress,
               COUNT(*) FILTER (WHERE d.delivery_unknown_reason = 'canceled_or_unavailable') AS canceled,
               COUNT(*) FILTER (WHERE d.delivery_outcome = 'unknown') AS unknown,
               PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY d.days_to_deliver)
                   FILTER (WHERE {known} AND NOT d.has_date_issue) AS median_days,
               AVG(d.delay_days) FILTER (WHERE d.delivery_outcome = 'late') AS avg_days_late,
               COUNT(*) FILTER (WHERE d.handoff_status = 'late') AS handoff_late,
               COUNT(*) FILTER (WHERE d.handoff_status <> 'unknown') AS handoff_checked,
               COUNT(*) FILTER (WHERE d.handoff_status = 'late' AND d.delivery_outcome = 'late') AS late_after_late_handoff,
               COUNT(*) FILTER (WHERE d.handoff_status = 'late' AND {known}) AS known_after_late_handoff,
               COUNT(*) FILTER (WHERE d.handoff_status = 'on_time' AND d.delivery_outcome = 'late') AS late_after_on_time_handoff,
               COUNT(*) FILTER (WHERE d.handoff_status = 'on_time' AND {known}) AS known_after_on_time_handoff
        FROM order_delivery d WHERE {condition}
    """, params)
    monthly = run_query(f"""
        SELECT d.purchase_month AS month, COUNT(*) AS known,
               COUNT(*) FILTER (WHERE d.delivery_outcome = 'late') AS late
        FROM order_delivery d
        WHERE {known} AND d.purchase_month BETWEEN :first_month AND :last_month AND {condition}
        GROUP BY 1 ORDER BY 1
    """, {**params, "first_month": TREND_MONTHS[0], "last_month": TREND_MONTHS[1]})
    severity = run_query(f"""
        SELECT d.delay_bucket AS bucket, COUNT(*) AS orders,
               COUNT(r.review_score) AS reviewed, AVG(r.review_score) AS avg_score
        FROM order_delivery d LEFT JOIN order_reviews r USING (order_id)
        WHERE {known} AND {condition}
        GROUP BY 1
        ORDER BY CASE d.delay_bucket WHEN 'On time / early' THEN 0 WHEN '1-3 days late' THEN 1
                                     WHEN '4-7 days late' THEN 2 ELSE 3 END
    """, params)
    states = run_query(f"""
        SELECT c.customer_state AS state, COUNT(*) AS known,
               COUNT(*) FILTER (WHERE d.delivery_outcome = 'late') AS late,
               PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY d.days_to_deliver)
                   FILTER (WHERE NOT d.has_date_issue) AS median_days
        FROM order_delivery d JOIN orders o USING (order_id) JOIN customers c USING (customer_id)
        WHERE {known} AND {condition}
        GROUP BY 1 ORDER BY 1
    """, params)
    return {"summary": records(summary)[0], "monthly": records(monthly), "severity": records(severity),
            "states": records(states), "trend_months": TREND_MONTHS}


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



app.include_router(complaints_router)


# Vite serves the UI during development. Render serves its production build here.
frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="dashboard")
