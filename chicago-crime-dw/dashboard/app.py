"""
CHICAGO CRIME INTELLIGENCE — Public Safety Analytics Platform
16-Page Analytics, Three-Architecture Data Warehouse & Machine Learning Platform
"""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components.data_loader import (
    get_platform_health,
    load_benchmark_payload,
    load_incident_data,
)
from dashboard.components.theme import (
    PALETTE,
    inject_global_css,
    status_pill_html,
)
from dashboard.views import (
    page_01_overview,
    page_02_crime_patterns,
    page_03_geographic,
    page_04_temporal,
    page_05_crime_category,
    page_05_data_quality,
    page_06_warehouse_design,
    page_07_olap,
    page_08_architecture_comparison,
    page_09_benchmarks,
    page_10_live_ops,
    page_12_arm,
    page_12_insights,
    page_13_decision_tree,
    page_14_regression,
    page_15_model_comparison,
)

st.set_page_config(
    page_title="Chicago Crime Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_global_css()

NAV_GROUPS = [
    ("OVERVIEW", [
        ("overview", "1. Executive Overview"),
    ]),
    ("CRIME ANALYTICS", [
        ("patterns", "2. Crime Patterns & Trends"),
        ("geographic", "3. Geographic Hotspots"),
        ("temporal", "4. Temporal Analysis"),
        ("categories", "5. Crime Category Analysis"),
    ]),
    ("DATA ENGINEERING", [
        ("dq_etl", "6. Data Quality & ETL"),
        ("design", "7. Data Warehouse Design"),
        ("olap", "8. OLAP Explorer"),
        ("arch_comp", "9. Architecture Comparison"),
        ("benchmarks", "10. Performance Benchmarking"),
        ("live_ops", "11. Real-Time Operations"),
    ]),
    ("MACHINE LEARNING & DATA MINING", [
        ("arm", "12. Association Rule Mining"),
        ("decision_tree", "13. Decision Tree Analysis"),
        ("regression", "14. Regression Analysis"),
        ("model_comp", "15. Model Comparison & Evaluation"),
    ]),
    ("INSIGHTS", [
        ("insights", "16. Insights & Recommendations"),
    ]),
]

VALID_PAGES = {k for _, items in NAV_GROUPS for k, _ in items}

if "active_page" not in st.session_state:
    qp = st.query_params.get("page", "overview")
    st.session_state["active_page"] = qp if qp in VALID_PAGES else "overview"

# Load data and live health probes
df_all, data_source = load_incident_data()
health = get_platform_health()
bench_payload = load_benchmark_payload()

# ==========================================
# SIDEBAR NAVIGATION & STATUS
# ==========================================
with st.sidebar:
    st.markdown(
        """
        <div class="cci-brand-box">
            <div class="cci-brand-title">Chicago Crime Intelligence</div>
            <div class="cci-brand-sub">Public Safety Analytics Platform</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="cci-source-box">
            {"Connected to PostgreSQL Batch DW" if "PostgreSQL" in data_source else "Using curated dataset fallback"}
        </div>
        """,
        unsafe_allow_html=True,
    )

    for group_name, items in NAV_GROUPS:
        st.markdown(
            f"<div style='font-size:10px;font-weight:700;color:{PALETTE['text_muted']};letter-spacing:0.08em;margin:7px 0 2px 4px;'>{group_name}</div>",
            unsafe_allow_html=True,
        )
        for page_key, page_label in items:
            is_active = st.session_state["active_page"] == page_key
            if st.button(
                page_label,
                key=f"nav_{page_key}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                st.session_state["active_page"] = page_key
                st.query_params["page"] = page_key
                st.rerun()

    st.markdown("---")
    with st.expander("Analytical Slicers", expanded=False):
        sel_years = st.multiselect("Incident Year", options=[2024, 2025], default=[2024, 2025])
        if not sel_years:
            sel_years = [2024, 2025]
        all_q = sorted(df_all["quarter"].unique())
        sel_quarters = st.multiselect("Quarter", options=all_q, default=all_q)
        if not sel_quarters:
            sel_quarters = all_q
        period_map = {"All Days": [0, 1], "Weekdays (Mon–Fri)": [0], "Weekends (Sat–Sun)": [1]}
        sel_period = st.radio("Day Period", options=list(period_map.keys()))
        sel_wknds = period_map[sel_period]
        all_cats = sorted(df_all["crimecategorygroup"].unique())
        sel_cats = st.multiselect("Crime Category", options=all_cats, default=all_cats)
        if not sel_cats:
            sel_cats = all_cats
        all_tb = ["Morning", "Afternoon", "Evening", "Night"]
        sel_tb = st.multiselect("TimeBand", options=all_tb, default=all_tb)
        if not sel_tb:
            sel_tb = all_tb

    st.markdown(
        f"""
        <div class="cci-card" style="padding:10px 12px;margin-top:8px;">
            <div style="font-size:10px;font-weight:700;color:{PALETTE['cyan']};letter-spacing:0.06em;margin-bottom:5px;">
                INFRASTRUCTURE STATUS
            </div>
            <div style="font-size:11px;color:{PALETTE['text_secondary']};margin-bottom:5px;">
                Dataset: 2024–2025 ({len(df_all):,} rows)
            </div>
            <div style="display:flex;flex-direction:column;gap:4px;">
                {status_pill_html("Batch PG16", health["batch"]["connected"])}
                {status_pill_html("Citus Dist", health["citus"]["connected"])}
                {status_pill_html("Kafka", health["kafka"]["connected"])}
                {status_pill_html("ClickHouse", health["clickhouse"]["connected"])}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Apply global slicers
mask = (
    df_all["year"].isin(sel_years)
    & df_all["quarter"].isin(sel_quarters)
    & df_all["isweekend"].isin(sel_wknds)
    & df_all["crimecategorygroup"].isin(sel_cats)
    & df_all["timeband"].isin(sel_tb)
)
df_filtered = df_all[mask]

# ==========================================
# ROUTE TO ACTIVE PAGE (16 PAGES)
# ==========================================
active = st.session_state["active_page"]

if active == "overview":
    page_01_overview.render(df_filtered, data_source, health)
elif active == "patterns":
    page_02_crime_patterns.render(df_filtered)
elif active == "geographic":
    page_03_geographic.render(df_filtered)
elif active == "temporal":
    page_04_temporal.render(df_filtered)
elif active == "categories":
    page_05_crime_category.render(df_filtered)
elif active == "dq_etl":
    page_05_data_quality.render()
elif active == "design":
    page_06_warehouse_design.render()
elif active == "olap":
    page_07_olap.render(df_filtered, health)
elif active == "arch_comp":
    page_08_architecture_comparison.render(health, bench_payload)
elif active == "benchmarks":
    page_09_benchmarks.render(bench_payload)
elif active == "live_ops":
    page_10_live_ops.render(health)
elif active == "arm":
    page_12_arm.render()
elif active == "decision_tree":
    page_13_decision_tree.render()
elif active == "regression":
    page_14_regression.render()
elif active == "model_comp":
    page_15_model_comparison.render()
elif active == "insights":
    page_12_insights.render(bench_payload)
