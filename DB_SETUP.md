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
