from pathlib import Path
import duckdb

db_path = Path("db/airline_ops.db")
conn = duckdb.connect(str(db_path))


def get_total_rows(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM live_flight_states
    """).fetchone()[0]


def get_unique_candidate_key_rows(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT
                icao24,
                ingested_at
            FROM live_flight_states
        )
    """).fetchone()[0]


total_rows = get_total_rows(conn)
unique_rows = get_unique_candidate_key_rows(conn)

duplicate_rows = total_rows - unique_rows

duplicate_rate = round(
    (duplicate_rows / total_rows) * 100,
    4
)

if duplicate_rows == 0:
    status = "PASS"
else:
    status = "FAIL"

print("\n" + "=" * 40)
print("PROJECT AIRLINE DUPLICATE REPORT")
print("=" * 40)

print("\nDUPLICATE ANALYSIS")
print("-" * 20)

print(f"Total Rows: {total_rows}")
print(f"Unique Rows: {unique_rows}")
print(f"Duplicate Rows: {duplicate_rows}")
print(f"Duplicate Rate: {duplicate_rate}%")

print("\nCANDIDATE KEY")
print("-" * 20)

print("(icao24, ingested_at)")

print("\nSTATUS")
print("-" * 20)

print(f"Duplicate Check: {status}")

print("\n" + "=" * 40)
print("END OF REPORT")
print("=" * 40)