"""Page 7: Interactive OLAP Explorer."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.data_loader import execute_olap_sql
from dashboard.components.theme import (
    CATEGORY_COLOR_MAP,
    PALETTE,
    SCALE_HEAT,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render(df: pd.DataFrame, health: dict) -> None:
    render_page_header(
        "Interactive OLAP Cube Explorer",
        "Execute and inspect Roll-Up, Drill-Down, Slice, Dice, Pivot, and CUBE / GROUPING SETS operations",
        metadata_items=[
            ("OLAP Operations", "6 Standard Cube Ops"),
            ("Batch PG16", health["batch"]["status"]),
            ("Citus Distributed", health["citus"]["status"]),
        ],
    )

    engine_options = ["Curated In-Memory Engine (Pandas Fallback)"]
    if health["batch"]["connected"]:
        engine_options.insert(0, "PostgreSQL 16 Batch DW (Live SQL)")
    if health["citus"]["connected"]:
        engine_options.insert(1 if health["batch"]["connected"] else 0, "Citus Distributed DW (Live SQL)")

    c_eng, c_op = st.columns([5, 7])
    with c_eng:
        chosen_engine = st.selectbox("Execution Engine", engine_options)
    with c_op:
        op = st.selectbox(
            "Select OLAP Operation",
            [
                "1. Roll-Up (Year → Quarter → Month)",
                "2. Drill-Down (Month → Day → Hour)",
                "3. Slice (Single District Focus)",
                "4. Dice (Multi-Dimensional Sub-Cube)",
                "5. Pivot (Hour × Day of Week Matrix)",
                "6. GROUPING SETS / CUBE (Multi-Grain Subtotals)",
            ],
        )

    use_live_pg = "Batch DW" in chosen_engine
    use_live_citus = "Citus" in chosen_engine
    target = "citus" if use_live_citus else "batch"
    schema = "citus_dw" if use_live_citus else "dw"
    id_col = "IncidentID" if use_live_citus else "IncidentKey"

    if op.startswith("1."):
        st.info("**Roll-Up** climbs a concept hierarchy (Month → Quarter → Year → Grand Total) to summarize metrics at coarser granularity.")
        sql = f"""
        SELECT d.Year, d.Quarter, d.Month,
               COUNT(f.{id_col}) AS TotalIncidents,
               SUM(f.ArrestCount) AS TotalArrests,
               ROUND((SUM(f.ArrestCount)::NUMERIC / NULLIF(COUNT(f.{id_col}),0)) * 100.0, 2) AS ArrestRate
        FROM {schema}.FactCrimeIncident f
        JOIN {schema}.DimDate d ON f.DateKey = d.DateKey
        GROUP BY ROLLUP (d.Year, d.Quarter, d.Month)
        ORDER BY d.Year NULLS LAST, d.Quarter NULLS LAST, d.Month NULLS LAST;
        """
        if use_live_pg or use_live_citus:
            res_df, mode = execute_olap_sql(sql, target=target)
        else:
            res_df = (
                df.groupby(["year", "quarter", "month"], as_index=False)
                .agg(TotalIncidents=("incidentcount", "sum"), TotalArrests=("arrestflag", "sum"))
            )
            res_df["ArrestRate"] = (res_df["TotalArrests"] / res_df["TotalIncidents"] * 100).round(2)
            mode = "In-Memory Curated Roll-Up"

        fig = px.bar(
            res_df.dropna(subset=["month" if "month" in res_df else "Month"]).assign(
                Period=lambda x: x["year" if "year" in x else "Year"].astype(int).astype(str) + "-" + x["month" if "month" in x else "Month"].astype(int).astype(str).str.zfill(2)
            ),
            x="Period", y="TotalIncidents" if "TotalIncidents" in res_df else "totalincidents",
            color_discrete_sequence=[PALETTE["forest"]],
        )
        style_plotly_fig(fig, height=340, title="Roll-Up Output: Monthly → Quarterly → Annual Hierarchy")
        st.plotly_chart(fig, width="stretch")

    elif op.startswith("2."):
        st.info("**Drill-Down** navigates from coarse summaries (Month) into granular sub-dimensions (Day → Hour) to inspect micro-patterns.")
        sel_yr = st.selectbox("Year", [2024, 2025], index=0)
        sel_mo = st.slider("Month", 1, 12, 7)
        sql = f"""
        SELECT d.Month, d.Day, t.Hour,
               COUNT(f.{id_col}) AS IncidentVolume,
               SUM(f.ArrestCount) AS Arrests
        FROM {schema}.FactCrimeIncident f
        JOIN {schema}.DimDate d ON f.DateKey = d.DateKey
        JOIN {schema}.DimTime t ON f.TimeKey = t.TimeKey
        WHERE d.Year = {sel_yr} AND d.Month = {sel_mo}
        GROUP BY d.Month, d.Day, t.Hour
        ORDER BY d.Month, d.Day, t.Hour;
        """
        if use_live_pg or use_live_citus:
            res_df, mode = execute_olap_sql(sql, target=target)
        else:
            sub = df[(df["year"] == sel_yr) & (df["month"] == sel_mo)]
            res_df = sub.groupby(["month", "hour"], as_index=False).agg(IncidentVolume=("incidentcount", "sum"), Arrests=("arrestflag", "sum"))
            mode = "In-Memory Curated Drill-Down"
        fig = px.line(res_df, x="hour" if "hour" in res_df else "Hour", y="IncidentVolume" if "IncidentVolume" in res_df else "incidentvolume", markers=True, color_discrete_sequence=[PALETTE["forest"]])
        style_plotly_fig(fig, height=340, title=f"Drill-Down: Hourly Volume in {sel_yr}-{sel_mo:02d}")
        st.plotly_chart(fig, width="stretch")

    elif op.startswith("3."):
        st.info("**Slice** fixes a single dimension value (e.g., Police District) to examine a 2D cross-section of the OLAP cube.")
        dists = sorted(df["district"].astype(str).unique().tolist())
        sel_dist = st.selectbox("Select Police District", dists, index=dists.index("011") if "011" in dists else 0)
        sql = f"""
        SELECT c.CrimeCategoryGroup, c.PrimaryType,
               COUNT(f.{id_col}) AS Incidents, SUM(f.ArrestCount) AS Arrests
        FROM {schema}.FactCrimeIncident f
        JOIN {schema}.DimLocation l ON f.LocationKey = l.LocationKey
        JOIN {schema}.DimCrimeType c ON f.CrimeTypeKey = c.CrimeTypeKey
        WHERE l.District = '{sel_dist}'
        GROUP BY c.CrimeCategoryGroup, c.PrimaryType
        ORDER BY Incidents DESC LIMIT 12;
        """
        if use_live_pg or use_live_citus:
            res_df, mode = execute_olap_sql(sql, target=target)
        else:
            sub = df[df["district"].astype(str) == sel_dist]
            res_df = (
                sub.groupby(["crimecategorygroup", "primarytype"], as_index=False)
                .agg(Incidents=("incidentcount", "sum"), Arrests=("arrestflag", "sum"))
                .sort_values("Incidents", ascending=False)
                .head(12)
            )
            mode = "In-Memory Curated Slice"
        fig = px.bar(
            res_df, x="Incidents" if "Incidents" in res_df else "incidents",
            y="primarytype" if "primarytype" in res_df else "PrimaryType",
            orientation="h", color_discrete_sequence=[PALETTE["terracotta"]],
        )
        style_plotly_fig(fig, height=360, title=f"District {sel_dist} Slice: Top Offenses")
        fig.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig, width="stretch")

    elif op.startswith("4."):
        st.info("**Dice** extracts a sub-cube by constraining multiple dimensions simultaneously (Districts × TimeBands × Categories).")
        sel_dists = st.multiselect("Districts", ["001", "007", "011", "015", "018"], default=["007", "011", "015"])
        sel_tbs = st.multiselect("TimeBands", ["Morning", "Afternoon", "Evening", "Night"], default=["Evening", "Night"])
        if not sel_dists:
            sel_dists = ["011"]
        if not sel_tbs:
            sel_tbs = ["Night"]
        d_list = ",".join(f"'{d}'" for d in sel_dists)
        t_list = ",".join(f"'{t}'" for t in sel_tbs)
        sql = f"""
        SELECT l.District, c.CrimeCategoryGroup, t.TimeBand,
               COUNT(f.{id_col}) AS IncidentCount, SUM(f.ArrestCount) AS Arrests
        FROM {schema}.FactCrimeIncident f
        JOIN {schema}.DimLocation l ON f.LocationKey = l.LocationKey
        JOIN {schema}.DimCrimeType c ON f.CrimeTypeKey = c.CrimeTypeKey
        JOIN {schema}.DimTime t ON f.TimeKey = t.TimeKey
        WHERE l.District IN ({d_list}) AND t.TimeBand IN ({t_list})
        GROUP BY l.District, c.CrimeCategoryGroup, t.TimeBand
        ORDER BY IncidentCount DESC;
        """
        if use_live_pg or use_live_citus:
            res_df, mode = execute_olap_sql(sql, target=target)
        else:
            sub = df[df["district"].astype(str).isin(sel_dists) & df["timeband"].isin(sel_tbs)]
            res_df = (
                sub.groupby(["district", "crimecategorygroup", "timeband"], as_index=False)
                .agg(IncidentCount=("incidentcount", "sum"), Arrests=("arrestflag", "sum"))
                .sort_values("IncidentCount", ascending=False)
            )
            mode = "In-Memory Curated Dice"
        fig = px.bar(
            res_df,
            x="district" if "district" in res_df else "District",
            y="IncidentCount" if "IncidentCount" in res_df else "incidentcount",
            color="crimecategorygroup" if "crimecategorygroup" in res_df else "CrimeCategoryGroup",
            barmode="group",
            color_discrete_map=CATEGORY_COLOR_MAP,
        )
        style_plotly_fig(fig, height=360, title="Multi-Dimensional Dice Sub-Cube")
        st.plotly_chart(fig, width="stretch")

    elif op.startswith("5."):
        st.info("**Pivot** rotates dimensional axes into a 2D cross-tabulation matrix (Hour of Day × Day of Week).")
        sql = f"""
        SELECT t.Hour,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 1) AS Mon,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 2) AS Tue,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 3) AS Wed,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 4) AS Thu,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 5) AS Fri,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 6) AS Sat,
               COUNT(f.{id_col}) FILTER (WHERE d.DayOfWeek = 7) AS Sun
        FROM {schema}.FactCrimeIncident f
        JOIN {schema}.DimDate d ON f.DateKey = d.DateKey
        JOIN {schema}.DimTime t ON f.TimeKey = t.TimeKey
        GROUP BY t.Hour ORDER BY t.Hour;
        """
        if use_live_pg or use_live_citus:
            res_df, mode = execute_olap_sql(sql, target=target)
            piv = res_df.set_index(res_df.columns[0])
        else:
            piv = df.pivot_table(index="hour", columns="dayofweek", values="incidentcount", aggfunc="sum", fill_value=0)
            piv.columns = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            res_df = piv.reset_index()
            mode = "In-Memory Curated Pivot"
        fig = px.imshow(piv, color_continuous_scale=SCALE_HEAT, aspect="auto")
        style_plotly_fig(fig, height=380, title="OLAP Pivot Matrix (Hour × Day of Week)")
        st.plotly_chart(fig, width="stretch")

    else:
        st.info("**GROUPING SETS / CUBE** computes multiple aggregation grains in a single query pass.")
        sql = f"""
        SELECT d.Year, l.District, c.CrimeCategoryGroup,
               COUNT(f.{id_col}) AS IncidentCount, SUM(f.ArrestCount) AS ArrestCount
        FROM {schema}.FactCrimeIncident f
        JOIN {schema}.DimDate d ON f.DateKey = d.DateKey
        JOIN {schema}.DimLocation l ON f.LocationKey = l.LocationKey
        JOIN {schema}.DimCrimeType c ON f.CrimeTypeKey = c.CrimeTypeKey
        WHERE l.District IN ('001', '011')
        GROUP BY GROUPING SETS ((d.Year, l.District, c.CrimeCategoryGroup), (d.Year, l.District), (d.Year, c.CrimeCategoryGroup), ());
        """
        if use_live_pg or use_live_citus:
            res_df, mode = execute_olap_sql(sql, target=target)
        else:
            sub = df[df["district"].astype(str).isin(["001", "011"])]
            g1 = sub.groupby(["year", "district", "crimecategorygroup"], as_index=False).agg(IncidentCount=("incidentcount", "sum"), ArrestCount=("arrestflag", "sum"))
            g2 = sub.groupby(["year", "district"], as_index=False).agg(IncidentCount=("incidentcount", "sum"), ArrestCount=("arrestflag", "sum"))
            res_df = pd.concat([g1, g2], ignore_index=True)
            mode = "In-Memory Curated Multi-Grain Aggregation"

    with st.expander(f"Technical SQL & Result Table ({mode})"):
        st.code(sql.strip(), language="sql")
        st.dataframe(res_df, width="stretch")
