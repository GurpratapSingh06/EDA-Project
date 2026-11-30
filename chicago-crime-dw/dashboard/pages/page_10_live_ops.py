"""Page 10: Live Operations (Kafka + Spark + ClickHouse Historical Replay)."""

import time
import pandas as pd
import plotly.express as px
import streamlit as st

from config.db import get_clickhouse_client
from config.settings import CLICKHOUSE_CFG
from dashboard.components.theme import (
    PALETTE,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    status_pill_html,
    style_plotly_fig,
)
from streaming.replay_manager import get_replay_status, start_replay, stop_replay


def render(health: dict) -> None:
    render_page_header(
        "📡 Live Operations — Historical Event Replay Monitor",
        "Real-time streaming telemetry over Apache Kafka, PySpark Structured Streaming, and ClickHouse",
        badge_text="HISTORICAL REPLAY SIMULATION (NOT LIVE CPD FEED)",
        badge_kind="warn",
        metadata_items=[
            ("Kafka Topic", "chicago-crimes-stream"),
            ("Spark Window", "15-min Sliding (1-min Slide)"),
            ("ClickHouse", health["clickhouse"]["status"]),
        ],
    )

    k_on = health["kafka"]["connected"]
    ch_on = health["clickhouse"]["connected"]
    replay_state = get_replay_status()
    spark_status = replay_state.get("spark", {}).get("status", "OFFLINE")
    spark_on = spark_status in ("LISTENING", "ACTIVE")

    # Connection Status Bar
    st.markdown(
        f"""
        <div class="cci-card" style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;">
            <div style="display:flex;flex-wrap:wrap;gap:10px;">
                {status_pill_html("Kafka Broker", k_on)}
                {status_pill_html("Spark Streaming", spark_on, spark_status)}
                {status_pill_html("ClickHouse DW", ch_on)}
            </div>
            <div style="font-size:12px;color:{PALETTE['text_secondary']};">
                Topic: <code>chicago-crimes-stream</code> | Window: 15-min sliding (1-min slide)
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Replay Controls
    render_section_heading("Historical Event Replay Controls", "Controls invoke streaming/kafka_producer.py directly via subprocess")
    c_ctrl1, c_ctrl2, c_ctrl3, c_ctrl4 = st.columns([3, 3, 3, 3])
    with c_ctrl1:
        speed = st.number_input("Replay Speed (events/sec, 0=max)", min_value=0, max_value=5000, value=100, step=50)
    with c_ctrl2:
        limit = st.number_input("Batch Limit (records)", min_value=100, max_value=50000, value=2000, step=500)
    with c_ctrl3:
        st.write("")
        if st.button("Start Historical Replay", type="primary", use_container_width=True, disabled=not k_on):
            res = start_replay(speed_eps=float(speed), limit=int(limit))
            st.toast(res["message"])
            time.sleep(0.5)
            st.rerun()
    with c_ctrl4:
        st.write("")
        if st.button("Stop Replay", use_container_width=True, disabled=not replay_state["producer_running"]):
            res = stop_replay()
            st.toast(res["message"])
            time.sleep(0.5)
            st.rerun()

    prod = replay_state.get("producer", {})
    ch_details = health["clickhouse"]["details"]
    raw_cnt = ch_details.get("raw_events", 0)
    win_cnt = ch_details.get("window_aggs", 0)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Producer Status", prod.get("status", "IDLE"), f"Produced: {prod.get('produced_count', 0):,}", PALETTE["accent_blue"])
    with k2:
        render_kpi_card("Ingestion Rate", f"{prod.get('actual_rate_eps', 0)} eps", f"Target: {speed} eps", PALETTE["teal"])
    with k3:
        render_kpi_card("ClickHouse Raw Events", f"{raw_cnt:,}" if ch_on else "OFFLINE", "crime_events_raw", PALETTE["purple"])
    with k4:
        render_kpi_card("15m Sliding Windows", f"{win_cnt:,}" if ch_on else "OFFLINE", "crime_window_15m_agg", PALETTE["amber"])

    st.write("")
    if not ch_on:
        st.error(
            "ClickHouse Real-Time DW is currently **OFFLINE**. "
            "Start Docker Desktop and run the streaming stack to view live Kafka → Spark → ClickHouse events and 15-minute sliding-window aggregations:"
        )
        st.code("docker compose -f streaming/docker-compose.realtime.yml up -d", language="bash")
        return

    # Query real ClickHouse tables
    client = get_clickhouse_client(connect_timeout=3)
    col_l, col_r = st.columns(2)
    with col_l:
        dist_res = client.query(f"""
            SELECT district, sum(incident_count) AS incidents, sum(arrest_count) AS arrests
            FROM {CLICKHOUSE_CFG.database}.crime_district_hourly_agg
            GROUP BY district ORDER BY incidents DESC LIMIT 12
        """)
        if dist_res.result_rows:
            df_d = pd.DataFrame(dist_res.result_rows, columns=["District", "Incidents", "Arrests"])
            fig_d = px.bar(df_d, x="District", y="Incidents", color_discrete_sequence=[PALETTE["accent_blue"]])
            style_plotly_fig(fig_d, height=340, title="Live District Activity (ClickHouse)")
            st.plotly_chart(fig_d, use_container_width=True)
        else:
            st.info("ClickHouse connected, waiting for streamed events in crime_district_hourly_agg.")

    with col_r:
        win_res = client.query(f"""
            SELECT window_start, sum(incident_count) AS incidents
            FROM {CLICKHOUSE_CFG.database}.crime_window_15m_agg
            GROUP BY window_start ORDER BY window_start DESC LIMIT 30
        """)
        if win_res.result_rows:
            df_w = pd.DataFrame(win_res.result_rows, columns=["WindowStart", "Incidents"]).sort_values("WindowStart")
            fig_w = px.line(df_w, x="WindowStart", y="Incidents", markers=True, color_discrete_sequence=[PALETTE["teal"]])
            style_plotly_fig(fig_w, height=340, title="15-Minute Sliding-Window Trend (Spark → ClickHouse)")
            st.plotly_chart(fig_w, use_container_width=True)
        else:
            st.info("Waiting for Spark 15-minute sliding-window micro-batches.")

    render_section_heading("Recent Replayed Incidents (ClickHouse crime_events_raw)")
    recent = client.query(f"""
        SELECT incident_id, case_number, event_timestamp, district, primary_type, location_group, arrest_flag
        FROM {CLICKHOUSE_CFG.database}.crime_events_raw
        ORDER BY ingested_at DESC LIMIT 20
    """)
    if recent.result_rows:
        st.dataframe(
            pd.DataFrame(recent.result_rows, columns=["IncidentID", "CaseNumber", "EventTime", "District", "PrimaryType", "LocationGroup", "Arrest"]),
            use_container_width=True,
            hide_index=True,
        )
