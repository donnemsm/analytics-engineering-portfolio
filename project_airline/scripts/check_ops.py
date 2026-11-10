from pathlib import Path
import duckdb

db_path = Path("db/airline_ops.db")

conn = duckdb.connect(str(db_path))

result = conn.execute("""
SELECT *
FROM ops.ingestion_runs
""").fetchall()

print(result)

conn.close()