Project Airline

Stage 3 \- Historical Data Platform (Bronze)

Objective

Establish a historical data platform capable of supporting long\-term flight observation analysis and future Silver and Gold layer development.

Architecture

OpenSky API ↓ ingest\_flights.py ↓ live\_flight\_states ↓ Bronze Layer

Stage 3 Investigation

Before implementing a dedicated Bronze table, the existing platform architecture was validated to determine whether historical storage capabilities already existed.

The investigation included:

- Historical retention validation
- Ingestion behavior review
- Candidate key validation
- Duplicate analysis
- Ingestion cadence analysis
- Historical coverage analysis

Key Findings

Historical Retention

Dataset Coverage:

2026\-11\-05 through 2026\-11\-15

Rows Retained:

2,488,773

Assessment:

Historical observations are being preserved.

Ingestion Behavior

Review of ingest\_flights.py confirmed that observations are inserted into live\_flight\_states using append\-only ingestion.

No logic exists to:

- Delete observations
- Truncate the table
- Overwrite historical data

Assessment:

Historical growth occurs naturally through ingestion.

Candidate Key Validation

Validated Candidate Key:

(icao24, ingested\_at)

Validation Results:

Total Rows: 2,488,773

Distinct Candidate Keys: 2,488,773

Duplicate Rows: 0

Duplicate Rate: 0.0%

Assessment:

PASS

Ingestion Cadence Analysis

Historical ingestion runs were reviewed using operational metadata.

Observed Results:

2026\-11\-10: 2 successful runs

2026\-11\-12: 10 successful runs

2026\-11\-13: 43 successful runs

2026\-11\-14: 40 successful runs

2026\-11\-15: 27 successful runs

Assessment:

The platform is accumulating observations across multiple ingestion cycles and multiple days.

Aircraft Observation Analysis

Historical observations support:

- Country\-level traffic analysis
- Airborne\-only filtering using on\_ground = FALSE
- Time\-series analysis
- Future density calculations

Assessment:

The dataset already supports Bronze\-layer analytical requirements.

Architecture Decision

Original Proposal

OpenSky API ↓ live\_flight\_states ↓ bronze\_flight\_states

Final Decision

OpenSky API ↓ live\_flight\_states

Bronze Layer = live\_flight\_states

Rationale

Validation demonstrated that live\_flight\_states already satisfies Bronze\-layer characteristics:

- Historical retention
- Append\-only growth
- Source fidelity
- Time\-series preservation
- Candidate key integrity
- Zero duplicate rate

Creating a separate bronze\_flight\_states table would duplicate data already being retained and increase operational complexity without providing additional value.

Engineering Lessons Learned

Validate Before Building

Assumption:

A dedicated Bronze table was required.

Validation Result:

The existing dataset already functioned as a Bronze layer.

Decision:

Validate architectural assumptions before introducing new storage components.

Historical Storage Can Emerge Naturally

Append\-only ingestion combined with operational metadata can create a historical platform before a formal Bronze designation exists.

Architecture Should Follow Evidence

Technology patterns and reference architectures should be validated against the implemented system before adoption.

Stage 3 Outcome

Project Airline evolved from:

Trusted Ingestion Pipeline

into:

Historical Data Platform

with:

✅ Historical Retention Validation

✅ Historical Coverage Analysis

✅ Ingestion Cadence Validation

✅ Candidate Key Validation

✅ Duplicate Validation

✅ Bronze Layer Certification

✅ Architecture Decision Validation

Final Bronze Layer

live\_flight\_states

Future Stages

Silver Layer: Not Started

Gold Layer: Not Started

Stage 3 Status

COMPLETE

