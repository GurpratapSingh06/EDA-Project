"""Page 2: Crime Patterns."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.theme import (
    CATEGORY_COLOR_MAP,
    PALETTE,
    SCALE_FOREST,
    SCALE_TERRACOTTA,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render(df: pd.DataFrame) -> None:
    render_page_header(
        "Crime Patterns & Clearance Analytics",
        "Offense taxonomy, volume-to-clearance disparities, environmental premise distribution, and domestic outcomes",
        metadata_items=[
            ("Primary Offenses", f"{df['primarytype'].nunique()}"),
            ("Location Groups", f"{df['locationgroup'].nunique()}"),
            ("Filtered Incidents", f"{len(df):,}"),
        ],
    )

    c1, c2 = st.columns([6, 6])
    with c1:
        top15 = df["primarytype"].value_counts().head(15).reset_index()
        top15.columns = ["PrimaryType", "Incidents"]
        fig_top = px.bar(
            top15, x="Incidents", y="PrimaryType", orientation="h",
            color="Incidents", color_continuous_scale=SCALE_FOREST,
        )
        style_plotly_fig(fig_top, height=440, title="Top 15 Primary Crime Types")
        fig_top.update_yaxes(autorange="reversed", title="")
        fig_top.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig_top, width="stretch")

    with c2:
        pt_rates = (
            df.groupby("primarytype")
            .agg(Incidents=("incidentcount", "sum"), Arrests=("arrestflag", "sum"), Domestic=("domesticflag", "sum"))
            .reset_index()
        )
        pt_rates["ArrestRate"] = (pt_rates["Arrests"] / pt_rates["Incidents"] * 100).round(2)
        top20 = pt_rates.sort_values("Incidents", ascending=False).head(20).copy()
        label_set = {
            "THEFT", "BATTERY", "NARCOTICS", "WEAPONS VIOLATION", "OTHER OFFENSE",
        }
        top20["Label"] = top20["primarytype"].where(top20["primarytype"].isin(label_set), "")
        fig_sc = px.scatter(
            top20, x="Incidents", y="ArrestRate", size="Domestic",
            color="ArrestRate", hover_name="primarytype",
            hover_data={"Incidents": ":,", "ArrestRate": ":.2f", "Domestic": ":,", "Label": False},
            text="Label",
            color_continuous_scale=SCALE_TERRACOTTA,
            labels={"Incidents": "Incident Volume", "ArrestRate": "Arrest Rate (%)"},
        )
        fig_sc.update_traces(textposition="top center", textfont_size=9.5)
        style_plotly_fig(fig_sc, height=440, title="Volume vs. Arrest Clearance Matrix (Top 20 Offenses)")
        fig_sc.update_yaxes(range=[-5, 108])
        st.plotly_chart(fig_sc, width="stretch")

    r2_c1, r2_c2 = st.columns([6, 6])
    with r2_c1:
        cat_break = (
            df.groupby("crimecategorygroup")
            .agg(Incidents=("incidentcount", "sum"), Arrests=("arrestflag", "sum"))
            .reset_index()
            .sort_values("Incidents", ascending=False)
        )
        cat_break["ArrestRate"] = (cat_break["Arrests"] / cat_break["Incidents"] * 100).round(2)
        fig_cb = px.bar(
            cat_break, x="crimecategorygroup", y="Incidents", color="crimecategorygroup",
            text="ArrestRate", color_discrete_map=CATEGORY_COLOR_MAP,
        )
        fig_cb.update_traces(texttemplate="%{text:.1f}% arr", textposition="outside")
        style_plotly_fig(fig_cb, height=370, title="Crime Category Breakdown & Clearance Rate")
        fig_cb.update_xaxes(title="")
        fig_cb.update_layout(showlegend=False)
        st.plotly_chart(fig_cb, width="stretch")

    with r2_c2:
        loc_df = (
            df.groupby("locationgroup")
            .agg(Incidents=("incidentcount", "sum"), Arrests=("arrestflag", "sum"))
            .reset_index()
            .sort_values("Incidents", ascending=False)
        )
        fig_loc = px.bar(
            loc_df, x="Incidents", y="locationgroup", orientation="h",
            color_discrete_sequence=[PALETTE["slate"]],
        )
        style_plotly_fig(fig_loc, height=370, title="Crime Distribution by Environmental Location Group")
        fig_loc.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig_loc, width="stretch")

    render_section_heading("Arrest & Domestic Outcome Breakdown")
    r3_c1, r3_c2 = st.columns(2)
    with r3_c1:
        arr_df = df.groupby(["crimecategorygroup", "arrestflag"]).size().reset_index(name="Incidents")
        arr_df["Outcome"] = arr_df["arrestflag"].map({1: "Arrest Made", 0: "No Arrest"})
        fig_arr = px.bar(
            arr_df, x="crimecategorygroup", y="Incidents", color="Outcome", barmode="stack",
            color_discrete_map={"Arrest Made": PALETTE["terracotta"], "No Arrest": "#D8D2C5"},
        )
        style_plotly_fig(fig_arr, height=340, title="Arrest vs. Non-Arrest by Category")
        fig_arr.update_xaxes(title="")
        st.plotly_chart(fig_arr, width="stretch")

    with r3_c2:
        dom_df = df.groupby(["crimecategorygroup", "domesticflag"]).size().reset_index(name="Incidents")
        dom_df["Type"] = dom_df["domesticflag"].map({1: "Domestic Related", 0: "Non-Domestic"})
        fig_dom = px.bar(
            dom_df, x="crimecategorygroup", y="Incidents", color="Type", barmode="stack",
            color_discrete_map={"Domestic Related": PALETTE["amber"], "Non-Domestic": PALETTE["forest"]},
        )
        style_plotly_fig(fig_dom, height=340, title="Domestic vs. Non-Domestic by Category")
        fig_dom.update_xaxes(title="")
        st.plotly_chart(fig_dom, width="stretch")
