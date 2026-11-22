from fastapi import FastAPI
from src.db.connection import run_query

app = FastAPI(title="Business X-Ray")


@app.get("/api/overview")
def get_overview():
    result = run_query("SELECT COUNT(*) AS total_orders FROM orders")
    return {"total_orders": int(result.at[0, "total_orders"])}


@app.get("/api/orders/monthly")
def get_monthly_orders():
    result = run_query("""
        SELECT
            TO_CHAR(order_purchase_timestamp, 'YYYY-MM') AS month,
            COUNT(*) AS total_orders
        FROM orders
        WHERE order_purchase_timestamp IS NOT NULL
        GROUP BY 1
        ORDER BY 1
    """)
    return result.to_dict(orient="records")
