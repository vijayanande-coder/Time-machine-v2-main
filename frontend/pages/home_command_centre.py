import os
from typing import Any, Callable
import pandas as pd
import streamlit as st

from backend.data.sample_projects import SAMPLE_PROJECTS
from backend.tools.data_loader import validate_forest_evidence_csv, validate_forest_historical_csv
from frontend.components import render_agent_pipeline, render_kpi_card, render_provenance_notice, render_top_banner
from visualizations.charts import (
    build_agent_timing_chart,
    build_forest_projection_chart,
    build_scenario_bar_chart,
)


def _load_test_pack_into_session() -> bool:
    """Load the 4 supplied deforestation CSVs if present in data/uploads/deforestation_test_pack."""
    base_dir = os.path.join("data", "uploads", "deforestation_test_pack")
    hist_path = os.path.join(base_dir, "deforestation_historical_data.csv")
    scen_path = os.path.join(base_dir, "deforestation_scenario_assumptions.csv")
    ev_path = os.path.join(base_dir, "deforestation_evidence.csv")
    preset_path = os.path.join(base_dir, "deforestation_test_preset.csv")
    if not os.path.exists(hist_path):
        return False

    hist_df = pd.read_csv(hist_path)
    scen_df = pd.read_csv(scen_path)
    ev_df = pd.read_csv(ev_path)
    preset_df = pd.read_csv(preset_path)
    p = preset_df.iloc[0].to_dict()

    st.session_state["project_inputs"].update(
        {
            "project_name": str(p.get("project_name", "Illustrative Forest Loss Prediction")),
            "location": str(p.get("location", "Example Forest Region (fictional)")),
            "domain": "Deforestation / Forestry",
            "plan": str(p.get("plan", "")),
            "horizon_years": int(p.get("horizon_years", 30)),
            "historical_forest_area_ha": float(hist_df["forest_area_ha"].iloc[0]),
            "current_forest_area_ha": float(p.get("starting_forest_area_ha", hist_df["forest_area_ha"].iloc[-1])),
            "annual_forest_loss_ha": float(hist_df["annual_tree_cover_loss_ha"].iloc[-1]),
            "annual_deforestation_rate_pct": float(p.get("annual_loss_rate", 0.015)) * 100.0,
            "annual_restoration_ha": 300.0,
            "forest_base_year": int(hist_df["year"].iloc[-1]),
            "forest_historical_data": hist_df.to_dict(orient="records"),
            "forest_evidence_data": ev_df.to_dict(orient="records"),
            "forest_scenario_assumptions": scen_df.to_dict(orient="records"),
        }
    )
    return True


def render_home_command_centre(
    inputs: dict[str, Any],
    result: dict[str, Any] | None,
    execute_workflow_fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    render_top_banner(
        "Command Centre",
        "AI-powered temporal & spatial decision-screening digital twin. Configure a proposal and launch the 11-agent LangGraph pipeline.",
        badge_text="11-AGENT ORCHESTRATION",
    )

    st.info(
        "Research & hackathon prototype: all built-in calculations are transparent screening estimates, "
        "not calibrated engineering, hydraulic, or real forest forecasts."
    )

    is_forestry = "forest" in str(inputs.get("domain", "")).lower() or "deforestation" in str(inputs.get("domain", "")).lower()

    # Preset loader & CSV ingestion
    col_preset, col_upload = st.columns([1.2, 1.0])
    with col_preset:
        st.markdown("#### Quick-Load Scenario Preset")
        preset_choice = st.selectbox(
            "Choose an illustrative preset",
            ["Custom (keep current inputs)"] + list(SAMPLE_PROJECTS.keys()),
            key="home_preset_select",
        )
        b1, b2 = st.columns(2)
        if b1.button("Load Selected Preset", use_container_width=True) and preset_choice != "Custom (keep current inputs)":
            preset = SAMPLE_PROJECTS[preset_choice]
            st.session_state["project_inputs"].update(preset)
            st.success(f"Loaded preset: {preset['project_name']}")
            st.rerun()
        if b2.button("Load Deforestation Test Pack CSVs", use_container_width=True):
            if _load_test_pack_into_session():
                st.success("Loaded all 4 deforestation test pack CSVs!")
                st.rerun()
            else:
                st.warning("Test pack folder not found in data/uploads/deforestation_test_pack.")

    with col_upload:
        st.markdown("#### Optional Evidence Dataset (CSV)")
        if is_forestry:
            up_hist = st.file_uploader("Historical Forest CSV (year, forest_area_ha, ...)", type=["csv"], key="hist_forest_csv")
            if up_hist is not None:
                try:
                    hdf = pd.read_csv(up_hist)
                    val = validate_forest_historical_csv(hdf.to_dict(orient="records"))
                    for w in val["warnings"]:
                        st.warning(w)
                    for e in val["errors"]:
                        st.error(e)
                    if val["valid"]:
                        st.session_state["project_inputs"]["forest_historical_data"] = val["clean_records"]
                        st.session_state["project_inputs"]["historical_forest_area_ha"] = val["clean_records"][0]["forest_area_ha"]
                        st.session_state["project_inputs"]["current_forest_area_ha"] = val["clean_records"][-1]["forest_area_ha"]
                        st.session_state["project_inputs"]["forest_base_year"] = val["clean_records"][-1]["year"]
                        st.success(f"Validated {len(val['clean_records'])} historical forest rows.")
                except Exception as exc:
                    st.error(f"Could not parse historical forest CSV: {exc}")

            up_ev = st.file_uploader("Forest Evidence CSV (evidence_id, indicator, unit, ...)", type=["csv"], key="ev_forest_csv")
            if up_ev is not None:
                try:
                    edf = pd.read_csv(up_ev)
                    val_ev = validate_forest_evidence_csv(edf.to_dict(orient="records"))
                    for w in val_ev["warnings"]:
                        st.warning(w)
                    for e in val_ev["errors"]:
                        st.error(e)
                    if val_ev["valid"]:
                        st.session_state["project_inputs"]["forest_evidence_data"] = val_ev["clean_records"]
                        st.success(f"Validated {len(val_ev['clean_records'])} forest evidence rows.")
                except Exception as exc:
                    st.error(f"Could not parse forest evidence CSV: {exc}")
        else:
            uploaded = st.file_uploader("Upload local measurements or spatial coordinates", type=["csv"], key="home_csv_uploader")
            if uploaded is not None:
                try:
                    df = pd.read_csv(uploaded)
                    st.session_state["project_inputs"]["uploaded_data"] = df.to_dict(orient="records")
                    st.session_state["project_inputs"]["uploaded_columns"] = list(df.columns)
                    st.success(f"Loaded {len(df):,} rows × {len(df.columns)} columns.")
                except Exception as exc:
                    st.error(f"Could not parse CSV file: {exc}")

    st.divider()

    # Core proposal editor (adapts cleanly to Forestry vs. Water/Transport/Urban)
    with st.form("command_centre_form"):
        c1, c2 = st.columns([1.3, 1.0])
        with c1:
            plan = st.text_area(
                "Decision / Project Proposal",
                value=inputs.get("plan", ""),
                height=105,
                help="Describe what is being proposed and its primary objectives.",
            )
        with c2:
            lat = st.number_input("Reference Latitude", value=float(inputs.get("latitude", 30.3753)), format="%.4f")
            lon = st.number_input("Reference Longitude", value=float(inputs.get("longitude", 78.4804)), format="%.4f")

        if is_forestry:
            f1, f2, f3 = st.columns(3)
            with f1:
                hist_forest = st.number_input(
                    "Historical forest area (ha)", min_value=0.0, value=float(inputs.get("historical_forest_area_ha", 100000.0)), step=1000.0
                )
                curr_forest = st.number_input(
                    "Current forest area (ha)", min_value=0.0, value=float(inputs.get("current_forest_area_ha", 76000.0)), step=1000.0
                )
            with f2:
                ann_loss = st.number_input(
                    "Annual forest loss (ha/yr)", min_value=0.0, value=float(inputs.get("annual_forest_loss_ha", 920.0)), step=50.0
                )
                defor_rate = st.number_input(
                    "Annual deforestation rate (%)", min_value=0.0, max_value=100.0, value=float(inputs.get("annual_deforestation_rate_pct", 1.5)), step=0.1
                )
            with f3:
                rest_area = st.number_input(
                    "Annual restoration area (ha/yr)", min_value=0.0, value=float(inputs.get("annual_restoration_ha", 300.0)), step=25.0
                )
                pred_horizon = st.select_slider(
                    "Prediction horizon (years)", options=[5, 10, 20, 30], value=int(inputs.get("horizon_years", 30)) if int(inputs.get("horizon_years", 30)) in [5, 10, 20, 30] else 30
                )
        else:
            a1, a2, a3, a4 = st.columns(4)
            with a1:
                inflow = st.number_input("Annual Inflow (MCM)", min_value=0.0, value=float(inputs.get("annual_inflow_mcm", 1000.0)), step=50.0)
            with a2:
                storage = st.number_input("Proposed Storage (MCM)", min_value=0.0, value=float(inputs.get("proposed_storage_mcm", 300.0)), step=10.0)
            with a3:
                downstream = st.number_input("Baseline Downstream (MCM)", min_value=0.0, value=float(inputs.get("baseline_downstream_mcm", 800.0)), step=25.0)
            with a4:
                release_pct = st.slider("Eco Release Floor (%)", 0, 100, int(inputs.get("environmental_release_pct", 30)))

        submitted = st.form_submit_button("Launch TIME MACHINE Analysis", type="primary", use_container_width=True)

    if submitted:
        updated = dict(st.session_state["project_inputs"])
        updated.update({"plan": plan, "latitude": lat, "longitude": lon})
        if is_forestry:
            updated.update(
                {
                    "historical_forest_area_ha": hist_forest,
                    "current_forest_area_ha": curr_forest,
                    "annual_forest_loss_ha": ann_loss,
                    "annual_deforestation_rate_pct": defor_rate,
                    "annual_restoration_ha": rest_area,
                    "horizon_years": int(pred_horizon),
                }
            )
        else:
            updated.update(
                {
                    "annual_inflow_mcm": inflow,
                    "proposed_storage_mcm": storage,
                    "baseline_downstream_mcm": downstream,
                    "environmental_release_pct": release_pct,
                }
            )
        st.session_state["project_inputs"] = updated
        result = execute_workflow_fn(updated)

    if result:
        st.divider()
        st.markdown(f"### Active Analysis: **{result.get('project_name')}** · `{result.get('location')}`")
        if result.get("warnings"):
            for w in result["warnings"]:
                st.warning(w)

        fp = result.get("forest_projection") or {}
        if fp:
            render_provenance_notice(fp.get("provenance", "SYNTHETIC_BASELINE"))
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card("Historical Forest", f"{fp.get('historical_forest_area_ha', 0):,.0f} ha", "Baseline start")
            with k2:
                render_kpi_card("Current Forest", f"{fp.get('current_forest_area_ha', 0):,.0f} ha", f"Year {fp.get('base_year', 2025)}")
            with k3:
                render_kpi_card("Historical Loss %", f"{fp.get('historical_loss_pct', 0):.2f}%", "Observed / demo decline")
            with k4:
                total_ms = sum(result.get("agent_timings", {}).values())
                render_kpi_card("11-Agent Latency", f"{total_ms:.0f} ms", str(result.get("mode", "Demo Mode")))

            st.plotly_chart(
                build_forest_projection_chart(inputs.get("forest_historical_data"), fp),
                use_container_width=True,
            )
            st.markdown("#### 5, 10, 20, and 30-Year Scenario Milestones (Synthetic Screening)")
            st.dataframe(pd.DataFrame(fp.get("milestones", [])), use_container_width=True, hide_index=True)

        else:
            k1, k2, k3, k4 = st.columns(4)
            with k1:
                render_kpi_card("Domain", str(result.get("domain", "N/A")), f"{result.get('horizon_years', 30)}-yr horizon")
            with k2:
                render_kpi_card("Execution Mode", str(result.get("mode", "Demo Mode")), str(result.get("run_timestamp", "")))
            with k3:
                render_kpi_card("Scenarios Built", str(len(result.get("scenarios", []))), result.get("impacts", {}).get("method", ""))
            with k4:
                total_ms = sum(result.get("agent_timings", {}).values())
                render_kpi_card("Agent Latency", f"{total_ms:.0f} ms", "LangGraph state pipeline")

        left, right = st.columns([1.2, 1.0])
        with left:
            st.markdown("#### Executive Decision Brief")
            st.markdown(result.get("executive_summary", ""))
            st.markdown("#### Key Findings")
            for item in result.get("key_findings", []):
                st.markdown(f"- {item}")
        with right:
            df = pd.DataFrame(result.get("scenarios", []))
            numeric = [c for c in df.columns if c != "scenario" and pd.api.types.is_numeric_dtype(df[c])]
            if not df.empty and numeric:
                fig = build_scenario_bar_chart(result["scenarios"], numeric[0])
                st.plotly_chart(fig, use_container_width=True)

        with st.expander("LangGraph Agent Execution Pipeline & Telemetry", expanded=False):
            c_pipe, c_chart = st.columns([1.2, 1.0])
            with c_pipe:
                render_agent_pipeline(result)
            with c_chart:
                t_fig = build_agent_timing_chart(result.get("agent_timings", {}))
                if t_fig:
                    st.plotly_chart(t_fig, use_container_width=True)
    else:
        st.markdown("#### Agent Pipeline Ready (Standby)")
        render_agent_pipeline(None)
