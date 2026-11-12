Project Airline

Stage 2 - Trusted Data

Objective

Build data quality controls and monitoring before proceeding to Bronze, Silver, Gold, or Analytics layers.

Architecture

OpenSky API
      ↓
ingest_flights.py
      ↓
live_flight_states
      ↓
Data Quality Controls
      ↓
Trusted Data

Data Quality Framework

Artifacts:

scripts/profile_data.py
scripts/check_data_freshness.py
scripts/check_null_quality.py
scripts/check_duplicates.py
scripts/check_data_quality.py
    
Sprint 2.1 - Source Data Profiling

Implemented:

Dataset row count analysis

Column inventory

Data type inventory

Timestamp coverage analysis

Null analysis

Completeness metrics

Candidate key analysis

Commit: 

13d81b8  Add source data profiling report

Outcome:

Established a data quality baseline and documented the characteristics of the live_flight_states dataset.

Key Findings:

Rows Profiled:

2,000,000+

Columns:

13

Coverage Window:

2026-11-05 through 2026-11-12

Candidate Key:

(icao24, ingested_at)

Sprint 2.2 - Freshness Validation

Implemented:

Latest record detection

Data age calculation

Freshness status rules

Freshness reporting

Primary Artifact:

scripts/check_data_freshness.py

Outcome:

Dataset freshness can now be measured and monitored.

Freshness Rules:

FRESH

< 1 hour

WARNING

1–2 hours

STALE

> 2 hours

Sprint 2.3 - Null Quality Analysis

Implemented:

Critical field monitoring

Important field monitoring

Optional field classification

Null quality reporting

Primary Artifact:

scripts/check_null_quality.py

Outcome:

Null quality standards established for operational monitoring.

Critical Fields:

icao24

ingested_at

Important Fields:

callsign

latitude

longitude

velocity

Optional Fields:

time_position

baro_altitude

vertical_rate

Sprint 2.4 - Duplicate Detection

Implemented:

Candidate key validation

Duplicate rate calculation

Duplicate quality reporting

Primary Artifact:

scripts/check_duplicates.py

Outcome:

Validated that the identified candidate key contains no duplicate records.

Results:

Total Rows:
2,088,284+

Duplicate Rows:
0

Duplicate Rate:
0.0%

Candidate Key:

(icao24, ingested_at)

Assessment:

PASS

Sprint 2.5 - Data Quality Monitoring

Implemented:

Consolidated data quality dashboard

Freshness quality monitoring

Null quality monitoring

Duplicate quality monitoring

Overall quality status reporting

Primary Artifact:

scripts/check_data_quality.py

Outcome:

Data quality monitoring evolved into an operational reporting utility.

Current Data Quality Dashboard

Sample Output:

========================================
PROJECT AIRLINE DATA QUALITY DASHBOARD
========================================

Data Profile
--------------------
Rows: 2,094,798

Freshness
--------------------
Status: PASS

Null Quality
--------------------
Status: PASS

Duplicate Quality
--------------------
Status: PASS

Overall Data Quality
--------------------
Status: PASS

========================================
END OF DASHBOARD
========================================

Data Quality Findings

Freshness

Status:

PASS

Assessment:

Data remains current and within freshness thresholds.

Null Quality

Status:

PASS

Assessment:

No critical field violations detected.

Duplicate Quality

Status:

PASS

Assessment:

No candidate key violations detected.

Candidate Key

(icao24, ingested_at)

Assessment:

Unique across all profiled records.

Engineering Lessons Learned

Profiling Before Enforcement

Decision:

Profile first

Measure second

Enforce third

Data Quality Before Historical Storage

Decision:

No Bronze Layer

No Silver Layer

No Gold Layer

until data quality controls have been established.

Candidate Keys Must Be Proven

Assumption:

icao24

Potential Key

Validation Result:

Not Unique

Validated Key:

(icao24, ingested_at)

Stage 2 Commit History

9fb98d4  Add consolidated data quality dashboard
5cd5fbb Add duplicate quality monitoring
9d38012 Add null quality monitoring
01fd86d Add data freshness monitoring
13d81b8 Add source data profiling report
15a70f3 Add data profiling row count inventory and null analysis



Stage 2 Assessment

Freshness Monitoring      9/10

Null Quality             9/10

Duplicate Detection      9/10

Data Quality Monitoring  9/10

Bronze Layer             Not Started

Silver Layer             Not Started

Gold Layer               Not Started

Stage 2 Outcome

Project Airline evolved from:

Monitored Ingestion Pipeline

into:

Trusted Ingestion Pipeline

with:

✅ Source Data Profiling

✅ Freshness Validation

✅ Null Quality Analysis

✅ Duplicate Detection

✅ Candidate Key Validation

✅ Data Quality Monitoring

✅ Data Quality Dashboard

✅ Data Quality Documentation

✅ Stage Handoff Capability

Stage 2 Status

COMPLETE