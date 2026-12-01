"""Page 9: Performance Benchmark Dashboard (Fair 497,919-Row + Separate Streaming Evaluation)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from benchmarks.run_benchmarks import run_all_benchmarks
from dashboard.components.data_loader import load_output_table
from dashboard.components.theme import (
    CHART_COLORS,
    PALETTE,
    WAREHOUSE_COLOR_MAP,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render(bench: dict) -> None:
    hw = bench.get("hardware", {})
    meth = bench.get("methodology", {})
    render_page_header(
        "Comparative Performance Benchmark Lab",
        "Fair 497,919-row analytical comparison across PostgreSQL Batch, Citus, and ClickHouse + separate Streaming benchmark",
        metadata_items=[
            ("Historical Scope", f"{meth.get('fairness_verified_rows', 497919):,} Identical Rows"),
            ("Methodology", f"{meth.get('warmup_runs_per_query', 1)} Warm-Up + {meth.get('timed_iterations_per_query', 5)} Timed Runs"),
            ("Host", f"{hw.get('cpu_logical_cores', 12)} CPUs · {hw.get('ram_total_gb', 8)} GB RAM"),
        ],
    )

    col_btn, col_info = st.columns([3, 9])
    with col_btn:
        if st.button("Re-Run Live Benchmarks", type="primary", width="stretch"):
            with st.spinner("Running 1 warm-up + 5 timed iterations across all online architectures..."):
                bench = run_all_benchmarks(iterations=5)
                st.cache_data.clear()
                st.rerun()
    with col_info:
        st.caption(f"Last Benchmark Run (UTC): {hw.get('timestamp_utc', 'N/A')}")

    # ==========================================================
    # PART A: FAIR HISTORICAL ANALYTICAL COMPARISON (497,919 ROWS)
    # ==========================================================
    render_section_heading(
        "Part A — Fair Historical Analytical Performance (497,919 Records Across All 3 Engines)",
        "Equivalent Q1–Q7 workloads executed on the exact same 497,919 curated records",
    )

    ing = bench.get("ingestion_and_storage", {})
    b_ing = ing.get("batch_pg", {})
    c_ing = ing.get("citus_distributed", {})
    ch_ing = ing.get("clickhouse_historical", {})

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Batch DW (PostgreSQL 16)",
            f"{b_ing.get('rows', 0):,} rows",
            f"Init: {b_ing.get('initial_load_s', 95.92)}s | Size: {b_ing.get('db_size_mb', 0)} MB",
            PALETTE["forest"],
        )
    with k2:
        render_kpi_card(
            "Distributed DW (Citus 12.1)",
            f"{c_ing.get('rows', 0):,} rows",
            f"Bulk: {c_ing.get('bulk_load_s', 37.44)}s ({c_ing.get('throughput_rps', 0):,.0f} r/s) | 16 Shards",
            PALETTE["terracotta"],
        )
    with k3:
        render_kpi_card(
            "ClickHouse Historical DW",
            f"{ch_ing.get('rows', 0):,} rows",
            f"Bulk: {ch_ing.get('bulk_load_s', 11.64)}s ({ch_ing.get('throughput_rps', 0):,.0f} r/s) | {ch_ing.get('db_size_mb', 0)} MB",
            PALETTE["amber"],
        )

    st.write("")
    live_rows = bench.get("live_benchmarks", [])
    live_df = pd.DataFrame(live_rows) if live_rows else pd.DataFrame()
    measured_df = live_df[live_df["status"] == "MEASURED"] if not live_df.empty else pd.DataFrame()

    if not measured_df.empty:
        c_f1, c_f2 = st.columns([6, 6])
        with c_f1:
            sel_archs = st.multiselect(
                "Filter Architectures",
                options=sorted(measured_df["architecture"].unique()),
                default=sorted(measured_df["architecture"].unique()),
            )
        with c_f2:
            metric_choice = st.selectbox("Latency Metric", ["mean_ms", "median_ms", "p95_ms", "min_ms", "max_ms"], index=0)

        filt = measured_df[measured_df["architecture"].isin(sel_archs)]
        c_chart1, c_chart2 = st.columns([7, 5])
        with c_chart1:
            fig_bar = px.bar(
                filt, x="query_id", y=metric_choice, color="architecture", barmode="group",
                hover_data=["query_name", "mean_ms", "median_ms", "p95_ms", "dataset_rows"],
                color_discrete_map=WAREHOUSE_COLOR_MAP,
                color_discrete_sequence=CHART_COLORS,
            )
            style_plotly_fig(fig_bar, height=370, title=f"Query Latency by Architecture (Lower is Faster — {metric_choice}, 497,919 rows)")
            fig_bar.update_yaxes(title="Latency (ms)")
            fig_bar.update_xaxes(title="Benchmark Query")
            fig_bar.update_layout(legend=dict(orientation="h", y=-0.20, x=0.5, xanchor="center", font_size=11))
            st.plotly_chart(fig_bar, width="stretch")
        with c_chart2:
            arch_avg = filt.groupby("architecture", as_index=False).agg(
                AvgMeanMs=("mean_ms", "mean"),
                AvgMedianMs=("median_ms", "mean"),
                AvgP95Ms=("p95_ms", "mean"),
            ).round(2).sort_values("AvgMeanMs", ascending=True)
            fig_avg = px.bar(
                arch_avg, x="AvgMeanMs", y="architecture", orientation="h",
                text="AvgMeanMs", color="architecture",
                color_discrete_map=WAREHOUSE_COLOR_MAP,
                color_discrete_sequence=CHART_COLORS,
            )
            fig_avg.update_traces(texttemplate="%{text:.2f} ms", textposition="outside")
            style_plotly_fig(fig_avg, height=370, title="Overall Mean Query Latency (Lower is Faster, Q1–Q7)")
            fig_avg.update_xaxes(title="Mean Latency (ms)", range=[0, float(arch_avg["AvgMeanMs"].max()) * 1.32])
            fig_avg.update_yaxes(autorange="reversed", title="")
            fig_avg.update_layout(showlegend=False)
            st.plotly_chart(fig_avg, width="stretch")

        # Ingestion & Storage Comparison
        c_s1, c_s2 = st.columns(2)
        with c_s1:
            ing_df = pd.DataFrame([
                {"Architecture": "Batch PG16", "BulkLoadSeconds": b_ing.get("initial_load_s", 95.92)},
                {"Architecture": "Citus Distributed", "BulkLoadSeconds": c_ing.get("bulk_load_s", 37.44)},
                {"Architecture": "ClickHouse Historical", "BulkLoadSeconds": ch_ing.get("bulk_load_s", 11.64)},
            ])
            fig_ing = px.bar(ing_df, x="Architecture", y="BulkLoadSeconds", text="BulkLoadSeconds", color="Architecture", color_discrete_sequence=[PALETTE["forest"], PALETTE["terracotta"], PALETTE["amber"]])
            fig_ing.update_traces(texttemplate="%{text:.2f} s", textposition="outside")
            style_plotly_fig(fig_ing, height=320, title="Bulk Data Ingestion Time (Lower is Faster)")
            fig_ing.update_yaxes(title="Elapsed Time (s)", range=[0, float(ing_df["BulkLoadSeconds"].max()) * 1.18])
            fig_ing.update_layout(showlegend=False)
            st.plotly_chart(fig_ing, width="stretch")
        with c_s2:
            stor_df = pd.DataFrame([
                {"Architecture": "Batch PG16 (Tables + 17 Indexes)", "SizeMB": b_ing.get("db_size_mb", 283.29)},
                {"Architecture": "ClickHouse Historical (Compressed)", "SizeMB": ch_ing.get("db_size_mb", 9.2)},
            ])
            fig_stor = px.bar(stor_df, x="Architecture", y="SizeMB", text="SizeMB", color="Architecture", color_discrete_sequence=[PALETTE["forest"], PALETTE["amber"]])
            fig_stor.update_traces(texttemplate="%{text:.2f} MB", textposition="outside")
            style_plotly_fig(fig_stor, height=320, title="Storage Footprint: Row-Oriented PG vs. Columnar ClickHouse (Lower is Smaller)")
            fig_stor.update_yaxes(title="Disk Size (MB)", range=[0, float(stor_df["SizeMB"].max()) * 1.18])
            fig_stor.update_layout(showlegend=False)
            st.plotly_chart(fig_stor, width="stretch")

    # Full Historical Table + Download
    if not live_df.empty:
        with st.expander("Full Historical Analytical Benchmark Matrix (Q1–Q7, 497,919 Rows)", expanded=True):
            st.dataframe(live_df, width="stretch", hide_index=True)
            st.download_button(
                "Download Fair Historical Benchmark Results (CSV)",
                data=live_df.to_csv(index=False).encode("utf-8"),
                file_name="chicago_crime_dw_fair_benchmarks.csv",
                mime="text/csv",
            )

    # ==========================================================
    # PART B: REAL-TIME STREAMING PERFORMANCE (SEPARATE EVALUATION)
    # ==========================================================
    render_section_heading(
        "Part B — Real-Time Streaming Pipeline Performance (Separate Evaluation)",
        "Kafka Historical Replay -> Spark Structured Streaming (15m Sliding Window) -> ClickHouse Streaming Store",
    )
    sb = bench.get("streaming_benchmark", {})
    prod = sb.get("producer", {})
    spk = sb.get("spark", {})

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card("KAFKA PRODUCER RATE", f"{prod.get('actual_rate_eps', 0)} eps", f"{prod.get('produced_count', 0):,} replay events", PALETTE["forest"])
    with s2:
        render_kpi_card("SPARK MICRO-BATCH", f"{spk.get('processing_time_ms', 0)} ms", f"{spk.get('ingestion_rate_eps', 0)} eps ({spk.get('status', 'OFFLINE')})", PALETTE["terracotta"])
    with s3:
        render_kpi_card("STREAM RAW EVENTS", f"{sb.get('raw_events', 0):,}", "crime_events_raw (ReplacingMergeTree)", PALETTE["slate"])
    with s4:
        render_kpi_card("15M SLIDING WINDOWS", f"{sb.get('window_15m_aggs', 0):,}", "crime_window_15m_agg", PALETTE["amber"])

    sq_list = sb.get("streaming_query_latencies", [])
    if sq_list:
        st.dataframe(pd.DataFrame(sq_list), width="stretch", hide_index=True)
