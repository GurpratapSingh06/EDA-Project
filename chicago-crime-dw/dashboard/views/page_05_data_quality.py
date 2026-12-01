"""Page 5: Data Quality & ETL Observability."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.data_loader import load_output_table
from dashboard.components.theme import (
    PALETTE,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render() -> None:
    render_page_header(
        "Data Quality Audit & ETL Observability",
        "End-to-end lineage from City of Chicago Socrata API (ijzp-q8t2) through curation, staging, and warehouse reconciliation",
        metadata_items=[
            ("Source API", "Socrata ijzp-q8t2"),
            ("Derived Features", "+13 Engineered Columns"),
        ],
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Raw Extracted Rows", "497,919", "103.17 MB CSV (86.44 s)", PALETTE["forest"])
    with k2:
        render_kpi_card("Curated Retained Rows", "497,919", "203.07 MB | 0 Rows Dropped", PALETTE["muted_green"])
    with k3:
        render_kpi_card("Null GPS Coordinates", "4,904 (0.98%)", "Preserved via has_valid_coordinates=0", PALETTE["amber"])
    with k4:
        render_kpi_card("Exact Duplicates", "0", "51 shared Case Numbers retained", PALETTE["slate"])

    st.write("")
    miss_df = load_output_table("tables/missing_profile.csv")
    prof_df = load_output_table("tables/raw_profiling_summary.csv")
    if not miss_df.empty:
        c1, c2 = st.columns([6, 6])
        with c1:
            missing_only = miss_df[miss_df["MissingCount"] > 0].sort_values("MissingCount", ascending=False)
            if not missing_only.empty:
                fig_miss = px.bar(
                    missing_only, x="MissingCount", y="Column", orientation="h",
                    text="MissingPct", color_discrete_sequence=[PALETTE["amber"]],
                )
                fig_miss.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
                style_plotly_fig(fig_miss, height=340, title="Columns with Missing Values (Pre-Curation)")
                fig_miss.update_yaxes(autorange="reversed", title="")
                fig_miss.update_xaxes(range=[0, float(missing_only["MissingCount"].max()) * 1.18])
                st.plotly_chart(fig_miss, width="stretch")
        with c2:
            st.dataframe(prof_df if not prof_df.empty else miss_df, width="stretch", height=340, hide_index=True)
    else:
        st.info("Run `python etl/profile_data.py` to generate missing_profile.csv.")

    render_section_heading("ETL Execution Timeline & Load Reconciliation")
    etl_timeline = pd.DataFrame([
        {"Stage": "1. Socrata Extraction", "Window": "Jan 2024–Dec 2025", "Rows": "497,919", "Duration": "86.44 s", "Strategy": "Multi-threaded SoQL API"},
        {"Stage": "2. Curation & Features", "Window": "Full Dataset", "Rows": "497,919", "Duration": "~18.0 s", "Strategy": "Sentinel -1 imputation, +13 derived features"},
        {"Stage": "3. Initial DW Bulk Load", "Window": "Jan 2024–Nov 2025", "Rows": "480,310", "Duration": "88.61 s", "Strategy": "PostgreSQL COPY + surrogate key joins"},
        {"Stage": "4. Incremental Delta Load", "Window": "Dec 2025 Held-Back", "Rows": "+17,609", "Duration": "2.46 s", "Strategy": "Non-destructive append (+233 new DimLocation)"},
        {"Stage": "5. Post-Load Validation", "Window": "Full Warehouse", "Rows": "497,919", "Duration": "< 1.5 s", "Strategy": "0 orphan FKs, exact measure match"},
    ])
    st.dataframe(etl_timeline, width="stretch", hide_index=True)

    with st.expander("Sentinel (-1) Strategy & Measure Reconciliation Details", expanded=False):
        st.markdown("""
        - **Unknown Dimension Member (-1):** Rather than dropping 4,904 rows missing GPS coordinates, 2,424 missing Location Descriptions, 16 missing Community Areas, or 1 missing Ward, all dimensions include `Key = -1` to preserve 100% of reported counts.
        - **Exact Measure Reconciliation:** Total Incidents = **497,919** (Raw = Curated = Fact), Total Arrests = **74,379**, Total Domestic = **93,093**, Constellation Area-Day = **497,243** valid-area incidents.
        """)
