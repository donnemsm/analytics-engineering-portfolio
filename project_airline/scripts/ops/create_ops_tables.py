from pathlib import Path
import duckdb

db_path = (
    Path(__file__).resolve().parents[2]
    / "db"
    / "airline_ops.db"
)

conn = duckdb.connect(str(db_path))

conn.execute("""
CREATE SCHEMA IF NOT EXISTS ops;
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS ops.ingestion_runs (
    run_id BIGINT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR,
    rows_received INTEGER,
    duration_seconds DOUBLE,
    error_message VARCHAR
);
""")

print("Ops tables created successfully.")

conn.close()