"""Page 13: Decision Tree Analysis (CART vs. Binary Entropy; Conceptual ID3/C4.5)."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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
    meta = load_ml_json("dt_meta.json")
    comp_df = load_output_table("ml_experiments/dt_comparison.csv")
    roc_df = load_output_table("ml_experiments/dt_roc_curves.csv")
    fi_df = load_output_table("ml_experiments/dt_feature_importance.csv")
    tree_rules = load_ml_json("dt_tree_rules.json")

    render_page_header(
        "Decision Tree Analysis",
        "Arrest outcome classification (ArrestFlag 0/1) comparing CART (Gini), Binary Entropy, and conceptual ID3/C4.5",
        metadata_items=[
            ("Target", meta.get("target", "ArrestFlag (0/1)")),
            ("Chronological Train", f"{meta.get('train_rows', 0):,} rows"),
            ("Chronological Test", f"{meta.get('test_rows', 0):,} rows"),
            ("Positive Class Rate", f"{meta.get('positive_rate_pct', 14.94)}%"),
        ],
    )

    st.warning(
        "**Ethical & Methodological Notice:** Predictors exclude all post-arrest or target-derived fields (zero leakage). "
        "Class imbalance (~14.9% arrest rate) is handled via `class_weight='balanced'`. "
        "This model predicts individual incident `ArrestFlag (0/1)` strictly to study historical operational clearance patterns, "
        "and must never be used for individual predictive policing or automated enforcement."
    )

    # Conceptual vs Implemented Comparison
    render_section_heading("ID3 vs. C4.5 vs. CART — Algorithmic Comparison", "Clearly distinguishing implemented library models from conceptual textbook algorithms")
    concept_df = pd.DataFrame([
        {
            "Algorithm": "ID3 (Quinlan 1986)",
            "Splitting Criterion": "Information Gain (Entropy)",
            "Split Structure": "Multi-way categorical splits",
            "Continuous Features & Pruning": "No native continuous split; no pruning",
            "Project Status": "Conceptual Comparison Only (approximated via binary Entropy proxy)",
        },
        {
            "Algorithm": "C4.5 (Quinlan 1993)",
            "Splitting Criterion": "Gain Ratio (normalized Info Gain)",
            "Split Structure": "Multi-way categorical + binary threshold",
            "Continuous Features & Pruning": "Native continuous thresholds + pessimistic pruning",
            "Project Status": "Conceptual Comparison Only (scikit-learn lacks Gain Ratio)",
        },
        {
            "Algorithm": "CART (Breiman et al. 1984)",
            "Splitting Criterion": "Gini Impurity (Classification) / MSE (Regression)",
            "Split Structure": "Strictly binary splits",
            "Continuous Features & Pruning": "Native continuous + cost-complexity pruning (ccp_alpha)",
            "Project Status": "Fully Implemented (scikit-learn DecisionTreeClassifier)",
        },
    ])
    st.dataframe(concept_df, width="stretch", hide_index=True)

    if not comp_df.empty:
        best = comp_df.loc[comp_df["ROC_AUC"].idxmax()]
        k1, k2, k3, k4, k5 = st.columns(5)
        with k1:
            render_kpi_card("BEST ROC-AUC", f"{best['ROC_AUC']:.4f}", str(best["Model"]))
        with k2:
            render_kpi_card("ACCURACY", f"{best['Accuracy']:.4f}", "Balanced class weighting")
        with k3:
            render_kpi_card("RECALL (ARREST=1)", f"{best['Recall']:.4f}", f"TP={int(best['TP']):,} | FN={int(best['FN']):,}")
        with k4:
            render_kpi_card("PRECISION", f"{best['Precision']:.4f}", f"FP={int(best['FP']):,}")
        with k5:
            render_kpi_card("F1-SCORE", f"{best['F1_Score']:.4f}", f"Train: {best['TrainTimeSec']}s")

        st.write("")
        render_section_heading("Implemented Model Metrics (Chronological Test Set: Sep–Dec 2025)")
        st.dataframe(comp_df, width="stretch", hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            if not roc_df.empty:
                fig_roc = px.line(roc_df, x="FPR", y="TPR", color="Model", color_discrete_sequence=CHART_COLORS)
                fig_roc.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line=dict(dash="dash", color=PALETTE["neutral_grey"]))
                style_plotly_fig(fig_roc, height=370, title="ROC Curves Across Decision Tree Configurations")
                fig_roc.update_layout(legend=dict(orientation="h", y=-0.25, x=0.5, xanchor="center", font_size=10))
                st.plotly_chart(fig_roc, width="stretch")

        with c2:
            sel_model = st.selectbox("Inspect Confusion Matrix for Model", comp_df["Model"].tolist(), index=0)
            row = comp_df[comp_df["Model"] == sel_model].iloc[0]
            cm_mat = [[int(row["TN"]), int(row["FP"])], [int(row["FN"]), int(row["TP"])]]
            fig_cm = px.imshow(
                cm_mat,
                text_auto=",",
                x=["Pred: No Arrest (0)", "Pred: Arrest (1)"],
                y=["Actual: No Arrest (0)", "Actual: Arrest (1)"],
                color_continuous_scale=SCALE_FOREST,
            )
            style_plotly_fig(fig_cm, height=330, title=f"Confusion Matrix — {sel_model}")
            fig_cm.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_cm, width="stretch")

    c_fi, c_tr = st.columns(2)
    with c_fi:
        if not fi_df.empty:
            fig_fi = px.bar(
                fi_df.head(12), x="Importance", y="Feature", orientation="h",
                color_discrete_sequence=[PALETTE["forest"]],
            )
            style_plotly_fig(fig_fi, height=380, title="Top 12 CART Feature Importances (Gini)")
            fig_fi.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_fi, width="stretch")
    with c_tr:
        render_section_heading("Interpretable Tree Rules (Depth <= 4)", "Extracted directly via sklearn.tree.export_text")
        if tree_rules:
            chosen_tree = st.selectbox("Select Tree Rules", list(tree_rules.keys()), index=0)
            st.code(tree_rules[chosen_tree], language="text")
