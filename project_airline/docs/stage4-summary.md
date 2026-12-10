# Project Airline — Stage 4: Curated Spatial-Temporal Layer (Silver)

**Status:** COMPLETE  
**Branch / Key Commits:** `feature/stage4-silver-density` (`0202f2e`..`69dd422`)

## 1. Objective
Transform raw, append-only Bronze telemetry (`live_flight_states`) into an idempotent, event-time aligned, and sampling-normalized Silver spatial-temporal table (`silver_flight_density_30min`) free of transponder staleness and multi-poll sampling inflation.

## 2. Architecture & Data Flow

```text
live_flight_states (Bronze - Append-Only)
          │
          ▼
scripts/build_silver_flight_density.py (DENSE_RANK Deduplication + 30-Min Lookback Delete-Insert)
          │
          ▼
silver_flight_density_30min (Curated Silver Table)
          │
          ▼
scripts/validate_silver.py (Read-Only 5/5 Data Quality Gate)
```

## 3. Deliverables & Artifacts

| Artifact | Type | Purpose |
| :--- | :--- | :--- |
| `scripts/build_silver_flight_density.py` | Script | Materializes `silver_flight_density_30min` incrementally (or via `--full-refresh`) inside `BEGIN TRANSACTION / COMMIT` (`03c7d0d`, `8877a93`, `2b41f58`). |
| `scripts/validate_silver.py` | Script | Executes 5 read-only (`read_only=True`) data quality checks against Silver (`1096308`). |
| `scripts/run_scheduler.py` | Script | Wires incremental Silver build and validation sequentially after Bronze ingestion (`0202f2e`). |
| `docs/adr_002_silver_event_time.md` | ADR | Documents event-time bucketing, `DENSE_RANK()` canonical snapshot selection, and transactional delete-insert (`69dd422`). |

## 4. Schema & Grain Contracts
- **Target Object:** `silver_flight_density_30min` (`observation_window TIMESTAMP`, `lat_grid DOUBLE`, `lon_grid DOUBLE`, `aircraft_count BIGINT`)
- **Grain:** `(observation_window, lat_grid, lon_grid)` — 30-minute event-time window (`TIME_BUCKET(INTERVAL '30 minutes', TO_TIMESTAMP(time_position))`, rendered in local `Asia/Manila` session time) × `1° × 1°` spatial grid cell.
- **Timezone & Latency Semantics:**
  - `ingested_at` is stored as naive local **Asia/Manila (`UTC+8`)** and explicitly normalized via `EPOCH(ingested_at AT TIME ZONE 'Asia/Manila')` against UTC epoch `time_position`.
  - Freshness lag guard enforces `-5 <= lag_seconds <= 300` (`CLOCK_SKEW_TOLERANCE_SECONDS = -5`, `STALE_THRESHOLD_SECONDS = 300`).
- **Canonical Snapshot Filter:** `DENSE_RANK() OVER (PARTITION BY TIME_BUCKET(INTERVAL '30 minutes', ingested_at) ORDER BY ingested_at DESC) = 1` normalizes multi-poll windows to one canonical batch per 30-minute bucket.

## 5. Validation & Operational Evidence

### Point-in-Time Scale & DQ Verification (Snapshot: 2026-11-18)
- **Observation Window Range:** `2026-11-05 18:00:00` through `2026-11-18 21:30:00` MNL (`442` active windows, `974,866` curated rows).
- **Automated Silver DQ Suite (`scripts/validate_silver.py` — 5/5 PASS):**
  - `non_empty_table`: **PASS**
  - `no_null_keys_or_metrics`: **PASS**
  - `positive_aircraft_count`: **PASS**
  - `unique_grain_keys` (`0` duplicate `(observation_window, lat_grid, lon_grid)` keys): **PASS**
  - `valid_coordinate_bounds` (`lat` in `[-90, 90]`, `lon` in `[-180, 180]`): **PASS**

## 6. Key Engineering Decisions & Lessons Learned
- **Preserve Bronze Immutability, Normalize Sampling in Silver ([ADR-002](./adr_002_silver_event_time.md)):** Ranking ingestion batches via `DENSE_RANK()` in Silver eliminated artificial aircraft inflation during early multi-poll test windows without deleting Bronze audit history.
- **Explicit Timezone Normalization:** Naive DuckDB `TIMESTAMP` values require explicit `AT TIME ZONE 'Asia/Manila'` conversion before comparing against UTC Unix epoch `time_position` (preventing an 8-hour `28,800s` false-staleness bug).
- **Read-Only Consumer Isolation:** Running `validate_silver.py` with `read_only=True` prevents DuckDB single-writer lock conflicts during scheduler execution.

## 7. Stage Outcome & Handoff
- [x] Idempotent incremental Silver pipeline (`30-min` watermark lookback inside `BEGIN TRANSACTION / COMMIT`)
- [x] 5/5 automated read-only Silver DQ gate integrated into `scripts/run_scheduler.py`
- [x] Stage 4 commit history (`0202f2e`, `03c7d0d`, `8877a93`, `1096308`, `2b41f58`, `69dd422`)
