from pathlib import Path
import duckdb

db_path = Path("db/airline_ops.db")
conn = duckdb.connect(str(db_path))

def get_row_count(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM live_flight_states
    """).fetchone()[0]

total_rows = get_row_count(conn)

print("\n" + "=" * 40)
print("PROJECT AIRLINE DATA PROFILING REPORT")
print("=" * 40)


def get_column_inventory(conn):
    return conn.execute("""
        SELECT
            column_name,
            data_type
        FROM information_schema.columns
        WHERE table_name = 'live_flight_states'
        ORDER BY ordinal_position
    """).fetchall()

columns = get_column_inventory(conn)

print("\nCOLUMN INVENTORY")
print("-" * 20)

for column in columns:
    print(column)

def get_timestamp_coverage(conn):
    return conn.execute("""
        SELECT
            MIN(ingested_at),
            MAX(ingested_at)
        FROM live_flight_states
    """).fetchone()

coverage = get_timestamp_coverage(conn)

print("\nTIMESTAMP COVERAGE")
print("-" * 20)
print(f"First Record: {coverage[0]}")
print(f"Last Record : {coverage[1]}")

def get_null_count(conn, column_name):
    query = f"""
        SELECT COUNT(*)
        FROM live_flight_states
        WHERE {column_name} IS NULL
    """
    return conn.execute(query).fetchone()[0]

print("\nNULL ANALYSIS")
print("-" * 20)

column_names = [
    "icao24",
    "callsign",
    "origin_country",
    "time_position",
    "last_contact",
    "longitude",
    "latitude",
    "baro_altitude",
    "on_ground",
    "velocity",
    "true_track",
    "vertical_rate",
    "ingested_at"
]

for column in column_names:

    null_count = get_null_count(conn, column)

    null_pct = round(
        (null_count / total_rows) * 100,
        2
    )

    completeness_pct = round(100 - null_pct, 2
    )

    print(f"{column}:")
    print(f"    Nulls: {null_count} ({null_pct}%)")
    print(f"    Completeness: {completeness_pct}%")


def get_distinct_icao24(conn):
    return conn.execute("""
        SELECT COUNT(DISTINCT icao24)
        FROM live_flight_states
    """).fetchone()[0]

distinct_icao24 = get_distinct_icao24(conn)

print("\nCANDIDATE KEY ANALYSIS")
print("-" * 20)
print(f"Total Rows: {total_rows}")
print(f"Distinct ICAO24: {distinct_icao24}")

def get_distinct_icao24_ingested(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT
                icao24,
                ingested_at
            FROM live_flight_states
        )
    """).fetchone()[0]

distinct_icao24_ingested = \
    get_distinct_icao24_ingested(conn)

print(
    f"Distinct ICAO24 + ingested_at: "
    f"{distinct_icao24_ingested}"
)
