"""Page 8: Architecture Comparison."""

import pandas as pd
import streamlit as st

from dashboard.components.theme import (
    PALETTE,
    render_page_header,
    render_section_heading,
    status_pill_html,
)


def _arch_mean_ms(bench: dict, prefix: str) -> str:
    rows = [
        r for r in bench.get("live_benchmarks", [])
        if r.get("status") == "MEASURED" and r.get("architecture", "").startswith(prefix)
    ]
    if not rows:
        return "Unavailable"
    avg = sum(r["mean_ms"] for r in rows) / len(rows)
    return f"{avg:.2f} ms"


def render(health: dict, bench: dict) -> None:
    render_page_header(
        "🔬 Three Data Warehouse Architectures Comparison",
        "Physical implementation status, architectural pipelines, and fair 497,919-row Measured / Estimated / Qualitative evaluation",
        metadata_items=[
            ("Batch PG16", health["batch"]["status"]),
            ("Citus Distributed", health["citus"]["status"]),
            ("ClickHouse Real-Time", health["clickhouse"]["status"]),
        ],
    )

    b = health["batch"]
    c = health["citus"]
    k = health["kafka"]
    ch = health["clickhouse"]
    ing = bench.get("ingestion_and_storage", {})

    b_avg = _arch_mean_ms(bench, "Batch DW")
    c_avg = _arch_mean_ms(bench, "Distributed DW")
    ch_avg = _arch_mean_ms(bench, "ClickHouse Historical")

    col1, col2, col3 = st.columns(3)
    with col1:
        b_rows = b["details"].get("fact_rows", 497919)
        b_size = ing.get("batch_pg", {}).get("db_size_mb", b["details"].get("db_size_mb", 283.29))
        st.markdown(
            f"""
            <div class="cci-card" style="min-height:395px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <h4 style="margin:0;color:{PALETTE['text_primary']};">A. Batch Data Warehouse</h4>
                    {status_pill_html("PG16", b['connected'])}
                </div>
                <p style="font-size:12px;color:{PALETTE['cyan']};margin-top:4px;"><b>PostgreSQL 16 (Single-Node Relational)</b></p>
                <p style="font-size:12.5px;"><b>Pipeline:</b> CSV → Staging → Conformed Dims → Dual Fact Constellation → Certified Mart View</p>
                <p style="font-size:12.5px;"><b>Records:</b> {b_rows:,} | <b>Size:</b> {b_size} MB | <b>Q1–Q7 Mean:</b> {b_avg}</p>
                <p style="font-size:12.5px;"><b>Advantages:</b> Full ACID transactions, zero network join shuffle, 17 B-tree indexes, ~10.85 ms constellation queries, native Power BI & ML compatibility.</p>
                <p style="font-size:12.5px;"><b>Limitations:</b> Vertical scaling ceiling (~20M rows/node); higher storage footprint (283.29 MB vs. 9.2 MB columnar).</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        c_workers = c["details"].get("active_workers", 0)
        c_rows = c["details"].get("fact_rows", 0)
        st.markdown(
            f"""
            <div class="cci-card" style="min-height:395px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <h4 style="margin:0;color:{PALETTE['text_primary']};">B. Distributed Warehouse</h4>
                    {status_pill_html("Citus", c['connected'])}
                </div>
                <p style="font-size:12px;color:{PALETTE['cyan']};margin-top:4px;"><b>PostgreSQL + Citus 12.1 (1 Coord + 2 Workers)</b></p>
                <p style="font-size:12.5px;"><b>Pipeline:</b> Coordinator → Hash Shard (<code>IncidentID</code>, 16 shards) + Reference Dims → Parallel Worker Scans</p>
                <p style="font-size:12.5px;"><b>Workers:</b> {c_workers} active | <b>Records:</b> {c_rows:,} | <b>Q1–Q7 Mean:</b> {c_avg}</p>
                <p style="font-size:12.5px;"><b>Advantages:</b> Horizontal multi-node scale, zero-shuffle joins via reference dimensions, fastest on sharded Q1 (32.24 ms) & Q5 (8.37 ms).</p>
                <p style="font-size:12.5px;"><b>Limitations:</b> Coordinator scatter-gather TCP overhead makes complex joins (Q2, Q7) ~2x slower than single-node PG/ClickHouse at 500K rows.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        ch_hist_rows = ing.get("clickhouse_historical", {}).get("rows", 497919)
        ch_hist_mb = ing.get("clickhouse_historical", {}).get("db_size_mb", 9.2)
        ch_stream_rows = ch["details"].get("raw_events", 0)
        st.markdown(
            f"""
            <div class="cci-card" style="min-height:395px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <h4 style="margin:0;color:{PALETTE['text_primary']};">C. Real-Time & Columnar DW</h4>
                    {status_pill_html("CH", ch['connected'])}
                </div>
                <p style="font-size:12px;color:{PALETTE['cyan']};margin-top:4px;"><b>Kafka + Spark Streaming + ClickHouse</b></p>
                <p style="font-size:12.5px;"><b>Pipeline:</b> Bulk MergeTree ({ch_hist_rows:,} rows) + Kafka → Spark 15m Sliding Window → Stream Store ({ch_stream_rows:,} events)</p>
                <p style="font-size:12.5px;"><b>Bulk Size:</b> {ch_hist_mb} MB | <b>Q1–Q7 Mean (497K):</b> {ch_avg}</p>
                <p style="font-size:12.5px;"><b>Advantages:</b> Fastest bulk ingestion (11.64 s), 30.8x columnar compression (9.2 MB), fastest full-scan Q2–Q4 & Q6–Q7, live 15m sliding windows.</p>
                <p style="font-size:12.5px;"><b>Limitations:</b> Highest operational complexity (3 engines); lacks full relational ACID foreign-key enforcement.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_section_heading(
        "Architectural Comparison Matrix",
        "Fair 497,919-row measurements alongside operational characteristics tagged [Measured] or [Qualitative]",
    )

    matrix = pd.DataFrame([
        {
            "Criterion": "Data Arrival Pattern",
            "Batch DW (PostgreSQL 16)": "[Measured] Scheduled Bulk (480k) + Monthly Delta (17.6k)",
            "Distributed DW (Citus)": "[Measured] Parallel Coordinator COPY (497,919 rows)",
            "Real-Time & Columnar DW (ClickHouse)": "[Measured] Bulk MergeTree (497,919) + Continuous Stream Replay",
        },
        {
            "Criterion": "Bulk Ingestion Time (497,919 rows)",
            "Batch DW (PostgreSQL 16)": "[Measured] 95.92 s (init) + 9.57 s (delta)",
            "Distributed DW (Citus)": "[Measured] 37.44 s (13,299 rows/s)",
            "Real-Time & Columnar DW (ClickHouse)": "[Measured] 11.64 s (42,776.5 rows/s)",
        },
        {
            "Criterion": "Analytical Query Latency (Q1–Q7 Mean)",
            "Batch DW (PostgreSQL 16)": f"[Measured] {b_avg} (Q5 Constellation: 10.85 ms)",
            "Distributed DW (Citus)": f"[Measured] {c_avg} (Q5: 8.37 ms; Q2: 210.64 ms)",
            "Real-Time & Columnar DW (ClickHouse)": f"[Measured] {ch_avg} (Q6: 56.89 ms; Q3: 57.35 ms)",
        },
        {
            "Criterion": "Storage Footprint (497,919 rows)",
            "Batch DW (PostgreSQL 16)": f"[Measured] {ing.get('batch_pg', {}).get('db_size_mb', 283.29)} MB (Row-oriented + 17 Indexes)",
            "Distributed DW (Citus)": "[Measured] 14.66 MB (coord) + 16 worker shards",
            "Real-Time & Columnar DW (ClickHouse)": f"[Measured] {ing.get('clickhouse_historical', {}).get('db_size_mb', 9.2)} MB (30.8x Columnar Compression)",
        },
        {
            "Criterion": "Infrastructure Overhead",
            "Batch DW (PostgreSQL 16)": "[Measured] 1 container (~240 MiB RAM)",
            "Distributed DW (Citus)": "[Measured] 3 containers (~323 MiB RAM combined)",
            "Real-Time & Columnar DW (ClickHouse)": "[Measured] 3 containers (~1.40 GiB RAM combined)",
        },
        {
            "Criterion": "Operational Suitability",
            "Batch DW (PostgreSQL 16)": "[Qualitative] Primary historical BI, ACID, OLAP, Power BI, ML",
            "Distributed DW (Citus)": "[Qualitative] Multi-decade multi-city archives (>20M rows)",
            "Real-Time & Columnar DW (ClickHouse)": "[Qualitative] Live dispatch alerts & high-compression OLAP",
        },
    ])
    st.dataframe(matrix, use_container_width=True, hide_index=True)
