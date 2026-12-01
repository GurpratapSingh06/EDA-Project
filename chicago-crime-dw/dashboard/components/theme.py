"""
Editorial Public Safety Intelligence Design System for Chicago Crime Intelligence.
Warm alabaster canvas (#F5F2EA), refined charcoal sidebar (#252B27), crisp white
surfaces (#FFFFFF), and restrained forest-green, terracotta, amber, and brick-red accents.
"""

from typing import List, Optional, Tuple
import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "bg_canvas": "#F5F2EA",        # Warm alabaster paper
    "bg_sidebar": "#252B27",       # Refined dark charcoal sidebar
    "bg_sidebar_card": "#2E3530",  # Subtle dark card inside sidebar
    "bg_sidebar_hover": "#343D37",
    "bg_surface": "#FFFFFF",       # Main card & chart frame background
    "bg_hero": "#FFFFFF",          # Editorial masthead surface
    "bg_elevated": "#EAE5D9",      # Subtle warm stone
    "border": "#E3DED2",           # Hairline border
    "border_strong": "#CEC7B6",    # Emphasized border
    "border_sidebar": "#3B443D",   # Subtle sidebar divider
    "text_primary": "#252B27",     # Deep charcoal ink
    "text_secondary": "#697168",   # Muted sage-grey
    "text_muted": "#828A80",       # Metadata label ink
    "text_on_dark": "#F5F2EA",     # Crisp warm white on charcoal
    "text_on_dark_muted": "#A7AFA6",
    "forest": "#315B48",           # Primary accent (total volume / primary)
    "terracotta": "#C47A43",       # Secondary accent (arrest-related / secondary)
    "amber": "#B88A32",            # Supporting accent (warnings / highlights)
    "brick": "#9D5147",            # Critical accent (violent / errors)
    "muted_green": "#5B8266",      # Property crime / secondary positive
    "slate": "#5C6B73",            # Other offenses / neutral series
    "purple": "#7B6888",           # Substance offenses
    "neutral_grey": "#9A9E99",     # Baselines / reference lines
    # Semantic aliases for transitional compatibility
    "cyan": "#315B48",
    "teal": "#5B8266",
    "red": "#9D5147",
    "accent_blue": "#C47A43",
    "primary_blue": "#315B48",
}

CHART_COLORS = [
    "#315B48",  # Forest green
    "#C47A43",  # Terracotta
    "#5B8266",  # Muted green
    "#9D5147",  # Brick red
    "#5C6B73",  # Slate
    "#7B6888",  # Muted purple
    "#B88A32",  # Muted amber
]

CATEGORY_COLOR_MAP = {
    "Property Crime": "#5B8266",
    "Violent Crime": "#9D5147",
    "Other Offenses": "#5C6B73",
    "Public Order & Weapons": "#B88A32",
    "Substance Offense": "#7B6888",
}

WAREHOUSE_COLOR_MAP = {
    "Batch DW (PostgreSQL 16)": "#315B48",
    "Distributed DW (Citus + PostgreSQL)": "#C47A43",
    "ClickHouse Historical DW (497,919)": "#B88A32",
    "PostgreSQL Batch DW": "#315B48",
    "Citus Distributed DW": "#C47A43",
    "ClickHouse Analytical DW": "#B88A32",
}

SCALE_FOREST = ["#EAE5D9", "#87A593", "#315B48"]
SCALE_TERRACOTTA = ["#EAE5D9", "#D79E73", "#C47A43"]
SCALE_HEAT = ["#F5F2EA", "#D7B46A", "#C47A43", "#9D5147"]


def inject_global_css() -> None:
    st.markdown(
        f"""
        <style>
        /* Top Header & Editorial Paper Canvas */
        header[data-testid="stHeader"] {{
            background-color: rgba(245, 242, 234, 0.94) !important;
            border-bottom: 1px solid {PALETTE["border"]};
        }}
        .stApp {{
            background-color: {PALETTE["bg_canvas"]};
            color: {PALETTE["text_primary"]};
            font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        .block-container {{
            padding: 3.1rem 2rem 2.2rem 2rem !important;
            max-width: 1420px;
        }}
        h1, h2, h3, h4 {{
            color: {PALETTE["text_primary"]};
            letter-spacing: -0.015em;
        }}
        p, li, span {{
            color: {PALETTE["text_secondary"]};
        }}
        code {{
            background-color: {PALETTE["bg_elevated"]} !important;
            color: {PALETTE["forest"]} !important;
            border: 1px solid {PALETTE["border"]};
            padding: 1px 5px;
            border-radius: 4px;
            font-size: 11.5px;
        }}

        /* Refined Dark Charcoal Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {PALETTE["bg_sidebar"]};
            border-right: 1px solid {PALETTE["border_sidebar"]};
            min-width: 262px;
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding: 0.75rem 0.85rem 1.2rem 0.85rem;
        }}
        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {{
            gap: 0.35rem !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stElementContainer"] {{
            margin: 0 !important;
            padding: 0 !important;
            height: auto !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] {{
            margin: 0 !important;
            padding: 0 !important;
            height: auto !important;
        }}
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] label {{
            color: {PALETTE["text_on_dark_muted"]};
        }}
        section[data-testid="stSidebar"] hr {{
            border-color: {PALETTE["border_sidebar"]};
            margin: 0.55rem 0;
        }}
        .cci-nav-group {{
            display: block;
            font-size: 9.5px;
            font-weight: 700;
            color: #8E998D;
            letter-spacing: 0.09em;
            padding: 6px 4px 2px 4px;
            margin: 0;
            line-height: 1.4;
        }}

        /* Sidebar Navigation Buttons */
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button {{
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 0.34rem 0.65rem !important;
            min-height: 2.05rem !important;
            height: auto !important;
            box-sizing: border-box !important;
            font-size: 12.2px;
            font-weight: 500;
            border-radius: 5px;
            margin: 0 !important;
            border: 1px solid transparent;
            transition: background-color 0.14s ease, border-color 0.14s ease;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button div[data-testid="stMarkdownContainer"],
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button p {{
            width: 100%;
            text-align: left !important;
            margin: 0 !important;
            line-height: 1.25 !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"] {{
            background-color: transparent;
            color: {PALETTE["text_on_dark_muted"]};
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"] p {{
            color: {PALETTE["text_on_dark_muted"]} !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"]::before {{
            content: "";
            display: inline-block;
            width: 7px;
            height: 7px;
            min-width: 7px;
            border-radius: 50%;
            border: 1.5px solid #59655C;
            margin-right: 8px;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"]:hover {{
            background-color: {PALETTE["bg_sidebar_hover"]};
            border-color: {PALETTE["border_sidebar"]};
            color: {PALETTE["text_on_dark"]};
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"]:hover p {{
            color: {PALETTE["text_on_dark"]} !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"] {{
            background-color: {PALETTE["bg_sidebar_hover"]};
            border: 1px solid #4B574E;
            border-left: 3px solid {PALETTE["terracotta"]};
            color: {PALETTE["text_on_dark"]};
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"] p {{
            color: {PALETTE["text_on_dark"]} !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"]::before {{
            content: "";
            display: inline-block;
            width: 7px;
            height: 7px;
            min-width: 7px;
            border-radius: 50%;
            background-color: {PALETTE["terracotta"]};
            margin-right: 8px;
        }}

        /* Sidebar Expander Styling */
        section[data-testid="stSidebar"] details {{
            background-color: {PALETTE["bg_sidebar_card"]} !important;
            border: 1px solid {PALETTE["border_sidebar"]} !important;
            border-radius: 6px !important;
        }}
        section[data-testid="stSidebar"] details summary p {{
            color: {PALETTE["text_on_dark"]} !important;
            font-size: 12px !important;
            font-weight: 600 !important;
        }}

        /* Primary Buttons inside Main Content */
        div[data-testid="stMain"] button[kind="primary"],
        div[data-testid="stMain"] button[data-testid="stBaseButton-primary"] {{
            background-color: {PALETTE["forest"]} !important;
            border-color: {PALETTE["forest"]} !important;
            color: #FFFFFF !important;
        }}
        div[data-testid="stMain"] button[kind="primary"] *,
        div[data-testid="stMain"] button[data-testid="stBaseButton-primary"] * {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}

        /* Editorial Masthead / Page Header */
        .cci-hero {{
            background-color: {PALETTE["bg_hero"]};
            border: 1px solid {PALETTE["border"]};
            border-top: 3px solid {PALETTE["forest"]};
            border-radius: 6px;
            padding: 15px 20px;
            margin-bottom: 14px;
        }}
        .cci-hero-title {{
            font-size: 21px;
            font-weight: 700;
            color: {PALETTE["text_primary"]};
            line-height: 1.25;
            margin: 0;
        }}
        .cci-hero-sub {{
            font-size: 13px;
            color: {PALETTE["text_secondary"]};
            margin-top: 3px;
        }}
        .cci-hero-meta {{
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
            margin-top: 10px;
            padding-top: 9px;
            border-top: 1px solid {PALETTE["border"]};
            font-size: 11.5px;
            color: {PALETTE["text_secondary"]};
            font-variant-numeric: tabular-nums;
        }}
        .cci-hero-meta-item b {{
            color: {PALETTE["text_primary"]};
            font-weight: 600;
        }}

        /* Content Panels & Uniform KPI Cards */
        .cci-card {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 6px;
            padding: 14px 16px;
            margin-bottom: 12px;
        }}
        .cci-kpi {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 6px;
            padding: 12px 14px;
            min-height: 118px;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            margin-bottom: 6px;
        }}
        .cci-kpi-label {{
            font-size: 10px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {PALETTE["text_secondary"]};
            line-height: 1.25;
        }}
        .cci-kpi-value {{
            font-size: clamp(16px, 1.45vw, 22px);
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            color: {PALETTE["forest"]};
            line-height: 1.2;
            margin: 4px 0;
        }}
        .cci-kpi-delta {{
            font-size: 11px;
            color: {PALETTE["text_muted"]};
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            font-variant-numeric: tabular-nums;
        }}

        /* Status Pills */
        .cci-pill {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 10.5px;
            font-weight: 600;
            letter-spacing: 0.03em;
            border: 1px solid transparent;
            font-variant-numeric: tabular-nums;
        }}
        .cci-pill-online {{
            background-color: rgba(49, 91, 72, 0.14);
            color: #244737;
            border-color: rgba(49, 91, 72, 0.35);
        }}
        .cci-pill-offline {{
            background-color: rgba(157, 81, 71, 0.14);
            color: #7D3B33;
            border-color: rgba(157, 81, 71, 0.35);
        }}
        .cci-pill-warn {{
            background-color: rgba(184, 138, 50, 0.14);
            color: #7C5B1B;
            border-color: rgba(184, 138, 50, 0.35);
        }}
        .cci-pill-info {{
            background-color: {PALETTE["bg_elevated"]};
            color: {PALETTE["text_primary"]};
            border-color: {PALETTE["border_strong"]};
        }}

        /* Sidebar-specific Status Pills (high contrast on charcoal) */
        section[data-testid="stSidebar"] .cci-pill-online {{
            background-color: rgba(91, 130, 102, 0.22);
            color: #C7DFCE;
            border-color: rgba(91, 130, 102, 0.45);
        }}
        section[data-testid="stSidebar"] .cci-pill-offline {{
            background-color: rgba(157, 81, 71, 0.24);
            color: #F2C4BE;
            border-color: rgba(157, 81, 71, 0.48);
        }}

        /* Section Header */
        .cci-section {{
            border-left: 3px solid {PALETTE["forest"]};
            padding-left: 10px;
            margin: 16px 0 9px 0;
        }}
        .cci-section-title {{
            font-size: 15px;
            font-weight: 600;
            color: {PALETTE["text_primary"]};
            margin: 0;
        }}
        .cci-section-sub {{
            font-size: 12px;
            color: {PALETTE["text_secondary"]};
            margin-top: 2px;
        }}

        /* Sidebar Brand & Source Box */
        .cci-brand-box {{
            padding: 4px 2px 8px 2px;
            margin-bottom: 4px;
            border-bottom: 1px solid {PALETTE["border_sidebar"]};
        }}
        .cci-brand-title {{
            font-size: 13px;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: {PALETTE["text_on_dark"]};
            margin: 0;
        }}
        .cci-brand-sub {{
            font-size: 11px;
            color: {PALETTE["text_on_dark_muted"]};
            margin-top: 2px;
            font-weight: 400;
        }}
        .cci-source-box {{
            background-color: {PALETTE["bg_sidebar_card"]};
            border: 1px solid {PALETTE["border_sidebar"]};
            border-radius: 5px;
            padding: 6px 9px;
            font-size: 11px;
            color: #D2D8D1;
            margin: 6px 0 14px 0;
        }}
        .cci-sidebar-status {{
            background-color: {PALETTE["bg_sidebar_card"]};
            border: 1px solid {PALETTE["border_sidebar"]};
            border-radius: 6px;
            padding: 9px 11px;
            margin-top: 8px;
        }}

        /* Framed Chart Containers & Native Expanders/Tabs */
        div[data-testid="stPlotlyChart"] {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 6px;
            padding: 10px 12px 4px 12px;
        }}
        div[data-testid="stMain"] details {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 6px;
        }}
        div[data-testid="stMain"] button[role="tab"] {{
            font-size: 12.5px;
            font-weight: 600;
            color: {PALETTE["text_secondary"]};
        }}
        div[data-testid="stMain"] button[role="tab"][aria-selected="true"] {{
            color: {PALETTE["forest"]};
            border-bottom-color: {PALETTE["forest"]};
        }}

        /* Responsive Adjustments (1366x768 & 1024x768) */
        @media (max-width: 1200px) {{
            section[data-testid="stSidebar"] {{
                min-width: 232px;
            }}
            .block-container {{
                padding: 2.7rem 1.25rem 1.8rem 1.25rem !important;
            }}
            .cci-kpi-value {{
                font-size: 19px;
            }}
            .cci-hero-title {{
                font-size: 18.5px;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(
    title: str,
    subtitle: str,
    badge_text: Optional[str] = None,
    badge_kind: str = "info",
    metadata_items: Optional[List[Tuple[str, str]]] = None,
) -> None:
    badge_html = ""
    if badge_text:
        cls = f"cci-pill cci-pill-{badge_kind}"
        badge_html = f'<span class="{cls}" style="margin-left:10px;vertical-align:middle;">{badge_text}</span>'

    meta_html = ""
    if metadata_items:
        items_html = [
            f'<span class="cci-hero-meta-item">{k}: <b>{v}</b></span>'
            for k, v in metadata_items
        ]
        meta_html = f'<div class="cci-hero-meta">{"".join(items_html)}</div>'

    st.markdown(
        f"""
        <div class="cci-hero">
            <div class="cci-hero-title">{title}{badge_html}</div>
            <div class="cci-hero-sub">{subtitle}</div>
            {meta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    delta: str = "",
    accent: str = PALETTE["forest"],
) -> None:
    st.markdown(
        f"""
        <div class="cci-kpi" style="border-left:3px solid {accent};">
            <div class="cci-kpi-label">{label}</div>
            <div class="cci-kpi-value" style="color:{accent};">{value}</div>
            <div class="cci-kpi-delta">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_heading(title: str, subtitle: str = "") -> None:
    sub_html = f'<div class="cci-section-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="cci-section">
            <div class="cci-section-title">{title}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_pill_html(label: str, is_online: bool, detail: str = "") -> str:
    cls = "cci-pill-online" if is_online else "cci-pill-offline"
    txt = f"{label}: {'ONLINE' if is_online else 'OFFLINE'}"
    if detail:
        txt += f" ({detail})"
    return f'<span class="cci-pill {cls}">{txt}</span>'


def style_plotly_fig(fig: go.Figure, height: int = 355, title: Optional[str] = None) -> go.Figure:
    title_text = title or (fig.layout.title.text if fig.layout.title else None)
    layout_kwargs = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=11.5, color=PALETTE["text_primary"]),
        legend=dict(font=dict(color=PALETTE["text_secondary"], size=11), bgcolor="rgba(0,0,0,0)"),
        height=height,
        margin=dict(l=56, r=36, t=48 if title_text else 22, b=48),
        hoverlabel=dict(
            bgcolor=PALETTE["bg_sidebar"],
            bordercolor=PALETTE["terracotta"],
            font_color=PALETTE["text_on_dark"],
        ),
        xaxis=dict(
            gridcolor=PALETTE["bg_elevated"],
            zerolinecolor=PALETTE["border_strong"],
            tickfont=dict(color=PALETTE["text_secondary"], size=11),
            title_font=dict(color=PALETTE["text_primary"], size=12),
            showline=True,
            linecolor=PALETTE["border"],
            automargin=True,
        ),
        yaxis=dict(
            gridcolor=PALETTE["bg_elevated"],
            zerolinecolor=PALETTE["border_strong"],
            tickfont=dict(color=PALETTE["text_secondary"], size=11),
            title_font=dict(color=PALETTE["text_primary"], size=12),
            showline=False,
            automargin=True,
        ),
        coloraxis_colorbar=dict(
            tickfont=dict(color=PALETTE["text_secondary"], size=10.5),
            title_font=dict(color=PALETTE["text_primary"], size=11),
        ),
    )
    if title_text:
        layout_kwargs["title"] = dict(
            text=title_text,
            font=dict(size=14, color=PALETTE["text_primary"], weight=600),
            x=0.01,
            y=0.96,
        )
    fig.update_layout(**layout_kwargs)
    return fig
