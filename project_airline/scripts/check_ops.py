from pathlib import Path
import duckdb

db_path = Path("db/airline_ops.db")

conn = duckdb.connect(str(db_path))

rows = conn.execute("""
SELECT *
FROM ops.ingestion_runs
""").fetchall()

for row in rows:
    print(row)

conn.close()