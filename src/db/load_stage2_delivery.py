from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from src.db.connection import get_engine

ROOT = Path(__file__).resolve().parents[2]
CSV_DIR = ROOT / "data" / "stage2" / "delivery"

DDL = """
CREATE TABLE IF NOT EXISTS order_delivery (
    order_id                              TEXT PRIMARY KEY REFERENCES orders(order_id),
    order_status                          TEXT NOT NULL,
    purchase_month                        CHAR(7),
    order_purchase_timestamp              TIMESTAMP,
    order_delivered_carrier_date          TIMESTAMP,
    order_delivered_customer_date         TIMESTAMP,
    order_estimated_delivery_date         TIMESTAMP,
    delivery_outcome                      TEXT NOT NULL CHECK (delivery_outcome IN ('on_time', 'late', 'unknown')),
    delivery_unknown_reason               TEXT,
    delay_days                            INTEGER,
    delay_bucket                          TEXT,
    days_to_deliver                       NUMERIC(8, 2),
    n_sellers                             SMALLINT NOT NULL,
    shipping_limit_date                   TIMESTAMP,
    handoff_status                        TEXT NOT NULL CHECK (handoff_status IN ('on_time', 'late', 'unknown')),
    handoff_unknown_reason                TEXT,
    handoff_delay_days                    NUMERIC(8, 2),
    flag_delivered_no_customer_date       BOOLEAN NOT NULL,
    flag_delivered_no_carrier_date        BOOLEAN NOT NULL,
    flag_not_delivered_has_customer_date  BOOLEAN NOT NULL,
    flag_delivery_before_carrier          BOOLEAN NOT NULL,
    flag_carrier_before_approval          BOOLEAN NOT NULL,
    flag_carrier_before_purchase          BOOLEAN NOT NULL,
    flag_delivery_before_approval         BOOLEAN NOT NULL,
    flag_deadline_outlier                 BOOLEAN NOT NULL,
    has_date_issue                        BOOLEAN NOT NULL,
    date_issues                           TEXT
);

CREATE INDEX IF NOT EXISTS idx_order_delivery_outcome ON order_delivery(delivery_outcome);
CREATE INDEX IF NOT EXISTS idx_order_delivery_month   ON order_delivery(purchase_month);

CREATE TABLE IF NOT EXISTS delivery_summary (
    section      TEXT NOT NULL,
    metric       TEXT NOT NULL,
    orders       INTEGER NOT NULL,
    denominator  INTEGER NOT NULL,
    share        DOUBLE PRECISION,
    definition   TEXT,
    PRIMARY KEY (section, metric)
);
"""


def read_header(path: Path) -> list[str]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def copy_csv(cur, table: str, path: Path) -> None:
    columns = ", ".join(f'"{c}"' for c in read_header(path))
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        cur.copy_expert(f"COPY {table} ({columns}) FROM STDIN WITH (FORMAT csv, HEADER true)", f)


def upsert_order_delivery(cur, path: Path) -> None:
    header = read_header(path)
    columns = ", ".join(f'"{c}"' for c in header)
    updates = ", ".join(f'"{c}" = EXCLUDED."{c}"' for c in header if c != "order_id")
    cur.execute("CREATE TEMP TABLE stage_order_delivery (LIKE order_delivery) ON COMMIT DROP")
    copy_csv(cur, "stage_order_delivery", path)
    cur.execute(
        f"INSERT INTO order_delivery ({columns}) SELECT {columns} FROM stage_order_delivery "
        f"ON CONFLICT (order_id) DO UPDATE SET {updates}"
    )


def csv_rows(path: Path) -> int:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Load Stage 2 delivery results into PostgreSQL")
    ap.add_argument("--csv-dir", default=str(CSV_DIR), help="folder with order_delivery.csv and delivery_summary.csv")
    args = ap.parse_args(argv)

    csv_dir = Path(args.csv_dir)
    order_csv = csv_dir / "order_delivery.csv"
    summary_csv = csv_dir / "delivery_summary.csv"
    missing = [p.name for p in (order_csv, summary_csv) if not p.exists()]
    if missing:
        print(f"Missing files in {csv_dir}: {missing}. Run src.analytics.stage2.analyze_delivery first.")
        return 1

    with get_engine().begin() as conn:
        cur = conn.connection.cursor()
        cur.execute(DDL)
        upsert_order_delivery(cur, order_csv)
        cur.execute("DELETE FROM delivery_summary")
        copy_csv(cur, "delivery_summary", summary_csv)

        cur.execute("SELECT COUNT(*), COUNT(DISTINCT order_id) FROM order_delivery")
        n_rows, n_orders = cur.fetchone()
        cur.execute("SELECT COUNT(*) FROM delivery_summary")
        n_summary = cur.fetchone()[0]
        if n_rows != n_orders or n_rows != csv_rows(order_csv):
            raise RuntimeError(
                f"order_delivery has {n_rows} rows for {n_orders} orders; CSV has {csv_rows(order_csv)}"
            )

    print(f"  order_delivery    {n_rows:>9,} rows ({n_orders:,} distinct orders)")
    print(f"  delivery_summary  {n_summary:>9,} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
