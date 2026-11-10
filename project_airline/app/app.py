from pathlib import Path
import duckdb
import streamlit as st

st.set_page_config(page_title="Airline Operations Viewer", layout="wide")

st.title("Airline Operations - Live Flight States")

db_path = Path("db/airline_ops.db")

if not db_path.exists():
  st.error(
      "Database not found at db/airline_ops.db. Run your ingestion worker"
      " first!"
  )
else:
  conn = duckdb.connect(str(db_path), read_only=True)

  # Direct query - no sidebars, no extra filters
  df = conn.execute("SELECT * FROM live_flight_states;").df()

  st.metric("Total Rows", len(df))
  st.dataframe(df, use_container_width=True)

  conn.close()
