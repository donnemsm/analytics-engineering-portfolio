from pathlib import Path
import duckdb

db_path = Path("db/airline_ops.db")
conn = duckdb.connect(str(db_path))


def get_row_count(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM live_flight_states
    """).fetchone()[0]


def get_null_count(conn, column_name):
    query = f"""
        SELECT COUNT(*)
        FROM live_flight_states
        WHERE {column_name} IS NULL
    """
    return conn.execute(query).fetchone()[0]


total_rows = get_row_count(conn)

critical_fields = [
    "icao24",
    "ingested_at"
]

important_fields = [
    "callsign",
    "latitude",
    "longitude",
    "velocity"
]

optional_fields = [
    "time_position",
    "baro_altitude",
    "vertical_rate"
]

print("\n" + "=" * 40)
print("PROJECT AIRLINE NULL QUALITY REPORT")
print("=" * 40)

overall_status = "PASS"

print("\nCRITICAL FIELDS")
print("-" * 20)

for column in critical_fields:

    null_count = get_null_count(conn, column)

    if null_count == 0:
        status = "PASS"
    else:
        status = "FAIL"
        overall_status = "FAIL"

    print(f"\n{column}")
    print(f"Nulls: {null_count}")
    print(f"Status: {status}")

print("\nIMPORTANT FIELDS")
print("-" * 20)

for column in important_fields:

    null_count = get_null_count(conn, column)

    null_pct = round(
        (null_count / total_rows) * 100,
        2
    )

    if null_pct <= 5:
        status = "PASS"
    else:
        status = "WARNING"

    print(f"\n{column}")
    print(f"Nulls: {null_count}")
    print(f"Null Rate: {null_pct}%")
    print(f"Status: {status}")

print("\nOPTIONAL FIELDS")
print("-" * 20)

for column in optional_fields:

    null_count = get_null_count(conn, column)

    null_pct = round(
        (null_count / total_rows) * 100,
        2
    )

    print(f"\n{column}")
    print(f"Nulls: {null_count}")
    print(f"Null Rate: {null_pct}%")
    print("Status: INFORMATIONAL")

print("\n" + "=" * 40)
print(f"NULL QUALITY STATUS: {overall_status}")
print("=" * 40)