from pathlib import Path
import sys
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "airline_ops.db"


def validate_silver() -> bool:
  conn = duckdb.connect(str(DB_PATH), read_only=True)
  try:
    checks = {
        "non_empty_table": """
                SELECT CASE WHEN COUNT(*) = 0 THEN 1 ELSE 0 END
                FROM silver_flight_density_30min
            """,
        "no_null_keys_or_metrics": """
                SELECT COUNT(*) FROM silver_flight_density_30min
                WHERE observation_window IS NULL
                   OR lat_grid IS NULL
                   OR lon_grid IS NULL
                   OR aircraft_count IS NULL
            """,
        "positive_aircraft_count": """
                SELECT COUNT(*) FROM silver_flight_density_30min
                WHERE aircraft_count <= 0
            """,
        "unique_grain_keys": """
                SELECT COUNT(*) FROM (
                    SELECT observation_window, lat_grid, lon_grid
                    FROM silver_flight_density_30min
                    GROUP BY 1, 2, 3
                    HAVING COUNT(*) > 1
                )
            """,
        "valid_coordinate_bounds": """
                SELECT COUNT(*) FROM silver_flight_density_30min
                WHERE lat_grid NOT BETWEEN -90 AND 90
                   OR lon_grid NOT BETWEEN -180 AND 180
            """,
    }

    failed = False
    for name, query in checks.items():
      (violations,) = conn.execute(query).fetchone()
      status = "PASS" if violations == 0 else f"FAIL ({violations} violations)"
      print(f"[DQ CHECK] {name:<28} -> {status}")
      if violations > 0:
        failed = True

    return not failed
  finally:
    conn.close()


if __name__ == "__main__":
  if not validate_silver():
    print("\nSilver DQ validation FAILED.")
    sys.exit(1)
  print("\nAll Silver DQ checks PASSED.")
