"""Load a review-level CSV export into the existing Business X-Ray Neon database.

Run src/db/complaint_topics.sql in the database first (it creates complaint_topics).

python -m pip install "psycopg[binary]"
python src/db/load_review_analysis.py data/stage2/topics/reviews_with_problem_id.csv          # Preview
python src/db/load_review_analysis.py data/stage2/topics/reviews_with_problem_id.csv --apply  # Commit
"""
import argparse
import csv
import getpass
import math
import os
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

KEYS = ("order_id", "review_id")
FIELDS = (
    "review_comment_title_en", "review_comment_message_en", "translation_status",
    "source_row", "analysis_status", "problem_id", "topic_probability",
)
COLUMNS = KEYS + FIELDS
STAGING = """
    CREATE TEMP TABLE review_import (
        order_id text PRIMARY KEY,
        review_id text NOT NULL,
        review_comment_title_en text,
        review_comment_message_en text,
        translation_status text,
        source_row integer CHECK (source_row >= 0),
        analysis_status text,
        problem_id integer,
        topic_probability double precision CHECK (topic_probability BETWEEN 0 AND 1)
    ) ON COMMIT DROP
"""


def integer_value(value):
    if value is None:
        return None
    number = Decimal(value)
    if not number.is_finite() or number != number.to_integral_value():
        raise ValueError("expected a whole number")
    if not -2147483648 <= number <= 2147483647:
        raise ValueError("integer is outside the PostgreSQL integer range")
    return int(number)


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        first_line = stream.readline()
        stream.seek(0)
        delimiter = max((",", ";", "\t"), key=first_line.count)
        reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
        headers = [name.strip() for name in (reader.fieldnames or [])]
        missing = set(COLUMNS).difference(headers)
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
        if len(headers) != len(set(headers)):
            raise ValueError("The CSV contains duplicate column names.")
        reader.fieldnames = headers
        for record in reader:
            try:
                if None in record or any(record[name] is None for name in COLUMNS):
                    raise ValueError("wrong number of fields")
                values = {name: record[name] if record[name].strip() else None for name in COLUMNS}
                for name in KEYS:
                    if values[name] is None:
                        raise ValueError(f"missing {name}")
                    values[name] = values[name].strip()
                for field in ("source_row", "problem_id"):
                    try:
                        values[field] = integer_value(values[field])
                    except (InvalidOperation, ValueError) as exc:
                        raise ValueError(f"invalid {field}") from exc
                if values["source_row"] is not None and values["source_row"] < 0:
                    raise ValueError("source_row must be zero or greater")
                if values["topic_probability"] is not None:
                    probability = float(values["topic_probability"])
                    if not math.isfinite(probability) or not 0 <= probability <= 1:
                        raise ValueError("topic_probability must be between 0 and 1")
                    values["topic_probability"] = probability
                yield tuple(values[name] for name in COLUMNS)
            except ValueError as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc


def load(cursor, path, apply):
    cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
    cursor.execute(STAGING)
    count = 0
    with cursor.copy(f"COPY review_import ({', '.join(COLUMNS)}) FROM STDIN") as writer:
        for row in csv_rows(path):
            writer.write_row(row)
            count += 1
    if not count:
        raise ValueError("The CSV has a header but no review records.")
    cursor.execute("ANALYZE review_import")
    cursor.execute("""
        SELECT s.order_id, s.review_id
        FROM review_import s
        LEFT JOIN public.order_reviews r
          ON r.order_id = s.order_id AND r.review_id = s.review_id
        WHERE r.order_id IS NULL
        LIMIT 1
    """)
    mismatch = cursor.fetchone()
    if mismatch:
        raise ValueError(f"No matching order_id and review_id in Neon: {mismatch}")
    cursor.execute("""
        SELECT DISTINCT s.problem_id FROM review_import s
        LEFT JOIN public.complaint_topics t ON t.problem_id = s.problem_id
        WHERE s.problem_id IS NOT NULL AND t.problem_id IS NULL
        ORDER BY s.problem_id
    """)
    unknown = [r[0] for r in cursor.fetchall()]
    if unknown:
        raise ValueError(f"Topic IDs missing from public.complaint_topics: {unknown}")
    cursor.execute("""
        SELECT count(problem_id), count(*) FILTER (WHERE problem_id = -1)
        FROM review_import
    """)
    analyzed, unclassified = cursor.fetchone()
    print(f"Matched reviews: {count:,} | With topic ID (including -1): {analyzed:,}"
          f" | Unclassified (-1): {unclassified:,} | No topic ID: {count - analyzed:,}")

    # Both lists come from the fixed FIELDS tuple, never from CSV headers.
    target = ", ".join("r." + field for field in FIELDS)
    source = ", ".join("s." + field for field in FIELDS)
    condition = f"""r.order_id = s.order_id AND r.review_id = s.review_id
                    AND ({target}) IS DISTINCT FROM ({source})"""
    if apply:
        cursor.execute(f"""UPDATE public.order_reviews AS r
                           SET ({', '.join(FIELDS)}) = ({source})
                           FROM review_import AS s WHERE {condition}""")
        return cursor.rowcount
    cursor.execute(f"""SELECT count(*) FROM public.order_reviews AS r
                       JOIN review_import AS s ON {condition}""")
    return cursor.fetchone()[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_file", type=Path, help="Path to the review-level UTF-8 CSV")
    parser.add_argument("--apply", action="store_true", help="Commit changes (default: preview)")
    args = parser.parse_args()
    if not args.csv_file.is_file():
        parser.error(f"File not found: {args.csv_file}")
    try:
        import psycopg
    except ImportError:
        parser.exit(1, 'Install the driver with: python -m pip install "psycopg[binary]"\n')
    dsn = os.environ.get("DATABASE_URL") or getpass.getpass("Paste your Neon connection string (hidden): ")
    if not dsn.strip():
        parser.error("A Neon connection string is required.")
    try:
        with psycopg.connect(dsn.strip(), connect_timeout=20) as conn:
            with conn.cursor() as cursor:
                changed = load(cursor, args.csv_file, args.apply)
        print(f"Committed: {changed:,} reviews updated." if args.apply
              else f"Preview: {changed:,} reviews would change. Run again with --apply to commit.")
    except (psycopg.Error, OSError, ValueError, csv.Error) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
