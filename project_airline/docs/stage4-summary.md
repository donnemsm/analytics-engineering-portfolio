# Project Airline

## Stage 4 - Curated Spatial-Temporal Layer (Silver)

### Objective

Establish an idempotent, event-time aligned, and sampling-normalized Silver aggregation layer (`silver_flight_density_30min`) capable of supporting downstream Gold KPIs, congestion analytics, and BI visualization without raw telemetry noise or duplicate sampling bias.

### Architecture

```text
live_flight_states (Bronze - Append-Only)
    ↓
build_silver_flight_density.py (Snapshot Deduplication + Event-Time Delete-Insert)
    ↓
silver_flight_density_30min (Silver)
    ↓
validate_silver.py (Read-Only Data Quality Gate)
```

---

### Stage 4 Investigation & Engineering Controls

Before certifying the Silver layer, raw Bronze telemetry was analyzed for temporal drift, transponder staleness, irregular manual sampling frequency, and incremental replay safety:

- Event-time vs. ingestion-time alignment (`time_position` vs. `ingested_at`)
- Timezone normalization between naive `Asia/Manila` (`UTC+8`) storage and UTC epoch seconds
- Stale transponder latency filtering (`>300` seconds lag)
- Ingestion snapshot deduplication (`DENSE_RANK()` to select 1 canonical batch per 30-minute bucket)
- Spatial grid discretization (`1° × 1°` latitude/longitude buckets)
- Incremental boundary window idempotency (`30-minute` watermark lookback)
- DuckDB single-writer concurrency isolation

---

### Key Findings & Validation Metrics

#### Dataset Coverage & Scale

- **Observation Window Range:** `2026-11-05 18:00:00` through `2026-11-18 21:30:00`
- **Active 30-Minute Windows:** `442`
- **Curated Silver Rows:** `974,866`
- **Grain:** `(observation_window, lat_grid, lon_grid)`

#### Data Quality & Freshness Filtering

Raw `live_flight_states` vectors pass through strict Silver quality predicates prior to aggregation:

- Airborne aircraft only (`on_ground = FALSE`)
- Valid geographic bounds (`latitude BETWEEN -90 AND 90`, `longitude BETWEEN -180 AND 180`)
- Non-null `time_position` and `ingested_at`
- Freshness latency guard: `(EPOCH(ingested_at AT TIME ZONE 'Asia/Manila') - time_position) BETWEEN -5 AND 300`
- Canonical snapshot selection: `DENSE_RANK() OVER (PARTITION BY TIME_BUCKET(INTERVAL '30 minutes', ingested_at) ORDER BY ingested_at DESC) = 1`

#### Automated Silver DQ Suite (`validate_silver.py`)

Executed via `duckdb.connect(..., read_only=True)` to prevent write-lock contention:

- `non_empty_table`: **PASS**
- `no_null_keys_or_metrics`: **PASS**
- `positive_aircraft_count`: **PASS**
- `unique_grain_keys` (`0` duplicates across `974,866` rows): **PASS**
- `valid_coordinate_bounds`: **PASS**

---

### Engineering Lessons Learned

#### Preserve Bronze Immutability, Normalize Sampling in Silver

During early development, multiple ad-hoc ingestion runs occurred inside single 30-minute intervals. Rather than deleting historical rows from append-only `live_flight_states`, ranking batches via `DENSE_RANK()` in Silver preserves full Bronze auditability while ensuring statistically consistent 30-minute snapshots.

#### Timezone Semantics Must Be Explicit

Naive `TIMESTAMP` columns in DuckDB do not carry offset metadata. Explicitly normalizing `ingested_at AT TIME ZONE 'Asia/Manila'` before computing epoch differences prevented an 8-hour (`28,800s`) false-staleness bug.

#### Isolate Read-Only Consumers

Separating write transformations (`build_silver_flight_density.py`) from read-only validation (`validate_silver.py`) and BI layers ensures zero concurrency failures on embedded analytical databases.

---

### Stage 4 Outcome

- ✅ Timezone-Normalized Event-Time Alignment
- ✅ Stale Transponder & Geospatial Bounds Filtering
- ✅ Canonical 30-Minute Snapshot Deduplication (`DENSE_RANK()`)
- ✅ Idempotent Incremental Delete-Insert Pipeline
- ✅ Sequential Scheduler Orchestration (`run_scheduler.py`)
- ✅ Automated Read-Only Data Quality Gate (`validate_silver.py`)
- ✅ Architecture Decision Record (`ADR-002`)

### Final Silver Table

`silver_flight_density_30min`

### Stage 4 Status

**COMPLETE**
