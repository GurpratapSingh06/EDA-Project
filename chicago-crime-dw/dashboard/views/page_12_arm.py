"""Page 12: Association Rule Mining (Apriori, FP-Growth, ECLAT, Multilevel)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.data_loader import load_ml_json, load_output_table
from dashboard.components.theme import (
    CHART_COLORS,
    PALETTE,
    SCALE_TERRACOTTA,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render() -> None:
    meta = load_ml_json("arm_meta.json")
    comp_df = load_output_table("ml_experiments/arm_algorithm_comparison.csv")
    rules_df = load_output_table("ml_experiments/arm_rules_full.csv")
    fi_df = load_output_table("ml_experiments/arm_frequent_itemsets.csv")
    ml_df = load_output_table("ml_experiments/arm_multilevel_rules.csv")
    sp_df = load_output_table("ml_experiments/arm_spatiotemporal_rules.csv")

    render_page_header(
        "Association Rule Mining",
        "Comparison of Apriori, FP-Growth, Pure-Python ECLAT, and Multilevel Rule Mining on Chicago Crime Contexts",
        metadata_items=[
            ("Incident Transactions", f"{meta.get('incident_transactions', 497919):,}"),
            ("Spatiotemporal Baskets", f"{meta.get('spatiotemporal_baskets', 0):,}"),
            ("Total Rules Mined", f"{meta.get('total_rules_mined', 0):,}"),
        ],
    )

    st.markdown(
        f"""
        <div class="cci-card" style="background-color:{PALETTE['bg_elevated']};border-left:3px solid {PALETTE['forest']};">
            <b>Metrics Guide:</b> <b>Support</b> = P(A ∪ B) measures pattern frequency across transactions;
            <b>Confidence</b> = P(B | A) measures conditional rule reliability;
            <b>Lift</b> = Confidence / P(B) measures association strength above random independence (&gt;1.0 indicates positive co-occurrence).
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Transaction Formulations & Methodological Guardrail", expanded=False):
        st.markdown(f"""
        Individual crime incidents are not retail market baskets. We model two complementary formulations:
        1. **Operational Context Baskets (497,919 incidents):** 7-item operational profile `[PrimaryType, LocationGroup, DistrictRegion, TimeBand, DayPeriod, DomesticStatus, ArrestStatus]`.
        2. **Spatiotemporal Co-Occurrence Baskets ({meta.get('spatiotemporal_baskets', 0):,} baskets):** Incidents grouped by `(District × Date × TimeBand)` to measure which crime categories co-occur in the same patrol window.
        """)

    # Algorithm Comparison Section
    render_section_heading(
        "Algorithm Runtime & Memory Comparison",
        "Dataset-size-matched comparisons: Full 497,919-row benchmark vs. 50,000-row sample benchmark",
    )
    if not comp_df.empty:
        has_scope = "Scope" in comp_df.columns
        full_comp = comp_df[comp_df["Scope"].str.startswith("Full")] if has_scope else comp_df[comp_df["DatasetRows"] == 497919]
        samp_comp = comp_df[comp_df["Scope"].str.startswith("Sample")] if has_scope else comp_df[comp_df["DatasetRows"] == 50000]

        t_full, t_samp = st.tabs(["Full Dataset (497,919 rows: Apriori vs. FP-Growth)", "Matched 50K Sample (50,000 rows: Apriori vs. FP-Growth vs. ECLAT)"])
        with t_full:
            c1, c2 = st.columns(2)
            with c1:
                fig_rt = px.bar(
                    full_comp, x="Algorithm", y="RuntimeSec", text="RuntimeSec",
                    color="Algorithm", color_discrete_sequence=CHART_COLORS,
                )
                fig_rt.update_traces(texttemplate="%{text:.3f} s", textposition="outside")
                style_plotly_fig(fig_rt, height=330, title="Full-Dataset Runtime (497,919 rows, Seconds)")
                fig_rt.update_layout(showlegend=False)
                st.plotly_chart(fig_rt, width="stretch")
            with c2:
                st.dataframe(full_comp, width="stretch", hide_index=True, height=330)
        with t_samp:
            c1, c2 = st.columns(2)
            with c1:
                fig_rt_s = px.bar(
                    samp_comp, x="Algorithm", y="RuntimeSec", text="RuntimeSec",
                    color="Algorithm", color_discrete_sequence=CHART_COLORS,
                )
                fig_rt_s.update_traces(texttemplate="%{text:.3f} s", textposition="outside")
                style_plotly_fig(fig_rt_s, height=330, title="50,000-Row Sample Runtime (Seconds)")
                fig_rt_s.update_layout(showlegend=False)
                st.plotly_chart(fig_rt_s, width="stretch")
            with c2:
                st.dataframe(samp_comp, width="stretch", hide_index=True, height=330)

    with st.expander("Algorithm Principles, Advantages & Limitations"):
        st.markdown("""
        - **Apriori (`mlxtend`, 497,919 rows):** Horizontal breadth-first candidate generation using the anti-monotone Apriori property. Simple but requires repeated dataset scans and candidate-set memory expansion.
        - **FP-Growth (`mlxtend`, 497,919 rows):** Compresses transactions into a prefix tree (FP-Tree) in two scans and mines patterns recursively without candidate generation — fastest on dense operational data.
        - **ECLAT (Pure-Python Vertical Bitmask, 50,000-row sample):** Transforms horizontal baskets into vertical item tidsets and computes support via fast bitwise `AND` intersections (`mask_a & mask_b`). Evaluated on a 50,000-row sample for Python integer-bitmask memory safety.
        - **Multilevel ARM:** Mines coarse **Level 1** (`CrimeCategoryGroup`, `min_support >= 0.05`) and fine **Level 2** (`PrimaryType`, `min_support >= 0.02`) using the documented `DimCrimeType` hierarchy.
        """)

    # Interactive Rule Explorer
    render_section_heading("Interactive Association Rule Explorer", "Filter mined rules by Support, Confidence, and Lift")
    if not rules_df.empty:
        f1, f2, f3 = st.columns(3)
        with f1:
            min_sup = st.slider("Minimum Support", 0.02, 0.25, 0.02, 0.01)
        with f2:
            min_conf = st.slider("Minimum Confidence", 0.20, 0.98, 0.40, 0.05)
        with f3:
            min_lift = st.slider("Minimum Lift", 1.0, 10.0, 1.5, 0.25)

        filt = rules_df[
            (rules_df["support"] >= min_sup)
            & (rules_df["confidence"] >= min_conf)
            & (rules_df["lift"] >= min_lift)
        ].copy()

        k1, k2, k3 = st.columns(3)
        with k1:
            render_kpi_card("MATCHING RULES", f"{len(filt):,}", f"Out of {len(rules_df):,} total mined rules")
        with k2:
            max_lift = f"{filt['lift'].max():.2f}x" if len(filt) else "N/A"
            render_kpi_card("MAX LIFT IN SELECTION", max_lift, "Strength above random independence")
        with k3:
            max_conf = f"{filt['confidence'].max() * 100:.1f}%" if len(filt) else "N/A"
            render_kpi_card("MAX CONFIDENCE", max_conf, "Conditional rule probability")

        st.write("")
        if not filt.empty:
            c_sc, c_hi = st.columns(2)
            with c_sc:
                fig_sc = px.scatter(
                    filt.head(250), x="support", y="confidence", size="lift", color="lift",
                    hover_data=["antecedents_str", "consequents_str"],
                    color_continuous_scale=SCALE_TERRACOTTA,
                )
                style_plotly_fig(fig_sc, height=360, title="Support vs. Confidence Bubble Plot (Size/Color = Lift)")
                st.plotly_chart(fig_sc, width="stretch")
            with c_hi:
                fig_lift = px.histogram(filt, x="lift", nbins=25, color_discrete_sequence=[PALETTE["forest"]])
                style_plotly_fig(fig_lift, height=360, title="Lift Distribution Across Filtered Rules")
                st.plotly_chart(fig_lift, width="stretch")

            st.dataframe(filt.head(30).round(4), width="stretch", hide_index=True)

    tab_fi, tab_ml, tab_sp = st.tabs([
        "Top Frequent Itemsets",
        "Multilevel ARM (Level 1 vs. Level 2)",
        "Spatiotemporal Co-Occurrence Baskets",
    ])
    with tab_fi:
        if not fi_df.empty:
            top_fi = fi_df[fi_df["length"] >= 2].head(15)
            fig_fi = px.bar(
                top_fi, x="support", y="itemset", orientation="h",
                color_discrete_sequence=[PALETTE["forest"]],
            )
            style_plotly_fig(fig_fi, height=400, title="Top 15 Multi-Item Frequent Itemsets")
            fig_fi.update_yaxes(autorange="reversed", title="")
            st.plotly_chart(fig_fi, width="stretch")
    with tab_ml:
        if not ml_df.empty:
            st.dataframe(ml_df.round(4), width="stretch", hide_index=True)
    with tab_sp:
        if not sp_df.empty:
            st.dataframe(sp_df.round(4), width="stretch", hide_index=True)
