from pathlib import Path
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "airline_ops.db"


GOLD_MART_DDL = """
-- Clean up superseded Stage 5 prototype objects if present
DROP TABLE IF EXISTS gold_pipeline_health_sla;
DROP TABLE IF EXISTS gold_data_freshness_status;


-- 1. Airspace Capacity & Surge Monitoring (Materialized Table | Grain: 1 row per 30-min observation_window)
CREATE OR REPLACE TABLE gold_airspace_congestion_30min AS
WITH window_agg AS (
    SELECT
        observation_window,
        SUM(aircraft_count) AS total_active_aircraft,
        COUNT(*) AS active_grid_cells,
        MAX(aircraft_count) AS peak_cell_density,
        ROUND(AVG(aircraft_count), 2) AS avg_cell_density
    FROM silver_flight_density_30min
    GROUP BY observation_window
),
with_baseline AS (
    SELECT
        observation_window,
        total_active_aircraft,
        active_grid_cells,
        peak_cell_density,
        avg_cell_density,
        -- 48 buckets = 24-hour trailing rolling baseline (47 preceding + current row)
        ROUND(
            AVG(total_active_aircraft) OVER (
                ORDER BY observation_window
                ROWS BETWEEN 47 PRECEDING AND CURRENT ROW
            ),
            1
        ) AS rolling_24h_avg_aircraft
    FROM window_agg
)
SELECT
    observation_window,
    total_active_aircraft,
    active_grid_cells,
    peak_cell_density,
    avg_cell_density,
    rolling_24h_avg_aircraft,
    ROUND(
        (total_active_aircraft - rolling_24h_avg_aircraft)
        / NULLIF(rolling_24h_avg_aircraft, 0) * 100,
        1
    ) AS pct_vs_24h_baseline,
    CASE
        WHEN (total_active_aircraft - rolling_24h_avg_aircraft)
             / NULLIF(rolling_24h_avg_aircraft, 0) * 100 > 15.0
        THEN TRUE
        ELSE FALSE
    END AS surge_flag
FROM with_baseline;


-- 2. Air Corridor Hotspots & Congestion Tiers (Materialized Table | Grain: 1 row per 1x1 degree grid cell)
CREATE OR REPLACE TABLE gold_corridor_hotspots AS
WITH cell_stats AS (
    SELECT
        lat_grid,
        lon_grid,
        COUNT(DISTINCT observation_window) AS active_windows,
        SUM(aircraft_count) AS cumulative_aircraft_sightings,
        ROUND(AVG(aircraft_count), 2) AS avg_aircraft_per_window,
        MAX(aircraft_count) AS peak_aircraft_count,
        CAST(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY aircraft_count) AS INTEGER) AS p95_aircraft_count
    FROM silver_flight_density_30min
    GROUP BY lat_grid, lon_grid
),
ranked_cells AS (
    SELECT
        *,
        DENSE_RANK() OVER (ORDER BY p95_aircraft_count DESC, avg_aircraft_per_window DESC) AS congestion_rank,
        NTILE(10) OVER (ORDER BY p95_aircraft_count DESC) AS congestion_decile
    FROM cell_stats
)
SELECT
    lat_grid,
    lon_grid,
    active_windows,
    cumulative_aircraft_sightings,
    avg_aircraft_per_window,
    peak_aircraft_count,
    p95_aircraft_count,
    congestion_rank,
    CASE
        WHEN congestion_decile = 1 THEN 'Critical Corridor (Top 10%)'
        WHEN congestion_decile IN (2, 3) THEN 'High Density (Top 30%)'
        WHEN congestion_decile BETWEEN 4 AND 7 THEN 'Moderate Traffic'
        ELSE 'Low Density'
    END AS congestion_tier
FROM ranked_cells;


-- 3. Historical Daily Pipeline SLA Fact Table (Materialized Table | Grain: 1 row per ingestion date)
CREATE OR REPLACE TABLE gold_pipeline_daily_sla AS
WITH daily_runs AS (
    SELECT
        CAST(started_at AS DATE) AS run_date,
        COUNT(*) AS total_runs,
        COUNT(*) FILTER (WHERE status = 'SUCCESS') AS successful_runs,
        COUNT(*) FILTER (WHERE status = 'FAILED') AS failed_runs,
        COUNT(*) FILTER (WHERE status = 'RUNNING') AS running_runs,
        ROUND(AVG(duration_seconds) FILTER (WHERE status = 'SUCCESS'), 2) AS avg_duration_sec,
        ROUND(
            PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY duration_seconds)
            FILTER (WHERE status = 'SUCCESS'),
            2
        ) AS p95_duration_sec,
        ROUND(AVG(rows_received) FILTER (WHERE status = 'SUCCESS'), 2) AS avg_rows_received,
        COALESCE(SUM(rows_received) FILTER (WHERE status = 'SUCCESS'), 0) AS total_rows_ingested,
        COUNT(*) FILTER (WHERE status = 'SUCCESS' AND duration_seconds <= 30.0) AS runs_within_30s_sla
    FROM ops.ingestion_runs
    GROUP BY CAST(started_at AS DATE)
)
SELECT
    run_date,
    total_runs,
    successful_runs,
    failed_runs,
    running_runs,
    ROUND(successful_runs * 100.0 / NULLIF(total_runs, 0), 2) AS success_rate_pct,
    CASE
        WHEN (successful_runs * 100.0 / NULLIF(total_runs, 0)) >= 95.0 THEN 'GOOD'
        WHEN (successful_runs * 100.0 / NULLIF(total_runs, 0)) >= 90.0 THEN 'FAIR'
        ELSE 'POOR'
    END AS daily_health_status,
    avg_duration_sec,
    p95_duration_sec,
    avg_rows_received,
    total_rows_ingested,
    runs_within_30s_sla,
    ROUND(runs_within_30s_sla * 100.0 / NULLIF(successful_runs, 0), 2) AS sla_30s_compliance_pct
FROM daily_runs;


-- 4. Live Pipeline Health & Freshness Status (Dynamic View | Grain: 1 row evaluated at query time)
-- Evaluates LOCALTIMESTAMP dynamically so freshness is never frozen between scheduler runs
CREATE OR REPLACE VIEW gold_pipeline_live_status AS
WITH run_totals AS (
    SELECT
        COUNT(*) AS lifetime_total_runs,
        COUNT(*) FILTER (WHERE status = 'SUCCESS') AS lifetime_successful_runs,
        COUNT(*) FILTER (WHERE status = 'FAILED') AS lifetime_failed_runs,
        COUNT(*) FILTER (WHERE status = 'RUNNING') AS active_running_runs,
        ROUND(AVG(duration_seconds) FILTER (WHERE status = 'SUCCESS'), 2) AS lifetime_avg_duration_sec,
        ROUND(
            COUNT(*) FILTER (WHERE status = 'SUCCESS' AND duration_seconds <= 30.0) * 100.0
            / NULLIF(COUNT(*) FILTER (WHERE status = 'SUCCESS'), 0),
            2
        ) AS lifetime_sla_30s_compliance_pct
    FROM ops.ingestion_runs
),
bronze_freshness AS (
    SELECT
        MAX(ingested_at) AS latest_bronze_ingested_at,
        LOCALTIMESTAMP AS evaluated_at
    FROM live_flight_states
),
silver_freshness AS (
    SELECT
        MAX(observation_window) AS latest_silver_window
    FROM silver_flight_density_30min
)
SELECT
    r.lifetime_total_runs,
    r.lifetime_successful_runs,
    r.lifetime_failed_runs,
    r.active_running_runs,
    ROUND(r.lifetime_successful_runs * 100.0 / NULLIF(r.lifetime_total_runs, 0), 2) AS lifetime_success_rate_pct,
    CASE
        WHEN (r.lifetime_successful_runs * 100.0 / NULLIF(r.lifetime_total_runs, 0)) >= 95.0 THEN 'GOOD'
        WHEN (r.lifetime_successful_runs * 100.0 / NULLIF(r.lifetime_total_runs, 0)) >= 90.0 THEN 'FAIR'
        ELSE 'POOR'
    END AS overall_health_status,
    r.lifetime_avg_duration_sec,
    r.lifetime_sla_30s_compliance_pct,
    b.latest_bronze_ingested_at,
    s.latest_silver_window,
    b.evaluated_at,
    ROUND(EPOCH(b.evaluated_at) - EPOCH(b.latest_bronze_ingested_at), 1) AS bronze_age_seconds,
    CASE
        WHEN (EPOCH(b.evaluated_at) - EPOCH(b.latest_bronze_ingested_at)) < 3600 THEN 'FRESH'
        WHEN (EPOCH(b.evaluated_at) - EPOCH(b.latest_bronze_ingested_at)) < 7200 THEN 'WARNING'
        ELSE 'STALE'
    END AS freshness_status
FROM run_totals r
CROSS JOIN bronze_freshness b
CROSS JOIN silver_freshness s;
"""


def build_gold_marts() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"DuckDB database not found at {DB_PATH}")

    with duckdb.connect(str(DB_PATH)) as con:
        con.execute("BEGIN TRANSACTION;")
        try:
            con.execute(GOLD_MART_DDL)
            con.execute("COMMIT;")
        except Exception:
            con.execute("ROLLBACK;")
            raise

        objects = [
            ("TABLE", "gold_airspace_congestion_30min"),
            ("TABLE", "gold_corridor_hotspots"),
            ("TABLE", "gold_pipeline_daily_sla"),
            ("VIEW", "gold_pipeline_live_status"),
        ]
        print("Stage 5 Gold objects built successfully:")
        for obj_type, name in objects:
            count = con.execute(f"SELECT COUNT(*) FROM {name};").fetchone()[0]
            print(f"  - [{obj_type}] {name}: {count:,} rows")


if __name__ == "__main__":
    build_gold_marts()
