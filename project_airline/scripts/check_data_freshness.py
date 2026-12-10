from pathlib import Path
import duckdb
from datetime import datetime



db_path = Path("db/airline_ops.db")
conn = duckdb.connect(str(db_path))

def get_latest_ingestion(conn):
    return conn.execute("""
        SELECT MAX(ingested_at)
        FROM live_flight_states
    """).fetchone()[0]

latest_record = get_latest_ingestion(conn)

print("\n" + "=" * 40)
print("PROJECT AIRLINE FRESHNESS REPORT")
print("=" * 40)

print("\nDATA FRESHNESS")
print("-" * 20)
print(f"Latest Record: {latest_record}")


current_time = datetime.now()

print(f"Current Time : {current_time}")

data_age = current_time - latest_record

print(f"Data Age     : {data_age}")

if data_age.total_seconds() < 3600:
    freshness_status = "FRESH"

elif data_age.total_seconds() < 7200:
    freshness_status = "WARNING"

else:
    freshness_status = "STALE"

print(f"Freshness Status: {freshness_status}")