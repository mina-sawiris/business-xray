"""Run: python -m src.agent.text_to_sql.check_access"""
from .db import connect
from .schema_context import ALLOWED_TABLES, live_columns


def main():
    columns = live_columns()
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_user")
            print("Connected as:", cur.fetchone()[0])
            for table in sorted(ALLOWED_TABLES):
                if table not in columns:
                    print(f"  NOT VISIBLE  {table}")
                    continue
                cur.execute(
                    "SELECT has_table_privilege(%s, 'INSERT, UPDATE, DELETE, TRUNCATE')",
                    (f"public.{table}",),
                )
                warning = "  <-- HAS WRITE ACCESS, tell Mina" if cur.fetchone()[0] else ""
                print(f"  OK           {table}: {', '.join(columns[table])}{warning}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
