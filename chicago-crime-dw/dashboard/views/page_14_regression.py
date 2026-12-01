"""Page 14: Comprehensive Regression Analysis (10 Models, Chronological Split)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.data_loader import load_ml_json, load_output_table
from dashboard.components.theme import (
    CHART_COLORS,
    PALETTE,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render() -> None:
    meta = load_ml_json("regression_meta.json")
    reg_df = load_output_table("ml_experiments/regression_all_models.csv")
    sample_df = load_output_table("ml_experiments/regression_test_sample.csv")
    fi_df = load_output_table("ml_experiments/regression_feature_importance.csv")
    lc_df = load_output_table("ml_experiments/regression_learning_curve.csv")

    best = meta.get("best_model", {})
    render_page_header(
        "Regression Analysis — Area-Daily Incident Forecasting",
        "Chronological forecasting of AreaDailyIncidentCount across 77 Chicago community areas (zero future leakage)",
        metadata_items=[
            ("Target", meta.get("target", "AreaDailyIncidentCount")),
            ("Train Period", meta.get("train_period", "2024-01-08 to 2025-08-31")),
            ("Test Period", meta.get("test_period", "2025-09-01 to 2025-12-31")),
            ("Total Rows", f"{meta.get('total_rows', 0):,}"),
        ],
    )

    if best:
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("BEST MODEL (BY TEST RMSE)", str(best.get("Model", "N/A")), "Chronological Holdout Winner", PALETTE["forest"])
        with k2:
            render_kpi_card("TEST RMSE", f"{best.get('RMSE', 0):.3f}", "Incidents / Area-Day", PALETTE["terracotta"])
        with k3:
            render_kpi_card("TEST MAE", f"{best.get('MAE', 0):.3f}", "Mean Absolute Error", PALETTE["amber"])
        with k4:
            render_kpi_card("TEST R²", f"{best.get('R2', 0):.4f}", "Explained Variance", PALETTE["muted_green"])

    st.write("")
    if not reg_df.empty:
        render_section_heading("10-Model Evaluation Matrix", "All models trained and evaluated on the identical chronological train/test split")
        st.markdown(
            f"""
            <div class="cci-card" style="background-color:{PALETTE['bg_elevated']};border-left:3px solid {PALETTE['forest']};padding:11px 15px;">
                <b>Stability Note:</b> Polynomial Regression (Degree=2, Ridge) has the lowest test RMSE (<b>3.419</b>, R²=<b>0.7834</b>),
                but its gain over linear Ridge Regression (RMSE=<b>3.425</b>, R²=<b>0.7826</b>) is marginal (~0.2%) and is not consistently
                established across earlier chronological folds (Spring/Summer 2025).
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.dataframe(
            reg_df.round({"MAE": 3, "MSE": 3, "RMSE": 3, "R2": 4, "TrainTimeSec": 3}),
            width="stretch",
            hide_index=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            fig_rmse = px.bar(
                reg_df, x="RMSE", y="Model", orientation="h", text="RMSE",
                color="Family", color_discrete_sequence=CHART_COLORS,
            )
            fig_rmse.update_traces(texttemplate="%{text:.3f}", textposition="outside")
            style_plotly_fig(fig_rmse, height=380, title="Model-Wise Test RMSE (Lower is Better)")
            fig_rmse.update_yaxes(autorange="reversed", title="")
            fig_rmse.update_xaxes(range=[0, float(reg_df["RMSE"].max()) * 1.18], title="Test RMSE (Incidents / Area-Day)")
            fig_rmse.update_layout(legend=dict(orientation="h", y=-0.24, x=0.5, xanchor="center"))
            st.plotly_chart(fig_rmse, width="stretch")

        with c2:
            fig_r2 = px.bar(
                reg_df.sort_values("R2", ascending=False), x="R2", y="Model", orientation="h",
                text="R2", color="Family", color_discrete_sequence=CHART_COLORS,
            )
            fig_r2.update_traces(texttemplate="%{text:.4f}", textposition="outside")
            style_plotly_fig(fig_r2, height=380, title="Model-Wise Test R² (Higher is Better)")
            fig_r2.update_yaxes(autorange="reversed", title="")
            fig_r2.update_xaxes(range=[0, 0.94], title="Test R²")
            fig_r2.update_layout(legend=dict(orientation="h", y=-0.24, x=0.5, xanchor="center"))
            st.plotly_chart(fig_r2, width="stretch")

    if not sample_df.empty:
        render_section_heading("Actual vs. Predicted & Residual Diagnostics (Best Model)")
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            fig_ap = px.scatter(
                sample_df, x="actual", y="predicted", opacity=0.45,
                color_discrete_sequence=[PALETTE["forest"]],
                labels={"actual": "Actual Incidents", "predicted": "Predicted Incidents"},
            )
            max_v = float(max(sample_df["actual"].max(), sample_df["predicted"].max()))
            fig_ap.add_shape(type="line", x0=0, y0=0, x1=max_v, y1=max_v, line=dict(dash="dash", color=PALETTE["terracotta"], width=2.2))
            style_plotly_fig(fig_ap, height=350, title="Actual vs. Predicted (Dashed y = x Reference)")
            st.plotly_chart(fig_ap, width="stretch")

        with c_p2:
            fig_rp = px.scatter(
                sample_df, x="predicted", y="residual", opacity=0.45,
                color_discrete_sequence=[PALETTE["slate"]],
                labels={"predicted": "Predicted Incidents", "residual": "Residual (Actual - Pred)"},
            )
            fig_rp.add_hline(y=0, line_dash="dash", line_color=PALETTE["brick"], line_width=2.2)
            style_plotly_fig(fig_rp, height=350, title="Residual vs. Predicted (Zero Reference Line)")
            st.plotly_chart(fig_rp, width="stretch")

        c_h, c_l = st.columns(2)
        with c_h:
            fig_hist = px.histogram(sample_df, x="residual", nbins=40, color_discrete_sequence=[PALETTE["muted_green"]])
            style_plotly_fig(fig_hist, height=330, title="Residual Distribution (Error Normality Check)")
            st.plotly_chart(fig_hist, width="stretch")
        with c_l:
            if not lc_df.empty:
                lc_m = lc_df.melt(id_vars=["TrainFraction", "TrainRows"], value_vars=["Ridge_RMSE", "GBR_RMSE"], var_name="Model", value_name="TestRMSE")
                fig_lc = px.line(lc_m, x="TrainFraction", y="TestRMSE", color="Model", markers=True, color_discrete_sequence=CHART_COLORS)
                style_plotly_fig(fig_lc, height=330, title="Learning Curve: Test RMSE vs. Training Set Size (%)")
                st.plotly_chart(fig_lc, width="stretch")

    if not fi_df.empty:
        fig_fi = px.bar(
            fi_df.head(12), x="GBR_Importance", y="Feature", orientation="h",
            color_discrete_sequence=[PALETTE["forest"]],
        )
        style_plotly_fig(fig_fi, height=340, title="Top Feature Importances (Gradient Boosting Regressor)")
        fig_fi.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig_fi, width="stretch")
