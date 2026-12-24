from typing import Any
import streamlit as st

from backend.llm import is_gemini_configured


def render_top_banner(title: str, subtitle: str, badge_text: str | None = None) -> None:
    """Render a clean, readable glassmorphic header."""
    gemini_on = is_gemini_configured()
    mode_badge = (
        '<span class="tm-badge tm-badge-live">● AI NARRATIVE READY</span>'
        if gemini_on
        else '<span class="tm-badge tm-badge-demo">● OFFLINE / DEMO MODE</span>'
    )
    extra = f'<span class="tm-badge tm-badge-sim">{badge_text}</span>' if badge_text else ""

    st.markdown(
        f"""
        <div class="tm-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div>
                    <h2 style="margin:0; font-size:1.65rem; color:#F8FAFC;">{title}</h2>
                    <p style="margin:0.25rem 0 0 0; color:#94A3B8; font-size:0.95rem;">{subtitle}</p>
                </div>
                <div style="display:flex; gap:6px; flex-wrap:wrap;">
                    {mode_badge} {extra}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str = "") -> None:
    """Render a clean dark KPI card."""
    st.markdown(
        f"""
        <div class="tm-card">
            <div class="tm-kpi-label">{label}</div>
            <div class="tm-kpi-value">{value}</div>
            <div class="tm-kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_provenance_notice(provenance: str) -> None:
    """Display a transparent data provenance pill."""
    if "USER" in provenance or "LIVE" in provenance:
        cls = "tm-badge-live"
    elif "SIMULATED" in provenance:
        cls = "tm-badge-sim"
    else:
        cls = "tm-badge-warn"
    st.markdown(
        f'<span class="tm-badge {cls}">DATA STATUS: {provenance}</span>',
        unsafe_allow_html=True,
    )


def render_location_photo_card(loc_profile: dict[str, Any], img_info: dict[str, Any]) -> None:
    """Display real location photograph with district, river, and source attribution."""
    st.markdown(
        f"**{loc_profile.get('location_name', 'Selected Location')}** · "
        f"District: {loc_profile.get('district', 'Maharashtra')} · "
        f"River/Feature: {loc_profile.get('river', 'Basin')}"
    )
    if img_info.get("available") and img_info.get("image_url"):
        st.image(img_info["image_url"], caption=img_info.get("caption", ""), use_container_width=True)
        st.caption(
            f"Source attribution: [{img_info.get('attribution', 'Wikimedia Commons')}]({img_info.get('source_url', '#')}) "
            f"· Retrieved {img_info.get('retrieved_at', '')}"
        )
    else:
        st.info(
            f"Real photograph unavailable ({img_info.get('caption', 'offline')}). "
            "No synthetic image is shown as a real location."
        )
