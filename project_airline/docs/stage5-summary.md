# Stage 5 Summary — Gold Semantic Marts & Operational SLAs

## Overview
Stage 5 transforms the validated 30-minute spatial-temporal Silver table (`silver_flight_density_30min`) and operational metadata (`ops.ingestion_runs`) into three materialized Gold tables and one live operational status view inside `db/airline_ops.db`. Materializing analytical and historical SLA marts ensures sub-10ms query latency for downstream BI dashboards while keeping clock-relative freshness dynamically evaluated at query time.

---

## Gold Data Models & Grain Contracts

| Object Name | Type | Grain | Verified Rows | Business Purpose |
| :--- | :---: | :--- | :---: | :--- |
| `gold_airspace_congestion_30min` | Table | 1 row per `observation_window` (30-min) | **482** | Tracks global airborne aircraft volume, active spatial coverage, 24-hour trailing rolling average (`48` buckets), `% vs 24h baseline`, and abnormal traffic surges (`surge_flag` when `> +15.0%`). |
| `gold_corridor_hotspots` | Table | 1 row per `(lat_grid, lon_grid)` (`1° × 1°` cell) | **8,068** | Ranks airspace corridors by `p95_aircraft_count` (`PERCENTILE_CONT(0.95)`) and classifies cells into 4 operational tiers (`Critical Corridor (Top 10%)`, `High Density (Top 30%)`, `Moderate Traffic`, `Low Density`). |
| `gold_pipeline_daily_sla` | Table | 1 row per `run_date` | **9** | Tracks historical daily run reliability (`GOOD` ≥95%, `FAIR` ≥90%, `POOR` <90%), P95 latency, average payload size, and `≤ 30.0s` ingestion SLA compliance. |
| `gold_pipeline_live_status` | View | 1 row (evaluated at query time) | **1** | Combines lifetime pipeline health rollups with live clock-relative Bronze/Silver freshness (`FRESH` <1h, `WARNING` <2h, `STALE` ≥2h) using `LOCALTIMESTAMP`. |

---

## Key Architectural Decisions
- **Hybrid SLA Architecture (Materialized Daily Table + Dynamic Live View):** Historical daily SLAs are materialized in `gold_pipeline_daily_sla` for fast BI trend reporting, whereas `gold_pipeline_live_status` is implemented as a `VIEW` evaluating `LOCALTIMESTAMP - MAX(ingested_at)` dynamically so freshness never freezes between scheduler cycles.
- **Materialized Analytical Marts over Views:** Pre-aggregating `PERCENTILE_CONT(0.95)`, `NTILE(10)`, and 48-row moving averages across ~975k Silver rows inside atomic transactions (`BEGIN TRANSACTION / COMMIT`) eliminates repeated full-table scans during interactive BI filtering.
- **Row-Based vs. Range-Based Rolling Windows:** Used `ROWS BETWEEN 47 PRECEDING AND CURRENT ROW` rather than `RANGE BETWEEN INTERVAL '24 hours'` so trailing baselines remain statistically stable across 48 observed intervals even when upstream API downtime creates clock-time gaps.
- **Unified Threshold Governance:** Reused the exact health (`95%` / `90%`) and freshness (`3600s` / `7200s`) thresholds from `scripts/check_health.py` and `scripts/check_data_freshness.py` so CLI diagnostics and BI dashboards share a single source of truth.

---

## Data Quality Verification (`scripts/validate_gold.py`)
Executed read-only (`read_only=True`) validation suite: **9/9 checks PASS**
- Non-empty row count checks across all 3 Gold tables and 1 live status view.
- Primary grain uniqueness checks (`0` duplicate windows in `gold_airspace_congestion_30min`; `0` duplicate grid cells in `gold_corridor_hotspots`; `0` duplicate dates in `gold_pipeline_daily_sla`).
- Domain integrity checks confirming valid `daily_health_status`, `overall_health_status`, and `freshness_status` enums alongside bounded `success_rate_pct` (`0–100%`).
