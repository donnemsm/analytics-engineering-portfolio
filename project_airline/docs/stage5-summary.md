# Project Airline — Stage 5: Gold Semantic Marts & Operational SLAs

**Status:** COMPLETE  
**Branch / Key Commits:** `feature/stage5-gold-metrics` (`a55e918`..`9a12f3d`)

## 1. Objective
Materialize low-latency analytical Gold tables (`gold_airspace_congestion_30min`, `gold_corridor_hotspots`, `gold_pipeline_daily_sla`) alongside a clock-relative live status view (`gold_pipeline_live_status`), protected by an automated 9-check read-only Gold data quality gate.

## 2. Architecture & Data Flow

```text
silver_flight_density_30min ──┬──▶ gold_airspace_congestion_30min (Table: 30-Min Global Trends & Surges)
                              └──▶ gold_corridor_hotspots (Table: 1° × 1° P95 Corridor Rankings)
                                          │
ops.ingestion_runs ───────────┬──▶ gold_pipeline_daily_sla (Table: Daily SLA & Latency Rollups)
  + live_flight_states ───────┴──▶ gold_pipeline_live_status (View: Live Freshness & Lifetime Health)
                                          │
                                          ▼
                            scripts/validate_gold.py (Read-Only 9/9 Data Quality Gate)
```

## 3. Deliverables & Artifacts

| Artifact | Type | Purpose |
| :--- | :--- | :--- |
| `scripts/build_gold_marts.py` | Script | Atomically materializes 3 Gold tables and replaces `gold_pipeline_live_status` view inside `BEGIN TRANSACTION / COMMIT` (`a55e918`). |
| `scripts/validate_gold.py` | Script | Executes 9 read-only (`read_only=True`) schema, grain uniqueness, and enum/range checks across all 4 Gold objects (`a55e918`). |
| `scripts/run_scheduler.py` | Script | Extends 30-minute automated cycle to execute Gold materialization and Gold DQ gate (`a55e918`). |

## 4. Schema & Grain Contracts

| Object Name | Type | Grain | Key Metrics & SLA Rules |
| :--- | :---: | :--- | :--- |
| `gold_airspace_congestion_30min` | Table | 1 row per `observation_window` (30-min MNL) | `total_active_aircraft`, `rolling_24h_avg_aircraft` (`ROWS BETWEEN 47 PRECEDING AND CURRENT ROW`), `pct_vs_24h_baseline`, `surge_flag` (`> +15.0%`). |
| `gold_corridor_hotspots` | Table | 1 row per `(lat_grid, lon_grid)` (`1° × 1°`) | `p95_aircraft_count` (`PERCENTILE_CONT(0.95)`), `avg_aircraft_per_window`, `congestion_tier` (`Critical Corridor (Top 10%)`, `High Density (Top 30%)`, `Moderate Traffic`, `Low Density`). |
| `gold_pipeline_daily_sla` | Table | 1 row per `run_date` (MNL) | `success_rate_pct`, `daily_health_status` (`GOOD` >=95%, `FAIR` >=90%, `POOR` <90%), `p95_duration_sec`, `sla_30s_compliance_pct` (`<= 30.0s`). |
| `gold_pipeline_live_status` | View | 1 row (evaluated at query time) | Lifetime health rollups + live clock-relative freshness (`FRESH` <1h, `WARNING` <2h, `STALE` >=2h) via `LOCALTIMESTAMP` (MNL). |

## 5. Validation & Operational Evidence

### Point-in-Time Gold Marts & DQ Verification (Snapshot: 2026-11-19)
- **Materialized Row Counts:** `gold_airspace_congestion_30min` (`482` rows), `gold_corridor_hotspots` (`8,068` rows), `gold_pipeline_daily_sla` (`9` rows), `gold_pipeline_live_status` (`1` row).
- **Automated Gold DQ Suite (`scripts/validate_gold.py` — 9/9 PASS):**
  - Non-empty row count checks across all 3 Gold tables and 1 live status view.
  - Zero duplicate grain keys (`observation_window`, `(lat_grid, lon_grid)`, `run_date`).
  - Domain integrity checks confirming valid `daily_health_status`, `overall_health_status`, and `freshness_status` enums plus bounded `success_rate_pct` (`0–100%`).

## 6. Key Engineering Decisions & Lessons Learned
- **Hybrid SLA Architecture (Materialized Daily Table + Dynamic Live View):** Historical daily SLAs are materialized in `gold_pipeline_daily_sla` for fast trend queries, whereas `gold_pipeline_live_status` is a `VIEW` evaluating `LOCALTIMESTAMP - MAX(ingested_at)` at query time so freshness status never freezes between scheduler runs.
- **Row-Based (`48` Buckets) vs. Range-Based Moving Windows:** Used `ROWS BETWEEN 47 PRECEDING AND CURRENT ROW` rather than `RANGE BETWEEN INTERVAL '24 hours'` so trailing baselines remain statistically stable across 48 observed windows even during upstream API outages.
- **Unified Threshold Governance:** Reused exact Stage 1/2 thresholds (`95%`/`90%` health, `3600s`/`7200s` freshness) so CLI diagnostics and Gold marts enforce a single source of truth.

## 7. Stage Outcome & Handoff
- [x] Three materialized Gold marts + one dynamic live status view in `db/airline_ops.db`
- [x] 9/9 automated read-only Gold DQ gate wired into `scripts/run_scheduler.py`
- [x] Stage 5 commit history (`a55e918`, `9a12f3d`)
