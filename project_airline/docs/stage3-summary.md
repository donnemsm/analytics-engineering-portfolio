# Project Airline — Stage 3: Historical Data Platform (Bronze)

**Status:** COMPLETE  
**Branch / Key Commits:** `feature/stage3-historical-platform` (`b2c3722`..`219b73e`)

## 1. Objective
Validate historical retention, append-only ingestion behavior, and cadence stability to certify `live_flight_states` as the immutable Bronze layer without introducing redundant table duplication.

## 2. Architecture & Data Flow

```text
OpenSky API ──▶ scripts/run_scheduler.py (:00 / :30 MNL)
                        │
                        ▼
             scripts/ingest_flights.py (Append-Only)
                        │
                        ▼
             live_flight_states (Certified Bronze Layer)
```

## 3. Deliverables & Artifacts

| Artifact | Type | Purpose |
| :--- | :--- | :--- |
| `docs/adr_001_live_flight_states_bronze_layer.md` | ADR | Documents architectural decision to certify `live_flight_states` as Bronze rather than duplicating into `bronze_flight_states` (`219b73e`). |
| `scripts/run_scheduler.py` | Script | Aligns automated ingestion cycles to `:00` and `:30` Asia/Manila clock boundaries (`dee7cea`). |
| `.gitignore` | Config | Stops tracking local DuckDB binary/WAL artifacts (`295a6a8`). |
| `sql/monitoring/archive/ingestion_health.sql` | SQL | Archives legacy standalone SQL script superseded by Python CLI monitors (`b2c3722`). |

## 4. Schema & Grain Contracts
- **Target Object:** `live_flight_states` (Certified Bronze Layer)
- **Grain:** `(icao24, ingested_at)` — immutable append-only state vector observations.
- **Retention & Write Policy:** Strictly append-only (`INSERT`); no `DELETE`, `TRUNCATE`, or `UPDATE` mutations permitted on Bronze records.
- **Ingestion Cadence:** Scheduled every 30 minutes at `:00` and `:30` **Asia/Manila (`UTC+8`)**.

## 5. Validation & Operational Evidence

### Historical Point-in-Time Retention & Cadence Audit (2026-11-15)
- **Dataset Coverage:** `2026-11-05` through `2026-11-15` (`2,488,773` retained rows).
- **Candidate Key Integrity:** `2,488,773` distinct `(icao24, ingested_at)` keys (`0` duplicates, `0.0%` duplicate rate — **PASS**).
- **Observed Daily Successful Runs (Snapshot as of 2026-11-15 mid-day):**
  - `2026-11-10`: 2 runs | `2026-11-12`: 10 runs | `2026-11-13`: 43 runs | `2026-11-14`: 40 runs | `2026-11-15`: 27 runs *(in-progress day at snapshot time)*.

## 6. Key Engineering Decisions & Lessons Learned
- **Validate Before Building ([ADR-001](./adr_001_live_flight_states_bronze_layer.md)):** Rejected creating a separate `bronze_flight_states` copy after proving `live_flight_states` already satisfied append-only immutability, source fidelity, and zero-duplicate grain integrity—halving storage footprint and write latency.
- **Clock-Aligned Scheduling (`:00` / `:30`):** Anchoring scheduler execution to half-hour wall-clock boundaries (`dee7cea`) created predictable time windows required for downstream Silver spatial-temporal aggregation.

## 7. Stage Outcome & Handoff
- [x] `live_flight_states` certified as immutable Bronze source (`ADR-001`)
- [x] Half-hour wall-clock scheduler cadence (`:00` / `:30` MNL) operational
- [x] Stage 3 commit history (`b2c3722`, `295a6a8`, `dee7cea`, `219b73e`)
