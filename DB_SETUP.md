# Database setup (Stage 1)

```bash
pip install -r requirements.txt
copy .env.example .env          # Windows  (cp on Mac/Linux) then edit the password
docker compose up -d            # starts PostgreSQL 16
python -m src.db.connection     # prints the PG version if connection works
python -m src.data.load_postgres   # creates schema + loads data/processed/*.csv
python -m src.data.validate_db        # row counts, key integrity, join safety
pytest tests/test_data_quality.py
```

Without Docker: install PostgreSQL locally, create a DB/user matching `.env`, then run the same python commands.
Reload data only: `python -m src.data.load_postgres --no-schema`
Run every command from the repo root (the folder that contains `src/`).

## Updating an existing Stage 1 database

Run the default loader once against the local project database to recreate its tables
and views from the prepared CSVs. This replaces the existing project tables and drops
objects that depend on them. Back up any custom data or dependent views first.
Schema recreation and all nine CSV imports commit together. A failed import rolls
back the whole operation. Use `--no-schema` for later data-only reloads.

## Dashboard handoff

Use `SELECT * FROM dashboard_kpis` for the six cards. The late-delivery rate is
a fraction (multiply by 100 for display). The monthly chart uses January 2017
through August 2018; the cards use the full dataset. See
`src/analytics/queries.sql` for chart queries. Run
`python -m pytest tests/test_data_quality.py` with PostgreSQL running and loaded
to check database integrity and compare all six SQL cards with the Pandas metrics.
