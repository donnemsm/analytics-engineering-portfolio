Analytics Engineering Portfolio



Production-grade data engineering, dimensional modeling, and observability projects built with Python, SQL, DuckDB, dbt Core, and Streamlit/Plotly.



Featured Projects





1\. Project Airline — End-to-End Flight Telemetry \& Airspace Observability Platform



Status: Complete | Stack: Python, DuckDB, SQL, Streamlit, Plotly, OpenSky REST API

An automated Medallion data platform ingesting live global aircraft state vectors on a 30-minute cadence (Asia/Manila, UTC+8) to track spatial-temporal airspace congestion and operational pipeline SLAs.

• Scale \& Reliability: Ingested 5.56M+ raw state vectors (0.0% duplicate composite keys) and curated 1.42M Silver rows across 635 windows and 8,304 global corridors.

• Data Quality \& Governance: Enforced 14/14 automated read-only data quality gates (5/5 Silver, 9/9 Gold), DENSE\_RANK() canonical snapshot deduplication, and explicit UTC-to-MNL timezone normalization.

• Lock-Free Executive BI: Built a cached Streamlit and Plotly dashboard backed by a hybrid SLA layer (materialized daily rollup table + dynamic LOCALTIMESTAMP freshness view) using read\_only=True connections and exponential IOException retry backoff.

• Documentation: Architecture \& Quickstart · ADR-001 (Bronze) · ADR-002 (Silver Event-Time)



2\. Project Financials — Kimball Star Schema \& Financial Ledger Warehouse (Up Next)



Status: In Design (Spec-First) | Stack: dbt Core, DuckDB / Cloud Warehouse, SQL

• Planned Scope: Dimensional financial data warehouse implementing a Kimball Star Schema, Slowly Changing Dimensions (SCD Type 2) via dbt snapshot, incremental fact models, and automated dbt test data contracts.

