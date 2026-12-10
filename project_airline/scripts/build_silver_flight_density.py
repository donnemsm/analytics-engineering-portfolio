import sys
import duckdb

from pathlib import Path
import sys
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "airline_ops.db"
STALE_THRESHOLD_SECONDS = 300  # 5-minute max transponder delay
CLOCK_SKEW_TOLERANCE_SECONDS = -5  # 5-second tolerance for minor clock drift


def build_silver_flight_density(full_refresh: bool = False) -> None:
  DB_PATH.parent.mkdir(parents=True, exist_ok=True)
  conn = duckdb.connect(str(DB_PATH))

  try:
    conn.execute("BEGIN TRANSACTION")

    if full_refresh:
      conn.execute("DROP TABLE IF EXISTS silver_flight_density_30min")

    conn.execute("""
            CREATE TABLE IF NOT EXISTS silver_flight_density_30min (
                observation_window TIMESTAMP,
                lat_grid DOUBLE,
                lon_grid DOUBLE,
                aircraft_count BIGINT
            )
        """)

    # Unpack the 1-element tuple cleanly into a scalar variable
    (max_window,) = conn.execute(
        "SELECT MAX(observation_window) FROM silver_flight_density_30min"
    ).fetchone()

    if max_window is None:
      print("Running FULL historical Silver load...")
      watermark_filter = "1=1"
    else:
      # 30-min lookback buffer safely recalculates boundary windows
      (watermark,) = conn.execute(
          "SELECT CAST(? AS TIMESTAMP) - INTERVAL '30 minutes'",
          [max_window],
      ).fetchone()
      print(f"Running INCREMENTAL Silver load from watermark: {watermark}")

      conn.execute(
          "DELETE FROM silver_flight_density_30min WHERE observation_window >= ?",
          [watermark],
      )
      watermark_filter = (
          "TIME_BUCKET(INTERVAL '30 minutes', TO_TIMESTAMP(time_position)) >= "
          f"TIMESTAMP '{watermark}'"
      )

    conn.execute(f"""
            INSERT INTO silver_flight_density_30min (
                observation_window,
                lat_grid,
                lon_grid,
                aircraft_count
            )
            WITH ranked_snapshots AS (
                SELECT
                    icao24,
                    time_position,
                    latitude,
                    longitude,
                    ingested_at,
                    DENSE_RANK() OVER (
                        PARTITION BY TIME_BUCKET(INTERVAL '30 minutes', ingested_at)
                        ORDER BY ingested_at DESC
                    ) AS snapshot_rank
                FROM live_flight_states
                WHERE
                    on_ground = FALSE
                    AND latitude BETWEEN -90 AND 90
                    AND longitude BETWEEN -180 AND 180
                    AND time_position IS NOT NULL
                    AND ingested_at IS NOT NULL
                    -- Normalize naive Asia/Manila (UTC+8) ingested_at to UTC epoch seconds
                    AND (EPOCH(ingested_at AT TIME ZONE 'Asia/Manila') - time_position)
                        BETWEEN -5 AND 300
                    AND {watermark_filter}
            ),
            valid_observations AS (
                SELECT
                    icao24,
                    TO_TIMESTAMP(time_position) AS position_ts,
                    FLOOR(latitude)  AS lat_grid,
                    FLOOR(longitude) AS lon_grid
                FROM ranked_snapshots
                WHERE snapshot_rank = 1
            )
        SELECT
            TIME_BUCKET(INTERVAL '30 minutes', position_ts) AS observation_window,
            lat_grid,
            lon_grid,
            COUNT(DISTINCT icao24) AS aircraft_count
        FROM valid_observations
        GROUP BY
            observation_window,
            lat_grid,
            lon_grid
        ORDER BY
            observation_window,
            lat_grid,
            lon_grid

        """)

    conn.execute("COMMIT")
    print("Silver build committed successfully.")

  except Exception as e:
    conn.execute("ROLLBACK")
    print(f"Error encountered, rolled back transaction: {e}")
    raise

  finally:
    conn.sql("""
            SELECT 
                COUNT(*) AS total_rows,
                COUNT(DISTINCT observation_window) AS active_windows,
                MIN(observation_window) AS earliest_window,
                MAX(observation_window) AS latest_window
            FROM silver_flight_density_30min
        """).show()
    conn.close()


if __name__ == "__main__":
  is_full_refresh = "--full-refresh" in sys.argv
  build_silver_flight_density(full_refresh=is_full_refresh)
