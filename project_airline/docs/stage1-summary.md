# Project Airline — Stage 1: Ingestion Observability

**Status:** COMPLETE  
**Branch / Key Commits:** `feature/stage1-ingestion-observability` (`51126f3`..`d37dc0d`)

## 1. Objective
Build an observable, failure-aware ingestion pipeline with persistent execution lifecycle metadata (`RUNNING` -> `SUCCESS` / `FAILED`) and automated health reporting before constructing Bronze, Silver, or Gold analytical tables.

## 2. Architecture & Data Flow

```text
OpenSky Network REST API
          │
          ▼
scripts/ingest_flights.py  ──▶  ops.ingestion_runs (Run Lifecycle & SLA Telemetry)
          │
          ▼
   live_flight_states      ──▶  scripts/check_health.py (Operational Health & Alerts)
```

## 3. Deliverables & Artifacts

| Artifact | Type | Purpose |
| :--- | :--- | :--- |
| `scripts/ops/create_ops_tables.py` | Script | Creates the `ops` schema and `ops.ingestion_runs` tracking table (`51126f3`). |
| `scripts/ops/run_helpers.py` | Module | Generates unique run identifiers via `generate_run_id()` (`376eb0a`). |
| `scripts/check_ops.py` | Script | Raw `ops.ingestion_runs` inspection utility used during Sprint 1.1–1.5 lifecycle verification (`d0e7bda`, `51126f3`). |
| `scripts/ingest_flights.py` | Script | Ingests OpenSky state vectors and logs start, completion, row counts, runtime, and errors (`d0e7bda`, `dab86e7`). |
| `scripts/check_health.py` | Script | Computes execution metrics, pipeline health score, and operational alerts (`1eb929a`, `f554360`, `6fa3d30`, `e1cf574`). |
| `sql/monitoring/archive/ingestion_health.sql` | SQL | Initial SQL health monitoring queries (archived in Stage 3 commit `b2c3722`). |
| `.gitignore` | Config | Excludes `__pycache__` and local build artifacts (`ea4e44d`). |

## 4. Schema & Grain Contracts
- **Target Object:** `ops.ingestion_runs`
- **Grain:** One row per ingestion execution (`run_id`).
- **Key Columns & Semantics:**
  - `run_id`: Unique execution identifier generated at process startup.
  - `started_at` / `completed_at`: Execution boundary timestamps recorded in **Asia/Manila (`UTC+8`)** local time (`started_at` tracks execution start; `live_flight_states.ingested_at` tracks record persistence).
  - `status`: Lifecycle state (`RUNNING`, `SUCCESS`, or `FAILED`).
  - `rows_received`, `duration_seconds`, `error_message`: Volume, latency, and failure diagnostics.

## 5. Validation & Operational Evidence

### Historical Point-in-Time Health Report Snapshot (2026-11-11)
```text
========================================
PROJECT AIRLINE HEALTH REPORT
========================================
Total Runs: 42 | Successful: 38 | Failed: 1 | Running: 3
Average Runtime: 43.76 sec | Average Rows Received: 9,480.32
Success Rate: 90.48% | Pipeline Health: FAIR
Latest Success: Run ID 1794371175121 (2026-11-11 12:26:55 MNL, 5,829 rows, 40.59s)
Latest Failure: Run ID 1794304817301 (2026-11-10 18:00:18 MNL, Error: HTTP 404)
```
- **Accepted Historical Artifacts:**
  - `3 RUNNING` records originated prior to `try/except` lifecycle completion handling (`dab86e7`) and are confirmed inactive.
  - `1 FAILED` record (`1794304817301`, `HTTP 404`) was intentionally triggered during Sprint 1.5 exception testing to verify failure persistence.

## 6. Key Engineering Decisions & Lessons Learned
- **Telemetry Is Not Operational Metadata:** `live_flight_states.ingested_at` records when flight rows were stored, whereas `ops.ingestion_runs.started_at` records when the job began—enabling accurate duration, failure rate, and SLA tracking even when 0 rows arrive.
- **Observability Before Analytics:** Enforced strict lifecycle tracking and alerting prior to downstream modeling so silent API outages cannot corrupt analytical layers.

## 7. Stage Outcome & Handoff
- [x] `ops` schema and `ops.ingestion_runs` lifecycle persistence (`RUNNING` / `SUCCESS` / `FAILED`)
- [x] Deterministic `run_id` generation and exception handling for HTTP/empty payload failures
- [x] Automated CLI health scoring and alerting via `scripts/check_health.py`
- [x] Stage 1 commit history (`51126f3`, `376eb0a`, `d0e7bda`, `997ff5b`, `dab86e7`, `ea4e44d`, `1eb929a`, `f554360`, `6fa3d30`, `bde32fd`, `e1cf574`, `d37dc0d`)
