"""Page 13: Decision Tree Analysis (CART vs. Binary Entropy Proxy; Conceptual ID3/C4.5)."""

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
    meta = load_ml_json("dt_meta.json")
    comp_df = load_output_table("ml_experiments/dt_comparison.csv")
    roc_df = load_output_table("ml_experiments/dt_roc_curves.csv")
    fi_df = load_output_table("ml_experiments/dt_feature_importance.csv")
    tree_rules = load_ml_json("dt_tree_rules.json")

    # A. Compact page heading and dataset/split information
    render_page_header(
        "Decision Tree Analysis",
        "Arrest outcome classification (ArrestFlag 0/1) on chronological split (Jan 2024–Aug 2025 train; Sep–Dec 2025 test)",
        metadata_items=[
            ("Target", meta.get("target", "ArrestFlag (0/1)")),
            ("Train Rows", f"{meta.get('train_rows', 0):,}"),
            ("Test Rows", f"{meta.get('test_rows', 0):,}"),
            ("Positive Rate", f"{meta.get('positive_rate_pct', 14.94)}%"),
        ],
    )

    # B. Small methodology note + collapsed expander for ethical & algorithmic details
    st.markdown(
        f"""
        <div class="cci-card" style="background-color:{PALETTE['bg_elevated']};border-left:3px solid {PALETTE['terracotta']};padding:11px 15px;">
            <b>Methodology:</b> Predicts individual incident <code>ArrestFlag (0/1)</code> using <code>class_weight='balanced'</code>
            and training-only one-hot encoding with zero post-arrest leakage.
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("Ethical Limitation & Algorithmic Scope", expanded=False):
        st.markdown("""
        - **Ethical Limitation:** This classifier predicts individual incident `ArrestFlag (0/1)` strictly to study historical operational clearance patterns and must **never** be used for individual predictive policing or automated enforcement.
        - **Implemented vs. Conceptual Distinction:** `CART (Gini)` is fully implemented via `scikit-learn` `DecisionTreeClassifier`. The `Entropy Binary Split` rows use `criterion='entropy'` as a binary-split proxy and are **not** full multi-way ID3 or Gain-Ratio C4.5 implementations.
        """)

    if not comp_df.empty:
        # C. Best CART model KPI row (ROC-AUC, Recall, Precision, F1-score)
        cart_rows = comp_df[comp_df["Model"].str.contains("CART", na=False)]
        best = cart_rows.loc[cart_rows["ROC_AUC"].idxmax()] if not cart_rows.empty else comp_df.loc[comp_df["ROC_AUC"].idxmax()]

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("BEST CART ROC-AUC", f"{best['ROC_AUC']:.4f}", str(best["Model"]), PALETTE["forest"])
        with k2:
            render_kpi_card("RECALL (ARREST=1)", f"{best['Recall']:.4f}", f"TP={int(best['TP']):,} | FN={int(best['FN']):,}", PALETTE["terracotta"])
        with k3:
            render_kpi_card("PRECISION", f"{best['Precision']:.4f}", f"FP={int(best['FP']):,}", PALETTE["amber"])
        with k4:
            render_kpi_card("F1-SCORE", f"{best['F1_Score']:.4f}", f"Accuracy: {best['Accuracy']:.4f}", PALETTE["muted_green"])

        st.write("")
        # D. Concise comparison table
        render_section_heading("Implemented Model Comparison (Chronological Test Set)")
        disp_cols = ["Model", "Implementation", "Accuracy", "Precision", "Recall", "F1_Score", "ROC_AUC"]
        disp_df = comp_df[[c for c in disp_cols if c in comp_df.columns]].copy()
        for col in ["Accuracy", "Precision", "Recall", "F1_Score", "ROC_AUC"]:
            if col in disp_df.columns:
                disp_df[col] = disp_df[col].round(4)
        st.dataframe(disp_df, width="stretch", hide_index=True)

        # E. ROC curves and confusion matrix in a balanced two-column layout
        c1, c2 = st.columns(2)
        with c1:
            if not roc_df.empty:
                fig_roc = px.line(roc_df, x="FPR", y="TPR", color="Model", color_discrete_sequence=CHART_COLORS)
                fig_roc.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line=dict(dash="dash", color=PALETTE["neutral_grey"], width=1.5))
                style_plotly_fig(fig_roc, height=370, title="ROC Curves Across Decision Tree Configurations")
                fig_roc.update_xaxes(title="False Positive Rate")
                fig_roc.update_yaxes(title="True Positive Rate")
                fig_roc.update_layout(legend=dict(orientation="h", y=-0.26, x=0.5, xanchor="center", font_size=10))
                st.plotly_chart(fig_roc, width="stretch")

        with c2:
            sel_model = st.selectbox("Inspect Confusion Matrix", comp_df["Model"].tolist(), index=1 if len(comp_df) > 1 else 0)
            row = comp_df[comp_df["Model"] == sel_model].iloc[0]
            cm_mat = [[int(row["TN"]), int(row["FP"])], [int(row["FN"]), int(row["TP"])]]
            fig_cm = px.imshow(
                cm_mat,
                text_auto=",",
                x=["Pred: No Arrest (0)", "Pred: Arrest (1)"],
                y=["Actual: No Arrest (0)", "Actual: Arrest (1)"],
                color_continuous_scale=SCALE_FOREST,
            )
            style_plotly_fig(fig_cm, height=315, title=f"Confusion Matrix — {sel_model}")
            fig_cm.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_cm, width="stretch")

    # F. Feature importance chart
    if not fi_df.empty:
        render_section_heading("Feature Importance (CART Gini Split Gain)")
        fig_fi = px.bar(
            fi_df.head(12), x="Importance", y="Feature", orientation="h",
            color_discrete_sequence=[PALETTE["forest"]],
        )
        style_plotly_fig(fig_fi, height=350, title="Top 12 Predictors by Gini Importance")
        fig_fi.update_yaxes(autorange="reversed", title="")
        fig_fi.update_xaxes(title="Relative Importance")
        st.plotly_chart(fig_fi, width="stretch")

    # G. Collapsed expander for extracted decision rules
    if tree_rules:
        with st.expander("Extracted Decision Rules (Depth <= 4, sklearn.tree.export_text)", expanded=False):
            chosen_tree = st.selectbox("Select Tree Rules", list(tree_rules.keys()), index=0)
            st.code(tree_rules[chosen_tree], language="text")

    # H. Collapsed expander for ID3, C4.5, and CART conceptual comparison
    with st.expander("Conceptual Comparison: ID3 vs. C4.5 vs. CART", expanded=False):
        concept_df = pd.DataFrame([
            {
                "Algorithm": "ID3 (Quinlan 1986)",
                "Splitting Criterion": "Information Gain (Entropy)",
                "Split Structure": "Multi-way categorical splits",
                "Project Status": "Conceptual Only (approximated via binary Entropy proxy)",
            },
            {
                "Algorithm": "C4.5 (Quinlan 1993)",
                "Splitting Criterion": "Gain Ratio (normalized Info Gain)",
                "Split Structure": "Multi-way categorical + binary threshold",
                "Project Status": "Conceptual Only (scikit-learn lacks Gain Ratio)",
            },
            {
                "Algorithm": "CART (Breiman et al. 1984)",
                "Splitting Criterion": "Gini Impurity",
                "Split Structure": "Strictly binary splits + cost-complexity pruning",
                "Project Status": "Fully Implemented (scikit-learn DecisionTreeClassifier)",
            },
        ])
        st.dataframe(concept_df, width="stretch", hide_index=True)
