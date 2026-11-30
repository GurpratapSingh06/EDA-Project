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
        "🛠️ Data Quality Audit & ETL Observability",
        "End-to-end lineage from City of Chicago Socrata API (ijzp-q8t2) through curation, staging, and warehouse reconciliation",
        metadata_items=[
            ("Row Reconciliation", "497,919 / 497,919 (100%)"),
            ("Rows Dropped", "0 (Sentinel -1 Strategy)"),
            ("Derived Features", "+13 Engineered Columns"),
        ],
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Raw Extracted Rows", "497,919", "103.17 MB CSV (86.44 s)", PALETTE["accent_blue"])
    with k2:
        render_kpi_card("Curated Retained Rows", "497,919", "203.07 MB | 0 Rows Dropped", PALETTE["teal"])
    with k3:
        render_kpi_card("Null GPS Coordinates", "4,904 (0.98%)", "Preserved via has_valid_coordinates=0", PALETTE["amber"])
    with k4:
        render_kpi_card("Exact Duplicates", "0", "51 shared Case Numbers retained", PALETTE["purple"])

    st.write("")
    render_section_heading("Pre-Cleaning Missing Value Profile", "Measured by etl/profile_data.py across 21 raw columns")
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
                st.plotly_chart(fig_miss, use_container_width=True)
        with c2:
            st.dataframe(prof_df if not prof_df.empty else miss_df, use_container_width=True, height=340, hide_index=True)
    else:
        st.info("Run `python etl/profile_data.py` to generate missing_profile.csv.")

    render_section_heading("ETL Execution Timeline & Load Reconciliation", "Initial bulk load vs. December 2025 incremental delta micro-batch")
    etl_timeline = pd.DataFrame([
        {"Stage": "1. Socrata Extraction", "Window": "Jan 2024–Dec 2025", "Rows": "497,919", "Duration": "86.44 s", "Strategy": "Multi-threaded SoQL API"},
        {"Stage": "2. Curation & Features", "Window": "Full Dataset", "Rows": "497,919", "Duration": "~18.0 s", "Strategy": "Sentinel -1 imputation, +13 derived features"},
        {"Stage": "3. Initial DW Bulk Load", "Window": "Jan 2024–Nov 2025", "Rows": "480,310", "Duration": "88.61 s", "Strategy": "PostgreSQL COPY + surrogate key joins"},
        {"Stage": "4. Incremental Delta Load", "Window": "Dec 2025 Held-Back", "Rows": "+17,609", "Duration": "2.46 s", "Strategy": "Non-destructive append (+233 new DimLocation)"},
        {"Stage": "5. Post-Load Validation", "Window": "Full Warehouse", "Rows": "497,919", "Duration": "< 1.5 s", "Strategy": "0 orphan FKs, exact measure match"},
    ])
    st.dataframe(etl_timeline, use_container_width=True, hide_index=True)

    c_l, c_r = st.columns(2)
    with c_l:
        st.markdown(
            f"""<div class="cci-card"><b>Unknown Dimension Member (-1) Strategy</b><br>
            Rather than deleting 4,904 rows missing GPS coordinates, 2,424 missing Location Descriptions, 16 missing Community Areas, or 1 missing Ward,
            all dimensions include an explicit sentinel member <code>Key = -1</code>. This preserves 100% of reported incident counts and arrest totals.</div>""",
            unsafe_allow_html=True,
        )
    with c_r:
        st.markdown(
            f"""<div class="cci-card"><b>Measure Reconciliation Verification</b><br>
            • Total Incidents: <b>497,919</b> (Raw = Curated = Fact)<br>
            • Total Arrests: <b>74,379</b> (Exact Match)<br>
            • Total Domestic: <b>93,093</b> (Exact Match)<br>
            • Constellation Area-Day Match: <b>497,243</b> valid-area incidents</div>""",
            unsafe_allow_html=True,
        )
