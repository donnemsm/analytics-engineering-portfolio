# Project Airline

# ADR-001

## Designate live_flight_states as the Bronze Layer

### Status

Accepted

### Date

2026-11-15

---

## Context

Stage 3 was initiated to establish a Bronze historical storage layer for Project Airline.

The original implementation approach proposed the creation of a dedicated Bronze table:

`bronze_flight_states`

### Proposed Architecture

```text
OpenSky API
    ↓
ingest_flights.py
    ↓
live_flight_states
    ↓
bronze_flight_states
```

The assumption was that historical storage capabilities did not yet exist and would require a separate Bronze persistence layer.

---

## Decision Drivers

The following questions were investigated before implementation:

- Does historical retention already exist?
- Is the dataset append-only?
- Does the dataset preserve source fidelity?
- Is the candidate key valid at scale?
- Does an additional Bronze table provide meaningful value?

---

## Prerequisites Established

Prior to Stage 3, the platform already included:

- Operational run tracking
- Failure monitoring
- Runtime monitoring
- Freshness monitoring
- Null quality monitoring
- Duplicate monitoring
- Candidate key validation

These controls enabled the historical dataset to be evaluated using measurable evidence rather than architectural assumptions.

---

## Investigation

### Schema Validation

The `live_flight_states` table contains 13 columns representing:

- Aircraft identification
- Flight metadata
- Position information
- Flight state attributes
- Ingestion timestamp history

Key columns include:

- `icao24`
- `origin_country`
- `longitude`
- `latitude`
- `on_ground`
- `velocity`
- `ingested_at`

The presence of `ingested_at` enables time-series retention and historical analysis across all 13 raw OpenSky columns (`icao24`, `callsign`, `origin_country`, `time_position`, `last_contact`, `longitude`, `latitude`, `baro_altitude`, `on_ground`, `velocity`, `true_track`, `vertical_rate`, `ingested_at`).

**Finding:** `live_flight_states` already stores full source telemetry with deterministic timestamps.

### Historical Retention & Uniqueness Validation (Snapshot: 2026-11-15)

- **Coverage Window:** `2026-11-05` through `2026-11-15`
- **Total Rows Retained:** `2,488,773`
- **Composite Candidate Key `(icao24, ingested_at)`:** `2,488,773` distinct keys (`0` duplicates, `0.0%` duplicate rate)
- **Write Behavior (`scripts/ingest_flights.py`):** Strictly append-only `INSERT` operations; zero `DELETE`, `TRUNCATE`, or `UPDATE` statements touch `live_flight_states`.

---

## Decision

**Certify `live_flight_states` directly as the Bronze layer** rather than creating a redundant `bronze_flight_states` table.

### Approved Architecture

```text
OpenSky API ──▶ scripts/run_scheduler.py (:00 / :30 MNL)
                        │
                        ▼
             scripts/ingest_flights.py (Append-Only)
                        │
                        ▼
             live_flight_states (Certified Bronze Layer)
```

---

## Consequences

### Positive

- **Zero Storage Duplication:** Avoids doubling disk usage and I/O in embedded DuckDB (`db/airline_ops.db`).
- **Lower Cycle Latency:** Eliminates an unnecessary Bronze-to-Bronze copy step inside the 30-minute scheduler loop.
- **Full Auditability:** Preserves raw source fidelity and exact ingestion timestamps for downstream Silver deduplication (`ADR-002`).

### Trade-Offs

- **Naming Convention:** The physical table remains `live_flight_states` rather than carrying a `bronze_` prefix, requiring clear schema documentation in Stage summaries and `README.md`.

