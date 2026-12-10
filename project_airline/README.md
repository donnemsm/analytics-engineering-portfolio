# Project Airline — End-to-End Flight Telemetry & Airspace Observability Platform

An automated, production-hardened **Medallion Data Engineering & Observability Platform** built with **Python, DuckDB, SQL, and Streamlit/Plotly**. The pipeline ingests live global aircraft state vectors from the **OpenSky Network REST API** on a 30-minute wall-clock cadence, enforces multi-layer automated data quality gates, models spatial-temporal airspace congestion and operational SLAs, and serves an interactive executive dashboard without single-writer lock contention.

---

## Executive Summary & Scale (Closeout Snapshot: Nov 23, 2026)

| Layer / Metric | Verified Value | Engineering Control |
| :--- | :--- | :--- |
| **Bronze (`live_flight_states`)** | **5,559,891** raw state vectors (`18` days) | Append-only ingestion; `(icao24, ingested_at)` composite key (`0.0%` duplicate rate) |
| **Silver (`silver_flight_density_30min`)** | **1,415,922** rows across **635** windows | `DENSE_RANK()` 30-min canonical snapshot deduplication + `1° × 1°` spatial discretization (`5/5` DQ checks PASS) |
| **Gold Semantic Marts** | **635** congestion windows · **8,304** corridors · **13** SLA days | Atomic `BEGIN TRANSACTION / COMMIT` materialization + dynamic `LOCALTIMESTAMP` live view (`9/9` DQ checks PASS) |
| **Rank #1 Global Corridor** | **40.0°N, -75.0°W** (Northeast US / PHL–NYC) | **144** peak airborne aircraft · **93** P95 aircraft · **41.52** avg/window across **625** windows |
| **BI & Concurrency Layer** | Sub-second cached Streamlit + Plotly app | `read_only=True` connection + `4 × 1.5s` `duckdb.IOException` retry backoff during `:00` / `:30` writes |

---

## System Architecture

```text
OpenSky Network REST API
          │
          ▼  (Scheduled every :00 & :30 Asia/Manila via scripts/run_scheduler.py)
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 1–3: INGESTION OBSERVABILITY & BRONZE LAYER                            │
│  • scripts/ingest_flights.py  ──▶ ops.ingestion_runs (RUNNING/SUCCESS/FAILED)│
│  • scripts/ingest_flights.py  ──▶ live_flight_states (Append-Only, 5.56M rows)│
│  • scripts/check_health.py & scripts/check_data_quality.py (Stage 1–2 Gates) │
└──────────────────────────────────────────────────────────────────────────────┘
          │
          ▼  (Incremental 30-min watermark delete-insert inside transaction)
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 4: CURATED SPATIAL-TEMPORAL SILVER LAYER                               │
│  • scripts/build_silver_flight_density.py ──▶ silver_flight_density_30min    │
│    - Airborne filter (on_ground = FALSE) & coordinate bounds validation      │
│    - Timezone normalization: Asia/Manila (UTC+8) vs. UTC epoch time_position │
│    - Stale transponder guard (-5s <= lag <= 300s) & DENSE_RANK() deduplication│
│  • scripts/validate_silver.py ──▶ Read-only 5/5 Data Quality Gate            │
└──────────────────────────────────────────────────────────────────────────────┘
          │
          ▼  (Atomic CREATE OR REPLACE inside BEGIN TRANSACTION / COMMIT)
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 5: GOLD SEMANTIC MARTS & HYBRID SLA LAYER                              │
│  • gold_airspace_congestion_30min (Table: 48-bucket rolling avg & >15% surge) │
│  • gold_corridor_hotspots (Table: 1° × 1° P95 density & NTILE(10) tiers)      │
│  • gold_pipeline_daily_sla (Table: daily success rate, P95 latency, <=30s SLA)│
│  • gold_pipeline_live_status (View: live clock-relative freshness via LOCALTIMESTAMP) │
│  • scripts/validate_gold.py ──▶ Read-only 9/9 Data Quality Gate              │
└──────────────────────────────────────────────────────────────────────────────┘
          │
          ▼  (duckdb.connect(..., read_only=True) + @st.cache_data(ttl=60))
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 6: EXECUTIVE BI & OBSERVABILITY DASHBOARD (app/app.py)                 │
│  • Live KPI Header: Freshness Status, Pipeline Health, <=30s SLA, Latest Window│
│  • Tab 1: Pipeline SLA & Reliability | Tab 2: Capacity & Surge | Tab 3: Map  │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## Key Architectural Decisions

1. **Certify `live_flight_states` Directly as Bronze ([ADR-001](docs/adr_001_live_flight_states_bronze_layer.md)):** Validated append-only growth, zero duplicate `(icao24, ingested_at)` keys, and complete source fidelity—eliminating a redundant Bronze-to-Bronze copy table.
2. **Canonical Snapshot Deduplication & Event-Time Windowing ([ADR-002](docs/adr_002_silver_event_time.md)):** Applied `DENSE_RANK() OVER (PARTITION BY TIME_BUCKET(INTERVAL '30 minutes', ingested_at) ORDER BY ingested_at DESC) = 1` in Silver so early multi-poll test runs never inflate occupied `1° × 1°` airspace cells while keeping Bronze 100% immutable.
3. **Explicit Timezone Governance (`Asia/Manila`, `UTC+8`):** Normalized naive DuckDB `TIMESTAMP` columns via `AT TIME ZONE 'Asia/Manila'` against UTC Unix epoch `time_position` in Silver, and standardized all dashboard KPI headers and Plotly axes to **`(MNL)`**.
4. **Hybrid SLA Architecture (Materialized Daily Table + Dynamic Live View):** Materialized historical daily rollups (`gold_pipeline_daily_sla`) for sub-10ms BI queries while implementing `gold_pipeline_live_status` as a SQL `VIEW` evaluating `LOCALTIMESTAMP - MAX(ingested_at)` at query time so freshness status never freezes between scheduler runs.
5. **Lock-Free Read Isolation on Embedded DuckDB:** Isolated all validation scripts (`validate_silver.py`, `validate_gold.py`) and `app/app.py` with `read_only=True` plus a `4 × 1.5s` `duckdb.IOException` retry loop to survive 3–5 second scheduler write windows.

---

## Repository Structure

```text
project_airline/
├── app/
│   └── app.py                                      # Streamlit + Plotly read-only operational dashboard
├── docs/
│   ├── adr_001_live_flight_states_bronze_layer.md  # ADR-001: Bronze layer certification
│   ├── adr_002_silver_event_time.md                # ADR-002: Event-time bucketing & DENSE_RANK deduplication
│   ├── stage1-summary.md                           # Stage 1: Ingestion observability & ops.ingestion_runs
│   ├── stage2-summary.md                           # Stage 2: Source profiling & data quality controls
│   ├── stage3-summary.md                           # Stage 3: Historical Bronze retention & scheduler cadence
│   ├── stage4-summary.md                           # Stage 4: Curated Silver spatial-temporal layer
│   ├── stage5-summary.md                           # Stage 5: Gold semantic marts & 9/9 DQ validation
│   └── stage6-summary.md                           # Stage 6: Executive BI & observability closeout
├── scripts/
│   ├── ops/
│   │   ├── create_ops_tables.py                    # Initializes ops schema & ops.ingestion_runs
│   │   └── run_helpers.py                          # Deterministic millisecond run_id generator
│   ├── ingest_flights.py                           # OpenSky API ingestion with lifecycle tracking
│   ├── check_ops.py                                # Raw ops.ingestion_runs table inspection utility
│   ├── check_health.py                             # CLI operational health score & SLA reporter
│   ├── profile_data.py                             # Baseline 13-column dataset & candidate key profiler
│   ├── check_data_freshness.py                     # CLI Bronze ingestion freshness monitor (<1h / <2h)
│   ├── check_null_quality.py                       # CLI critical/important/optional null completeness check
│   ├── check_duplicates.py                         # CLI composite key (icao24, ingested_at) uniqueness check
│   ├── check_data_quality.py                       # Consolidated Bronze data quality CLI dashboard
│   ├── build_silver_flight_density.py              # Incremental / --full-refresh Silver transformation
│   ├── validate_silver.py                          # 5-check read-only Silver DQ suite
│   ├── build_gold_marts.py                         # Atomic Gold tables & live status view builder
│   ├── validate_gold.py                            # 9-check read-only Gold DQ suite
│   └── run_scheduler.py                            # End-to-end :00 / :30 MNL orchestrator
├── sql/
│   └── monitoring/
│       └── archive/
│           └── ingestion_health.sql                # Legacy SQL health queries (archived in Stage 3)
├── .gitignore                                      # Excludes local DB binaries, WAL files, logs & cache
├── requirements.txt                                # Pinned Python dependencies
└── README.md
```

---

## Quickstart & Local Execution

### 1. Install Dependencies
```bash
python -m venv env
# Windows PowerShell:
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run a Single Pipeline Cycle or Automated Scheduler
```bash
# Run individual layers & read-only DQ gates:
python scripts/ingest_flights.py
python scripts/build_silver_flight_density.py
python scripts/validate_silver.py
python scripts/build_gold_marts.py
python scripts/validate_gold.py

# Or start the continuous :00 / :30 MNL orchestrator:
python scripts/run_scheduler.py
```

### 3. Launch the Executive BI Dashboard
```bash
streamlit run app/app.py
```

---

## Stage-by-Stage Engineering Documentation
- [Stage 1 — Ingestion Observability](docs/stage1-summary.md)
- [Stage 2 — Trusted Data & Quality Controls](docs/stage2-summary.md)
- [Stage 3 — Historical Data Platform (Bronze)](docs/stage3-summary.md)
- [Stage 4 — Curated Spatial-Temporal Layer (Silver)](docs/stage4-summary.md)
- [Stage 5 — Gold Semantic Marts & Operational SLAs](docs/stage5-summary.md)
- [Stage 6 — Executive BI & Pipeline Observability Layer](docs/stage6-summary.md)