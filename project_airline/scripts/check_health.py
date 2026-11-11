from pathlib import Path
import duckdb

db_path = Path("db/airline_ops.db")

conn = duckdb.connect(str(db_path))

# Total Runs
total_runs = conn.execute("""
SELECT COUNT(*)
FROM ops.ingestion_runs
""").fetchone()[0]

# Successful Runs
successful_runs = conn.execute("""
SELECT COUNT(*)
FROM ops.ingestion_runs
WHERE status = 'SUCCESS'
""").fetchone()[0]

# Failed Runs
failed_runs = conn.execute("""
SELECT COUNT(*)
FROM ops.ingestion_runs
WHERE status = 'FAILED'
""").fetchone()[0]

print("\nINGESTION HEALTH REPORT")
print("-" * 30)
print(f"Total Runs:      {total_runs}")
print(f"Successful Runs: {successful_runs}")
print(f"Failed Runs:     {failed_runs}")


status_counts = conn.execute("""
SELECT status, COUNT(*)
FROM ops.ingestion_runs
GROUP BY status
ORDER BY status
""").fetchall()

print("\nSTATUS BREAKDOWN")
print("-" * 30)

for status, count in status_counts:
    print(f"{status}: {count}")


success_rate = conn.execute("""
SELECT ROUND(
    100.0 *
    SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END)
    / COUNT(*),
    2
)
FROM ops.ingestion_runs
""").fetchone()[0]

print(f"\nSuccess Rate: {success_rate}%")

avg_runtime = conn.execute("""
SELECT ROUND(AVG(duration_seconds), 2)
FROM ops.ingestion_runs
WHERE status = 'SUCCESS'
""").fetchone()[0]

print(f"Average Runtime: {avg_runtime} sec")

avg_rows = conn.execute("""
SELECT ROUND(AVG(rows_received), 2)
FROM ops.ingestion_runs
WHERE status = 'SUCCESS'
""").fetchone()[0]

print(f"Average Rows Received: {avg_rows}")

latest_success = conn.execute("""
SELECT
    run_id,
    completed_at,
    rows_received,
    duration_seconds
FROM ops.ingestion_runs
WHERE status = 'SUCCESS'
ORDER BY completed_at DESC
LIMIT 1
""").fetchone()

print("\nLATEST SUCCESS")
print("-" * 30)
print(f"Run ID: {latest_success[0]}")
print(f"Completed At: {latest_success[1]}")
print(f"Rows Received: {latest_success[2]}")
print(f"Duration: {latest_success[3]} sec")

latest_failure = conn.execute("""
SELECT
    run_id,
    completed_at,
    error_message
FROM ops.ingestion_runs
WHERE status = 'FAILED'
ORDER BY completed_at DESC
LIMIT 1
""").fetchone()

print("\nLATEST FAILURE")
print("-" * 30)

if latest_failure:
    print(f"Run ID: {latest_failure[0]}")
    print(f"Completed At: {latest_failure[1]}")
    print(f"Error: {latest_failure[2]}")
else:
    print("No failures recorded.")


conn.close()