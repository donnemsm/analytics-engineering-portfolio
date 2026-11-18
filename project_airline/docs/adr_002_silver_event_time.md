# Project Airline

# ADR-002

## Event-Time Windowing, Snapshot Deduplication, and Incremental Delete-Insert for Silver Layer

### Status

Accepted

### Date

2026-11-18

---

## Context

Stage 4 required transforming raw, append-only aircraft state vectors in `live_flight_states` (Bronze) into an aggregated spatial-temporal table (`silver_flight_density_30min`) suitable for congestion analysis and dashboarding.

Four architectural challenges emerged during implementation:

1. **Temporal Drift:** Aircraft transponder timestamps (`time_position`, Unix epoch UTC) lag behind pipeline ingestion timestamps (`ingested_at`), which were stored as naive `TIMESTAMP` values in local `Asia/Manila` (`UTC+8`) context.
2. **Stale Telemetry:** OpenSky API responses occasionally include cached transponder pings delayed by several minutes, distorting active airspace density.
3. **Irregular Historical Sampling Cadence:** Early development runs executed multiple manual ingestions within single 30-minute windows. Because airborne jets traverse multiple `1° × 1°` grid cells within 30 minutes, aggregating all runs within a multi-poll window artificially inflates occupied cell counts compared to single-poll scheduled windows.
4. **Incremental Idempotency & Concurrency:** Rebuilding the full historical table every 30 minutes does not scale, while DuckDB enforces a single-writer lock per database file.

---

## Decisions

### 1. Canonical Snapshot Deduplication (`DENSE_RANK()`)

Within each 30-minute ingestion bucket (`TIME_BUCKET(INTERVAL '30 minutes', ingested_at)`), batches are ranked by `ingested_at DESC` and filtered to `snapshot_rank = 1`. This normalizes sampling density to one point-in-time snapshot per 30-minute interval without mutating append-only Bronze storage.

### 2. Event-Time Bucketing (`time_position`) with Freshness Lag Guard

Deduplicated observations are bucketed using `TIME_BUCKET(INTERVAL '30 minutes', TO_TIMESTAMP(time_position))` and filtered via:

```sql
(EPOCH(ingested_at AT TIME ZONE 'Asia/Manila') - time_position) BETWEEN -5 AND 300
```

### 3. Transactional Incremental Delete-Insert with Lookback Buffer

Incremental runs query `MAX(observation_window)`, subtract `INTERVAL '30 minutes'` to establish a boundary lookback watermark, and execute `DELETE` + `INSERT` inside an explicit `BEGIN TRANSACTION / COMMIT` block (with `ROLLBACK` on exception).

### 4. Sequential Execution & Read-Only Validation Isolation

- `run_scheduler.py` executes Bronze ingestion (`ingest_flights.py`) and Silver transformation (`build_silver_flight_density.py`) sequentially using repository-anchored `Path(__file__)` resolution.
- Downstream data quality checks (`validate_silver.py`) and BI consumers connect strictly with `read_only=True`.

---

## Consequences

### Positive

- **Statistically Comparable Windows:** Eliminates multi-run inflation while keeping `live_flight_states` 100% immutable.
- **Zero Duplicate Keys:** Verified `0` duplicate grain keys across `974,866` rows and `442` active windows.
- **Crash-Safe Atomicity & Lock-Free Reads:** Explicit transactions prevent partial writes, while `read_only=True` prevents lock contention.

### Trade-Offs

- **Full-Refresh Requirement for Historical Logic Changes:** Modifications to snapshot ranking or freshness thresholds require executing `build_silver_flight_density.py --full-refresh` to restate historical windows.
