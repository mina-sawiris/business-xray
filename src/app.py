from fastapi import FastAPI
from src.db.connection import run_query

app = FastAPI(title="Business X-Ray")


@app.get("/api/overview")
def get_overview():
    result = run_query("SELECT COUNT(*) AS total_orders FROM orders")
    return {"total_orders": int(result.at[0, "total_orders"])}