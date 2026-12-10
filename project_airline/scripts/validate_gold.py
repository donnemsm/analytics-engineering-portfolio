from pathlib import Path
import sys
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "airline_ops.db"


def validate_gold() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"DuckDB database not found at {DB_PATH}")

    checks = []
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        # 1. Non-empty checks across all 3 Gold tables + 1 live status view
        for obj in [
            "gold_airspace_congestion_30min",
            "gold_corridor_hotspots",
            "gold_pipeline_daily_sla",
            "gold_pipeline_live_status",
        ]:
            cnt = con.execute(f"SELECT COUNT(*) FROM {obj};").fetchone()[0]
            checks.append((f"{obj} non-empty", cnt > 0, f"rows={cnt}"))

        # 2. Grain uniqueness on materialized Gold tables
        dup_windows = con.execute("""
            SELECT COUNT(*) - COUNT(DISTINCT observation_window)
            FROM gold_airspace_congestion_30min;
        """).fetchone()[0]
        checks.append(("gold_airspace_congestion_30min unique grain", dup_windows == 0, f"dups={dup_windows}"))

        dup_cells = con.execute("""
            SELECT COUNT(*) - COUNT(DISTINCT (lat_grid, lon_grid))
            FROM gold_corridor_hotspots;
        """).fetchone()[0]
        checks.append(("gold_corridor_hotspots unique grain", dup_cells == 0, f"dups={dup_cells}"))

        dup_dates = con.execute("""
            SELECT COUNT(*) - COUNT(DISTINCT run_date)
            FROM gold_pipeline_daily_sla;
        """).fetchone()[0]
        checks.append(("gold_pipeline_daily_sla unique grain", dup_dates == 0, f"dups={dup_dates}"))

        # 3. Valid domain values on daily SLA table and live status view
        bad_daily = con.execute("""
            SELECT COUNT(*) FROM gold_pipeline_daily_sla
            WHERE daily_health_status NOT IN ('GOOD', 'FAIR', 'POOR')
               OR success_rate_pct < 0 OR success_rate_pct > 100;
        """).fetchone()[0]
        checks.append(("gold_pipeline_daily_sla valid domain", bad_daily == 0, f"invalid={bad_daily}"))

        bad_live = con.execute("""
            SELECT COUNT(*) FROM gold_pipeline_live_status
            WHERE overall_health_status NOT IN ('GOOD', 'FAIR', 'POOR')
               OR freshness_status NOT IN ('FRESH', 'WARNING', 'STALE');
        """).fetchone()[0]
        checks.append(("gold_pipeline_live_status valid domain", bad_live == 0, f"invalid={bad_live}"))

    passed = 0
    for name, ok, detail in checks:
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {name} ({detail})")
        if ok:
            passed += 1

    print(f"\nGold DQ Summary: {passed}/{len(checks)} checks passed.")
    if passed != len(checks):
        sys.exit(1)


if __name__ == "__main__":
    validate_gold()
