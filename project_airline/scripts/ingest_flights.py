from datetime import datetime, timezone
from pathlib import Path
import duckdb
import requests
from ops.run_helpers import generate_run_id

OPENSKY_LIVE_URL = "https://opensky-network.org/api/states/all"
REQUEST_HEADERS = {"User-Agent": "ProjectAirline-AnalyticsPipeline/1.0"}


def ingest_data() -> bool:
  run_id = generate_run_id()
  start_time = datetime.now(timezone.utc)
  print(f"Run ID: {run_id}")

  db_path = Path(__file__).resolve().parent.parent / "db" / "airline_ops.db"
  db_path.parent.mkdir(parents=True, exist_ok=True)
  conn = duckdb.connect(str(db_path))

  try:
    conn.execute(
        """
            INSERT INTO ops.ingestion_runs (
                run_id,
                started_at,
                status
            )
            VALUES (?, ?, ?)
            """,
        [run_id, start_time, "RUNNING"],
    )

    conn.execute("""
            CREATE TABLE IF NOT EXISTS live_flight_states (
                icao24 VARCHAR,
                callsign VARCHAR,
                origin_country VARCHAR,
                time_position BIGINT,
                last_contact BIGINT,
                longitude DOUBLE,
                latitude DOUBLE,
                baro_altitude DOUBLE,
                on_ground BOOLEAN,
                velocity DOUBLE,
                true_track DOUBLE,
                vertical_rate DOUBLE,
                ingested_at TIMESTAMP
            );
        """)

    print(
        f"[{datetime.now(timezone.utc)}] Executing live ingestion worker:"
        " connecting to OpenSky..."
    )

    response = requests.get(
        OPENSKY_LIVE_URL, headers=REQUEST_HEADERS, timeout=30
    )

    if response.status_code == 200:
      data = response.json()
      states = data.get("states", [])
      ingested_at = datetime.now(timezone.utc)

      if not states:
        end_time = datetime.now(timezone.utc)
        conn.execute(
            """
                    UPDATE ops.ingestion_runs
                    SET
                        completed_at = ?,
                        status = ?,
                        error_message = ?
                    WHERE run_id = ?
                    """,
            [end_time, "FAILED", "No states returned", run_id],
        )
        print("API returned 0 active states.")
        return False

      rows = []
      for s in states:
        rows.append((
            s[0],  # icao24
            s[1].strip() if s[1] else None,  # callsign
            s[2],  # origin_country
            s[3],  # time_position
            s[4],  # last_contact
            s[5],  # longitude
            s[6],  # latitude
            s[7],  # baro_altitude
            s[8],  # on_ground
            s[9],  # velocity
            s[10],  # true_track
            s[11],  # vertical_rate
            ingested_at,
        ))

      conn.executemany(
          """
                INSERT INTO live_flight_states VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
          rows,
      )

      end_time = datetime.now(timezone.utc)
      duration = (end_time - start_time).total_seconds()

      conn.execute(
          """
                UPDATE ops.ingestion_runs
                SET
                    completed_at = ?,
                    status = ?,
                    rows_received = ?,
                    duration_seconds = ?
                WHERE run_id = ?
                """,
          [end_time, "SUCCESS", len(rows), duration, run_id],
      )

      print(
          f"Successfully ingested {len(rows)} real aircraft vectors into"
          " live_flight_states."
      )
      return True

    else:
      end_time = datetime.now(timezone.utc)
      conn.execute(
          """
                UPDATE ops.ingestion_runs
                SET
                    completed_at = ?,
                    status = ?,
                    error_message = ?
                WHERE run_id = ?
                """,
          [end_time, "FAILED", f"HTTP {response.status_code}", run_id],
      )
      print(f"API Error {response.status_code}: {response.text}")
      return False

  except Exception as e:
    end_time = datetime.now(timezone.utc)
    conn.execute(
        """
            UPDATE ops.ingestion_runs
            SET
                completed_at = ?,
                status = ?,
                error_message = ?
            WHERE run_id = ?
            """,
        [end_time, "FAILED", str(e), run_id],
    )
    print(f"Ingestion failed with exception: {e}")
    return False

  finally:
    conn.close()


if __name__ == "__main__":
  ingest_data()
