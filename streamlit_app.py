"""
PMPML Smart Fleet Analytics — Interactive 4-Layer Decision Suite (Streamlit).

In-memory simulation replicating the AWS Big Data pipeline telemetry schemas
(`src/pmpml_generator.py`, `src/signal_telemetry_generator.py`) and Amazon Athena
enrichment logic (`sql/02_enriched_analytics_ctas.sql`) without writing data files
to disk or connecting to live AWS / RDS infrastructure.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# 1. PAGE CONFIG & CONSTANTS (Matched to src/pmpml_generator.py & Athena SQL)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="PMPML Smart Fleet Analytics | 4-Layer Decision Suite",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded",
)

NUM_BUSES = 2000
NUM_CNG = 1500
NUM_SIGNALS = 100
BUS_REPORT_INTERVAL_SEC = 3
SIGNAL_INTERVAL_SEC = 5

LAT_MIN, LAT_MAX = 18.45, 18.65
LON_MIN, LON_MAX = 73.75, 73.95
ROUTES = ["R-10", "R-12", "R-20", "R-42", "R-100"]
FUEL_TYPES = ["CNG", "Electric"]
SIGNAL_PHASES = ["Red", "Amber", "Green"]

SIGNAL_BOX_DEG = 0.01  # ±0.01° bounding box from sql/02_enriched_analytics_ctas.sql
EARTH_RADIUS_KM = 6371.0

# Verified AWS Pipeline Snapshot Metrics (from README.md)
VERIFIED_SNAPSHOT = {
    "records_processed": "13,914,542",
    "parquet_footprint": "42 GB",
    "high_risk_flagged": "47",
    "avg_speed_kmh": "30.00 km/h",
    "hard_braking_events": "145,389",
    "avg_distance_m": "826.00 m",
    "query_latency": "< 3s",
}

FUEL_COLORS = {"CNG": "#E66C37", "Electric": "#118DFF"}
RISK_COLORS = {
    "High Risk": "#D13438",
    "Moderate Risk": "#F2C80F",
    "Low Risk": "#107C10",
}
PHASE_COLORS = {"Red": "#D13438", "Amber": "#F2C80F", "Green": "#107C10"}


# ---------------------------------------------------------------------------
# 2. IN-MEMORY TELEMETRY SIMULATION & ATHENA-EQUIVALENT ENRICHMENT
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def generate_enriched_telemetry(seed: int, num_bursts: int) -> pd.DataFrame:
    """
    Simulate 2,000 buses (1,500 CNG + 500 EV) and 100 traffic signals in memory
    across `num_bursts` consecutive 3-second telemetry pings, then apply the exact
    Athena SQL enrichment formulas from `sql/02_enriched_analytics_ctas.sql`.
    """
    rng = np.random.default_rng(seed)

    # Fleet static/initial state (PMPML-C0001..C1500, PMPML-E1501..E2000)
    indices = np.arange(1, NUM_BUSES + 1)
    is_ev = indices > NUM_CNG
    bus_vins = np.array(
        [f"PMPML-{'E' if ev else 'C'}{idx:04d}" for idx, ev in zip(indices, is_ev)]
    )
    fuel_types = np.where(is_ev, "Electric", "CNG")
    route_ids = rng.choice(ROUTES, size=NUM_BUSES)

    bus_lat = np.round(rng.uniform(LAT_MIN, LAT_MAX, size=NUM_BUSES), 6)
    bus_lon = np.round(rng.uniform(LON_MIN, LON_MAX, size=NUM_BUSES), 6)
    odo_km = rng.integers(10000, 150001, size=NUM_BUSES).astype(float)

    # Signal initial state (SIGNAL-001..SIGNAL-100)
    signal_ids = np.array([f"SIGNAL-{i:03d}" for i in range(1, NUM_SIGNALS + 1)])
    sig_lat = np.round(rng.uniform(LAT_MIN, LAT_MAX, size=NUM_SIGNALS), 6)
    sig_lon = np.round(rng.uniform(LON_MIN, LON_MAX, size=NUM_SIGNALS), 6)
    sig_phase_idx = rng.integers(0, 3, size=NUM_SIGNALS)  # 0:Red, 1:Amber, 2:Green
    sig_remaining = rng.integers(5, 91, size=NUM_SIGNALS)

    base_epoch_ms = 1763202600000  # Deterministic anchor timestamp for clean axis formatting
    burst_frames: list[pd.DataFrame] = []

    for burst in range(num_bursts):
        ts_ms = base_epoch_ms + burst * BUS_REPORT_INTERVAL_SEC * 1000

        # Advance signal phases (Red -> Green -> Amber -> Red)
        for s_i in range(NUM_SIGNALS):
            if sig_remaining[s_i] <= 0:
                cur = sig_phase_idx[s_i]
                if cur == 0:  # Red -> Green
                    sig_phase_idx[s_i] = 2
                    sig_remaining[s_i] = int(rng.integers(30, 91))
                elif cur == 2:  # Green -> Amber
                    sig_phase_idx[s_i] = 1
                    sig_remaining[s_i] = int(rng.integers(3, 6))
                else:  # Amber -> Red
                    sig_phase_idx[s_i] = 0
                    sig_remaining[s_i] = int(rng.integers(30, 91))
            else:
                sig_remaining[s_i] -= SIGNAL_INTERVAL_SEC

        sig_phases = np.array([SIGNAL_PHASES[p] for p in sig_phase_idx])

        # Bus telemetry burst matching src/pmpml_generator.py
        speed_kmh = np.round(rng.uniform(0.0, 60.0, size=NUM_BUSES), 2)

        vibration = rng.uniform(1.0, 3.0, size=NUM_BUSES)
        spike_mask = rng.random(NUM_BUSES) < 0.05
        vibration[spike_mask] = rng.uniform(8.0, 10.0, size=int(spike_mask.sum()))
        vibration = np.round(vibration, 2)

        engine_temp_c = np.where(
            ~is_ev, np.round(rng.uniform(70.0, 95.0, size=NUM_BUSES), 2), 0.0
        )
        battery_soc_pct = np.where(
            is_ev, np.round(rng.uniform(10.0, 95.0, size=NUM_BUSES), 2), 0.0
        )
        fuel_flow_rate_lpm = np.where(
            ~is_ev, np.round(rng.uniform(0.2, 1.8, size=NUM_BUSES), 3), 0.0
        )
        power_draw_kw = np.where(
            is_ev, np.round(rng.uniform(10.0, 70.0, size=NUM_BUSES), 3), 0.0
        )

        distance_inc_km = np.round((speed_kmh / 3600.0) * BUS_REPORT_INTERVAL_SEC, 5)
        odo_km = odo_km + distance_inc_km
        bus_lat = np.round(bus_lat + rng.uniform(-0.0005, 0.0005, size=NUM_BUSES), 6)
        bus_lon = np.round(bus_lon + rng.uniform(-0.0005, 0.0005, size=NUM_BUSES), 6)

        # Fuel-specific maintenance_risk_score (sql/02_enriched_analytics_ctas.sql)
        maintenance_risk_score = np.where(
            ~is_ev,
            (vibration * 8.0) + (engine_temp_c * 0.4),
            100.0 - (battery_soc_pct * 0.1),
        )
        maintenance_risk_score = np.round(maintenance_risk_score, 2)

        # Vectorized Haversine distance within ±0.01° lat/lon window (2000 x 100)
        dlat = np.radians(bus_lat[:, None] - sig_lat[None, :])
        dlon = np.radians(bus_lon[:, None] - sig_lon[None, :])
        lat1_rad = np.radians(bus_lat[:, None])
        lat2_rad = np.radians(sig_lat[None, :])

        a = (
            np.sin(dlat / 2.0) ** 2
            + np.cos(lat1_rad) * np.cos(lat2_rad) * (np.sin(dlon / 2.0) ** 2)
        )
        dist_km_matrix = EARTH_RADIUS_KM * 2.0 * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))

        in_box = (
            (np.abs(bus_lat[:, None] - sig_lat[None, :]) < SIGNAL_BOX_DEG)
            & (np.abs(bus_lon[:, None] - sig_lon[None, :]) < SIGNAL_BOX_DEG)
        )
        masked_dist = np.where(in_box, dist_km_matrix, np.inf)
        nearest_idx = np.argmin(masked_dist, axis=1)
        nearest_dist_km = masked_dist[np.arange(NUM_BUSES), nearest_idx]
        has_signal = np.isfinite(nearest_dist_km)

        matched_signal_id = np.where(has_signal, signal_ids[nearest_idx], "Outside ±0.01°")
        matched_phase = np.where(has_signal, sig_phases[nearest_idx], "Unmatched")
        matched_remaining = np.where(has_signal, sig_remaining[nearest_idx], np.nan)
        distance_to_signal_km = np.where(has_signal, np.round(nearest_dist_km, 4), np.nan)
        distance_to_signal_m = np.where(
            has_signal, np.round(nearest_dist_km * 1000.0, 2), np.nan
        )

        burst_frames.append(
            pd.DataFrame(
                {
                    "bus_vin": bus_vins,
                    "ping_step": burst + 1,
                    "timestamp": ts_ms,
                    "route_id": route_ids,
                    "fuel_type": fuel_types,
                    "bus_lat": bus_lat,
                    "bus_lon": bus_lon,
                    "speed_kmh": speed_kmh,
                    "odo_reading_km": np.round(odo_km, 3),
                    "vibration_score": vibration,
                    "engine_temp_c": engine_temp_c,
                    "battery_soc_pct": battery_soc_pct,
                    "fuel_flow_rate_lpm": fuel_flow_rate_lpm,
                    "power_draw_kw": power_draw_kw,
                    "maintenance_risk_score": maintenance_risk_score,
                    "signal_id": matched_signal_id,
                    "current_phase": matched_phase,
                    "time_remaining_sec": matched_remaining,
                    "distance_to_signal_km": distance_to_signal_km,
                    "distance_to_signal_m": distance_to_signal_m,
                }
            )
        )

    df = pd.concat(burst_frames, ignore_index=True)
    df.sort_values(["bus_vin", "timestamp"], inplace=True, kind="mergesort")
    df["event_time"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True).dt.tz_convert(
        "Asia/Kolkata"
    )
    df["ping_label"] = df["event_time"].dt.strftime("%H:%M:%S")

    # Athena LAG(speed_kmh, 1) OVER (PARTITION BY bus_vin ORDER BY timestamp)
    speed_delta = df.groupby("bus_vin", sort=False)["speed_kmh"].diff()
    df["acceleration_rate"] = np.round(speed_delta / 3.6, 3)
    df["hard_braking_flag"] = (speed_delta < -5.0).astype(int)

    return df.reset_index(drop=True)


def classify_risk_tier(score: float) -> str:
    """Rule-based risk tier classification matching the 4-layer analytics suite."""
    if score >= 80.0:
        return "High Risk"
    if score >= 50.0:
        return "Moderate Risk"
    return "Low Risk"


def prescribe_action(row: pd.Series) -> str:
    """Rule-based prescriptive maintenance action matching Power BI Recommendation Matrix."""
    if row["avg_risk_score"] >= 80.0 or row["max_vibration"] >= 8.0:
        return "Immediate Depot Inspection"
    if row["avg_risk_score"] >= 50.0 or row["hard_braking_events"] >= 2:
        return "Schedule Maintenance"
    return "Continue Normal Operation"


def make_gauge(title: str, value: int, maximum: int, color: str) -> go.Figure:
    """Create a Power BI-style gauge indicator for Predictive Risk tiers."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            title={"text": title, "font": {"size": 15}},
            number={"font": {"size": 30}},
            gauge={
                "axis": {"range": [0, max(maximum, 1)]},
                "bar": {"color": color},
                "bgcolor": "#F0F2F6",
                "borderwidth": 0,
            },
        )
    )
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=45, b=10))
    return fig


def make_pune_map(latest_df: pd.DataFrame) -> go.Figure:
    """Render Pune GPS bus scatter map using scatter_mapbox with graceful fallback."""
    hover_cols = {
        "bus_vin": True,
        "route_id": True,
        "speed_kmh": ":.1f",
        "maintenance_risk_score": ":.1f",
        "bus_lat": ":.4f",
        "bus_lon": ":.4f",
    }
    if hasattr(px, "scatter_mapbox"):
        fig = px.scatter_mapbox(
            latest_df,
            lat="bus_lat",
            lon="bus_lon",
            color="fuel_type",
            color_discrete_map=FUEL_COLORS,
            hover_name="bus_vin",
            hover_data=hover_cols,
            zoom=10.6,
            center={"lat": 18.55, "lon": 73.85},
            mapbox_style="open-street-map",
            height=410,
        )
    elif hasattr(px, "scatter_map"):
        fig = px.scatter_map(
            latest_df,
            lat="bus_lat",
            lon="bus_lon",
            color="fuel_type",
            color_discrete_map=FUEL_COLORS,
            hover_name="bus_vin",
            hover_data=hover_cols,
            zoom=10.6,
            center={"lat": 18.55, "lon": 73.85},
            map_style="open-street-map",
            height=410,
        )
    else:
        fig = px.scatter(
            latest_df,
            x="bus_lon",
            y="bus_lat",
            color="fuel_type",
            color_discrete_map=FUEL_COLORS,
            hover_name="bus_vin",
            hover_data=hover_cols,
            height=410,
            labels={"bus_lon": "Longitude", "bus_lat": "Latitude"},
        )
    fig.update_layout(
        title="Pune Fleet GPS Distribution (Latest Ping per Bus)",
        margin=dict(l=10, r=10, t=42, b=10),
        legend_title_text="Fuel Type",
    )
    return fig


# ---------------------------------------------------------------------------
# 3. SIDEBAR CONTROLS
# ---------------------------------------------------------------------------
st.sidebar.title("Fleet Simulation Controls")
st.sidebar.caption(
    "Filters and simulation parameters update the in-memory Pune fleet telemetry."
)

selected_routes = st.sidebar.multiselect(
    "Routes",
    options=ROUTES,
    default=ROUTES,
)

selected_fuels = st.sidebar.multiselect(
    "Fuel Types",
    options=FUEL_TYPES,
    default=FUEL_TYPES,
)

sim_seed = int(
    st.sidebar.number_input(
        "Simulation Seed",
        min_value=0,
        max_value=999999,
        value=42,
        step=1,
        help="Deterministic seed controlling bus GPS, speed, sensor readings, and signal phases.",
    )
)

num_bursts = st.sidebar.slider(
    "Time-Step Bursts (3s pings / bus)",
    min_value=2,
    max_value=6,
    value=4,
    step=1,
    help="At least 2 consecutive pings are required to compute LAG() acceleration and hard-braking flags.",
)

st.sidebar.divider()
st.sidebar.markdown(
    "**Athena SQL Formulas Implemented:**\n"
    "- CNG Risk: `(vibration * 8) + (engine_temp * 0.4)`\n"
    "- EV Risk: `100 - (battery_soc * 0.1)`\n"
    "- Hard Braking: `speed_delta < -5 km/h`\n"
    "- Proximity: Haversine within `±0.01°` signal box"
)


# ---------------------------------------------------------------------------
# 4. HEADER, DISCLOSURE BANNER & VERIFIED PIPELINE SNAPSHOT
# ---------------------------------------------------------------------------
st.title("PMPML Smart Fleet Analytics — 4-Layer Decision Suite")
st.caption(
    "Interactive Streamlit Replica of the Power BI DirectQuery Suite | Simulated Pune Public Transit Telemetry"
)

st.info(
    "**Architecture & Simulation Notice:** This interactive app generates Pune bus (`2,000` buses: "
    "`1,500` CNG + `500` Electric) and traffic-signal (`100` intersections) telemetry **in memory**, "
    "mirroring `src/pmpml_generator.py`, `src/signal_telemetry_generator.py`, and `sql/02_enriched_analytics_ctas.sql`. "
    "Live Power BI **Publish-to-Web is disabled** on the institutional student tenant, and the AWS RDS SQL Server / "
    "Amazon Athena infrastructure is kept offline for cost control and credential security."
)

with st.expander("Quick Guide: How to Use This Fleet Suite & Key Concepts Explained", expanded=False):
    st.markdown(
        """
        **How to explore the 4 analytical layers:**
        - Use the **left sidebar** to filter by route (`R-10`–`R-100`), fuel type (`CNG` / `Electric`), random seed, or number of 3-second telemetry bursts.
        - **Tab 1 (Descriptive):** View live KPIs, the Pune GPS bus map, fuel split, and speed trends.
        - **Tab 2 (Diagnostic):** Inspect how CNG engine heat, vibration spikes, and route-level hard braking drive risk.
        - **Tab 3 (Predictive):** Monitor rule-based High/Moderate/Low risk gauges and route risk trends.
        - **Tab 4 (Prescriptive):** Review signal proximity and prioritized maintenance dispatch actions per bus.

        **Key concepts in plain English:**
        - **LAG() Hard Braking:** Compares each bus's speed against its previous 3-second ping to catch sudden drops (`> 5 km/h`).
        - **Haversine Distance:** Measures real-world distance (in meters) between each bus and the nearest traffic signal inside a `±0.01°` GPS box.
        - **Rule-Based Risk Score:** Combines vibration + engine temperature (CNG) or battery charge level (EV) to flag buses needing depot inspection.
        """
    )

with st.expander(
    "Verified AWS Pipeline Snapshot Metrics (Full 13.9M-Record Batch Run — Reference Benchmark)",
    expanded=True,
):
    snap_cols = st.columns(7)
    snap_cols[0].metric("Records Processed", VERIFIED_SNAPSHOT["records_processed"], help="Total simulated bus & signal pings processed across the AWS pipeline.")
    snap_cols[1].metric("S3 Parquet Footprint", VERIFIED_SNAPSHOT["parquet_footprint"], help="Compressed columnar Parquet storage size in Amazon S3.")
    snap_cols[2].metric("High-Risk Flagged", VERIFIED_SNAPSHOT["high_risk_flagged"], help="Buses flagged for immediate depot inspection in the reference snapshot.")
    snap_cols[3].metric("Snapshot Avg Speed", VERIFIED_SNAPSHOT["avg_speed_kmh"], help="Fleet-wide average operating speed across Pune routes.")
    snap_cols[4].metric("Hard-Braking Events", VERIFIED_SNAPSHOT["hard_braking_events"], help="Sudden deceleration events detected via Athena SQL LAG() window functions.")
    snap_cols[5].metric("Avg Signal Distance", VERIFIED_SNAPSHOT["avg_distance_m"], help="Mean Haversine distance from buses to nearest matched traffic signal.")
    snap_cols[6].metric("RDS Query Latency", VERIFIED_SNAPSHOT["query_latency"], help="Power BI DirectQuery response time after adding SQL Server composite indexes.")

st.divider()

if not selected_routes or not selected_fuels:
    st.warning("Please select at least one **Route** and one **Fuel Type** in the sidebar.")
    st.stop()


# ---------------------------------------------------------------------------
# 5. LOAD & FILTER IN-MEMORY SIMULATION DATA
# ---------------------------------------------------------------------------
raw_df = generate_enriched_telemetry(seed=sim_seed, num_bursts=num_bursts)
df = raw_df[
    raw_df["route_id"].isin(selected_routes) & raw_df["fuel_type"].isin(selected_fuels)
].copy()

if df.empty:
    st.warning("No simulated records match the current sidebar filters.")
    st.stop()

latest_step = int(df["ping_step"].max())
latest_df = df[df["ping_step"] == latest_step].copy()
latest_df["risk_tier"] = latest_df["maintenance_risk_score"].apply(classify_risk_tier)
df["risk_tier"] = df["maintenance_risk_score"].apply(classify_risk_tier)

# Per-bus summary across all simulated bursts
bus_summary = (
    df.groupby(["bus_vin", "route_id", "fuel_type"], as_index=False)
    .agg(
        avg_speed_kmh=("speed_kmh", "mean"),
        avg_risk_score=("maintenance_risk_score", "mean"),
        max_vibration=("vibration_score", "max"),
        hard_braking_events=("hard_braking_flag", "sum"),
        avg_distance_to_signal_m=("distance_to_signal_m", "mean"),
    )
)
latest_signal_cols = latest_df[
    ["bus_vin", "signal_id", "current_phase", "distance_to_signal_m"]
].rename(
    columns={
        "signal_id": "latest_signal_id",
        "current_phase": "latest_signal_phase",
        "distance_to_signal_m": "latest_distance_m",
    }
)
bus_summary = bus_summary.merge(latest_signal_cols, on="bus_vin", how="left")
bus_summary["avg_risk_score"] = bus_summary["avg_risk_score"].round(2)
bus_summary["avg_speed_kmh"] = bus_summary["avg_speed_kmh"].round(2)
bus_summary["avg_distance_to_signal_m"] = bus_summary["avg_distance_to_signal_m"].round(2)
bus_summary["risk_tier"] = bus_summary["avg_risk_score"].apply(classify_risk_tier)
bus_summary["prescribed_action"] = bus_summary.apply(prescribe_action, axis=1)


# ---------------------------------------------------------------------------
# 6. FOUR-LAYER ANALYTICS SUITE TABS
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "1. Descriptive Overview",
        "2. Diagnostic Root-Cause",
        "3. Predictive Risk Alerts (Rule-Based)",
        "4. Prescriptive Actions",
    ]
)

# === TAB 1: DESCRIPTIVE OVERVIEW ===========================================
with tab1:
    st.subheader("Live In-Browser Simulated Telemetry Sample — Fleet Overview")
    st.caption(
        f"Showing `{len(df):,}` simulated pings across `{latest_df['bus_vin'].nunique():,}` "
        f"active buses ({num_bursts} bursts × 3s interval, seed={sim_seed})."
    )

    active_buses = int(latest_df["bus_vin"].nunique())
    avg_speed = float(df["speed_kmh"].mean())
    cng_rows = df[df["fuel_type"] == "CNG"]
    ev_rows = df[df["fuel_type"] == "Electric"]
    avg_cng_temp = f"{cng_rows['engine_temp_c'].mean():.2f} °C" if not cng_rows.empty else "N/A"
    avg_ev_soc = f"{ev_rows['battery_soc_pct'].mean():.2f} %" if not ev_rows.empty else "N/A"
    avg_risk = float(df["maintenance_risk_score"].mean())
    fleet_health = classify_risk_tier(avg_risk)

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Active Buses", f"{active_buses:,}", help="Unique simulated buses matching your selected routes and fuel types.")
    k2.metric("Avg Speed (km/h)", f"{avg_speed:.2f}", help="Mean fleet speed across all simulated 3-second telemetry pings.")
    k3.metric("Avg CNG Engine Temp", avg_cng_temp, help="Average engine temperature (°C) across active CNG buses.")
    k4.metric("Avg EV Battery SOC", avg_ev_soc, help="Average battery State of Charge (%) across active Electric buses.")
    k5.metric("Avg Maintenance Risk", f"{avg_risk:.2f}", delta=fleet_health, delta_color="off", help="Fleet average heuristic risk score (Low < 50, Moderate 50–79.9, High >= 80).")

    map_col, right_col = st.columns([1.45, 1.0])
    with map_col:
        st.plotly_chart(make_pune_map(latest_df), use_container_width=True)

    with right_col:
        r_top1, r_top2 = st.columns(2)
        with r_top1:
            fuel_counts = (
                latest_df.groupby("fuel_type", as_index=False)["bus_vin"]
                .nunique()
                .rename(columns={"bus_vin": "buses"})
            )
            fig_donut = px.pie(
                fuel_counts,
                names="fuel_type",
                values="buses",
                hole=0.55,
                color="fuel_type",
                color_discrete_map=FUEL_COLORS,
                title="Fuel Type Split",
                height=220,
            )
            fig_donut.update_traces(textinfo="label+value")
            fig_donut.update_layout(showlegend=False, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_donut, use_container_width=True)

        with r_top2:
            risk_by_fuel = (
                df.groupby("fuel_type", as_index=False)["maintenance_risk_score"]
                .mean()
                .rename(columns={"maintenance_risk_score": "avg_risk"})
            )
            fig_risk_fuel = px.bar(
                risk_by_fuel,
                x="fuel_type",
                y="avg_risk",
                color="fuel_type",
                color_discrete_map=FUEL_COLORS,
                text_auto=".1f",
                title="Avg Risk by Fuel",
                height=220,
                labels={"fuel_type": "Fuel", "avg_risk": "Avg Risk"},
            )
            fig_risk_fuel.update_layout(showlegend=False, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_risk_fuel, use_container_width=True)

        speed_by_route = (
            df.groupby("route_id", as_index=False)["speed_kmh"]
            .mean()
            .sort_values("speed_kmh", ascending=False)
        )
        fig_speed_route = px.bar(
            speed_by_route,
            x="route_id",
            y="speed_kmh",
            text_auto=".2f",
            title="Average Speed by Route (km/h)",
            height=210,
            labels={"route_id": "Route", "speed_kmh": "Avg Speed (km/h)"},
            color_discrete_sequence=["#118DFF"],
        )
        fig_speed_route.update_layout(margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_speed_route, use_container_width=True)

    speed_trend = (
        df.groupby(["ping_step", "ping_label", "fuel_type"], as_index=False)["speed_kmh"]
        .mean()
        .sort_values("ping_step")
    )
    fig_speed_trend = px.line(
        speed_trend,
        x="ping_label",
        y="speed_kmh",
        color="fuel_type",
        color_discrete_map=FUEL_COLORS,
        markers=True,
        title="Simulated Fleet Speed Trend Across Ping Steps",
        labels={"ping_label": "Ping Timestamp (IST)", "speed_kmh": "Avg Speed (km/h)", "fuel_type": "Fuel Type"},
        height=270,
    )
    fig_speed_trend.update_layout(margin=dict(l=10, r=10, t=42, b=10))
    st.plotly_chart(fig_speed_trend, use_container_width=True)


# === TAB 2: DIAGNOSTIC ROOT-CAUSE ==========================================
with tab2:
    st.subheader("Diagnostic Analytics — Operational Root-Cause Patterns")
    st.caption(
        "Examines how vibration spikes (`8.0–10.0` at 5% probability), CNG engine temperature (`70–95 °C`), "
        "and `LAG()` speed-drop hard-braking events (`< -5 km/h`) drive elevated maintenance risk."
    )

    d_left, d_right = st.columns(2)

    with d_left:
        cng_diag = df[df["fuel_type"] == "CNG"]
        if cng_diag.empty:
            st.info("Select **CNG** in the Fuel Types sidebar filter to view CNG Engine Temperature vs. Risk.")
        else:
            fig_temp = px.scatter(
                cng_diag,
                x="engine_temp_c",
                y="maintenance_risk_score",
                color="vibration_score",
                color_continuous_scale="Turbo",
                render_mode="webgl",
                opacity=0.65,
                hover_data=["bus_vin", "route_id", "speed_kmh"],
                title="CNG Engine Temperature vs. Maintenance Risk",
                labels={
                    "engine_temp_c": "Engine Temperature (°C)",
                    "maintenance_risk_score": "Maintenance Risk Score",
                    "vibration_score": "Vibration",
                },
                height=370,
            )
            fig_temp.update_layout(margin=dict(l=10, r=10, t=45, b=10))
            st.plotly_chart(fig_temp, use_container_width=True)

    with d_right:
        fig_vib = px.scatter(
            df,
            x="vibration_score",
            y="maintenance_risk_score",
            color="fuel_type",
            color_discrete_map=FUEL_COLORS,
            render_mode="webgl",
            opacity=0.6,
            hover_data=["bus_vin", "route_id", "engine_temp_c", "battery_soc_pct"],
            title="Vibration Score vs. Maintenance Risk (Normal 1–3 vs. Spike 8–10)",
            labels={
                "vibration_score": "Vibration Score",
                "maintenance_risk_score": "Maintenance Risk Score",
                "fuel_type": "Fuel Type",
            },
            height=370,
        )
        fig_vib.update_layout(margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig_vib, use_container_width=True)

    hb_by_route = (
        df.groupby("route_id", as_index=False)["hard_braking_flag"]
        .sum()
        .rename(columns={"hard_braking_flag": "hard_braking_events"})
        .sort_values("hard_braking_events", ascending=False)
    )
    fig_hb_route = px.bar(
        hb_by_route,
        x="route_id",
        y="hard_braking_events",
        text_auto=",",
        title="Simulated Hard-Braking Events by Route (LAG Speed Drop < -5 km/h)",
        labels={"route_id": "Route", "hard_braking_events": "Hard-Braking Events"},
        color_discrete_sequence=["#118DFF"],
        height=310,
    )
    fig_hb_route.update_layout(margin=dict(l=10, r=10, t=45, b=10))
    st.plotly_chart(fig_hb_route, use_container_width=True)


# === TAB 3: PREDICTIVE RISK ALERTS (RULE-BASED) ============================
with tab3:
    st.subheader("Predictive Analytics — Rule-Based Risk Monitoring & Early Alerts")
    st.caption(
        "**Rule-based heuristic scoring (not a trained ML failure model):** "
        "Buses are categorized by latest ping risk score into **High Risk** (`≥ 80`), "
        "**Moderate Risk** (`50 – 79.99`), and **Low Risk** (`< 50`) using the Athena SQL risk formulas."
    )

    tier_counts = (
        latest_df["risk_tier"]
        .value_counts()
        .reindex(["High Risk", "Moderate Risk", "Low Risk"], fill_value=0)
    )
    total_active = max(int(latest_df["bus_vin"].nunique()), 1)

    g1, g2, g3 = st.columns(3)
    with g1:
        st.plotly_chart(
            make_gauge(
                "High Risk Buses (≥ 80)",
                int(tier_counts["High Risk"]),
                total_active,
                RISK_COLORS["High Risk"],
            ),
            use_container_width=True,
        )
    with g2:
        st.plotly_chart(
            make_gauge(
                "Moderate Risk Buses (50–79.9)",
                int(tier_counts["Moderate Risk"]),
                total_active,
                RISK_COLORS["Moderate Risk"],
            ),
            use_container_width=True,
        )
    with g3:
        st.plotly_chart(
            make_gauge(
                "Low Risk Buses (< 50)",
                int(tier_counts["Low Risk"]),
                total_active,
                RISK_COLORS["Low Risk"],
            ),
            use_container_width=True,
        )

    p_left, p_right = st.columns([1.0, 1.4])
    with p_left:
        tier_df = tier_counts.reset_index()
        tier_df.columns = ["risk_tier", "bus_count"]
        fig_tier_donut = px.pie(
            tier_df,
            names="risk_tier",
            values="bus_count",
            hole=0.55,
            color="risk_tier",
            color_discrete_map=RISK_COLORS,
            title="Fleet Risk Tier Distribution (Latest Ping)",
            height=340,
        )
        fig_tier_donut.update_traces(textinfo="label+value+percent")
        fig_tier_donut.update_layout(margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig_tier_donut, use_container_width=True)

    with p_right:
        risk_trend = (
            df.groupby(["ping_step", "ping_label", "route_id"], as_index=False)[
                "maintenance_risk_score"
            ]
            .mean()
            .sort_values("ping_step")
        )
        fig_risk_trend = px.line(
            risk_trend,
            x="ping_label",
            y="maintenance_risk_score",
            color="route_id",
            markers=True,
            title="Average Maintenance Risk Trend Across Ping Steps by Route",
            labels={
                "ping_label": "Ping Timestamp (IST)",
                "maintenance_risk_score": "Avg Maintenance Risk",
                "route_id": "Route",
            },
            height=340,
        )
        fig_risk_trend.update_layout(margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig_risk_trend, use_container_width=True)


# === TAB 4: PRESCRIPTIVE ACTIONS ===========================================
with tab4:
    st.subheader("Prescriptive Analytics — Signal Proximity & Recommended Dispatch Actions")
    st.caption(
        "Combines Haversine signal proximity (`±0.01°` lat/lon window), signal phase (`Red`/`Amber`/`Green`), "
        "hard-braking frequency, and heuristic risk score into an actionable dispatch matrix."
    )

    matched_df = df[df["current_phase"].isin(SIGNAL_PHASES)].copy()
    avg_dist_m = (
        f"{matched_df['distance_to_signal_m'].mean():.2f} m"
        if not matched_df.empty
        else "N/A"
    )
    total_hb = int(df["hard_braking_flag"].sum())
    immediate_count = int(
        (bus_summary["prescribed_action"] == "Immediate Depot Inspection").sum()
    )
    schedule_count = int(
        (bus_summary["prescribed_action"] == "Schedule Maintenance").sum()
    )

    pk1, pk2, pk3, pk4 = st.columns(4)
    pk1.metric(
        "Avg Distance to Nearest Signal",
        avg_dist_m,
        help="Mean Haversine distance from each bus ping to its nearest matched traffic signal within the ±0.01° box.",
    )
    pk2.metric(
        "Simulated Hard-Braking Events",
        f"{total_hb:,}",
        help="Count of abrupt deceleration pings (speed drop > 15 km/h over a 3-second interval) detected via LAG().",
    )
    pk3.metric(
        "Immediate Depot Inspection",
        f"{immediate_count:,}",
        help="Buses exceeding the High Risk threshold requiring same-day depot maintenance triage.",
    )
    pk4.metric(
        "Schedule Maintenance",
        f"{schedule_count:,}",
        help="Buses in the Moderate Risk band recommended for preventive workshop inspection in the next cycle.",
    )

    c_left, c_right = st.columns(2)
    with c_left:
        if matched_df.empty:
            st.info("No buses fell within ±0.01° of a simulated signal for the current filter.")
        else:
            hb_phase = (
                matched_df.groupby(["route_id", "current_phase"], as_index=False)[
                    "hard_braking_flag"
                ]
                .sum()
                .rename(columns={"hard_braking_flag": "hard_braking_events"})
            )
            fig_hb_phase = px.bar(
                hb_phase,
                x="route_id",
                y="hard_braking_events",
                color="current_phase",
                barmode="group",
                color_discrete_map=PHASE_COLORS,
                title="Hard-Braking Events by Route & Signal Phase",
                labels={
                    "route_id": "Route",
                    "hard_braking_events": "Hard-Braking Events",
                    "current_phase": "Signal Phase",
                },
                height=330,
            )
            fig_hb_phase.update_layout(margin=dict(l=10, r=10, t=45, b=10))
            st.plotly_chart(fig_hb_phase, use_container_width=True)

    with c_right:
        if matched_df.empty:
            st.info("No signal proximity records available for the current filter.")
        else:
            dist_phase = (
                matched_df.groupby(["route_id", "current_phase"], as_index=False)[
                    "distance_to_signal_m"
                ]
                .mean()
            )
            fig_dist_area = px.area(
                dist_phase,
                x="route_id",
                y="distance_to_signal_m",
                color="current_phase",
                color_discrete_map=PHASE_COLORS,
                title="Average Distance to Signal (m) by Route & Signal Phase",
                labels={
                    "route_id": "Route",
                    "distance_to_signal_m": "Avg Distance to Signal (m)",
                    "current_phase": "Signal Phase",
                },
                height=330,
            )
            fig_dist_area.update_layout(margin=dict(l=10, r=10, t=45, b=10))
            st.plotly_chart(fig_dist_area, use_container_width=True)

    st.markdown("### Prescribed Action Matrix (Prioritized by Highest Maintenance Risk)")
    action_options = [
        "Immediate Depot Inspection",
        "Schedule Maintenance",
        "Continue Normal Operation",
    ]
    selected_actions = st.multiselect(
        "Filter by Prescribed Action",
        options=action_options,
        default=action_options,
    )

    matrix_df = (
        bus_summary[bus_summary["prescribed_action"].isin(selected_actions)]
        .sort_values(
            ["avg_risk_score", "hard_braking_events", "max_vibration"],
            ascending=[False, False, False],
        )
        .reset_index(drop=True)
    )

    display_matrix = matrix_df[
        [
            "bus_vin",
            "route_id",
            "fuel_type",
            "avg_speed_kmh",
            "avg_risk_score",
            "max_vibration",
            "hard_braking_events",
            "latest_signal_id",
            "latest_signal_phase",
            "avg_distance_to_signal_m",
            "prescribed_action",
        ]
    ].rename(
        columns={
            "bus_vin": "Bus VIN",
            "route_id": "Route",
            "fuel_type": "Fuel Type",
            "avg_speed_kmh": "Avg Speed (km/h)",
            "avg_risk_score": "Avg Maintenance Risk",
            "max_vibration": "Peak Vibration",
            "hard_braking_events": "Hard-Braking Events",
            "latest_signal_id": "Nearest Signal",
            "latest_signal_phase": "Signal Phase",
            "avg_distance_to_signal_m": "Avg Signal Distance (m)",
            "prescribed_action": "Prescribed Action",
        }
    )

    st.dataframe(display_matrix, use_container_width=True, height=420, hide_index=True)
