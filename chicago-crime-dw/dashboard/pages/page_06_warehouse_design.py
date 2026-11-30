"""Page 6: Warehouse Design & Dimensional Modeling."""

import pandas as pd
import streamlit as st

from config.settings import ERD_DIR
from dashboard.components.theme import (
    PALETTE,
    render_page_header,
    render_section_heading,
)


def render() -> None:
    render_page_header(
        "🏛️ Dimensional Modeling & Warehouse Schema Design",
        "Evaluation of Star, Snowflake, and Fact Constellation schemas with Entity-Relationship Diagrams",
        metadata_items=[
            ("Selected Model", "Fact Constellation"),
            ("Fact Tables", "2 (Atomic + Area-Daily)"),
            ("Conformed Dimensions", "5 (with -1 Unknowns)"),
        ],
    )

    tab_const, tab_star, tab_snow = st.tabs([
        "Fact Constellation Schema (Selected)",
        "Star Schema",
        "Snowflake Schema",
    ])

    with tab_const:
        c1, c2 = st.columns([7, 5])
        with c1:
            erd_path = ERD_DIR / "constellation_schema_erd.png"
            if erd_path.exists():
                st.image(str(erd_path), use_container_width=True, caption="Implemented Fact Constellation ERD")
        with c2:
            st.markdown(
                f"""<div class="cci-card">
                <b>Dual-Fact Constellation Architecture</b><br><br>
                <b>Fact 1: <code>dw.FactCrimeIncident</code></b><br>
                • <b>Grain:</b> One row per reported crime incident (497,919 rows)<br>
                • <b>Foreign Keys:</b> DateKey, TimeKey, CrimeTypeKey, LocationKey, ContextKey<br>
                • <b>Degenerate Dims:</b> IncidentID, CaseNumber<br>
                • <b>Additive Measures:</b> IncidentCount, ArrestCount, DomesticCount, NightCount<br><br>
                <b>Fact 2: <code>dw.FactAreaDailyPublicSafety</code></b><br>
                • <b>Grain:</b> Community Area × Date (53,935 rows)<br>
                • <b>Measures:</b> TotalIncidentCount, TotalArrestCount, TotalDomesticCount, DistinctCrimeTypes, ArrestRate, DomesticRate<br>
                • <b>Benefit:</b> Sub-5ms area-daily aggregations (~4.2 ms vs. ~280 ms atomic scan).
                </div>""",
                unsafe_allow_html=True,
            )

    with tab_star:
        erd_path = ERD_DIR / "star_schema_erd.png"
        if erd_path.exists():
            st.image(str(erd_path), use_container_width=True, caption="Star Schema Conceptual ERD")

    with tab_snow:
        erd_path = ERD_DIR / "snowflake_schema_erd.png"
        if erd_path.exists():
            st.image(str(erd_path), use_container_width=True, caption="Normalized Snowflake Schema Conceptual ERD")

    render_section_heading("Schema Comparison Matrix", "Why Fact Constellation was selected for the Chicago Crime Data Warehouse")
    comp_df = pd.DataFrame([
        {
            "Dimension": "Query Join Complexity",
            "Star Schema": "Low (Single-hop joins to 5 dims)",
            "Snowflake Schema": "High (Multi-hop normalized joins)",
            "Fact Constellation (Selected)": "Low + Pre-Aggregated Fact 2 bypass",
        },
        {
            "Dimension": "Area-Daily ML Training Speed",
            "Star Schema": "~280 ms per scan of 497,919 rows",
            "Snowflake Schema": ">350 ms due to extra normalized joins",
            "Fact Constellation (Selected)": "~4.2 ms (>65x faster on FactAreaDailyPublicSafety)",
        },
        {
            "Dimension": "Surrogate Key Strategy",
            "Star Schema": "Integer SKs + -1 Unknown Member",
            "Snowflake Schema": "Cascading sub-dimension SKs",
            "Fact Constellation (Selected)": "Conformed Integer SKs shared across both facts",
        },
        {
            "Dimension": "BI / Power BI Usability",
            "Star Schema": "Excellent",
            "Snowflake Schema": "Complex model graph",
            "Fact Constellation (Selected)": "Optimal via mart.PublicSafetyAnalyticsMart view",
        },
    ])
    st.dataframe(comp_df, use_container_width=True, hide_index=True)
