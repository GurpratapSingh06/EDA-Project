"""Page 5: Crime Category Analysis."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.theme import (
    CATEGORY_COLOR_MAP,
    PALETTE,
    SCALE_TERRACOTTA,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render(df: pd.DataFrame) -> None:
    render_page_header(
        "Crime Category Analysis",
        "Category-level comparisons, longitudinal trends, arrest clearance disparities, and geographic distribution",
        metadata_items=[
            ("Categories", f"{df['crimecategorygroup'].nunique()}"),
            ("Primary Types", f"{df['primarytype'].nunique()}"),
            ("Incidents", f"{len(df):,}"),
        ],
    )

    cat_agg = (
        df.groupby("crimecategorygroup")
        .agg(
            Incidents=("incidentcount", "sum"),
            Arrests=("arrestflag", "sum"),
            Domestic=("domesticflag", "sum"),
            Night=("isnightincident", "sum"),
        )
        .reset_index()
        .sort_values("Incidents", ascending=False)
    )
    cat_agg["SharePct"] = (cat_agg["Incidents"] / max(len(df), 1) * 100).round(2)
    cat_agg["ArrestRate"] = (cat_agg["Arrests"] / cat_agg["Incidents"] * 100).round(2)
    cat_agg["DomesticRate"] = (cat_agg["Domestic"] / cat_agg["Incidents"] * 100).round(2)

    top_vol = cat_agg.iloc[0] if len(cat_agg) else None
    top_arr = cat_agg.loc[cat_agg["ArrestRate"].idxmax()] if len(cat_agg) else None
    low_arr = cat_agg.loc[cat_agg["ArrestRate"].idxmin()] if len(cat_agg) else None

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "HIGHEST VOLUME CATEGORY",
            str(top_vol["crimecategorygroup"]) if top_vol is not None else "N/A",
            f"{int(top_vol['Incidents']):,} ({top_vol['SharePct']:.2f}% share)" if top_vol is not None else "",
        )
    with k2:
        render_kpi_card(
            "HIGHEST CLEARANCE CATEGORY",
            str(top_arr["crimecategorygroup"]) if top_arr is not None else "N/A",
            f"{top_arr['ArrestRate']:.2f}% arrest rate" if top_arr is not None else "",
            PALETTE["terracotta"],
        )
    with k3:
        render_kpi_card(
            "LOWEST CLEARANCE CATEGORY",
            str(low_arr["crimecategorygroup"]) if low_arr is not None else "N/A",
            f"{low_arr['ArrestRate']:.2f}% arrest rate" if low_arr is not None else "",
            PALETTE["amber"],
        )

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        fig_vol = px.bar(
            cat_agg, x="Incidents", y="crimecategorygroup", orientation="h",
            text="SharePct", color="crimecategorygroup", color_discrete_map=CATEGORY_COLOR_MAP,
        )
        fig_vol.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        style_plotly_fig(fig_vol, height=350, title="Incident Volume & Share by Crime Category")
        fig_vol.update_yaxes(autorange="reversed", title="")
        fig_vol.update_xaxes(range=[0, float(cat_agg["Incidents"].max()) * 1.16])
        fig_vol.update_layout(showlegend=False)
        st.plotly_chart(fig_vol, width="stretch")

    with c2:
        fig_arr = px.bar(
            cat_agg.sort_values("ArrestRate", ascending=False),
            x="ArrestRate", y="crimecategorygroup", orientation="h",
            text="ArrestRate", color="ArrestRate", color_continuous_scale=SCALE_TERRACOTTA,
        )
        fig_arr.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        style_plotly_fig(fig_arr, height=350, title="Arrest Clearance Rate (%) by Crime Category")
        fig_arr.update_yaxes(autorange="reversed", title="")
        fig_arr.update_xaxes(range=[0, 114], title="Arrest Rate (%)")
        fig_arr.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig_arr, width="stretch")

    # Category-specific monthly trends
    render_section_heading("Category-Specific Monthly Trends (2024–2025)", "Comparing seasonal volatility across major crime categories")
    monthly_cat = (
        df.groupby(["year", "month", "crimecategorygroup"])
        .agg(Incidents=("incidentcount", "sum"))
        .reset_index()
        .sort_values(["year", "month"])
    )
    monthly_cat["YearMonth"] = monthly_cat["year"].astype(str) + "-" + monthly_cat["month"].astype(str).str.zfill(2)
    fig_tr = px.line(
        monthly_cat, x="YearMonth", y="Incidents", color="crimecategorygroup",
        markers=True, color_discrete_map=CATEGORY_COLOR_MAP,
    )
    style_plotly_fig(fig_tr, height=360, title="Monthly Incident Trajectory by Crime Category")
    fig_tr.update_layout(legend=dict(orientation="h", y=-0.22, x=0.5, xanchor="center"))
    st.plotly_chart(fig_tr, width="stretch")

    # Geographic distribution by category (Top 12 Districts)
    top_dists = df["district"].value_counts().head(12).index.tolist()
    dist_cat = (
        df[df["district"].isin(top_dists)]
        .groupby(["district", "crimecategorygroup"])
        .agg(Incidents=("incidentcount", "sum"))
        .reset_index()
    )
    dist_cat["District"] = "Dist " + dist_cat["district"].astype(str)
    fig_dc = px.bar(
        dist_cat, x="District", y="Incidents", color="crimecategorygroup", barmode="stack",
        color_discrete_map=CATEGORY_COLOR_MAP,
    )
    style_plotly_fig(fig_dc, height=360, title="Category Composition Across Top 12 Police Districts")
    fig_dc.update_layout(legend=dict(orientation="h", y=-0.22, x=0.5, xanchor="center"))
    st.plotly_chart(fig_dc, width="stretch")

    st.dataframe(cat_agg, width="stretch", hide_index=True)
