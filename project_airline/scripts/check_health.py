from pathlib import Path
import duckdb

def get_total_runs(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM ops.ingestion_runs
    """).fetchone()[0]


def get_successful_runs(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM ops.ingestion_runs
        WHERE status = 'SUCCESS'
    """).fetchone()[0]

def get_failed_runs(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM ops.ingestion_runs
        WHERE status = 'FAILE*'
    """).fetchone()[0]

def get_failed_runs(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM ops.ingestion_runs
        WHERE status = 'FAILED'
    """).fetchone()[0]

def get_running_runs(conn):
    return conn.execute("""
        SELECT COUNT(*)
        FROM ops.ingestion_runs
        WHERE status = 'RUNNING'
    """).fetchone()[0]

db_path = Path("db/airline_ops.db")

conn = duckdb.connect(str(db_path))

total_runs = get_total_runs(conn)
successful_runs = get_successful_runs(conn)
failed_runs = get_failed_runs(conn)
running_runs = get_running_runs(conn)

print("\n" + "=" * 40)
print("PROJECT AIRLINE HEALTH REPORT")
print("=" * 40)

print("\nExecution Metrics")
print("-" * 20)

print(f"Total Runs: {total_runs}")
print(f"Successful Runs: {successful_runs}")
print(f"Failed Runs: {failed_runs}")
print(f"Running Runs: {running_runs}")


success_rate = round(
    (successful_runs / total_runs) * 100,
    2
)

print(f"\nSuccess Rate: {success_rate}%")

if success_rate >= 95:
    health_score = "GOOD"
elif success_rate >= 90:
    health_score = "FAIR"
else:
    health_score = "POOR"

print(f"Pipeline Health: {health_score}")


print("\nAlerts")
print("-" * 20)

if running_runs > 0:
    print(f"WARNING: {running_runs} runs still marked RUNNING")

if failed_runs > 0:
    print(f"WARNING: {failed_runs} failed runs detected")

if failed_runs == 0 and running_runs == 0:
    print("No alerts detected.")

