"""Page 1: Executive Overview."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.components.theme import (
    CATEGORY_COLOR_MAP,
    PALETTE,
    SCALE_FOREST,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render(df: pd.DataFrame, data_source: str, health: dict) -> None:
    render_page_header(
        "Chicago Crime Intelligence: System-Wide Overview",
        "Citywide incident volume, clearance performance, and temporal-spatial distribution (Jan 2024 – Dec 2025)",
        metadata_items=[
            ("Filtered Incidents", f"{len(df):,}"),
            ("Data Source", "PostgreSQL Batch DW" if "PostgreSQL" in data_source else "Curated CSV"),
        ],
    )

    total_inc = len(df)
    total_arr = int(df["arrestflag"].sum())
    arr_rate = (total_arr / total_inc * 100.0) if total_inc else 0.0
    total_dom = int(df["domesticflag"].sum())
    dom_rate = (total_dom / total_inc * 100.0) if total_inc else 0.0
    total_night = int(df["isnightincident"].sum())
    night_rate = (total_night / total_inc * 100.0) if total_inc else 0.0
    n_areas = int(df[df["communityarea"] > 0]["communityarea"].nunique())

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    with k1:
        render_kpi_card("TOTAL INCIDENTS", f"{total_inc:,}", "24-Month Cumulative", PALETTE["forest"])
    with k2:
        render_kpi_card("TOTAL ARRESTS", f"{total_arr:,}", "Custodial Apprehensions", PALETTE["terracotta"])
    with k3:
        render_kpi_card("ARREST RATE", f"{arr_rate:.2f}%", "Citywide Clearance", PALETTE["terracotta"])
    with k4:
        render_kpi_card("DOMESTIC INCIDENT RATE", f"{dom_rate:.2f}%", f"{total_dom:,} Domestic Cases", PALETTE["amber"])
    with k5:
        render_kpi_card("NIGHT INCIDENT SHARE", f"{night_rate:.2f}%", f"{total_night:,} Night (21:00–04:59)", PALETTE["brick"])
    with k6:
        render_kpi_card("COMMUNITY AREAS", f"{n_areas}", "Active Chicago Areas", PALETTE["slate"])

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        monthly = (
            df.groupby(["year", "month"])
            .agg(Incidents=("incidentcount", "sum"))
            .reset_index()
            .sort_values(["year", "month"])
        )
        monthly["YearMonth"] = monthly["year"].astype(str) + "-" + monthly["month"].astype(str).str.zfill(2)

        fig_m = px.line(
            monthly, x="YearMonth", y="Incidents", markers=True,
            color_discrete_sequence=[PALETTE["forest"]],
        )
        fig_m.update_traces(line=dict(width=2.4), marker=dict(size=5.5))
        style_plotly_fig(fig_m, height=350, title="Monthly Crime Incident Trend (2024–2025)")
        fig_m.update_xaxes(
            title="Month",
            type="category",
            tickmode="array",
            tickvals=monthly["YearMonth"].iloc[::3].tolist() + ([monthly["YearMonth"].iloc[-1]] if len(monthly) > 1 else []),
            tickangle=-25,
        )
        fig_m.update_yaxes(title="Total Incidents")
        st.plotly_chart(fig_m, width="stretch")

    with c2:
        cat_df = df["crimecategorygroup"].value_counts().reset_index()
        cat_df.columns = ["Category", "Count"]
        fig_cat = px.pie(
            cat_df, values="Count", names="Category", hole=0.52,
            color="Category", color_discrete_map=CATEGORY_COLOR_MAP,
        )
        fig_cat.update_traces(textposition="inside", textinfo="percent")
        style_plotly_fig(fig_cat, height=350, title="Crime Category Distribution")
        fig_cat.update_layout(legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center", font_size=11))
        st.plotly_chart(fig_cat, width="stretch")

    r2_c1, r2_c2 = st.columns(2)
    with r2_c1:
        hr_df = df.groupby("hour").agg(Incidents=("incidentcount", "sum")).reset_index()
        fig_hr = px.bar(
            hr_df, x="hour", y="Incidents",
            color="Incidents", color_continuous_scale=SCALE_FOREST,
        )
        style_plotly_fig(fig_hr, height=340, title="Hourly Crime Incident Distribution (24-Hour Cycle)")
        fig_hr.update_layout(coloraxis_showscale=False)
        fig_hr.update_xaxes(title="Hour of Day (0–23)", dtick=2)
        st.plotly_chart(fig_hr, width="stretch")

    with r2_c2:
        dist_df = (
            df.groupby("district")
            .agg(Incidents=("incidentcount", "sum"))
            .reset_index()
            .sort_values("Incidents", ascending=False)
            .head(12)
        )
        dist_df["DistrictLabel"] = "District " + dist_df["district"].astype(str)
        fig_dist = px.bar(
            dist_df, x="Incidents", y="DistrictLabel", orientation="h",
            color_discrete_sequence=[PALETTE["forest"]],
        )
        style_plotly_fig(fig_dist, height=340, title="Top 12 Police Districts by Incident Volume")
        fig_dist.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig_dist, width="stretch")

    r3_c1, r3_c2 = st.columns([5, 7])
    with r3_c1:
        ca_top5 = (
            df[df["communityarea"] > 0]
            .groupby("communityarea")
            .agg(Incidents=("incidentcount", "sum"))
            .reset_index()
            .sort_values("Incidents", ascending=False)
            .head(5)
        )
        ca_top5["AreaLabel"] = "Community Area " + ca_top5["communityarea"].astype(int).astype(str)
        fig_ca = px.bar(
            ca_top5, x="Incidents", y="AreaLabel", orientation="h",
            color_discrete_sequence=[PALETTE["muted_green"]],
        )
        style_plotly_fig(fig_ca, height=310, title="Top 5 Chicago Community Areas")
        fig_ca.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig_ca, width="stretch")

    with r3_c2:
        yoy = (
            df.groupby(["year", "month"])
            .agg(Incidents=("incidentcount", "sum"))
            .reset_index()
            .sort_values(["year", "month"])
        )
        yoy["Year"] = yoy["year"].astype(str)
        fig_yoy = px.line(
            yoy, x="month", y="Incidents", color="Year", markers=True,
            color_discrete_map={"2024": PALETTE["slate"], "2025": PALETTE["forest"]},
        )
        style_plotly_fig(fig_yoy, height=310, title="Year-over-Year Monthly Comparison (2024 vs. 2025)")
        fig_yoy.update_xaxes(dtick=1, title="Month (1–12)")
        fig_yoy.update_layout(legend=dict(orientation="h", y=-0.22, x=0.5, xanchor="center"))
        st.plotly_chart(fig_yoy, width="stretch")

    render_section_heading("Executive Intelligence Brief", "Key empirical observations across 497,919 verified incidents")
    st.markdown(
        """
        <div class="cci-card">
            <b>1. Property Dominance vs. Clearance Gap:</b> Property crimes represent <b>54.38%</b> of incidents (270,758) with a <b>6.56%</b> arrest rate, whereas proactive substance offenses yield <b>96.48%</b>.<br>
            <b>2. Diurnal & Seasonal Surges:</b> Hourly volume surges <b>4.02x</b> from 05:00 (7,159) to 18:00 (28,812), and July peaks exceed February troughs by <b>41.5%</b>.<br>
            <b>3. Spatial & Multi-Year Stability:</b> Top 5 Community Areas (led by Area 25 Austin with 30,123 incidents) account for <b>22.02%</b> of crime; total volume held steady from 2024 (251,467) to 2025 (246,452).
        </div>
        """,
        unsafe_allow_html=True,
    )
