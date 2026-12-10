from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

from stage3.delivery_service import get_delivery_breakdowns, get_delivery_kpis
from stage3.web_search_tool import search_web

app = FastAPI(title="Business X-Ray")


@app.get("/api/delivery/summary")
def delivery_summary(
    outcome: str | None = None,
    delay_bucket: str | None = None,
    handoff_status: str | None = None,
    exclude_date_issues: bool = False,
):
    return get_delivery_kpis(
        outcome=outcome,
        delay_bucket=delay_bucket,
        handoff_status=handoff_status,
        exclude_date_issues=exclude_date_issues,
    )


@app.get("/api/delivery/breakdowns")
def delivery_breakdowns(exclude_date_issues: bool = False):
    return get_delivery_breakdowns(exclude_date_issues=exclude_date_issues)


@app.get("/api/delivery/web-search")
def delivery_web_search(
    q: str = Query(..., min_length=2, max_length=200),
    max_results: int = Query(5, ge=1, le=10),
):
    return search_web(query=q, max_results=max_results)


frontend_dist = Path(__file__).resolve().parent / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="dashboard")