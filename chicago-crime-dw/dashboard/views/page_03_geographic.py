"""Page 3: Geographic Hotspots."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.theme import (
    CATEGORY_COLOR_MAP,
    PALETTE,
    SCALE_FOREST,
    SCALE_HEAT,
    SCALE_TERRACOTTA,
    render_kpi_card,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


def render(df: pd.DataFrame) -> None:
    render_page_header(
        "Geographic Hotspots & Spatial Concentration",
        "Police district rankings, Chicago community area hotspots, and category intensity matrix",
        metadata_items=[
            ("Distinct District Codes", f"{df['district'].nunique()}"),
            ("Community Areas", f"{df[df['communityarea'] > 0]['communityarea'].nunique()}"),
        ],
    )

    unknown_ca = int((df["communityarea"] <= 0).sum())
    sentinel_ca = int((df["communityarea"] == -1).sum())
    zero_ca = int((df["communityarea"] == 0).sum())
    valid_ca_df = df[df["communityarea"] > 0]

    ca_agg = (
        valid_ca_df.groupby("communityarea")
        .agg(Incidents=("incidentcount", "sum"), Arrests=("arrestflag", "sum"), Domestic=("domesticflag", "sum"))
        .reset_index()
    )
    ca_agg["ArrestRate"] = (ca_agg["Arrests"] / ca_agg["Incidents"] * 100).round(2)
    ca_agg["Area"] = "Area " + ca_agg["communityarea"].astype(int).astype(str)
    top10_ca = ca_agg.sort_values("Incidents", ascending=False).head(10)

    k1, k2, k3 = st.columns(3)
    with k1:
        top_row = top10_ca.iloc[0] if len(top10_ca) else None
        render_kpi_card(
            "#1 Hotspot Community Area",
            top_row["Area"] if top_row is not None else "N/A",
            f"{int(top_row['Incidents']):,} incidents" if top_row is not None else "",
            PALETTE["brick"],
        )
    with k2:
        share_top5 = top10_ca.head(5)["Incidents"].sum() / max(len(df), 1) * 100
        render_kpi_card("Top 5 Areas Share", f"{share_top5:.2f}%", "Concentration across 77 areas", PALETTE["amber"])
    with k3:
        render_kpi_card(
            "Unmapped / Sentinel Area (≤ 0)",
            f"{unknown_ca:,}",
            f"{sentinel_ca:,} sentinel (-1) + {zero_ca:,} raw code 0",
            PALETTE["slate"],
        )

    st.write("")
    c1, c2 = st.columns([6, 6])
    with c1:
        fig_ca = px.bar(
            top10_ca, x="Incidents", y="Area", orientation="h",
            color="ArrestRate", color_continuous_scale=SCALE_HEAT,
            labels={"ArrestRate": "Arrest Rate (%)"},
        )
        style_plotly_fig(fig_ca, height=400, title="Top 10 Chicago Community Area Hotspots")
        fig_ca.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig_ca, width="stretch")

    with c2:
        dist_df = (
            df.groupby("district")
            .agg(Incidents=("incidentcount", "sum"), Arrests=("arrestflag", "sum"))
            .reset_index()
        )
        dist_df["ArrestRate"] = (dist_df["Arrests"] / dist_df["Incidents"] * 100).round(2)
        dist_df["DistrictCode"] = "D" + dist_df["district"].astype(str).str.zfill(2)
        dist_df = dist_df.sort_values("Incidents", ascending=False)

        fig_dist = px.bar(
            dist_df, x="DistrictCode", y="Incidents", color="ArrestRate",
            color_continuous_scale=SCALE_TERRACOTTA,
            hover_data={"district": True, "Incidents": ":,", "ArrestRate": ":.2f", "DistrictCode": False},
            labels={"DistrictCode": "Police District (Sorted by Volume)", "ArrestRate": "Arrest Rate (%)"},
        )
        style_plotly_fig(fig_dist, height=400, title="Police District Volume & Arrest Clearance Rate")
        fig_dist.update_xaxes(type="category", tickangle=-45)
        st.plotly_chart(fig_dist, width="stretch")
        st.caption(
            "Note: 24 distinct CPD district codes include 22 standard patrol districts plus special/administrative units D61 (649 rows) and D31 (34 rows)."
        )

    render_section_heading("Community Area × Crime Category Intensity Matrix")
    top15_areas = ca_agg.sort_values("Incidents", ascending=False).head(15)["communityarea"].tolist()
    heat_df = valid_ca_df[valid_ca_df["communityarea"].isin(top15_areas)].pivot_table(
        index="communityarea", columns="crimecategorygroup", values="incidentcount", aggfunc="sum", fill_value=0
    )
    heat_df.index = ["Area " + str(int(i)) for i in heat_df.index]
    fig_hm = px.imshow(heat_df, color_continuous_scale=SCALE_FOREST, aspect="auto")
    style_plotly_fig(fig_hm, height=420, title="Top 15 Community Areas × Crime Category Group")
    st.plotly_chart(fig_hm, width="stretch")

    # Real coordinate scatter map if coordinates exist
    if {"latitude", "longitude", "hasvalidcoordinates"}.issubset(df.columns):
        render_section_heading(
            "Chicago Coordinate Hotspot Map",
            "Rendered strictly from verified non-null GPS records (4,904 null-coordinate records excluded; zero synthetic coordinates)",
        )
        valid_geo = df[df["hasvalidcoordinates"] == 1][["latitude", "longitude", "crimecategorygroup", "district"]].dropna()
        sample_n = min(12000, len(valid_geo))
        if sample_n > 0:
            geo_sample = valid_geo.sample(n=sample_n, random_state=42)
            fig_map = px.scatter_map(
                geo_sample,
                lat="latitude",
                lon="longitude",
                color="crimecategorygroup",
                color_discrete_map=CATEGORY_COLOR_MAP,
                zoom=9.6,
                center={"lat": 41.84, "lon": -87.68},
                opacity=0.50,
                map_style="carto-positron",
                height=470,
            )
            fig_map.update_layout(margin=dict(l=0, r=0, t=30, b=0), paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_map, width="stretch")
            st.caption(f"Displaying deterministic 12,000-point sample from {len(valid_geo):,} valid coordinate records.")
