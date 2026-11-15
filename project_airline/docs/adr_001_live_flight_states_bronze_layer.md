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

The presence of `ingested_at` enables time-series retention and historical analysis.

**Finding**

