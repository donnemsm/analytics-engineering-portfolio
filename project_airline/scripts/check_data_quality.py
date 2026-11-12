from pathlib import Path
from datetime import datetime
import duckdb

db_path = Path("db/airline_ops.db")
conn = duckdb.connect(str(db_path))


def get_total_rows(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM live_flight_states
    """).fetchone()[0]


def get_latest_ingestion(conn):
    return conn.execute("""
        SELECT MAX(ingested_at)
        FROM live_flight_states
    """).fetchone()[0]


def get_null_count(conn, column_name):
    query = f"""
        SELECT COUNT(*)
        FROM live_flight_states
        WHERE {column_name} IS NULL
    """
    return conn.execute(query).fetchone()[0]


def get_duplicate_rows(conn):
    total_rows = conn.execute("""
        SELECT COUNT(*)
        FROM live_flight_states
    """).fetchone()[0]

    unique_rows = conn.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT
                icao24,
                ingested_at
            FROM live_flight_states
        )
    """).fetchone()[0]

    return total_rows - unique_rows


#
# Freshness
#

latest_record = get_latest_ingestion(conn)
current_time = datetime.now()
data_age = current_time - latest_record

if data_age.total_seconds() < 3600:
    freshness_status = "PASS"
elif data_age.total_seconds() < 7200:
    freshness_status = "WARNING"
else:
    freshness_status = "FAIL"

#
# Null Quality
#

critical_fields = ["icao24", "ingested_at"]

null_status = "PASS"

for column in critical_fields:
    if get_null_count(conn, column) > 0:
        null_status = "FAIL"

#
# Duplicate Quality
#

duplicate_rows = get_duplicate_rows(conn)

if duplicate_rows == 0:
    duplicate_status = "PASS"
else:
    duplicate_status = "FAIL"

#
# Overall Status
#

statuses = [
    freshness_status,
    null_status,
    duplicate_status
]

if "FAIL" in statuses:
    overall_status = "FAIL"
elif "WARNING" in statuses:
    overall_status = "WARNING"
else:
    overall_status = "PASS"

#
# Dashboard
#

print("\n" + "=" * 40)
print("PROJECT AIRLINE DATA QUALITY DASHBOARD")
print("=" * 40)

print("\nData Profile")
print("-" * 20)
print(f"Rows: {get_total_rows(conn):,}")

print("\nFreshness")
print("-" * 20)
print(f"Status: {freshness_status}")
print(f"Data Age: {data_age}")

print("\nNull Quality")
print("-" * 20)
print(f"Status: {null_status}")

print("\nDuplicate Quality")
print("-" * 20)
print(f"Status: {duplicate_status}")
print(f"Duplicate Rows: {duplicate_rows}")

print("\nCandidate Key")
print("-" * 20)
print("(icao24, ingested_at)")

print("\nOverall Data Quality")
print("-" * 20)
print(f"Status: {overall_status}")

print("\n" + "=" * 40)
print("END OF DASHBOARD")
print("=" * 40)

conn.close()