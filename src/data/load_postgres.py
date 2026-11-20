"""Load cleaned CSVs (data/processed) into PostgreSQL.

Run from the repo root:
    python -m src.data.load_postgres            # recreate schema + load
    python -m src.data.load_postgres --no-schema  # only reload data (truncate first)
"""
import argparse
import csv
import sys
from pathlib import Path

from src.db.connection import get_psycopg_connection

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
SCHEMA = ROOT / "src" / "db" / "schema.sql"

# Parents before children (foreign keys)
LOAD_ORDER = [
    ("geolocation", "geolocation.csv"),
    ("product_category_translation", "product_category_translation.csv"),
    ("customers", "customers.csv"),
    ("sellers", "sellers.csv"),
    ("products", "products.csv"),
    ("orders", "orders.csv"),
    ("order_items", "order_items.csv"),
    ("order_payments", "order_payments.csv"),
    ("order_reviews", "order_reviews.csv"),
]


def load_table(cur, table: str, csv_path: Path) -> int:
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f))
    cols = ", ".join(f'"{c}"' for c in header)
    sql = f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true)"
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        cur.copy_expert(sql, f)
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    return cur.fetchone()[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-schema", action="store_true",
                    help="keep existing tables, only truncate and reload data")
    args = ap.parse_args()

    missing = [f for _, f in LOAD_ORDER if not (PROCESSED / f).exists()]
    if missing:
        print(f"Missing files in {PROCESSED}: {missing}")
        return 1

    conn = get_psycopg_connection()
    try:
        with conn, conn.cursor() as cur:  # one transaction: all or nothing
            if args.no_schema:
                names = ", ".join(t for t, _ in LOAD_ORDER)
                cur.execute(f"TRUNCATE {names} CASCADE")
            else:
                print("Creating schema ...")
                cur.execute(SCHEMA.read_text(encoding="utf-8"))
            for table, fname in LOAD_ORDER:
                n = load_table(cur, table, PROCESSED / fname)
                print(f"  {table:<30} {n:>9,} rows")
    finally:
        conn.close()
    print("Done. Now run: python -m src.data.validate_db")
    return 0


if __name__ == "__main__":
    sys.exit(main())
