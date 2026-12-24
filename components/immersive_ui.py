from typing import Any
import streamlit as st


def inject_immersive_theme(reduced_motion: bool = False) -> None:
    """Apply the deep midnight-green, charcoal, and glowing emerald/cyan glassmorphic theme."""
    anim_css = "" if reduced_motion else """
        @keyframes tmPulseGlow {
            0%, 100% { box-shadow: 0 0 18px rgba(16, 185, 129, 0.22); }
            50% { box-shadow: 0 0 28px rgba(34, 211, 238, 0.36); }
        }
        @keyframes tmFadeSlide {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .tm-portal-hero { animation: tmFadeSlide 0.55s ease-out; }
        .tm-glow-cta { animation: tmPulseGlow 3.2s infinite ease-in-out; }
    """

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

        .stApp {{
            background: radial-gradient(circle at 18% 12%, rgba(16, 185, 129, 0.12), transparent 38%),
                        radial-gradient(circle at 84% 20%, rgba(34, 211, 238, 0.09), transparent 36%),
                        linear-gradient(180deg, #050C09 0%, #091410 55%, #0B1215 100%);
            color: #E2EFE9;
            font-family: 'Inter', system-ui, sans-serif;
        }}

        h1, h2, h3, h4 {{
            font-family: 'Space Grotesk', 'Inter', sans-serif !important;
            color: #F0FDF4 !important;
            letter-spacing: -0.02em;
        }}

        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #040A07 0%, #08130F 100%);
            border-right: 1px solid rgba(45, 212, 191, 0.16);
        }}

        .tm-glass {{
            background: rgba(11, 24, 19, 0.78);
            border: 1px solid rgba(45, 212, 191, 0.22);
            border-radius: 16px;
            padding: 1.25rem 1.45rem;
            margin-bottom: 0.9rem;
            backdrop-filter: blur(10px);
            box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
        }}

        .tm-portal-hero {{
            background: linear-gradient(135deg, rgba(10, 28, 22, 0.90), rgba(7, 17, 14, 0.72));
            border: 1px solid rgba(16, 185, 129, 0.32);
            border-radius: 18px;
            padding: 1.6rem 1.8rem;
            margin-bottom: 1rem;
        }}

        .tm-data-panel {{
            background: rgba(15, 28, 24, 0.92);
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-radius: 12px;
            padding: 1rem 1.2rem;
            margin-bottom: 0.75rem;
        }}

        .tm-kpi-label {{
            font-size: 0.73rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #94A3B8;
            font-weight: 600;
        }}
        .tm-kpi-val {{
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.55rem;
            font-weight: 700;
            color: #ECFDF5;
            margin-top: 0.2rem;
        }}
        .tm-kpi-sub {{
            font-size: 0.78rem;
            color: #2DD4BF;
            margin-top: 0.15rem;
        }}

        .tm-badge {{
            display: inline-block;
            padding: 0.18rem 0.62rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.04em;
        }}
        .tm-badge-obs  {{ background: rgba(16, 185, 129, 0.16); color: #34D399; border: 1px solid rgba(16,185,129,0.35); }}
        .tm-badge-mod  {{ background: rgba(34, 211, 238, 0.14); color: #67E8F9; border: 1px solid rgba(34,211,238,0.32); }}
        .tm-badge-ill  {{ background: rgba(251, 191, 36, 0.14); color: #FCD34D; border: 1px solid rgba(251,191,36,0.32); }}

        .tm-persist-bar {{
            background: rgba(8, 20, 16, 0.88);
            border: 1px solid rgba(45, 212, 191, 0.22);
            border-radius: 12px;
            padding: 0.55rem 1rem;
            margin-bottom: 0.85rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
        }}

        div.stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #059669, #0D9488) !important;
            border: 1px solid rgba(45, 212, 191, 0.45) !important;
            color: #FFFFFF !important;
            font-weight: 600;
            border-radius: 10px;
        }}
        div.stButton > button[kind="primary"]:hover {{
            background: linear-gradient(135deg, #10B981, #14B8A6) !important;
        }}

        {anim_css}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_glass_banner(title: str, subtitle: str, badge: str = "") -> None:
    badge_html = f'<span class="tm-badge tm-badge-obs">{badge}</span>' if badge else ""
    st.markdown(
        f"""
        <div class="tm-portal-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div>
                    <h2 style="margin:0; font-size:1.65rem;">{title}</h2>
                    <p style="margin:0.3rem 0 0 0; color:#A7C4B8; font-size:0.95rem;">{subtitle}</p>
                </div>
                <div>{badge_html}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_glass(label: str, value: str, sub: str = "") -> None:
    st.markdown(
        f"""
        <div class="tm-data-panel">
            <div class="tm-kpi-label">{label}</div>
            <div class="tm-kpi-val">{value}</div>
            <div class="tm-kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_persistent_bar(location_label: str, selected_period: str, mode_label: str) -> None:
    st.markdown(
        f"""
        <div class="tm-persist-bar">
            <span style="color:#E2EFE9; font-size:0.86rem;">
                📍 <strong>Location:</strong> {location_label}
            </span>
            <span style="color:#2DD4BF; font-size:0.86rem;">
                ⏳ <strong>Time Horizon:</strong> {selected_period}
            </span>
            <span class="tm-badge tm-badge-mod">{mode_label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
