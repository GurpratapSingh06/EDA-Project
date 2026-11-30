"""Page 11: Predictive Analytics & Data Mining Results."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from config.settings import OUTPUTS_DIR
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
        "🤖 Predictive Analytics & Data Mining",
        "Chronological area-level Regression forecasting, Apriori/FP-Growth Association Rules, and Class-Balanced Decision Tree classification",
        metadata_items=[
            ("Best Regression", "Ridge (R² = 0.7826)"),
            ("Association Rules", "FP-Growth (2.35s) vs Apriori (3.97s)"),
            ("Decision Tree", "ROC-AUC = 0.7392"),
        ],
    )

    st.warning(
        "**Ethical Public Safety Disclaimer:** All models operate exclusively on aggregate historical patterns to support municipal resource planning. "
        "They are **NOT** designed for and must **NEVER** be used as individual predictive policing or automated law enforcement tools."
    )

    tab_reg, tab_assoc, tab_dt = st.tabs([
        "1. Incident Volume Regression",
        "2. Association Rule Mining (Apriori vs. FP-Growth)",
        "3. Arrest Clearance Decision Tree",
    ])

    with tab_reg:
        reg_df = load_output_table("results/regression_metrics.csv")
        if not reg_df.empty:
            best_row = reg_df.loc[reg_df["R2"].idxmax()]
            k1, k2, k3 = st.columns(3)
            with k1:
                render_kpi_card("Best Regression Model", str(best_row["Model"]), "Chronological Sep–Dec 2025 Test Split", PALETTE["teal"])
            with k2:
                render_kpi_card("Test R² Score", f"{best_row['R2']:.4f}", "Lag-1 & 7-Day Rolling Features", PALETTE["accent_blue"])
            with k3:
                render_kpi_card("Test RMSE / MAE", f"{best_row['RMSE']:.3f} / {best_row['MAE']:.3f}", "Incidents per Community Area-Day", PALETTE["purple"])

            st.write("")
            c1, c2 = st.columns([6, 6])
            with c1:
                fig_reg = px.bar(reg_df, x="R2", y="Model", orientation="h", color="R2", color_continuous_scale="Teal")
                style_plotly_fig(fig_reg, height=320, title="Model R² Comparison (Test Set)")
                fig_reg.update_yaxes(autorange="reversed", title="")
                st.plotly_chart(fig_reg, use_container_width=True)
            with c2:
                st.dataframe(reg_df, use_container_width=True, hide_index=True, height=320)

        fig09 = OUTPUTS_DIR / "figures" / "fig09_regression_actual_vs_predicted.png"
        fig10 = OUTPUTS_DIR / "figures" / "fig10_regression_residuals.png"
        c_i1, c_i2 = st.columns(2)
        if fig09.exists():
            c_i1.image(str(fig09), use_container_width=True, caption="Actual vs. Predicted Area-Daily Incidents")
        if fig10.exists():
            c_i2.image(str(fig10), use_container_width=True, caption="Residual Diagnostics & Heteroscedasticity Check")

    with tab_assoc:
        k1, k2, k3 = st.columns(3)
        with k1:
            render_kpi_card("FP-Growth Runtime", "2.35 s", "1.7x faster than Apriori (3.97 s)", PALETTE["teal"])
        with k2:
            render_kpi_card("Frequent Itemsets", "1,123", "Min Support = 0.02", PALETTE["accent_blue"])
        with k3:
            render_kpi_card("Top Lift Score", "11.93x", "Narcotics → Street + Arrest + Non-Domestic", PALETTE["amber"])

        st.write("")
        rules_df = load_output_table("tables/association_rules_table.csv")
        if not rules_df.empty:
            st.dataframe(rules_df, use_container_width=True, hide_index=True)
        fig11 = OUTPUTS_DIR / "figures" / "fig11_association_rules_scatter.png"
        if fig11.exists():
            st.image(str(fig11), use_container_width=True, caption="Support vs. Confidence vs. Lift across Discovered Rules")

    with tab_dt:
        dt_df = load_output_table("results/decision_tree_metrics.csv")
        if not dt_df.empty:
            r = dt_df.iloc[0]
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card("Accuracy", f"{r['Accuracy']:.4f}", "Pruned max_depth=5, class_weight='balanced'", PALETTE["accent_blue"])
            with k2:
                render_kpi_card("ROC-AUC", f"{r['ROC_AUC']:.4f}", "Strong discrimination despite 14.9% positive class", PALETTE["teal"])
            with k3:
                render_kpi_card("Recall (Arrest=1)", f"{r['Recall']:.4f}", f"TP={int(r['TruePositives']):,} | FN={int(r['FalseNegatives']):,}", PALETTE["amber"])
            with k4:
                render_kpi_card("Precision / F1", f"{r['Precision']:.4f} / {r['F1_Score']:.4f}", "Balanced class weighting", PALETTE["purple"])

        st.write("")
        fi_df = load_output_table("tables/decision_tree_feature_importance.csv")
        if not fi_df.empty:
            fig_fi = px.bar(
                fi_df.head(12), x="Importance", y="Feature", orientation="h",
                color_discrete_sequence=[PALETTE["accent_blue"]],
            )
            style_plotly_fig(fig_fi, height=340, title="Top Decision Tree Feature Importances")
            fig_fi.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_fi, use_container_width=True)

        c_d1, c_d2 = st.columns(2)
        fig13 = OUTPUTS_DIR / "figures" / "fig13_decision_tree_roc_cm.png"
        fig14 = OUTPUTS_DIR / "figures" / "fig14_decision_tree_structure.png"
        if fig13.exists():
            c_d1.image(str(fig13), use_container_width=True, caption="ROC Curve & Confusion Matrix")
        if fig14.exists():
            c_d2.image(str(fig14), use_container_width=True, caption="Pruned Decision Tree Structure (Depth=5)")

        paths_md = OUTPUTS_DIR / "tables" / "decision_tree_paths.md"
        if paths_md.exists():
            with st.expander("Verbalized Decision Paths"):
                st.markdown(paths_md.read_text(encoding="utf-8"))
