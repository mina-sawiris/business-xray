"""Post-load validation: row counts, key integrity, join safety.

    python -m src.data.validate_db
Exit code 1 if any check FAILS (warnings do not fail).
"""
import csv
import sys

from src.data.load_postgres import LOAD_ORDER, PROCESSED
from src.db.connection import run_query


def _scalar(sql: str):
    return run_query(sql).iloc[0, 0]


def _csv_rows(path) -> int:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def run_checks() -> list[tuple[str, str, str]]:
    """Return a list of (status, name, detail); status is PASS / FAIL / WARN."""
    out = []

    def add(status, name, detail=""):
        out.append((status, name, detail))

    # 1. Row counts: DB vs CSV
    for table, fname in LOAD_ORDER:
        db_n, csv_n = int(_scalar(f"SELECT COUNT(*) FROM {table}")), _csv_rows(PROCESSED / fname)
        add("PASS" if db_n == csv_n else "FAIL", f"row count {table}", f"db={db_n:,} csv={csv_n:,}")

    # 2. Orphan foreign keys (constraints should already guarantee 0)
    orphans = {
        "products -> categories": "SELECT COUNT(*) FROM products p LEFT JOIN product_category_translation t USING(product_category_name) WHERE t.product_category_name IS NULL",
        "orders -> customers": "SELECT COUNT(*) FROM orders o LEFT JOIN customers c USING(customer_id) WHERE c.customer_id IS NULL",
        "items -> orders": "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL",
        "items -> products": "SELECT COUNT(*) FROM order_items i LEFT JOIN products p USING(product_id) WHERE p.product_id IS NULL",
        "items -> sellers": "SELECT COUNT(*) FROM order_items i LEFT JOIN sellers s USING(seller_id) WHERE s.seller_id IS NULL",
        "payments -> orders": "SELECT COUNT(*) FROM order_payments p LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL",
        "reviews -> orders": "SELECT COUNT(*) FROM order_reviews r LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL",
    }
    for name, sql in orphans.items():
        n = int(_scalar(sql))
        add("PASS" if n == 0 else "FAIL", f"orphans {name}", f"{n} orphan rows")

    # 3. Join fan-out safety: one review per order?
    dup = int(_scalar("SELECT COUNT(*) FROM (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1) t"))
    add("PASS" if dup == 0 else "FAIL", "one review per order",
        f"{dup} orders have >1 review (aggregate reviews per order before joining)")

    # 4. Joining items to orders must not change the sum of prices
    a = _scalar("SELECT COALESCE(SUM(price),0) FROM order_items")
    b = _scalar("SELECT COALESCE(SUM(i.price),0) FROM orders o JOIN order_items i USING(order_id)")
    add("PASS" if a == b else "FAIL", "gross item value stable after join", f"{a} vs {b}")

    # 5. Value sanity
    neg = int(_scalar("SELECT COUNT(*) FROM order_items WHERE price < 0 OR freight_value < 0"))
    add("PASS" if neg == 0 else "FAIL", "no negative price/freight", f"{neg} rows")
    bad_score = int(_scalar("SELECT COUNT(*) FROM order_reviews WHERE review_score NOT BETWEEN 1 AND 5"))
    add("PASS" if bad_score == 0 else "FAIL", "review_score in 1..5", f"{bad_score} rows")

    # 6. Informational
    no_items = int(_scalar("SELECT COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id=o.order_id)"))
    add("WARN" if no_items else "PASS", "orders without items", f"{no_items} orders (usually canceled/unavailable)")
    ts = int(_scalar("SELECT COUNT(*) FROM orders WHERE has_timestamp_issue"))
    add("WARN" if ts else "PASS", "orders flagged with timestamp issues", f"{ts} orders")

    return out


def main() -> int:
    results = run_checks()
    for status, name, detail in results:
        print(f"[{status}] {name:<42} {detail}")
    fails = sum(1 for s, _, _ in results if s == "FAIL")
    print(f"\n{len(results)} checks, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
