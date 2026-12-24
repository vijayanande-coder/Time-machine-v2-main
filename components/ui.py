import html
import streamlit as st
from config import COLORS


def inject_light_forest_theme() -> None:
    """
    Premium editorial off-white, deep forest green, emerald & charcoal design system.
    Inspired by Bloomberg Terminal clarity, Climate TRACE, and NASA Earth Observatory.
    """
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

        .stApp {{
            background-color: {COLORS['bg']};
            color: {COLORS['text']};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }}

        /* Typography */
        h1, h2, h3, h4 {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
            color: {COLORS['primary']} !important;
            letter-spacing: -0.025em;
        }}
        p, li, label, .stMarkdown {{
            color: {COLORS['text']};
        }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: #FFFFFF;
            border-right: 1px solid {COLORS['border']};
        }}
        section[data-testid="stSidebar"] .stRadio label {{
            padding: 0.35rem 0.6rem;
            border-radius: 8px;
            transition: background-color 0.15s ease;
            font-size: 0.90rem;
            font-weight: 500;
        }}
        section[data-testid="stSidebar"] .stRadio label:hover {{
            background-color: {COLORS['surface_alt']};
        }}

        /* Main container spacing */
        .block-container {{
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1380px;
        }}

        /* Hero / Section banners */
        .tm-hero {{
            background-color: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-top: 4px solid {COLORS['primary']};
            border-radius: 14px;
            padding: 1.7rem 2rem;
            margin-bottom: 1.2rem;
            box-shadow: 0 2px 12px rgba(20, 54, 40, 0.05);
        }}
        .tm-banner {{
            background-color: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-left: 4px solid {COLORS['primary']};
            border-radius: 12px;
            padding: 1.15rem 1.45rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 1px 8px rgba(20, 54, 40, 0.04);
        }}

        /* KPI & Content Cards */
        .tm-card {{
            background-color: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin-bottom: 0.75rem;
            box-shadow: 0 1px 5px rgba(20, 54, 40, 0.035);
            transition: box-shadow 0.18s ease, border-color 0.18s ease;
        }}
        .tm-card:hover {{
            box-shadow: 0 5px 16px rgba(20, 54, 40, 0.075);
            border-color: {COLORS['border_strong']};
        }}
        .tm-metric-label {{
            font-size: 0.70rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: {COLORS['muted_text']};
            font-weight: 700;
        }}
        .tm-metric-val {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: 1.55rem;
            font-weight: 700;
            color: {COLORS['primary']};
            margin-top: 0.22rem;
            line-height: 1.15;
        }}
        .tm-metric-sub {{
            font-size: 0.78rem;
            color: {COLORS['accent']};
            margin-top: 0.22rem;
            font-weight: 500;
        }}

        /* Timeline cards (PAST -> PRESENT -> FUTURE) */
        .tm-phase-card {{
            background: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            padding: 1.1rem 1.25rem;
            height: 100%;
            box-shadow: 0 1px 5px rgba(20, 54, 40, 0.03);
        }}
        .tm-phase-tag {{
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            padding: 0.18rem 0.55rem;
            border-radius: 4px;
            background: {COLORS['muted_bg']};
            color: {COLORS['primary']};
            margin-bottom: 0.45rem;
        }}
        .tm-phase-title {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 1.05rem;
            font-weight: 700;
            color: {COLORS['primary']};
            margin: 0.15rem 0 0.35rem 0;
        }}
        .tm-phase-desc {{
            font-size: 0.86rem;
            color: {COLORS['muted_text']};
            line-height: 1.48;
            margin: 0;
        }}

        /* Breadcrumb / Context Strip */
        .tm-breadcrumb {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 8px;
            background: {COLORS['surface_alt']};
            border: 1px solid {COLORS['border']};
            border-radius: 8px;
            padding: 0.45rem 0.9rem;
            margin-bottom: 0.9rem;
            font-size: 0.80rem;
            color: {COLORS['muted_text']};
        }}

        /* Status & Data-Classification Pills */
        .tm-pill {{
            display: inline-block;
            padding: 0.18rem 0.60rem;
            border-radius: 999px;
            font-size: 0.71rem;
            font-weight: 600;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }}
        .tm-pill-green {{ background: #DCFCE7; color: #166534; border: 1px solid #BBF7D0; }}
        .tm-pill-emerald {{ background: #D1FAE5; color: #065F46; border: 1px solid #A7F3D0; }}
        .tm-pill-blue  {{ background: #E0F2FE; color: #075985; border: 1px solid #BAE6FD; }}
        .tm-pill-amber {{ background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }}
        .tm-pill-red   {{ background: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }}
        .tm-pill-grey  {{ background: #E2E8F0; color: #475569; border: 1px solid #CBD5E1; }}

        /* Agent workflow cards */
        .tm-agent-card {{
            background: {COLORS['surface']};
            border: 1px solid {COLORS['border']};
            border-left: 4px solid {COLORS['emerald']};
            border-radius: 10px;
            padding: 0.95rem 1.15rem;
            margin-bottom: 0.7rem;
        }}
        .tm-agent-card.failed {{
            border-left-color: {COLORS['red']};
        }}
        .tm-agent-card.pending {{
            border-left-color: {COLORS['grey']};
            opacity: 0.85;
        }}

        /* Notice / disclaimer box */
        .tm-notice {{
            background: #F8FAF9;
            border: 1px solid {COLORS['border']};
            border-left: 3px solid {COLORS['amber']};
            border-radius: 8px;
            padding: 0.65rem 0.95rem;
            font-size: 0.82rem;
            color: {COLORS['muted_text']};
            margin: 0.55rem 0 0.85rem 0;
        }}

        /* Tabs styling */
        button[data-baseweb="tab"] {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            color: {COLORS['muted_text']} !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {COLORS['primary']} !important;
            border-bottom-color: {COLORS['emerald']} !important;
        }}

        /* Primary & secondary buttons */
        div.stButton > button[kind="primary"] {{
            background-color: {COLORS['primary']} !important;
            border: 1px solid {COLORS['primary']} !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            padding: 0.48rem 1.1rem !important;
        }}
        div.stButton > button[kind="primary"]:hover {{
            background-color: {COLORS['secondary']} !important;
            border-color: {COLORS['secondary']} !important;
        }}
        div.stButton > button {{
            border-radius: 8px !important;
            border-color: {COLORS['border_strong']} !important;
            font-weight: 500 !important;
        }}
        div.stDownloadButton > button[kind="primary"] {{
            background-color: {COLORS['emerald']} !important;
            border-color: {COLORS['emerald']} !important;
            color: #FFFFFF !important;
        }}

        /* Hide default Streamlit footer noise */
        footer {{ visibility: hidden; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero_banner(title: str, subtitle: str, intro: str, mode_label: str, is_ai: bool) -> None:
    pill_cls = "tm-pill-emerald" if is_ai else "tm-pill-grey"
    st.markdown(
        f"""
        <div class="tm-hero">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:10px;">
                <div>
                    <div style="font-family:'JetBrains Mono',monospace; font-size:0.72rem; font-weight:600; color:#059669; letter-spacing:0.12em; text-transform:uppercase;">
                        Environmental Decision Intelligence Platform
                    </div>
                    <h1 style="margin:0.2rem 0 0.25rem 0; font-size:2.35rem; font-weight:800; line-height:1.1;">
                        {html.escape(title)}
                    </h1>
                    <p style="margin:0; font-size:1.03rem; font-weight:500; color:#1F513B;">
                        {html.escape(subtitle)}
                    </p>
                </div>
                <div style="text-align:right;">
                    <span class="tm-pill {pill_cls}">{html.escape(mode_label)}</span>
                </div>
            </div>
            <p style="margin:0.85rem 0 0 0; font-size:0.90rem; color:#52625B; max-width:900px; line-height:1.55;">
                {html.escape(intro)}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str, badge_text: str = "", badge_kind: str = "emerald") -> None:
    badge_html = (
        f'<span class="tm-pill tm-pill-{html.escape(badge_kind)}">{html.escape(badge_text)}</span>'
        if badge_text
        else ""
    )
    st.markdown(
        f"""
        <div class="tm-banner">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div>
                    <h2 style="margin:0; font-size:1.45rem; font-weight:700;">{html.escape(title)}</h2>
                    <p style="margin:0.25rem 0 0 0; color:#52625B; font-size:0.90rem;">{html.escape(subtitle)}</p>
                </div>
                <div>{badge_html}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(label: str, value: str, sub: str = "") -> None:
    st.markdown(
        f"""
        <div class="tm-card">
            <div class="tm-metric-label">{html.escape(label)}</div>
            <div class="tm-metric-val">{html.escape(str(value))}</div>
            <div class="tm-metric-sub">{html.escape(str(sub))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_breadcrumb(section: str, project_name: str = "", location: str = "", run_id: int | None = None) -> None:
    right = ""
    if project_name:
        run_tag = f" (Run #{run_id})" if run_id else ""
        right = f"<span>Active Assessment: <strong>{html.escape(project_name[:48])}{html.escape(run_tag)}</strong> · {html.escape(location[:36])}</span>"
    else:
        right = "<span>No active assessment loaded</span>"
    st.markdown(
        f"""
        <div class="tm-breadcrumb">
            <span><strong>TIME MACHINE</strong> &nbsp;/&nbsp; {html.escape(section)}</span>
            {right}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_timeline_strip() -> None:
    c1, c2, c3 = st.columns(3)
    phases = [
        (c1, "PAST  ·  1990–2020", "Historical Baseline", "Understand historical environmental conditions, land-use shifts, and climate climatology."),
        (c2, "PRESENT  ·  2025", "Current Decision Impact", "Measure direct and indirect impacts of a proposed decision across water, land, forest, and transport."),
        (c3, "FUTURE  ·  2030–2060", "Modelled Scenarios", "Explore conditional outcomes across Business as Usual, Proposed, and Sustainable pathways."),
    ]
    for col, tag, title, desc in phases:
        with col:
            st.markdown(
                f"""
                <div class="tm-phase-card">
                    <span class="tm-phase-tag">{html.escape(tag)}</span>
                    <div class="tm-phase-title">{html.escape(title)}</div>
                    <p class="tm-phase-desc">{html.escape(desc)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_notice(text: str) -> None:
    st.markdown(f'<div class="tm-notice">{html.escape(text)}</div>', unsafe_allow_html=True)


def data_class_badge_html(classification: str) -> str:
    cls = (classification or "").upper()
    mapping = {
        "LIVE_RETRIEVED": ("tm-pill-emerald", "Live Retrieved Data"),
        "CLIMATOLOGICAL_AVERAGE": ("tm-pill-blue", "Climatological Average"),
        "COUNTRY_LEVEL_INDICATOR": ("tm-pill-blue", "Country-Level Indicator"),
        "HISTORICAL_REFERENCE": ("tm-pill-green", "Historical Reference"),
        "SIMULATED_SCENARIO": ("tm-pill-amber", "Simulated Scenario"),
        "SIMULATED_AND_USER_INPUT": ("tm-pill-amber", "Simulated + User Input"),
        "ESTIMATED_VALUE": ("tm-pill-amber", "Estimated Value"),
        "PORTAL_CHECK": ("tm-pill-grey", "Portal Check"),
        "UNAVAILABLE": ("tm-pill-red", "Unavailable Offline"),
    }
    pill_cls, label = mapping.get(cls, ("tm-pill-grey", classification or "Reference"))
    return f'<span class="tm-pill {pill_cls}">{html.escape(label)}</span>'


def risk_badge_html(risk: str) -> str:
    r = (risk or "").lower()
    if r == "low":
        return '<span class="tm-pill tm-pill-green">Low Risk</span>'
    if r == "moderate":
        return '<span class="tm-pill tm-pill-amber">Moderate Risk</span>'
    if r == "high":
        return '<span class="tm-pill tm-pill-red">High Risk</span>'
    return '<span class="tm-pill tm-pill-grey">Insufficient Data</span>'


def render_agent_card(entry: dict, step_num: int) -> None:
    status = entry.get("status", "Pending")
    card_cls = "failed" if status == "Failed" else ("pending" if status == "Pending" else "")
    pill_cls = "tm-pill-emerald" if status == "Completed" else ("tm-pill-red" if status == "Failed" else "tm-pill-grey")
    dur = entry.get("duration_ms")
    dur_html = f'<span style="font-family:\'JetBrains Mono\',monospace;font-size:0.74rem;color:#52625B;">{dur:.0f} ms</span>' if dur else ""
    tasks_html = "".join(f"<li style='margin:2px 0;font-size:0.84rem;color:#334155;'>{html.escape(t)}</li>" for t in entry.get("completed_tasks", []))
    findings_html = "".join(f"<div style='font-size:0.83rem;color:#143628;font-weight:500;margin-top:3px;'>• {html.escape(f)}</div>" for f in entry.get("key_findings", []))
    err_html = f"<div style='color:#991B1B;font-size:0.82rem;margin-top:4px;'><strong>Error:</strong> {html.escape(str(entry.get('error')))}</div>" if entry.get("error") else ""

    st.markdown(
        f"""
        <div class="tm-agent-card {card_cls}">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                <div>
                    <span style="font-family:'JetBrains Mono',monospace;font-size:0.72rem;color:#059669;font-weight:600;">AGENT {step_num}</span>
                    <span style="font-family:'Plus Jakarta Sans',sans-serif;font-weight:700;color:#143628;margin-left:8px;font-size:1rem;">{html.escape(entry.get('agent_name', 'Agent'))}</span>
                </div>
                <div style="display:flex;align-items:center;gap:10px;">
                    {dur_html}
                    <span class="tm-pill {pill_cls}">{html.escape(status)}</span>
                </div>
            </div>
            <div style="font-size:0.82rem;color:#52625B;margin:4px 0 6px 0;">{html.escape(entry.get('processing_stage', ''))}</div>
            {"<ul style='margin:4px 0 6px 18px;padding:0;'>" + tasks_html + "</ul>" if tasks_html else ""}
            {findings_html}
            {err_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
