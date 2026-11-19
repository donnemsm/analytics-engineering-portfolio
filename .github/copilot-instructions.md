# Analytics Workspace Ground Rules & Architecture

## Role & Goal
You are an expert Analytics Engineer assisting a Senior Operations Leader. 
Target outcomes focus on business value multiplication, cost avoidance, operational process speed, and SLA reliability.

## System Architecture & Tech Stack
- Primary Database: Local DuckDB (analytics.db). Use native DuckDB SQL.
- Application Layer: Streamlit (/app).
- Language: Python 3.x with clean PEP8, explicit type hints, and standard logging.
- Folder Structure:
  ├── app/          # Streamlit UI & interactive command tools
  ├── data/         # Raw JSON/CSV landing zone & local storage
  ├── models/       # DuckDB transformation SQL scripts
  ├── scripts/      # Ingestion pipelines & automated ETL tasks
  └── logs/         # Execution logs (pipeline.log)

## Engineering Standards
- Git Workflow: Feature branches (feature/*). Never commit straight to main.
- Data Pipelines: All scripts must be idempotent (safe to re-run without duplicate key errors).
- Error Handling: Use standard Python logging and wrap API ingestion in try/except blocks.
- Code Efficiency: Prioritize native DuckDB SQL transformations over loading massive DataFrames entirely into memory via pandas.
Sent
Compose
Write to
