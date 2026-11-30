"""
Enterprise Dark Navy & Cyan BI Design System for Chicago Crime Intelligence.
Cohesive commercial analytics palette with circular active-state sidebar indicators,
hero banners, uniform KPI cards, and consistent Plotly styling.
"""

from typing import List, Optional, Tuple
import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "bg_canvas": "#080E1A",        # Deep navy background
    "bg_sidebar": "#0B1425",       # Dark blue sidebar
    "bg_surface": "#111F35",       # Content panels
    "bg_hero": "#12233F",          # Highlighted dark-blue hero banner
    "bg_elevated": "#162742",      # Elevated cards
    "border": "#263B58",           # Subtle borders
    "border_strong": "#33527A",    # Highlighted border
    "text_primary": "#F1F5F9",     # Crisp light headings
    "text_secondary": "#A5B4C8",   # Readable light-grey descriptions
    "text_muted": "#7C8EA6",       # Muted metadata
    "cyan": "#22D3EE",             # Primary cyan
    "accent_blue": "#38BDF8",      # Secondary blue
    "primary_blue": "#38BDF8",     # Primary bar blue
    "teal": "#34D399",             # Success
    "amber": "#FBBF24",            # Warning
    "red": "#FB7185",              # Danger
    "purple": "#818CF8",           # Secondary indigo
}

CHART_COLORS = [
    "#22D3EE", "#38BDF8", "#34D399", "#FBBF24", "#818CF8", "#FB7185", "#2DD4BF"
]


def inject_global_css() -> None:
    st.markdown(
        f"""
        <style>
        /* Top Header & Canvas */
        header[data-testid="stHeader"] {{
            background-color: rgba(8, 14, 26, 0.94) !important;
            border-bottom: 1px solid {PALETTE["border"]};
        }}
        .stApp {{
            background-color: {PALETTE["bg_canvas"]};
            color: {PALETTE["text_primary"]};
            font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        section[data-testid="stSidebar"] {{
            background-color: {PALETTE["bg_sidebar"]};
            border-right: 1px solid {PALETTE["border"]};
            min-width: 270px;
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding: 0.7rem 0.8rem 1.2rem 0.8rem;
        }}
        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {{
            gap: 0.18rem;
        }}
        .block-container {{
            padding: 3.3rem 2rem 2.4rem 2rem !important;
            max-width: 1440px;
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
            color: {PALETTE["cyan"]} !important;
            padding: 1px 6px;
            border-radius: 4px;
            font-size: 11.5px;
        }}

        /* Compact Sidebar Navigation with Circular Selection Indicators */
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button {{
            justify-content: flex-start !important;
            text-align: left !important;
            padding: 0.24rem 0.6rem !important;
            min-height: 1.85rem !important;
            font-size: 12.2px;
            font-weight: 500;
            border-radius: 7px;
            margin-bottom: 0px;
            border: 1px solid transparent;
            transition: background-color 0.15s ease, border-color 0.15s ease;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button div[data-testid="stMarkdownContainer"] {{
            width: 100%;
            text-align: left !important;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"] {{
            background-color: transparent;
            color: {PALETTE["text_secondary"]};
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"]::before {{
            content: "";
            display: inline-block;
            width: 8px;
            height: 8px;
            min-width: 8px;
            border-radius: 50%;
            border: 1.5px solid {PALETTE["border_strong"]};
            margin-right: 8px;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="secondary"]:hover {{
            background-color: {PALETTE["bg_surface"]};
            border-color: {PALETTE["border"]};
            color: {PALETTE["text_primary"]};
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"] {{
            background-color: {PALETTE["bg_elevated"]};
            border: 1px solid {PALETTE["border_strong"]};
            color: {PALETTE["text_primary"]};
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"]::before {{
            content: "";
            display: inline-block;
            width: 8px;
            height: 8px;
            min-width: 8px;
            border-radius: 50%;
            background-color: {PALETTE["red"]};
            box-shadow: 0 0 0 2px rgba(251, 113, 133, 0.25);
            margin-right: 8px;
        }}

        /* High-contrast Primary Buttons inside Main Content */
        div[data-testid="stMain"] div[data-testid="stButton"] > button[kind="primary"] p,
        div[data-testid="stMain"] div[data-testid="stButton"] > button[kind="primary"] span {{
            color: #080E1A !important;
            font-weight: 700 !important;
        }}

        /* Hero Banner */
        .cci-hero {{
            background-color: {PALETTE["bg_hero"]};
            border: 1px solid {PALETTE["border_strong"]};
            border-radius: 10px;
            padding: 17px 22px;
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
            margin-top: 4px;
        }}
        .cci-hero-pills {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 11px;
        }}
        .cci-hero-pill {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 12px;
            border-radius: 7px;
            font-size: 11.5px;
            font-weight: 500;
            background-color: rgba(34, 211, 238, 0.10);
            border: 1px solid rgba(34, 211, 238, 0.30);
            color: #BAE6FD;
        }}
        .cci-hero-pill-amber {{
            background-color: rgba(251, 191, 36, 0.10);
            border: 1px solid rgba(251, 191, 36, 0.30);
            color: #FDE68A;
        }}

        /* Content Panels & Elevated Cards */
        .cci-card {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 15px 17px;
            margin-bottom: 12px;
        }}
        .cci-kpi {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 13px 15px;
            min-height: 106px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            margin-bottom: 6px;
        }}
        .cci-kpi-label {{
            font-size: 10.5px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {PALETTE["text_secondary"]};
        }}
        .cci-kpi-value {{
            font-size: 24px;
            font-weight: 700;
            color: {PALETTE["cyan"]};
            line-height: 1.1;
        }}
        .cci-kpi-delta {{
            font-size: 11px;
            color: {PALETTE["text_muted"]};
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        /* Status Pills */
        .cci-pill {{
            display: inline-block;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.03em;
            border: 1px solid transparent;
        }}
        .cci-pill-online {{
            background-color: rgba(52, 211, 153, 0.14);
            color: #34D399;
            border-color: rgba(52, 211, 153, 0.35);
        }}
        .cci-pill-offline {{
            background-color: rgba(251, 113, 133, 0.14);
            color: #FB7185;
            border-color: rgba(251, 113, 133, 0.35);
        }}
        .cci-pill-warn {{
            background-color: rgba(251, 191, 36, 0.14);
            color: #FBBF24;
            border-color: rgba(251, 191, 36, 0.35);
        }}
        .cci-pill-info {{
            background-color: rgba(34, 211, 238, 0.14);
            color: #22D3EE;
            border-color: rgba(34, 211, 238, 0.35);
        }}

        /* Section Header */
        .cci-section {{
            border-left: 3px solid {PALETTE["cyan"]};
            padding-left: 11px;
            margin: 16px 0 10px 0;
        }}
        .cci-section-title {{
            font-size: 15.5px;
            font-weight: 700;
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
        }}
        .cci-brand-title {{
            font-size: 13.5px;
            font-weight: 800;
            letter-spacing: 0.03em;
            color: {PALETTE["text_primary"]};
            margin: 0;
        }}
        .cci-brand-sub {{
            font-size: 11px;
            color: {PALETTE["cyan"]};
            margin-top: 2px;
            font-weight: 500;
        }}
        .cci-source-box {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 8px;
            padding: 7px 10px;
            font-size: 11.5px;
            color: #BAE6FD;
            margin-bottom: 8px;
        }}

        /* Framed Chart Containers */
        div[data-testid="stPlotlyChart"] {{
            background-color: {PALETTE["bg_surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 10px 12px 4px 12px;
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
        pills = []
        for idx, (k, v) in enumerate(metadata_items):
            p_cls = "cci-hero-pill cci-hero-pill-amber" if idx % 2 == 1 else "cci-hero-pill"
            pills.append(f'<span class="{p_cls}">{k}: <b>{v}</b></span>')
        meta_html = f'<div class="cci-hero-pills">{"".join(pills)}</div>'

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
    accent: str = PALETTE["cyan"],
) -> None:
    st.markdown(
        f"""
        <div class="cci-kpi">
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
        font=dict(family="Inter, Segoe UI, sans-serif", size=11.5, color="#CBD5E1"),
        legend=dict(font=dict(color="#CBD5E1", size=11)),
        height=height,
        margin=dict(l=48, r=20, t=44 if title_text else 20, b=42),
        hoverlabel=dict(bgcolor="#0B1425", bordercolor=PALETTE["cyan"], font_color="#F1F5F9"),
        xaxis=dict(gridcolor="#1B2E4B", zerolinecolor="#263B58", showline=False),
        yaxis=dict(gridcolor="#1B2E4B", zerolinecolor="#263B58", showline=False),
    )
    if title_text:
        layout_kwargs["title"] = dict(
            text=title_text,
            font=dict(size=13.5, color=PALETTE["text_primary"], weight=600),
            x=0.01,
            y=0.96,
        )
    fig.update_layout(**layout_kwargs)
    return fig
