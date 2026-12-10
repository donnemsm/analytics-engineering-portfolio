# Project Airline — Stage 2: Trusted Data & Quality Controls

**Status:** COMPLETE  
**Branch / Key Commits:** `feature/stage2-trusted-data` (`15a70f3`..`9366d19`)

## 1. Objective
Establish automated source data profiling, freshness thresholds, null completeness tiers, and candidate key uniqueness checks over `live_flight_states` before certifying historical storage or downstream transformations.

## 2. Architecture & Data Flow

```text
OpenSky API ──▶ ingest_flights.py ──▶ live_flight_states
                                              │
          ┌───────────────────┬───────────────┴───────────────┬───────────────────┐
          ▼                   ▼                               ▼                   ▼
   profile_data.py   check_data_freshness.py      check_null_quality.py   check_duplicates.py
          └───────────────────┴───────────────┬───────────────┴───────────────────┘
                                              ▼
                                 scripts/check_data_quality.py
                                (Consolidated Trusted Data Gate)
```

## 3. Deliverables & Artifacts

| Artifact | Type | Purpose |
| :--- | :--- | :--- |
| `scripts/profile_data.py` | Script | Profiles row count, 13-column schema, timestamp bounds, null rates, and candidate keys (`15a70f3`, `13d81b8`). |
| `scripts/check_data_freshness.py` | Script | Evaluates `MAX(ingested_at)` age against `FRESH` (`< 3600s`), `WARNING` (`< 7200s`), and `STALE` (`>= 7200s`) (`01fd86d`). |
| `scripts/check_null_quality.py` | Script | Enforces zero-null rules on critical fields and monitors important/optional field completeness (`9d38012`). |
| `scripts/check_duplicates.py` | Script | Audits uniqueness of composite candidate key `(icao24, ingested_at)` (`5cd5fbb`). |
| `scripts/check_data_quality.py` | Script | Consolidated CLI dashboard aggregating freshness, null, and duplicate gates (`9fb98d4`). |

## 4. Schema & Grain Contracts
- **Target Object:** `live_flight_states` (13 columns)
- **Validated Candidate Key (Grain):** `(icao24, ingested_at)`
- **Field Criticality Tiers:**
  - **Critical (0% null tolerance):** `icao24`, `ingested_at`
  - **Important (monitored):** `callsign`, `latitude`, `longitude`, `velocity`
  - **Optional (nullable by telemetry state):** `time_position`, `baro_altitude`, `vertical_rate`
- **Freshness SLA Thresholds:** `FRESH` (`< 1 hour`), `WARNING` (`1–2 hours`), `STALE` (`> 2 hours`), evaluated in **Asia/Manila (`UTC+8`)** local time.

## 5. Validation & Operational Evidence

### Historical Point-in-Time DQ Dashboard Snapshot (2026-11-12)
```text
========================================
PROJECT AIRLINE DATA QUALITY DASHBOARD
========================================
Data Profile      | Rows: 2,094,798 (Coverage: 2026-11-05 to 2026-11-12)
Freshness         | Status: PASS (< 1 hour threshold)
Null Quality      | Status: PASS (0 critical field violations)
Duplicate Quality | Status: PASS (2,088,284+ rows audited, 0 duplicates, 0.0% rate)
Overall Quality   | Status: PASS
========================================
```

## 6. Key Engineering Decisions & Lessons Learned
- **Candidate Keys Must Be Proven, Not Assumed:** `icao24` alone is non-unique across time-series snapshots; profiling proved `(icao24, ingested_at)` provides `0.0%` duplication across `2M+` records.
- **Profile First, Measure Second, Enforce Third:** Quantifying natural telemetry null rates (e.g., `baro_altitude` on grounded aircraft) prevented false-positive pipeline failures while locking down critical identifiers.

## 7. Stage Outcome & Handoff
- [x] Full 13-column baseline profile and candidate key certification `(icao24, ingested_at)`
- [x] Automated freshness, null-tier, and duplicate checks consolidated in `scripts/check_data_quality.py`
- [x] Stage 2 commit history (`15a70f3`, `13d81b8`, `01fd86d`, `9d38012`, `5cd5fbb`, `9fb98d4`, `9366d19`)
