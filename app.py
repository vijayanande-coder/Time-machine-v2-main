from typing import Any
import pandas as pd
import plotly.express as px
import streamlit as st
from pydantic import ValidationError
from streamlit_folium import st_folium

from agents.ai_guide import SUGGESTED_QUESTIONS, answer_environmental_question
from agents.schemas import ProjectInput, extract_structured_from_description
from backend.llm import is_gemini_configured
from components.ui import (
    data_class_badge_html,
    inject_light_forest_theme,
    render_agent_card,
    render_breadcrumb,
    render_hero_banner,
    render_notice,
    render_section_header,
    render_stat_card,
    render_timeline_strip,
    risk_badge_html,
)
from config import (
    APP_NAME,
    APP_SUBTITLE,
    APP_TAGLINE,
    CTA_TEXT,
    EXAMPLE_DECISIONS,
    PROJECT_CATEGORIES,
    PROJECT_SCALES,
    STATE_DISTRICT_COORDS,
)
from data.loaders import load_csv_bytes, load_json_bytes, load_pdf_bytes, load_webpage_url
from data.retrieval import EvidenceStore
from data.sources import CONNECTOR_CATALOG
from database.db import DatabaseManager
from reports.generate_report import generate_csv_report, generate_pdf_report
from simulation.environmental_model import build_past_present_future_series, run_category_simulation
from simulation.jayakwadi_model import get_decision_room_alternatives, simulate_jayakwadi_state
from visualizations.charts import (
    build_alternatives_radar_chart,
    build_alternatives_weighted_bar,
    build_forestry_projection_chart,
    build_future_water_chart,
    build_land_use_comparison_chart,
    build_nasa_climate_chart,
    build_scenario_bar_chart,
    build_timeline_comparison_chart,
    build_transport_emissions_chart,
    build_water_balance_chart,
)
from visualizations.jayakwadi_twin import build_jayakwadi_plotly_3d, build_jayakwadi_pydeck
from visualizations.maps import build_folium_map
from workflow.graph import AGENT_STEPS, run_decision_workflow

st.set_page_config(
    page_title="TIME MACHINE | Environmental Decision Intelligence",
    page_icon="leaf",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_SECTIONS = [
    "Overview",
    "New Decision",
    "Agent Workflow",
    "Environmental Analysis",
    "Future Scenarios",
    "Alternative Solutions",
    "AI Insights & RAG",
    "Reports & History",
]


@st.cache_resource
def _get_db() -> DatabaseManager:
    return DatabaseManager()


def _init_state() -> None:
    defaults: dict[str, Any] = {
        "nav_page": "Overview",
        "pending_nav": None,
        "use_llm": is_gemini_configured(),
        "active_state": None,
        "active_run_id": None,
        "form_preset": {},
        "qa_history": [],
        "selected_horizon": 2050,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _goto(page: str) -> None:
    st.session_state["pending_nav"] = page
    st.rerun()


def _load_run_into_session(run_id: int) -> bool:
    detail = _get_db().get_run_detail(run_id)
    if detail:
        st.session_state["active_state"] = detail
        st.session_state["active_run_id"] = run_id
        return True
    return False


def _ensure_active_assessment_notice(section_name: str) -> bool:
    if st.session_state.get("active_state"):
        return True
    render_notice(
        f"No active environmental assessment is loaded for {section_name}. "
        "Start a new assessment or reopen a saved record from Overview / Reports & History."
    )
    c1, c2 = st.columns([1, 2])
    with c1:
        if st.button(CTA_TEXT, type="primary", key=f"cta_empty_{section_name}"):
            _goto("New Decision")
    with c2:
        recent = _get_db().list_recent_runs(limit=1)
        if recent and st.button(f"Open Latest Saved Run (#{recent[0]['run_id']}: {recent[0]['project_name'][:32]})", key=f"reopen_empty_{section_name}"):
            if _load_run_into_session(recent[0]["run_id"]):
                st.rerun()
    return False


def _operating_mode() -> tuple[str, bool]:
    ai_ready = is_gemini_configured() and bool(st.session_state.get("use_llm"))
    if ai_ready:
        return "Gemini AI + Scientific Engine", True
    return "Offline Deterministic Engine", False


_init_state()
if st.session_state.get("pending_nav"):
    st.session_state["nav_page"] = st.session_state.pop("pending_nav")
inject_light_forest_theme()

db = _get_db()
mode_label, is_ai_mode = _operating_mode()

# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f"""
        <div style="padding:0.2rem 0 0.6rem 0;">
            <div style="font-family:'JetBrains Mono',monospace;font-size:0.68rem;color:#059669;letter-spacing:0.12em;font-weight:600;">
                ENVIRONMENTAL INTELLIGENCE
            </div>
            <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.35rem;font-weight:800;color:#143628;line-height:1.15;">
                {APP_NAME}
            </div>
            <div style="font-size:0.78rem;color:#52625B;margin-top:2px;">{APP_TAGLINE}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    nav_choice = st.radio(
        "Workspace",
        NAV_SECTIONS,
        index=NAV_SECTIONS.index(st.session_state["nav_page"]) if st.session_state["nav_page"] in NAV_SECTIONS else 0,
        label_visibility="collapsed",
    )
    st.session_state["nav_page"] = nav_choice

    st.divider()
    st.markdown("##### Engine Configuration")
    gemini_key_present = is_gemini_configured()
    st.session_state["use_llm"] = st.toggle(
        "Enable Gemini AI Explanations",
        value=bool(st.session_state["use_llm"] and gemini_key_present),
        disabled=not gemini_key_present,
        help="Requires GOOGLE_API_KEY in .env. Falls back transparently to Offline Deterministic Engine.",
    )
    if gemini_key_present:
        st.caption("Status: **Gemini API key detected**")
    else:
        st.caption("Status: **No GOOGLE_API_KEY** (Offline Deterministic Engine)")

    # Quick active assessment card
    active = st.session_state.get("active_state")
    if active:
        st.divider()
        st.markdown("##### Active Assessment")
        st.caption(f"**{active.get('project_name', 'Assessment')}**")
        st.caption(f"{active.get('category', '')} · {active.get('location', '')}")
        if st.session_state.get("active_run_id"):
            st.caption(f"Saved Record ID: `#{st.session_state['active_run_id']}`")

    try:
        rag_count = EvidenceStore().count()
    except Exception:
        rag_count = 0
    st.divider()
    st.caption(f"ChromaDB Documents: **{rag_count}** chunk(s)")
    st.caption(f"SQLite Assessments: **{db.get_stats()['total_assessments']}**")

page = st.session_state["nav_page"]
active_state: dict[str, Any] | None = st.session_state.get("active_state")

if page != "Overview":
    render_breadcrumb(
        page,
        project_name=(active_state or {}).get("project_name", ""),
        location=(active_state or {}).get("location", ""),
        run_id=st.session_state.get("active_run_id"),
    )

# ===========================================================================
# 1. OVERVIEW DASHBOARD
# ===========================================================================
if page == "Overview":
    render_hero_banner(
        title=APP_NAME,
        subtitle=APP_SUBTITLE,
        intro=(
            "TIME MACHINE combines live environmental datasets (NASA POWER, World Bank Open Data, "
            "India/Maharashtra portal checks), ChromaDB document retrieval, scientific screening models, "
            "and a five-agent LangGraph workflow to evaluate decisions across water, land, climate, "
            "forestry, and transportation from 1990 through 2060."
        ),
        mode_label=mode_label,
        is_ai=is_ai_mode,
    )

    stats = db.get_stats()
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_stat_card("Assessments Conducted", str(stats["total_assessments"]), "Real SQLite database count")
    with k2:
        render_stat_card("Scenarios Generated", str(stats["total_scenarios"]), "Stored simulation outputs")
    with k3:
        render_stat_card("Reports Exported", str(stats["total_reports"]), "Logged PDF & CSV downloads")
    with k4:
        render_stat_card("Data Connectors", str(len(CONNECTOR_CATALOG)), "NASA, World Bank, India & RAG")
    with k5:
        render_stat_card("Operating Mode", "AI + Engine" if is_ai_mode else "Deterministic", "Honest offline fallback")

    st.markdown("### Platform Framework: PAST → PRESENT → FUTURE")
    render_timeline_strip()

    st.markdown("")
    cta_col, info_col = st.columns([1.2, 1.8])
    with cta_col:
        if st.button(CTA_TEXT, type="primary", use_container_width=True):
            _goto("New Decision")
    with info_col:
        st.caption(
            "Launch a guided 12-category assessment with interactive mapping, real 5-agent LangGraph "
            "execution, 2030–2060 scenario modelling, sustainable alternative comparison, and downloadable PDF reports."
        )

    st.divider()
    col_hist, col_src = st.columns([1.55, 1.0])
    with col_hist:
        st.markdown("#### Recent Environmental Assessments")
        recent_runs = db.list_recent_runs(limit=8)
        if recent_runs:
            df_rec = pd.DataFrame(
                [
                    {
                        "ID": r["run_id"],
                        "Project": r["project_name"],
                        "Category": r["category"],
                        "Location": r["location"],
                        "Mode": r["mode"],
                        "Created (UTC)": r["created_at"],
                    }
                    for r in recent_runs
                ]
            )
            st.dataframe(df_rec, use_container_width=True, hide_index=True)
            pick_col, btn_col = st.columns([2, 1])
            with pick_col:
                sel_id = st.selectbox(
                    "Select assessment to reopen",
                    options=[r["run_id"] for r in recent_runs],
                    format_func=lambda rid: next(
                        f"#{r['run_id']} — {r['project_name']}" for r in recent_runs if r["run_id"] == rid
                    ),
                    label_visibility="collapsed",
                )
            with btn_col:
                if st.button("Open Assessment", use_container_width=True):
                    if _load_run_into_session(sel_id):
                        _goto("Environmental Analysis")
        else:
            st.info(
                "No assessments saved in SQLite yet. Click **Start New Environmental Assessment** "
                "above to run your first five-agent evaluation."
            )

    with col_src:
        st.markdown("#### Connected Data Architecture")
        df_conn = pd.DataFrame(CONNECTOR_CATALOG)
        st.dataframe(df_conn, use_container_width=True, hide_index=True)

# ===========================================================================
# 2. NEW DECISION — INTELLIGENT INPUT SYSTEM
# ===========================================================================
elif page == "New Decision":
    render_section_header(
        "New Environmental Decision Assessment",
        "Configure a proposal across 12 decision categories with dynamic scientific parameters and live coordinate mapping.",
        badge_text="Step 1 of 5",
        badge_kind="emerald",
    )

    # Example presets & quick description analyzer
    p_col1, p_col2 = st.columns([1.4, 1.0])
    with p_col1:
        preset_choice = st.selectbox(
            "Load an Example Decision Template (optional)",
            ["— Custom Decision —"] + list(EXAMPLE_DECISIONS.keys()),
        )
    with p_col2:
        st.write("")
        st.write("")
        if st.button("Apply Selected Template", use_container_width=True, disabled=(preset_choice == "— Custom Decision —")):
            st.session_state["form_preset"] = dict(EXAMPLE_DECISIONS[preset_choice])
            st.toast(f"Loaded template: {preset_choice}")
            st.rerun()

    preset = st.session_state.get("form_preset", {})

    with st.expander("Smart Description Helper (suggest category & missing assumptions)", expanded=False):
        quick_desc = st.text_area("Paste a brief project proposal description", value=preset.get("description", ""), key="quick_desc_helper")
        if st.button("Analyze Description"):
            ext = extract_structured_from_description(quick_desc)
            st.success(
                f"Suggested Category: **{ext['suggested_category']}** · Start Year: **{ext['suggested_start_year']}**"
            )
            st.caption("Confirm these parameters: " + ", ".join(ext["missing_assumptions_to_confirm"]))

    # Core fields outside form so State/District & Category dynamically update controls
    st.markdown("#### 1. Decision Identity & Location")
    c_id1, c_id2, c_id3 = st.columns([1.4, 1.0, 0.9])
    with c_id1:
        project_name = st.text_input(
            "Project Name *",
            value=preset.get("project_name", "Jayakwadi Multi-Purpose Dam & Flow Regulation"),
            help="Clear title identifying the proposed decision or infrastructure project.",
        )
    with c_id2:
        default_cat = preset.get("category", PROJECT_CATEGORIES[0])
        cat_idx = PROJECT_CATEGORIES.index(default_cat) if default_cat in PROJECT_CATEGORIES else 0
        category = st.selectbox("Decision Category *", PROJECT_CATEGORIES, index=cat_idx)
    with c_id3:
        default_scale = preset.get("project_scale", "Regional / Basin")
        scale_idx = PROJECT_SCALES.index(default_scale) if default_scale in PROJECT_SCALES else 2
        project_scale = st.selectbox("Project Scale", PROJECT_SCALES, index=scale_idx)

    c_loc1, c_loc2, c_loc3 = st.columns([1.0, 1.2, 1.2])
    states_list = list(STATE_DISTRICT_COORDS.keys())
    with c_loc1:
        st_name = st.selectbox(
            "State",
            states_list,
            index=states_list.index(preset.get("state", "Maharashtra")) if preset.get("state", "Maharashtra") in states_list else 0,
        )
    districts_map = STATE_DISTRICT_COORDS[st_name]
    dist_list = list(districts_map.keys())
    with c_loc2:
        preset_dist = preset.get("district", dist_list[0])
        dist_name = st.selectbox("District / Reference Site", dist_list, index=dist_list.index(preset_dist) if preset_dist in dist_list else 0)
    with c_loc3:
        location = st.text_input("Project Location Name *", value=preset.get("location", dist_name))

    ref_lat, ref_lon = districts_map[dist_name]
    c_geo1, c_geo2, c_geo3, c_geo4, c_geo5 = st.columns([1.0, 1.0, 1.0, 0.9, 0.9])
    with c_geo1:
        latitude = st.number_input("Latitude (°N)", value=float(preset.get("latitude", ref_lat)), format="%.4f", min_value=-90.0, max_value=90.0)
    with c_geo2:
        longitude = st.number_input("Longitude (°E)", value=float(preset.get("longitude", ref_lon)), format="%.4f", min_value=-180.0, max_value=180.0)
    with c_geo3:
        scale_area_ha = st.number_input("Project Area (ha)", value=float(preset.get("scale_area_ha", 3500.0)), min_value=0.0, step=50.0)
    with c_geo4:
        start_year = st.number_input("Start Year", value=int(preset.get("start_year", 2026)), min_value=1990, max_value=2080)
    with c_geo5:
        completion_year = st.number_input("Completion Year", value=int(preset.get("completion_year", 2031)), min_value=1990, max_value=2100)

    description = st.text_area(
        "Project Description",
        value=preset.get(
            "description",
            "Evaluate environmental, water, land-use, climate, forestry, and societal impacts of this proposed decision across 2030–2060.",
        ),
        height=85,
    )

    # Dynamic category-specific parameters
    st.markdown(f"#### 2. Category Parameters — *{category}*")
    dyn_kwargs: dict[str, Any] = {}
    cat_l = category.lower()

    if any(k in cat_l for k in ("dam", "river")):
        d1, d2, d3, d4, d5 = st.columns(5)
        dyn_kwargs["annual_inflow_mcm"] = d1.number_input("Annual River Inflow (MCM)", value=float(preset.get("annual_inflow_mcm", 2170.0)), min_value=0.0, step=50.0)
        dyn_kwargs["proposed_storage_mcm"] = d2.number_input("Proposed Storage / Diversion (MCM)", value=float(preset.get("proposed_storage_mcm", 1020.0)), min_value=0.0, step=25.0)
        dyn_kwargs["baseline_downstream_mcm"] = d3.number_input("Baseline Downstream (MCM)", value=float(preset.get("baseline_downstream_mcm", 1450.0)), min_value=0.0, step=25.0)
        dyn_kwargs["environmental_release_pct"] = d4.slider("Min. Env. Flow Release (%)", 5, 60, int(preset.get("environmental_release_pct", 30)))
        dyn_kwargs["affected_population"] = int(d5.number_input("Affected Population (est.)", value=int(preset.get("affected_population", 4500)), min_value=0, step=100))
    elif "highway" in cat_l:
        d1, d2, d3 = st.columns(3)
        dyn_kwargs["annual_vehicle_km"] = d1.number_input("Annual Vehicle-km", value=float(preset.get("annual_vehicle_km", 3200000.0)), min_value=0.0, step=100000.0)
        dyn_kwargs["emission_factor_kg_per_vehicle_km"] = d2.number_input("Emission Factor (kg CO₂e/vkm)", value=float(preset.get("emission_factor_kg_per_vehicle_km", 0.21)), min_value=0.0, step=0.01, format="%.3f")
        dyn_kwargs["affected_population"] = int(d3.number_input("Nearby Residents (est.)", value=int(preset.get("affected_population", 850)), min_value=0, step=50))
    elif any(k in cat_l for k in ("deforest", "afforest")):
        d1, d2, d3, d4 = st.columns(4)
        dyn_kwargs["historical_forest_area_ha"] = d1.number_input("Historical Forest Area (ha)", value=float(preset.get("historical_forest_area_ha", 100000.0)), min_value=0.0, step=1000.0)
        dyn_kwargs["current_forest_area_ha"] = d2.number_input("Current Forest Area (ha)", value=float(preset.get("current_forest_area_ha", 76000.0)), min_value=0.0, step=500.0)
        dyn_kwargs["annual_deforestation_rate_pct"] = d3.number_input("Annual Loss Rate (%/yr)", value=float(preset.get("annual_deforestation_rate_pct", 1.5)), min_value=0.0, max_value=25.0, step=0.1)
        dyn_kwargs["annual_restoration_ha"] = d4.number_input("Restoration Rate (ha/yr)", value=float(preset.get("annual_restoration_ha", 300.0)), min_value=0.0, step=50.0)
    elif any(k in cat_l for k in ("solar", "wind")):
        d1, d2, d3 = st.columns(3)
        dyn_kwargs["capacity_mw"] = d1.number_input("Proposed Capacity (MW)", value=float(preset.get("capacity_mw", 150.0)), min_value=0.0, step=10.0)
        dyn_kwargs["water_demand_mcm"] = d2.number_input("Annual Water Demand (MCM)", value=float(preset.get("water_demand_mcm", 1.8)), min_value=0.0, step=0.2)
        dyn_kwargs["affected_population"] = int(d3.number_input("Affected Residents (est.)", value=int(preset.get("affected_population", 120)), min_value=0, step=20))
    elif "urban" in cat_l:
        d1, d2, d3 = st.columns(3)
        dyn_kwargs["urban_population_added"] = int(d1.number_input("Additional Urban Population", value=int(preset.get("urban_population_added", 45000)), min_value=0, step=1000))
        dyn_kwargs["water_demand_mcm"] = d2.number_input("Est. Water Demand (MCM/yr)", value=float(preset.get("water_demand_mcm", 12.5)), min_value=0.0, step=0.5)
        dyn_kwargs["affected_population"] = int(d3.number_input("Displaced / Fringe Residents", value=int(preset.get("affected_population", 2200)), min_value=0, step=100))
    elif "mining" in cat_l:
        d1, d2, d3 = st.columns(3)
        dyn_kwargs["mining_depth_m"] = d1.number_input("Expected Excavation Depth (m)", value=float(preset.get("mining_depth_m", 45.0)), min_value=0.0, step=5.0)
        dyn_kwargs["water_demand_mcm"] = d2.number_input("Operational Water Demand (MCM/yr)", value=float(preset.get("water_demand_mcm", 3.5)), min_value=0.0, step=0.5)
        dyn_kwargs["affected_population"] = int(d3.number_input("Nearby Residents (est.)", value=int(preset.get("affected_population", 1200)), min_value=0, step=100))
    else:
        d1, d2 = st.columns(2)
        dyn_kwargs["water_demand_mcm"] = d1.number_input("Est. Water Demand (MCM/yr)", value=float(preset.get("water_demand_mcm", 4.0)), min_value=0.0, step=0.5)
        dyn_kwargs["affected_population"] = int(d2.number_input("Affected Residents (est.)", value=int(preset.get("affected_population", 500)), min_value=0, step=50))

    r_col1, r_col2 = st.columns(2)
    rainfall_shift = r_col1.slider("Climate Sensitivity: Rainfall Shift (%)", -35.0, 25.0, 0.0, 5.0)
    demand_drift = r_col2.slider("Demand Growth Sensitivity (%)", -10.0, 25.0, 0.0, 2.5)

    # Interactive Geographical Map
    with st.expander("Interactive Site Map (Folium)", expanded=True):
        fmap = build_folium_map(
            lat=latitude,
            lon=longitude,
            project_name=project_name or "Proposed Site",
            location_label=f"{location}, {dist_name}, {st_name}",
            category=category,
            scale_area_ha=scale_area_ha,
        )
        st_folium(fmap, height=310, width=None)

    # Run 5-Agent Assessment
    st.markdown("---")
    run_btn_col, note_col = st.columns([1.2, 2.0])
    with run_btn_col:
        trigger_run = st.button("Run 5-Agent Environmental Assessment", type="primary", use_container_width=True)
    with note_col:
        st.caption(
            f"Will execute all 5 LangGraph agents in **{mode_label}**, validate outputs with Pydantic, "
            "retrieve available real data sources, and save the completed assessment to SQLite."
        )

    if trigger_run:
        if completion_year < start_year:
            st.error("Completion year cannot be earlier than start year.")
        else:
            try:
                payload = ProjectInput(
                    project_name=project_name.strip(),
                    category=category,
                    description=description.strip(),
                    location=location.strip(),
                    state=st_name,
                    district=dist_name,
                    project_scale=project_scale,
                    latitude=latitude,
                    longitude=longitude,
                    scale_area_ha=scale_area_ha,
                    start_year=int(start_year),
                    completion_year=int(completion_year),
                    benefits=preset.get("benefits", ""),
                    concerns=preset.get("concerns", ""),
                    rainfall_change_pct=rainfall_shift,
                    demand_growth_pct=demand_drift,
                    use_llm=is_ai_mode,
                    **dyn_kwargs,
                ).model_dump()

                prog = st.progress(0, text="Initializing 5-Agent LangGraph Workflow...")
                status_box = st.status("Executing LangGraph Environmental Intelligence Pipeline...", expanded=True)

                def _cb(idx: int, total: int, msg: str) -> None:
                    prog.progress(int((idx / total) * 100), text=f"Step {idx}/{total} — {msg}")
                    status_box.write(f"Completed Agent {idx}/{total}: {msg}")

                result = run_decision_workflow(payload, on_step=_cb)
                run_id = db.save_analysis(result)
                result["run_id"] = run_id

                st.session_state["active_state"] = result
                st.session_state["active_run_id"] = run_id
                status_box.update(label=f"Assessment Complete — Saved to SQLite as Run #{run_id}", state="complete", expanded=False)
                prog.empty()
                st.success(f"5-agent workflow completed and saved as **Run #{run_id}**. Explore results across all tabs!")
                b1, b2, b3 = st.columns(3)
                if b1.button("Inspect Agent Workflow Trace", use_container_width=True):
                    _goto("Agent Workflow")
                if b2.button("Open Environmental Analysis", type="primary", use_container_width=True):
                    _goto("Environmental Analysis")
                if b3.button("Generate PDF Report", use_container_width=True):
                    _goto("Reports & History")
            except ValidationError as ve:
                st.error(f"Input validation failed: {ve}")
            except Exception as exc:
                st.error(f"Assessment encountered an error: {type(exc).__name__}: {exc}")

# ===========================================================================
# 3. FIVE-AGENT LANGGRAPH WORKFLOW
# ===========================================================================
elif page == "Agent Workflow":
    render_section_header(
        "Five-Agent LangGraph Workflow",
        "Genuine execution trace, processing stages, durations, completed tasks, and cross-agent verification.",
        badge_text="Multi-Agent Audit",
        badge_kind="blue",
    )

    if _ensure_active_assessment_notice("Agent Workflow"):
        trace = active_state.get("agent_trace", [])
        ver = active_state.get("verification_output", {}) or {}

        # High-level pipeline diagram
        st.markdown("#### Execution Pipeline Status")
        p_cols = st.columns(5)
        trace_map = {t.get("agent_id"): t for t in trace}
        for i, ((nid, name, _, _), col) in enumerate(zip(AGENT_STEPS, p_cols), start=1):
            t_entry = trace_map.get(nid, {})
            st_lbl = t_entry.get("status", "Pending")
            bg = "#DCFCE7" if st_lbl == "Completed" else ("#FEE2E2" if st_lbl == "Failed" else "#F1F5F9")
            fg = "#166534" if st_lbl == "Completed" else ("#991B1B" if st_lbl == "Failed" else "#475569")
            dur = f"{t_entry.get('duration_ms', 0):.0f} ms" if t_entry.get("duration_ms") else "—"
            with col:
                st.markdown(
                    f"""
                    <div style="background:{bg};border:1px solid #D4DDD7;border-radius:10px;padding:0.7rem;text-align:center;">
                        <div style="font-family:'JetBrains Mono',monospace;font-size:0.68rem;color:{fg};font-weight:700;">AGENT {i}</div>
                        <div style="font-size:0.84rem;font-weight:700;color:#143628;margin:3px 0;">{name.replace(' Agent', '')}</div>
                        <div style="font-size:0.73rem;color:{fg};font-weight:600;">{st_lbl} · {dur}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("")
        m1, m2, m3 = st.columns(3)
        with m1:
            render_stat_card("Data Quality Score", f"{ver.get('data_quality_score', 'N/A')}/100", ver.get("data_quality_badge", "Screening Model"))
        with m2:
            total_ms = sum(float(t.get("duration_ms", 0)) for t in trace)
            render_stat_card("Total Workflow Time", f"{total_ms:,.0f} ms", "Measured runtime (no fake delays)")
        with m3:
            render_stat_card("Operating Mode", active_state.get("mode", "Offline Deterministic Engine"), "Actual engine used for this run")

        st.markdown("#### Agent Execution Details")
        if trace:
            for i, entry in enumerate(trace, start=1):
                render_agent_card(entry, i)
        else:
            st.info("This older saved assessment did not store granular per-agent trace entries.")

        st.markdown("#### Verification Agent Audit Checks")
        vc1, vc2 = st.columns(2)
        with vc1:
            st.markdown("**Calculation Integrity**")
            for chk in ver.get("calculation_checks", ["Not recorded"]):
                st.write(f"- {chk}")
            st.markdown("**Cross-Agent Consistency**")
            for chk in ver.get("consistency_checks", ["Not recorded"]):
                st.write(f"- {chk}")
        with vc2:
            st.markdown("**Missing Information & Data Gaps**")
            for gap in ver.get("missing_information", ["None recorded"]):
                st.write(f"- {gap}")
            st.markdown("**Uncertainty Notes**")
            for un in ver.get("uncertainty_notes", ["Standard screening limits apply."]):
                st.write(f"- {un}")

        with st.expander("Inspect Raw Structured Pydantic Outputs (JSON)"):
            st.json(
                {
                    "research_output": {k: v for k, v in (active_state.get("research_output") or {}).items() if k != "datasets"},
                    "impact_output": active_state.get("impact_output"),
                    "scenario_output": {"horizon_highlights": (active_state.get("scenario_output") or {}).get("horizon_highlights")},
                    "solution_output": {"recommended_option": (active_state.get("solution_output") or {}).get("recommended_option")},
                    "verification_output": ver,
                }
            )

# ===========================================================================
# 4. ENVIRONMENTAL ANALYSIS DASHBOARD (5 DOMAINS)
# ===========================================================================
elif page == "Environmental Analysis":
    render_section_header(
        "Environmental Analysis Dashboard",
        "Scientific domain breakdown across Water, Land-Use, Climate, Forestry & Environment, and Transportation.",
        badge_text="5 Domains",
        badge_kind="emerald",
    )

    if _ensure_active_assessment_notice("Environmental Analysis"):
        domains = active_state.get("domain_analyses") or {}
        if not domains:
            st.info("Domain breakdown not stored in this legacy record; rerun in New Decision for full 5-domain analytics.")
        else:
            st.markdown("#### Executive Summary")
            st.markdown(active_state.get("executive_summary", ""))

            tab_w, tab_l, tab_c, tab_f, tab_t = st.tabs(
                ["A. Water Analysis", "B. Land-Use Analysis", "C. Climate Analysis", "D. Forestry & Environment", "E. Transportation"]
            )

            # A. WATER
            with tab_w:
                wd = domains["water"]
                wm = wd["metrics"]
                st.markdown(data_class_badge_html(wd.get("data_classification", "")), unsafe_allow_html=True)
                k1, k2, k3, k4 = st.columns(4)
                with k1: render_stat_card("Water Availability", f"{wm['annual_availability_mcm']:,.1f}", "MCM/year (rainfall-adjusted)")
                with k2: render_stat_card("Estimated Demand", f"{wm['estimated_demand_mcm']:,.2f}", "MCM/year")
                with k3: render_stat_card("Net Water Balance", f"{wm['net_balance_mcm']:,.1f}", wm["water_stress_label"])
                with k4: render_stat_card("Dry-Season Supply", f"{wm['dry_season_availability_mcm']:,.1f}", f"Stress ratio: {wm['stress_ratio']}")
                c1, c2 = st.columns(2)
                with c1: st.plotly_chart(build_water_balance_chart(wm), use_container_width=True)
                with c2: st.plotly_chart(build_future_water_chart(wd["future_series"]), use_container_width=True)
                st.info(wd["plain_explanation"])
                with st.expander("Assumptions, Source & Uncertainty"):
                    st.write(f"**Source:** {wd['data_source']}  |  **Period:** {wd['period']}")
                    for a in wd["assumptions"]: st.write(f"- {a}")
                    st.caption(f"**Uncertainty:** {wd['uncertainty']}")

            # B. LAND-USE
            with tab_l:
                ld = domains["land_use"]
                lm = ld["metrics"]
                st.markdown(data_class_badge_html(ld.get("data_classification", "")), unsafe_allow_html=True)
                k1, k2, k3, k4 = st.columns(4)
                with k1: render_stat_card("Total Footprint", f"{lm['total_footprint_ha']:,.1f} ha", "Original proposed area")
                with k2: render_stat_card("Agricultural Impact", f"{lm['agricultural_land_ha']:,.1f} ha", "Estimated cropland share")
                with k3: render_stat_card("Forest / Cover", f"{lm['forest_vegetation_ha']:,.1f} ha", "Estimated native vegetation")
                with k4: render_stat_card("Degradation Risk", f"{lm['degradation_risk_score']}/100", f"Sustainable alt: {lm['sustainable_footprint_ha']:,.0f} ha")
                st.plotly_chart(build_land_use_comparison_chart(ld["breakdown"]), use_container_width=True)
                st.info(ld["plain_explanation"])
                with st.expander("Assumptions, Source & Uncertainty"):
                    st.write(f"**Source:** {ld['data_source']}  |  **Period:** {ld['period']}")
                    for a in ld["assumptions"]: st.write(f"- {a}")
                    st.caption(f"**Uncertainty:** {ld['uncertainty']}")

            # C. CLIMATE
            with tab_c:
                cd = domains["climate"]
                cm = cd["metrics"]
                st.markdown(data_class_badge_html(cd.get("data_classification", "")), unsafe_allow_html=True)
                k1, k2, k3, k4 = st.columns(4)
                with k1: render_stat_card("Annual Precipitation", f"{cm['annual_precipitation_mm']} mm" if cm.get("annual_precipitation_mm") is not None else "Unavailable", "NASA POWER 1981–2020")
                with k2: render_stat_card("Mean Temperature", f"{cm['mean_temperature_c']} °C" if cm.get("mean_temperature_c") is not None else "Unavailable", "2m air temperature avg")
                with k3: render_stat_card("Relative Humidity", f"{cm['mean_humidity_pct']}%" if cm.get("mean_humidity_pct") is not None else "Unavailable", "Annual mean RH2M")
                with k4: render_stat_card("Sensitivity Shift", f"{cm['rainfall_sensitivity_pct']:+.0f}%", "User rainfall stress setting")
                fig_cl = build_nasa_climate_chart(cd.get("monthly_precip_mm_day", {}), cd.get("monthly_temp_c", {}))
                if fig_cl:
                    st.plotly_chart(fig_cl, use_container_width=True)
                else:
                    render_notice("NASA POWER monthly climatology could not be retrieved in this offline session. No fabricated climate chart is displayed.")
                st.info(cd["plain_explanation"])
                with st.expander("Assumptions, Source & Uncertainty"):
                    st.write(f"**Source:** {cd['data_source']}  |  **Period:** {cd['period']}")
                    for a in cd["assumptions"]: st.write(f"- {a}")
                    st.caption(f"**Uncertainty:** {cd['uncertainty']}")

            # D. FORESTRY
            with tab_f:
                fd = domains["forestry"]
                fm = fd["metrics"]
                st.markdown(data_class_badge_html(fd.get("data_classification", "")), unsafe_allow_html=True)
                k1, k2, k3, k4 = st.columns(4)
                with k1: render_stat_card("Starting Forest", f"{fm['starting_forest_ha']:,.0f} ha", f"Hist. loss: {fm['historical_loss_pct']:.1f}%")
                with k2: render_stat_card("BAU (30-Year)", f"{fm['bau_30yr_ha']:,.0f} ha", "Synthetic baseline trend")
                with k3: render_stat_card("Restoration (30-Yr)", f"{fm['restoration_30yr_ha']:,.0f} ha", "Conservation + planting")
                with k4: render_stat_card("Net Canopy Delta", f"{fm['net_benefit_ha']:+,.0f} ha", "Restoration minus BAU")
                fig_f = build_forestry_projection_chart(fd["projection"])
                if fig_f:
                    st.plotly_chart(fig_f, use_container_width=True)
                st.info(fd["plain_explanation"])
                with st.expander("Assumptions, Source & Uncertainty"):
                    st.write(f"**Source:** {fd['data_source']}  |  **Period:** {fd['period']}")
                    for a in fd["assumptions"]: st.write(f"- {a}")
                    st.caption(f"**Uncertainty:** {fd['uncertainty']}")

            # E. TRANSPORTATION
            with tab_t:
                td = domains["transportation"]
                tm = td["metrics"]
                st.markdown(data_class_badge_html(td.get("data_classification", "")), unsafe_allow_html=True)
                k1, k2, k3, k4 = st.columns(4)
                with k1: render_stat_card("Activity", f"{tm['annual_vehicle_km']:,.0f}", "vehicle-km/year")
                with k2: render_stat_card("Baseline Emissions", f"{tm['baseline_emissions_tco2e']:,.1f} t", "CO₂e/year (estimated)")
                with k3: render_stat_card("Electric / Rail Shift", f"{tm['electric_shift_emissions_tco2e']:,.1f} t", "CO₂e/year (-58%)")
                with k4: render_stat_card("Fuel Consumption", f"{tm['fuel_consumption_kl']:,.1f} kL", "Mixed fleet estimate/yr")
                st.plotly_chart(build_transport_emissions_chart(td["comparison"]), use_container_width=True)
                st.info(td["plain_explanation"])
                with st.expander("Assumptions, Source & Uncertainty"):
                    st.write(f"**Source:** {td['data_source']}  |  **Period:** {td['period']}")
                    for a in td["assumptions"]: st.write(f"- {a}")
                    st.caption(f"**Uncertainty:** {td['uncertainty']}")

            # Data sources provenance table
            st.divider()
            st.markdown("#### Retrieved Data Sources & Provenance")
            ds_rows = [
                {
                    "Dataset": d.get("dataset_name"),
                    "Organization": d.get("source_org"),
                    "Classification": d.get("data_classification", "REF"),
                    "Status": "Active" if d.get("available") else "Unavailable",
                    "Period": d.get("period"),
                    "Retrieved": d.get("retrieval_date"),
                    "Scope / Limitation": d.get("limitations"),
                }
                for d in active_state.get("datasets", [])
            ]
            if ds_rows:
                st.dataframe(pd.DataFrame(ds_rows), use_container_width=True, hide_index=True)

# ===========================================================================
# 5. FUTURE SCENARIO SIMULATOR (2030–2060)
# ===========================================================================
elif page == "Future Scenarios":
    render_section_header(
        "Future Scenario Explorer (2030–2060)",
        "Compare Business as Usual, Proposed Development, and Sustainable Alternative under adjustable assumptions.",
        badge_text="Modelled Scenarios",
        badge_kind="amber",
    )

    if _ensure_active_assessment_notice("Future Scenarios"):
        render_notice(
            "IMPORTANT: All 2030–2060 curves are conditional modelled scenarios based on stated assumptions "
            "and screening formulas — they are NOT guaranteed predictions or real future telemetry."
        )

        # Interactive assumption controls
        st.markdown("#### Adjust Scenario Assumptions & Rerun Simulation")
        inp = dict(active_state.get("inputs", {}) or {})
        c_s1, c_s2, c_s3, c_s4 = st.columns([1.0, 1.0, 1.0, 0.9])
        with c_s1:
            sel_year = st.select_slider("Focus Horizon Year", options=[2030, 2040, 2050, 2060], value=int(st.session_state["selected_horizon"]))
            st.session_state["selected_horizon"] = sel_year
        with c_s2:
            rain_s = st.slider("Rainfall Shift (%)", -35.0, 25.0, float(inp.get("rainfall_change_pct", 0.0)), 5.0, key="fs_rain")
        with c_s3:
            dem_s = st.slider("Demand Growth Adjustment (%)", -10.0, 25.0, float(inp.get("demand_growth_pct", 0.0)), 2.5, key="fs_dem")
        with c_s4:
            eco_s = st.slider("Eco-Flow Reserve (%)", 10, 50, int(inp.get("environmental_release_pct", 30)), key="fs_eco")

        rerun_params = dict(inp)
        rerun_params["rainfall_change_pct"] = rain_s
        rerun_params["demand_growth_pct"] = dem_s
        rerun_params["environmental_release_pct"] = eco_s

        live_sim = run_category_simulation(rerun_params)
        live_series = build_past_present_future_series(rerun_params, live_sim, rainfall_shift_pct=rain_s, demand_growth_pct=dem_s)

        focus_row = next((r for r in live_series if r["year"] == sel_year), live_series[-1])
        bau_v = focus_row.get("Business as Usual", focus_row.get("Do Nothing", 0))
        prop_v = focus_row.get("Proposed Development", focus_row.get("Original Proposal", 0))
        sust_v = focus_row.get("Sustainable Alternative", 0)
        gap_v = round(sust_v - prop_v, 1)

        k1, k2, k3, k4 = st.columns(4)
        with k1: render_stat_card(f"Business as Usual ({sel_year})", f"{bau_v}/100", "Continuation of baseline")
        with k2: render_stat_card(f"Proposed Dev. ({sel_year})", f"{prop_v}/100", f"{prop_v - bau_v:+.1f} vs BAU")
        with k3: render_stat_card(f"Sustainable Alt. ({sel_year})", f"{sust_v}/100", f"{gap_v:+.1f} vs Proposed")
        with k4: render_stat_card(f"Env. Pressure ({sel_year})", f"{focus_row.get('env_pressure_index', 100 - prop_v):.1f}/100", "Higher = greater stress")

        st.plotly_chart(build_timeline_comparison_chart(live_series, selected_year=sel_year), use_container_width=True)

        sc_df = pd.DataFrame(live_sim["scenarios"])
        num_cols = [c for c in sc_df.columns if c not in ("scenario", "risk_level") and pd.api.types.is_numeric_dtype(sc_df[c])]
        if num_cols:
            metric_choice = st.selectbox("Compare Screening Metric Across Scenarios", num_cols, index=num_cols.index("sustainability_index") if "sustainability_index" in num_cols else 0)
            st.plotly_chart(build_scenario_bar_chart(live_sim["scenarios"], metric_choice), use_container_width=True)

        st.markdown("#### Full Horizon Comparison Table (2030–2060)")
        fut_df = pd.DataFrame([r for r in live_series if r["year"] in (2030, 2040, 2050, 2060)])[
            ["year", "Business as Usual", "Proposed Development", "Modified Proposal", "Sustainable Alternative", "env_pressure_index", "data_type"]
        ]
        st.dataframe(fut_df, use_container_width=True, hide_index=True)

# ===========================================================================
# 6. ALTERNATIVE SOLUTIONS & DECISION MATRIX
# ===========================================================================
elif page == "Alternative Solutions":
    render_section_header(
        "Alternative Solutions & Decision Comparison",
        "Transparent multi-criteria comparison of Original Proposal, Alternatives 1 & 2, and Sustainable Alternative.",
        badge_text="Decision Matrix",
        badge_kind="emerald",
    )

    if _ensure_active_assessment_notice("Alternative Solutions"):
        alts = active_state.get("alternatives", [])
        matrix = active_state.get("comparison_matrix", [])
        sol = active_state.get("solution_output", {}) or {}

        if alts:
            rec_name = sol.get("recommended_option", alts[-1]["option"])
            st.success(f"**Highest-Scoring Option (Transparent Criteria):** {rec_name}")
            if sol.get("why_better"):
                st.markdown(sol["why_better"])

            c_r1, c_r2 = st.columns([1.15, 1.0])
            with c_r1:
                st.plotly_chart(build_alternatives_radar_chart(alts), use_container_width=True)
            with c_r2:
                st.plotly_chart(build_alternatives_weighted_bar(alts), use_container_width=True)

            st.markdown("#### Weighted Decision Comparison Matrix")
            st.caption("Weights: Environmental Impact 25% · Water Efficiency 20% · Land Efficiency 15% · Social Equity 15% · Long-term Sustainability 15% · Feasibility 10%. No financial costs are invented.")
            if matrix:
                st.dataframe(pd.DataFrame(matrix), use_container_width=True, hide_index=True)

            st.markdown("#### Detailed Side-by-Side Trade-Offs")
            detail_rows = [
                {
                    "Option": a.get("option"),
                    "Environmental Impact": a.get("environmental_impact"),
                    "Water Requirements": a.get("water_requirements", "See Water Analysis"),
                    "Land Requirements": a.get("land_requirements", "See Land-Use Analysis"),
                    "Social Implications": a.get("social_impact"),
                    "Sustainability Outlook": a.get("sustainability_outlook", "—"),
                    "Feasibility": a.get("feasibility"),
                    "Estimated Cost": a.get("estimated_cost", "Requires BOQ / site study"),
                    "Remaining Risks": a.get("remaining_risks"),
                }
                for a in alts
            ]
            st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)

            m_c1, m_c2 = st.columns(2)
            with m_c1:
                st.markdown("#### Recommended Mitigation Measures")
                for m in active_state.get("mitigations", []):
                    st.write(f"- {m}")
            with m_c2:
                st.markdown("#### Restoration Strategies")
                for r in sol.get("restoration_strategies", ["Implement native buffer restoration and ongoing monitoring."]):
                    st.write(f"- {r}")

            # Optional Jayakwadi 3D Digital Twin expander for water/dam projects
            cat_l = str(active_state.get("category", "")).lower()
            if any(k in cat_l for k in ("dam", "water", "river")):
                with st.expander("Optional: Jayakwadi Dam Conceptual 3D Twin & Decision Room"):
                    inp = active_state.get("inputs", {}) or {}
                    snap = simulate_jayakwadi_state(
                        year=2040,
                        scenario="Climate-Resilient Management",
                        base_inflow_mcm=float(inp.get("annual_inflow_mcm", 2170.0) or 2170.0),
                        rainfall_shift_pct=float(inp.get("rainfall_change_pct", 0.0) or 0.0),
                    )
                    st.caption("Conceptual geometry for the Godavari/Jayakwadi pilot site.")
                    t1, t2 = st.columns(2)
                    with t1:
                        try:
                            st.pydeck_chart(build_jayakwadi_pydeck(water_level_pct=snap["reservoir_level_pct"]), use_container_width=True)
                        except Exception:
                            st.info("PyDeck 3D map unavailable; view Plotly 3D terrain on the right.")
                    with t2:
                        st.plotly_chart(build_jayakwadi_plotly_3d(snap["reservoir_level_pct"]), use_container_width=True)
                    st.dataframe(
                        pd.DataFrame(get_decision_room_alternatives(base_inflow_mcm=float(inp.get("annual_inflow_mcm", 2170.0) or 2170.0))),
                        use_container_width=True,
                        hide_index=True,
                    )

# ===========================================================================
# 7. AI ENVIRONMENTAL INSIGHTS & RAG KNOWLEDGE BASE
# ===========================================================================
elif page == "AI Insights & RAG":
    render_section_header(
        "AI Environmental Insights & Knowledge Base",
        "Ask natural-language questions grounded in your simulation results, sources, and ChromaDB documents.",
        badge_text="Gemini AI" if is_ai_mode else "Offline Rule-Based",
        badge_kind="emerald" if is_ai_mode else "grey",
    )

    if not is_ai_mode:
        render_notice(
            "Running in Offline Deterministic Rule-Based Engine mode (no GOOGLE_API_KEY active or AI toggle off). "
            "Answers are generated deterministically from your simulation results and retrieved documents — not an LLM."
        )

    tab_qa, tab_rag = st.tabs(["Ask Environmental Questions", "Manage ChromaDB Knowledge Base"])

    with tab_qa:
        st.markdown("##### Suggested Questions")
        sq_cols = st.columns(3)
        chosen_q = None
        for i, q_txt in enumerate(SUGGESTED_QUESTIONS):
            if sq_cols[i % 3].button(q_txt, key=f"sq_{i}", use_container_width=True):
                chosen_q = q_txt

        with st.form("ai_qa_form", clear_on_submit=False):
            user_q = st.text_input(
                "Ask a question about this decision, region, or 2030–2060 outlook",
                value=chosen_q or "",
                placeholder="e.g. Which alternative is more environmentally sustainable and why?",
            )
            ask_btn = st.form_submit_button("Generate Grounded Answer", type="primary")

        effective_q = chosen_q or (user_q.strip() if ask_btn else "")
        if effective_q:
            rag_hits = []
            try:
                store = EvidenceStore()
                if store.count() > 0:
                    rag_hits = store.query(effective_q, n_results=4)
            except Exception:
                rag_hits = []
            res_qa = answer_environmental_question(
                question=effective_q,
                assessment_state=active_state,
                rag_snippets=rag_hits,
                use_llm=is_ai_mode,
            )
            st.session_state["qa_history"].insert(0, res_qa)

        if st.session_state["qa_history"]:
            for idx, item in enumerate(st.session_state["qa_history"][:6]):
                with st.container(border=True):
                    hc1, hc2 = st.columns([3, 1])
                    hc1.markdown(f"**Q:** {item['question']}")
                    hc2.caption(f"Engine: **{item['mode_label']}**")
                    st.markdown(item["answer"])
                    if item.get("sources"):
                        st.caption("**Sources:** " + " · ".join(item["sources"][:5]))
                    if item.get("key_findings"):
                        st.caption("**Key Findings:** " + " | ".join(item["key_findings"]))
        else:
            st.caption("Select a suggested question above or type your own to get started.")

    with tab_rag:
        st.markdown("#### Ingest Documents into ChromaDB Vector Store")
        st.caption("Supported formats: **PDF**, **CSV**, **JSON**, and **Research Webpages**. Indexed chunks are automatically queried by the Research Agent and AI Insights.")
        up_file = st.file_uploader("Upload PDF, CSV, or JSON", type=["pdf", "csv", "json"])
        if up_file is not None and st.button("Index Uploaded File", type="primary"):
            try:
                raw = up_file.read()
                low = up_file.name.lower()
                if low.endswith(".pdf"):
                    parsed = load_pdf_bytes(raw, up_file.name)
                elif low.endswith(".csv"):
                    parsed = load_csv_bytes(raw, up_file.name)
                else:
                    parsed = load_json_bytes(raw, up_file.name)
                added = EvidenceStore().add_chunks(parsed["chunks"], parsed["source_name"], parsed["format"])
                st.success(f"Indexed **{added}** chunk(s) from `{up_file.name}` into ChromaDB.")
            except Exception as exc:
                st.error(f"Could not index file: {type(exc).__name__}: {exc}")

        st.divider()
        url_in = st.text_input("Ingest a Research Webpage URL", placeholder="https://example.org/environmental-report")
        if st.button("Fetch & Index Webpage") and url_in.strip():
            try:
                parsed_web = load_webpage_url(url_in.strip())
                added = EvidenceStore().add_chunks(parsed_web["chunks"], parsed_web["source_name"], parsed_web["format"], parsed_web.get("source_url", ""))
                st.success(f"Indexed **{added}** chunk(s) from `{parsed_web['source_name']}`.")
            except Exception as exc:
                st.error(f"Webpage ingestion failed (check internet access or URL): {type(exc).__name__}")

# ===========================================================================
# 8. REPORTS & HISTORY
# ===========================================================================
elif page == "Reports & History":
    render_section_header(
        "Reports & Assessment History",
        "Download styled 16-section PDF reports with embedded charts, export CSV tables, and reopen saved SQLite runs.",
        badge_text="SQLite Archive",
        badge_kind="emerald",
    )

    if active_state:
        st.markdown(f"### Export Active Assessment: *{active_state.get('project_name')}*")
        ver = active_state.get("verification_output", {}) or {}
        st.caption(
            f"Run ID: `#{st.session_state.get('active_run_id')}` · Mode: `{active_state.get('mode', mode_label)}` · "
            f"Quality: `{ver.get('data_quality_badge', 'Screening Model')} ({ver.get('data_quality_score', 'N/A')}/100)`"
        )
        run_id_active = st.session_state.get("active_run_id")
        slug = "".join(ch if ch.isalnum() else "_" for ch in str(active_state.get("project_name", "report")).lower()).strip("_")[:36] or "assessment"
        pdf_name = f"time_machine_{slug}.pdf"
        csv_name = f"time_machine_{slug}.csv"

        pdf_bytes = generate_pdf_report(active_state)
        csv_bytes = generate_csv_report(active_state)

        d1, d2 = st.columns(2)
        with d1:
            if st.download_button(
                "Download Full PDF Report (16 Sections + Charts)",
                data=pdf_bytes,
                file_name=pdf_name,
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            ):
                db.record_report_export(run_id_active, "PDF", pdf_name)
                st.toast("PDF report download logged in SQLite.")
        with d2:
            if st.download_button(
                "Download Full CSV Data Export",
                data=csv_bytes,
                file_name=csv_name,
                mime="text/csv",
                use_container_width=True,
            ):
                db.record_report_export(run_id_active, "CSV", csv_name)
                st.toast("CSV report download logged in SQLite.")

        with st.expander("Report Contents Checklist (16 Sections)"):
            st.markdown(
                "1. TIME MACHINE Branding · 2. Executive Summary · 3. Project Details · 4. Geographical Context · "
                "5. Data Sources · 6. Historical Context · 7. Present Assessment · 8. Water Analysis · "
                "9. Land-Use Analysis · 10. Climate & Forestry · 11. Future Scenarios (2030–2060) + Chart · "
                "12. Alternative Solution Matrix + Chart · 13. Recommendations · 14. Assumptions & Limitations · "
                "15. Verification Audit · 16. References"
            )
    else:
        render_notice("No active assessment selected for export. Create a new assessment or reopen one below.")

    st.divider()
    st.markdown("### Searchable Assessment History (SQLite)")
    f1, f2 = st.columns([2, 1])
    search_q = f1.text_input("Search by project name, location, or description", placeholder="e.g. Jayakwadi, Pune, Highway")
    cat_filter = f2.selectbox("Filter by Category", ["All"] + PROJECT_CATEGORIES)

    runs = db.list_recent_runs(limit=50, search=search_q, category=cat_filter)
    if runs:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Run ID": r["run_id"],
                        "Project": r["project_name"],
                        "Category": r["category"],
                        "Location": r["location"],
                        "Mode": r["mode"],
                        "Quality Badge": r["data_quality_badge"],
                        "Scenarios": r["scenario_count"],
                        "Reports": r["report_count"],
                        "Created (UTC)": r["created_at"],
                    }
                    for r in runs
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )

        act1, act2, act3 = st.columns([2.2, 1, 1])
        chosen_run_id = act1.selectbox(
            "Select saved run",
            options=[r["run_id"] for r in runs],
            format_func=lambda rid: next(f"#{r['run_id']} — {r['project_name']} ({r['created_at']})" for r in runs if r["run_id"] == rid),
        )
        with act2:
            st.write("")
            st.write("")
            if st.button("Reopen Assessment", type="primary", use_container_width=True):
                if _load_run_into_session(chosen_run_id):
                    st.success(f"Loaded Run #{chosen_run_id}!")
                    st.rerun()
        with act3:
            st.write("")
            st.write("")
            if st.button("Delete Record", use_container_width=True):
                if db.delete_run(chosen_run_id):
                    if st.session_state.get("active_run_id") == chosen_run_id:
                        st.session_state["active_state"] = None
                        st.session_state["active_run_id"] = None
                    st.toast(f"Deleted Run #{chosen_run_id}.")
                    st.rerun()
    else:
        st.info("No matching assessments found in SQLite.")

    rep_log = db.list_reports(limit=15)
    if rep_log:
        with st.expander(f"Exported Report Log ({len(rep_log)} recent)"):
            st.dataframe(pd.DataFrame(rep_log), use_container_width=True, hide_index=True)
