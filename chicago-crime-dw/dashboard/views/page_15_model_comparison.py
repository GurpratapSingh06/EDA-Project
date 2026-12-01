"""Page 15: Unified Model Comparison & Evaluation."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.data_loader import load_ml_json, load_output_table
from dashboard.components.theme import (
    CHART_COLORS,
    PALETTE,
    SCALE_FOREST,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render() -> None:
    reg_df = load_output_table("ml_experiments/regression_all_models.csv")
    dt_df = load_output_table("ml_experiments/dt_comparison.csv")
    arm_df = load_output_table("ml_experiments/arm_algorithm_comparison.csv")
    reg_meta = load_ml_json("regression_meta.json")
    dt_meta = load_ml_json("dt_meta.json")

    render_page_header(
        "Model Comparison & Evaluation",
        "Task-separated evaluation across Regression, Decision Tree Classification, and Association Rule Mining",
        metadata_items=[
            ("Regression Models", f"{len(reg_df)}"),
            ("Decision Tree Models", f"{len(dt_df)}"),
            ("ARM Algorithms", f"{arm_df['Algorithm'].nunique() if not arm_df.empty else 0}"),
        ],
    )

    st.markdown(
        f"""
        <div class="cci-card" style="background-color:{PALETTE['bg_elevated']};border-left:3px solid {PALETTE['forest']};padding:11px 15px;">
            <b>Methodological Rigor:</b> Regression (RMSE / R²), Classification (ROC-AUC / Recall), and Association Mining (Support / Confidence / Lift / Runtime)
            solve fundamentally different tasks and are evaluated strictly on their own primary metrics — never merged into a single score.
        </div>
        """,
        unsafe_allow_html=True,
    )

    best_reg = reg_df.iloc[0] if not reg_df.empty else None
    best_dt = dt_df.loc[dt_df["ROC_AUC"].idxmax()] if not dt_df.empty else None
    arm_full = arm_df[arm_df["DatasetRows"] == 497919] if not arm_df.empty else pd.DataFrame()
    fastest_arm = arm_full.loc[arm_full["RuntimeSec"].idxmin()] if not arm_full.empty else None

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "BEST REGRESSION MODEL",
            str(best_reg["Model"]) if best_reg is not None else "N/A",
            f"RMSE: {best_reg['RMSE']:.3f} | R²: {best_reg['R2']:.4f}" if best_reg is not None else "",
            PALETTE["forest"],
        )
    with k2:
        render_kpi_card(
            "BEST CLASSIFIER (ROC-AUC)",
            str(best_dt["Model"]) if best_dt is not None else "N/A",
            f"ROC-AUC: {best_dt['ROC_AUC']:.4f} | Recall: {best_dt['Recall']:.4f}" if best_dt is not None else "",
            PALETTE["terracotta"],
        )
    with k3:
        render_kpi_card(
            "FASTEST FULL-DATASET ARM",
            str(fastest_arm["Algorithm"]) if fastest_arm is not None else "N/A",
            f"Runtime: {fastest_arm['RuntimeSec']:.3f}s" if fastest_arm is not None else "",
            PALETTE["amber"],
        )

    st.write("")
    render_section_heading("1. Regression Models Comparison (AreaDailyIncidentCount)", f"Same chronological test split ({reg_meta.get('test_rows', 0):,} rows)")
    if not reg_df.empty:
        c1, c2 = st.columns(2)
        with c1:
            fig_r = px.bar(reg_df, x="RMSE", y="Model", orientation="h", color="TrainTimeSec", color_continuous_scale=SCALE_FOREST)
            style_plotly_fig(fig_r, height=360, title="Test RMSE vs. Training Time")
            fig_r.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_r, width="stretch")
        with c2:
            st.dataframe(reg_df[["Model", "Family", "MAE", "RMSE", "R2", "TrainTimeSec"]], width="stretch", hide_index=True, height=360)

    render_section_heading("2. Decision Tree Classifiers Comparison (ArrestFlag 0/1)", f"Same chronological test split ({dt_meta.get('test_rows', 0):,} rows)")
    if not dt_df.empty:
        c_d1, c_d2 = st.columns(2)
        with c_d1:
            dt_m = dt_df.melt(id_vars=["Model"], value_vars=["Accuracy", "Precision", "Recall", "F1_Score", "ROC_AUC"], var_name="Metric", value_name="Score")
            fig_dt = px.bar(dt_m, x="Metric", y="Score", color="Model", barmode="group", color_discrete_sequence=CHART_COLORS)
            style_plotly_fig(fig_dt, height=360, title="Classifier Metrics Comparison")
            fig_dt.update_layout(legend=dict(orientation="h", y=-0.28, x=0.5, xanchor="center", font_size=10))
            st.plotly_chart(fig_dt, width="stretch")
        with c_d2:
            st.dataframe(dt_df[["Model", "Implementation", "Accuracy", "Precision", "Recall", "F1_Score", "ROC_AUC"]], width="stretch", hide_index=True, height=360)

    render_section_heading("3. Association Mining Algorithms Comparison", "Separated by dataset scope so 497,919-row and 50,000-row runtimes are never mixed")
    if not arm_df.empty:
        c_a1, c_a2 = st.columns(2)
        with c_a1:
            st.markdown("**Full Dataset (497,919 rows)**")
            st.dataframe(arm_df[arm_df["DatasetRows"] == 497919], width="stretch", hide_index=True)
        with c_a2:
            st.markdown("**Matched Sample (50,000 rows — ECLAT evaluated on 50K sample)**")
            st.dataframe(arm_df[arm_df["DatasetRows"] == 50000], width="stretch", hide_index=True)
