# Project Airline — Stage 6: Executive BI & Pipeline Observability Layer

**Status:** COMPLETE  
**Branch / Key Commits:** `feature/stage6-visualization` (final closeout commit)

## 1. Objective
Expose the Stage 5 Gold semantic marts and live SLA status view through a read-only, lock-resilient Streamlit + Plotly operational dashboard (`app/app.py`) with consistent **Asia/Manila (`MNL`, `UTC+8`)** timezone labeling across all views.

## 2. Architecture & Data Flow

```text
db/airline_ops.db (Gold Tables & Live View)
          │  duckdb.connect(..., read_only=True) + 4 × 1.5s IOException retry
          ▼
app/app.py (@st.cache_data(ttl=60) + Manual Cache-Bust Refresh)
          │
          ├──▶ Live KPI Header (gold_pipeline_live_status)
          ├──▶ Tab 1: Pipeline SLA & Reliability (gold_pipeline_daily_sla)
          ├──▶ Tab 2: Airspace Capacity & Surge Monitor (gold_airspace_congestion_30min)
          └──▶ Tab 3: Global Corridor Hotspots (gold_corridor_hotspots)
```

## 3. Deliverables & Artifacts

| Artifact | Type | Purpose |
| :--- | :--- | :--- |
| `app/app.py` | App | Read-only Streamlit + Plotly dashboard rendering live pipeline health, daily SLAs, 30-min surge detection, and global hotspot maps (`MNL` aligned). |
| `requirements.txt` | Config | Pins runtime dependencies (`streamlit==1.66.1`, `plotly==7.1.0`, `duckdb`, `pandas`). |
| `docs/stage1-summary.md`..`stage6-summary.md` | Docs | Standardized 7-section stage documentation verified against production scripts and DuckDB schemas. |
| `README.md` | Docs | Executive portfolio overview, Medallion architecture diagram, validation summary, and local setup guide. |

## 4. Schema & Grain Contracts
- **Consumed Gold Objects:**
  - `gold_pipeline_live_status` (1-row live view) -> Top KPI banner (`Freshness Status`, `Pipeline Health`, `<=30s Latency SLA`, `Latest Silver Window (MNL)`).
  - `gold_pipeline_daily_sla` (`run_date` grain) -> Tab 1 reliability, duration, and ingestion volume trends (`Run Date (MNL)`).
  - `gold_airspace_congestion_30min` (`observation_window` grain) -> Tab 2 summed cell-level distinct airborne aircraft sightings (`SUM(aircraft_count)`) vs. 48-window baseline (`Observation Window (MNL)`).
  - `gold_corridor_hotspots` (`(lat_grid, lon_grid)` grain) -> Tab 3 `1° × 1°` Natural Earth projection and top-50 ranked sector table.
- **Timezone Alignment Standard:** All timestamps and axis labels across header KPIs and Tabs 1–3 are explicitly labeled **`(MNL)` (`UTC+8`)** to match the underlying DuckDB storage convention.

## 5. Validation & Operational Evidence

### Final Closeout Read-Only Database Audit (Snapshot: 2026-11-23 10:30 MNL)
- **Bronze (`live_flight_states`):** `5,559,891` rows (`2026-11-05 18:17:25` through `2026-11-23 10:30:02 MNL`).
- **Silver (`silver_flight_density_30min`):** `1,415,922` rows across `635` active 30-minute windows.
- **Gold Marts:** `gold_airspace_congestion_30min` (`635` rows), `gold_corridor_hotspots` (`8,304` grid cells), `gold_pipeline_daily_sla` (`13` run dates), `gold_pipeline_live_status` (`1` dynamic row).
- **Rank #1 Global Corridor Hotspot:** `40.0°N, -75.0°W` (Northeast US / Philadelphia–New York Corridor) with **`144`** peak aircraft, **`93`** P95 aircraft, and **`41.52`** avg aircraft/window across **`625`** active windows.
- **Concurrency & UI Verification:** Confirmed zero `duckdb.IOException` lock failures during `:00` / `:30` scheduler runs and verified clean rendering across all 3 tabs.

## 6. Key Engineering Decisions & Lessons Learned
- **Read-Only Connection + Retry Backoff:** Connecting with `read_only=True` paired with a `4 × 1.5s` `duckdb.IOException` retry loop isolates the BI layer from DuckDB's single-writer lock during 3–5 second scheduler commits.
- **End-to-End Timezone Explicitness:** Standardizing every KPI header and Plotly axis to `(MNL)` eliminates ambiguity between UTC transponder epoch fields (`time_position`) and local scheduler boundaries.

## 7. Stage Outcome & Handoff
- [x] Production-ready Streamlit + Plotly dashboard (`app/app.py`) with zero DB write-lock contention
- [x] Standardized Stage 1–6 documentation, ADRs (`ADR-001`, `ADR-002`), and portfolio `README.md`
- [x] Ready for Stage 6 commit and `--no-ff` merge to `main`
