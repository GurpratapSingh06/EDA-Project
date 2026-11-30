"""Page 4: Temporal Analysis."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.theme import (
    PALETTE,
    render_kpi_card,
    render_page_header,
    style_plotly_fig,
)


def render(df: pd.DataFrame) -> None:
    render_page_header(
        "🕒 Temporal & Diurnal Intelligence",
        "24-hour diurnal cycles, day-of-week matrices, weekend displacement, and seasonal volatility",
        metadata_items=[
            ("Granularity", "Hour × Day × Month"),
            ("Night Window", "21:00 – 04:59"),
            ("Reporting Span", "Jan 2024 – Dec 2025"),
        ],
    )

    hr_counts = df.groupby("hour").agg(Incidents=("incidentcount", "sum")).reset_index()
    peak_hr = hr_counts.loc[hr_counts["Incidents"].idxmax()]
    nadir_hr = hr_counts.loc[hr_counts["Incidents"].idxmin()]
    night_pct = df["isnightincident"].mean() * 100
    wknd_pct = df["isweekend"].mean() * 100

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Peak Crime Hour", f"{int(peak_hr['hour']):02d}:00", f"{int(peak_hr['Incidents']):,} incidents", PALETTE["red"])
    with k2:
        render_kpi_card("Diurnal Nadir", f"{int(nadir_hr['hour']):02d}:00", f"{int(nadir_hr['Incidents']):,} incidents", PALETTE["teal"])
    with k3:
        render_kpi_card("Night Share (21:00–04:59)", f"{night_pct:.2f}%", "Elevated tactical patrol window", PALETTE["purple"])
    with k4:
        render_kpi_card("Weekend Share (Sat–Sun)", f"{wknd_pct:.2f}%", "vs. 28.57% uniform baseline", PALETTE["amber"])

    st.write("")
    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    heat_pivot = (
        df.pivot_table(index="dayname", columns="hour", values="incidentcount", aggfunc="sum", fill_value=0)
        .reindex(days_order)
    )
    fig_hm = px.imshow(
        heat_pivot,
        labels=dict(x="Hour of Day (0–23)", y="Day of Week", color="Incidents"),
        color_continuous_scale="YlOrRd",
    )
    style_plotly_fig(fig_hm, height=400, title="24 × 7 Day-of-Week × Hour Incident Concentration Heatmap")
    st.plotly_chart(fig_hm, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        wk = df.groupby(["hour", "isweekend"]).agg(Incidents=("incidentcount", "sum")).reset_index()
        wk["Period"] = wk["isweekend"].map({1: "Weekend (Sat–Sun)", 0: "Weekday (Mon–Fri)"})
        fig_wk = px.line(
            wk, x="hour", y="Incidents", color="Period", markers=True,
            color_discrete_map={"Weekend (Sat–Sun)": PALETTE["amber"], "Weekday (Mon–Fri)": PALETTE["accent_blue"]},
        )
        style_plotly_fig(fig_wk, height=350, title="Weekday vs. Weekend Diurnal Curve")
        fig_wk.update_xaxes(title="Hour of Day")
        st.plotly_chart(fig_wk, use_container_width=True)

    with c2:
        dow = (
            df.groupby("dayname")
            .agg(Incidents=("incidentcount", "sum"))
            .reindex(days_order)
            .reset_index()
        )
        fig_dow = px.bar(dow, x="dayname", y="Incidents", color_discrete_sequence=[PALETTE["teal"]])
        style_plotly_fig(fig_dow, height=350, title="Day-of-Week Total Incident Volume")
        fig_dow.update_xaxes(title="")
        st.plotly_chart(fig_dow, use_container_width=True)

    # Monthly Seasonal Trend
    m_df = (
        df.groupby(["year", "month"])
        .agg(Incidents=("incidentcount", "sum"), Night=("isnightincident", "sum"))
        .reset_index()
        .sort_values(["year", "month"])
    )
    m_df["Year"] = m_df["year"].astype(str)
    fig_season = px.line(
        m_df, x="month", y="Incidents", color="Year", markers=True,
        color_discrete_map={"2024": PALETTE["accent_blue"], "2025": PALETTE["teal"]},
    )
    style_plotly_fig(fig_season, height=340, title="Seasonal Monthly Comparison (2024 vs. 2025)")
    fig_season.update_xaxes(dtick=1, title="Month (1 = Jan, 12 = Dec)")
    st.plotly_chart(fig_season, use_container_width=True)
