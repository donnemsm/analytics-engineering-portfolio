from pathlib import Path
import time
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Airspace Operations & Pipeline Observability",
    page_icon="\u2708\uFE0F",
    layout="wide",
)

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "airline_ops.db"


@st.cache_data(ttl=60, show_spinner=False)
def load_gold_datasets() -> dict[str, pd.DataFrame]:
    with duckdb.connect(str(DB_PATH), read_only=True) as conn:
        live_status = conn.execute("SELECT * FROM gold_pipeline_live_status;").df()
        daily_sla = conn.execute(
            "SELECT * FROM gold_pipeline_daily_sla ORDER BY run_date ASC;"
        ).df()
        congestion = conn.execute(
            "SELECT * FROM gold_airspace_congestion_30min ORDER BY observation_window ASC;"
        ).df()
        hotspots = conn.execute(
            "SELECT * FROM gold_corridor_hotspots ORDER BY congestion_rank ASC;"
        ).df()
    return {
        "live_status": live_status,
        "daily_sla": daily_sla,
        "congestion": congestion,
        "hotspots": hotspots,
    }


def main() -> None:
    st.title("\u2708\uFE0F Airspace Operations & Pipeline Observability")
    st.caption(
        "Medallion Lakehouse (Bronze -> Silver -> Gold) | DuckDB Read-Only Analytics Layer"
    )

    if not DB_PATH.exists():
        st.error(
            f"Database not found at `{DB_PATH}`. Run `python scripts/run_scheduler.py` first."
        )
        st.stop()

    col_refresh, _ = st.columns([1, 5])
    with col_refresh:
        if st.button("\U0001F504 Refresh Gold Data"):
            st.cache_data.clear()
            st.rerun()

    data = load_gold_datasets()
    live_df = data["live_status"]
    daily_df = data["daily_sla"]
    cong_df = data["congestion"]
    hot_df = data["hotspots"]

    if not live_df.empty:
        row = live_df.iloc[0]
        age_mins = round(float(row["bronze_age_seconds"]) / 60.0, 1)
        freshness = str(row["freshness_status"])
        health = str(row["overall_health_status"])

        k1, k2, k3, k4 = st.columns(4)
        k1.metric(
            label="Freshness Status",
            value=freshness,
            delta=f"{age_mins} min since Bronze ingest",
            delta_color="normal" if freshness == "FRESH" else "inverse",
        )
        k2.metric(
            label="Overall Pipeline Health",
            value=health,
            delta=f"{row['lifetime_success_rate_pct']:.1f}% lifetime success",
            delta_color="normal" if health == "GOOD" else "inverse",
        )
        k3.metric(
            label="30s Latency SLA Compliance",
            value=f"{row['lifetime_sla_30s_compliance_pct']:.1f}%",
            delta=f"Avg runtime: {row['lifetime_avg_duration_sec']:.2f}s",
        )
        k4.metric(
            label="Latest Silver Window (MNL)",
            value=str(row["latest_silver_window"])[:16],
            delta=f"Total runs: {int(row['lifetime_total_runs']):,}",
        )

    st.divider()

    tab_sla, tab_surge, tab_hotspots = st.tabs(
        [
            "\U0001F4CA Pipeline SLA & Reliability",
            "\U0001F4C8 Airspace Capacity & Surge Monitor",
            "\U0001F30D Global Corridor Hotspots",
        ]
    )
    with tab_sla:
        st.subheader("Daily Ingestion Reliability & Latency SLAs")
        if daily_df.empty:
            st.info("No daily SLA records available.")
        else:
            c1, c2 = st.columns(2)
            with c1:
                fig_sla = go.Figure()
                fig_sla.add_trace(
                    go.Scatter(
                        x=daily_df["run_date"],
                        y=daily_df["success_rate_pct"],
                        mode="lines+markers",
                        name="Success Rate (%)",
                        line=dict(color="#2E86C1", width=3),
                    )
                )
                fig_sla.add_trace(
                    go.Scatter(
                        x=daily_df["run_date"],
                        y=daily_df["sla_30s_compliance_pct"],
                        mode="lines+markers",
                        name="<=30s Latency SLA (%)",
                        line=dict(color="#28B463", width=3),
                    )
                )
                fig_sla.add_hline(
                    y=95.0,
                    line_dash="dash",
                    line_color="#E74C3C",
                    annotation_text="95% Target SLA",
                )
                fig_sla.update_layout(
                    title="Daily Success Rate vs. 30s Latency SLA (%)",
                    yaxis=dict(range=[0, 105], title="Percentage (%)"),
                    xaxis_title="Run Date (MNL)",
                    legend=dict(orientation="h", y=1.12),
                    height=380,
                )
                st.plotly_chart(fig_sla, width="stretch")

            with c2:
                fig_dur = go.Figure()
                fig_dur.add_trace(
                    go.Bar(
                        x=daily_df["run_date"],
                        y=daily_df["avg_duration_sec"],
                        name="Avg Duration (s)",
                        marker_color="#5DADE2",
                    )
                )
                fig_dur.add_trace(
                    go.Scatter(
                        x=daily_df["run_date"],
                        y=daily_df["p95_duration_sec"],
                        mode="lines+markers",
                        name="P95 Duration (s)",
                        line=dict(color="#E67E22", width=3),
                    )
                )
                fig_dur.add_hline(
                    y=30.0,
                    line_dash="dash",
                    line_color="#E74C3C",
                    annotation_text="30s SLA Threshold",
                )
                fig_dur.update_layout(
                    title="Ingestion Runtime: Average vs. P95 (Seconds)",
                    yaxis_title="Duration (s)",
                    xaxis_title="Run Date (MNL)",
                    legend=dict(orientation="h", y=1.12),
                    height=380,
                )
                st.plotly_chart(fig_dur, width="stretch")

            fig_vol = px.bar(
                daily_df,
                x="run_date",
                y="total_rows_ingested",
                text_auto=".2s",
                title="Daily Bronze State Vectors Ingested",
                labels={"run_date": "Run Date (MNL)", "total_rows_ingested": "Rows Ingested"},
                color_discrete_sequence=["#34495E"],
            )
            fig_vol.update_layout(height=300)
            st.plotly_chart(fig_vol, width="stretch")

            st.markdown("#### Daily SLA Audit Table")
            st.dataframe(
                daily_df.sort_values("run_date", ascending=False),
                width="stretch",
                hide_index=True,
            )

    with tab_surge:
        st.subheader("30-Minute Airborne Aircraft vs. 24h Rolling Baseline")
        if cong_df.empty:
            st.info("No airspace congestion windows available.")
        else:
            cong_df["observation_window"] = pd.to_datetime(
                cong_df["observation_window"]
            )
            window_choice = st.radio(
                "Observation Horizon",
                options=[
                    "Last 48 Hours (96 windows)",
                    "Last 7 Days (336 windows)",
                    "All Windows",
                ],
                index=1,
                horizontal=True,
            )

            if window_choice.startswith("Last 48 Hours"):
                plot_df = cong_df.tail(96).copy()
            elif window_choice.startswith("Last 7 Days"):
                plot_df = cong_df.tail(336).copy()
            else:
                plot_df = cong_df.copy()

            surges = plot_df[plot_df["surge_flag"] == True]  # noqa: E712

            m1, m2, m3 = st.columns(3)
            m1.metric("Windows Shown", f"{len(plot_df):,}")
            m2.metric(
                "Peak Airborne Aircraft",
                f"{int(plot_df['total_active_aircraft'].max()):,}",
            )
            m3.metric("Surge Anomalies (> +15% vs 24h)", f"{len(surges):,}")
            fig_surge = go.Figure()
            fig_surge.add_trace(
                go.Scatter(
                    x=plot_df["observation_window"],
                    y=plot_df["total_active_aircraft"],
                    mode="lines",
                    name="Active Airborne Aircraft",
                    line=dict(color="#1F618D", width=2.5),
                )
            )
            fig_surge.add_trace(
                go.Scatter(
                    x=plot_df["observation_window"],
                    y=plot_df["rolling_24h_avg_aircraft"],
                    mode="lines",
                    name="24h Rolling Baseline",
                    line=dict(color="#7F8C8D", width=2, dash="dot"),
                )
            )
            if not surges.empty:
                fig_surge.add_trace(
                    go.Scatter(
                        x=surges["observation_window"],
                        y=surges["total_active_aircraft"],
                        mode="markers",
                        name="Surge Flag (> +15%)",
                        marker=dict(color="#E74C3C", size=9, symbol="diamond"),
                    )
                )
            fig_surge.update_layout(
                title="Global Airborne Aircraft Density & Capacity Surges",
                xaxis_title="Observation Window (MNL)",
                yaxis_title="Distinct Aircraft (ICAO24)",
                legend=dict(orientation="h", y=1.1),
                height=440,
            )
            st.plotly_chart(fig_surge, width="stretch")

            if not surges.empty:
                st.markdown(
                    "#### Detected Capacity Surge Windows (> +15% vs. 24h Baseline)"
                )
                st.dataframe(
                    surges[
                        [
                            "observation_window",
                            "total_active_aircraft",
                            "rolling_24h_avg_aircraft",
                            "pct_vs_24h_baseline",
                            "active_grid_cells",
                            "peak_cell_density",
                        ]
                    ].sort_values("observation_window", ascending=False),
                    width="stretch",
                    hide_index=True,
                )

    with tab_hotspots:
        st.subheader("Airspace Corridor Congestion Hotspots")
        if hot_df.empty:
            st.info("No corridor hotspot records available.")
        else:
            available_tiers = [
                "Critical Corridor (Top 10%)",
                "High Density (Top 30%)",
                "Moderate Traffic",
                "Low Density",
            ]
            existing_tiers = [
                t for t in available_tiers if t in hot_df["congestion_tier"].unique()
            ]
            selected_tiers = st.multiselect(
                "Filter by Congestion Tier",
                options=existing_tiers,
                default=existing_tiers[:2]
                if len(existing_tiers) >= 2
                else existing_tiers,
            )

            filtered_hot = hot_df[hot_df["congestion_tier"].isin(selected_tiers)].copy()
            filtered_hot["lat_center"] = filtered_hot["lat_grid"] + 0.5
            filtered_hot["lon_center"] = filtered_hot["lon_grid"] + 0.5

            st.caption(
                f"Displaying {len(filtered_hot):,} of {len(hot_df):,} total airspace grid cells."
            )

            if not filtered_hot.empty:
                fig_map = px.scatter_geo(
                    filtered_hot,
                    lat="lat_center",
                    lon="lon_center",
                    color="p95_aircraft_count",
                    size="avg_aircraft_per_window",
                    hover_name="congestion_tier",
                    hover_data={
                        "congestion_rank": True,
                        "lat_grid": True,
                        "lon_grid": True,
                        "peak_aircraft_count": True,
                        "p95_aircraft_count": True,
                        "active_windows": True,
                        "lat_center": False,
                        "lon_center": False,
                    },
                    color_continuous_scale="YlOrRd",
                    projection="natural earth",
                    title="Global Airspace Corridor Density (Colored by P95 Aircraft, Sized by Window Avg)",
                )
                fig_map.update_layout(height=500, margin=dict(l=0, r=0, t=40, b=0))
                st.plotly_chart(fig_map, width="stretch")

                st.markdown("#### Top Ranked Congested Sectors")
                st.dataframe(
                    filtered_hot[
                        [
                            "congestion_rank",
                            "congestion_tier",
                            "lat_grid",
                            "lon_grid",
                            "peak_aircraft_count",
                            "p95_aircraft_count",
                            "avg_aircraft_per_window",
                            "active_windows",
                            "cumulative_aircraft_sightings",
                        ]
                    ].head(50),
                    width="stretch",
                    hide_index=True,
                )


if __name__ == "__main__":
    main()

