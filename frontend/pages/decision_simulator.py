from typing import Any, Callable
import pandas as pd
import streamlit as st

from backend.data_sources.maharashtra_locations import MAHARASHTRA_LOCATIONS, get_location_profile
from backend.simulation.scenario_engine import run_four_scenario_comparison
from backend.tools.data_loader import validate_forest_historical_csv
from frontend.components import render_top_banner
from frontend.pages.home_page import PROJECT_TYPES
from visualizations.charts import build_forest_projection_chart, build_scenario_bar_chart


def render_decision_simulator(
    inputs: dict[str, Any],
    execute_workflow_fn: Callable[[dict[str, Any]], dict[str, Any]],
    navigate_fn: Callable[[str], None],
) -> None:
    render_top_banner(
        "Decision Simulator",
        "Describe what you want to build or change, and compare 4 scenarios side-by-side.",
        badge_text="WHAT-IF SIMULATOR",
    )

    loc_keys = list(MAHARASHTRA_LOCATIONS.keys())
    cur_loc = inputs.get("maharashtra_location", loc_keys[0])
    loc_idx = loc_keys.index(cur_loc) if cur_loc in loc_keys else 0

    cur_pt = inputs.get("project_type_choice", PROJECT_TYPES[0])
    pt_idx = PROJECT_TYPES.index(cur_pt) if cur_pt in PROJECT_TYPES else 0

    with st.form("simple_decision_form"):
        c1, c2 = st.columns(2)
        with c1:
            project_type = st.selectbox("1. What do you want to build or change?", PROJECT_TYPES, index=pt_idx)
            location_key = st.selectbox("2. Where do you want to build it? (Maharashtra)", loc_keys, index=loc_idx)
        with c2:
            objective = st.text_area(
                "3. What is the objective?",
                value=inputs.get("plan", "Supply irrigation, drinking water, and clean energy while protecting downstream communities."),
                height=108,
            )
            horizon = st.select_slider(
                "4. What is the expected time horizon (years)?",
                options=[5, 10, 20, 30, 50],
                value=int(inputs.get("horizon_years", 30)) if int(inputs.get("horizon_years", 30)) in [5, 10, 20, 30, 50] else 30,
            )

        with st.expander("Adjust Assumptions (Optional)", expanded=False):
            is_forest = "deforest" in project_type.lower() or "forest" in project_type.lower()
            if is_forest:
                f1, f2, f3 = st.columns(3)
                hist_f = f1.number_input("Historical forest (ha)", min_value=0.0, value=float(inputs.get("historical_forest_area_ha", 100000.0)), step=1000.0)
                curr_f = f2.number_input("Current forest (ha)", min_value=0.0, value=float(inputs.get("current_forest_area_ha", 76000.0)), step=1000.0)
                rate_f = f3.number_input("Annual loss rate (%)", min_value=0.0, max_value=100.0, value=float(inputs.get("annual_deforestation_rate_pct", 1.5)), step=0.1)
                rest_f = st.number_input("Annual restoration (ha/yr)", min_value=0.0, value=float(inputs.get("annual_restoration_ha", 300.0)), step=25.0)
            else:
                a1, a2, a3 = st.columns(3)
                inflow = a1.number_input("Annual inflow (million m³)", min_value=0.0, value=float(inputs.get("annual_inflow_mcm", 2170.0)), step=50.0)
                storage = a2.number_input("Proposed storage (million m³)", min_value=0.0, value=float(inputs.get("proposed_storage_mcm", 1020.0)), step=50.0)
                release_pct = a3.slider("Minimum river release (%)", 0, 100, int(inputs.get("environmental_release_pct", 30)))
                rain_delta = st.slider("Climate / rainfall sensitivity (%)", -35, 25, int(inputs.get("rainfall_change_pct", 0)))

        b1, b2 = st.columns(2)
        preview_btn = b1.form_submit_button("Preview 4-Scenario Comparison", use_container_width=True)
        run_full_btn = b2.form_submit_button("Run Full Analysis & View Results", type="primary", use_container_width=True)

    # Optional CSV upload outside form
    uploaded = st.file_uploader("Upload local measurements CSV (optional)", type=["csv"], key="sim_csv_upload")
    if uploaded is not None:
        try:
            df_up = pd.read_csv(uploaded)
            st.session_state["project_inputs"]["uploaded_data"] = df_up.to_dict(orient="records")
            st.session_state["project_inputs"]["uploaded_columns"] = list(df_up.columns)
            if {"year", "forest_area_ha"}.issubset(set(df_up.columns)):
                val = validate_forest_historical_csv(df_up.to_dict(orient="records"))
                if val["valid"]:
                    st.session_state["project_inputs"]["forest_historical_data"] = val["clean_records"]
            st.success(f"Loaded {len(df_up):,} rows from {uploaded.name}.")
        except Exception as exc:
            st.error(f"Could not read CSV: {exc}")

    if preview_btn or run_full_btn:
        loc_profile = get_location_profile(location_key)
        updated = dict(st.session_state["project_inputs"])
        updated.update(
            {
                "project_type_choice": project_type,
                "maharashtra_location": location_key,
                "project_name": f"{project_type} — {loc_profile['location_name']}",
                "location": f"{loc_profile['location_name']}, {loc_profile['district']}, Maharashtra",
                "latitude": loc_profile["latitude"],
                "longitude": loc_profile["longitude"],
                "plan": objective,
                "horizon_years": int(horizon),
            }
        )
        if "deforest" in project_type.lower() or "forest" in project_type.lower():
            updated.update(
                {
                    "historical_forest_area_ha": hist_f,
                    "current_forest_area_ha": curr_f,
                    "annual_deforestation_rate_pct": rate_f,
                    "annual_restoration_ha": rest_f,
                }
            )
        else:
            updated.update(
                {
                    "annual_inflow_mcm": inflow,
                    "proposed_storage_mcm": storage,
                    "baseline_downstream_mcm": loc_profile["default_downstream_mcm"],
                    "environmental_release_pct": release_pct,
                    "rainfall_change_pct": float(rain_delta),
                }
            )
        st.session_state["project_inputs"] = updated
        if run_full_btn:
            execute_workflow_fn(updated)
            navigate_fn("Results")
            return

    sim = run_four_scenario_comparison(st.session_state["project_inputs"])
    st.markdown("### Scenario Comparison Preview")
    if sim.get("forest_projection"):
        st.plotly_chart(
            build_forest_projection_chart(st.session_state["project_inputs"].get("forest_historical_data"), sim["forest_projection"]),
            use_container_width=True,
        )

    df = pd.DataFrame(sim["scenarios"])
    st.dataframe(df, use_container_width=True, hide_index=True)
    numeric = [c for c in df.columns if c != "scenario" and pd.api.types.is_numeric_dtype(df[c])]
    if numeric:
        metric = st.selectbox("Select Indicator to Compare", numeric)
        st.plotly_chart(build_scenario_bar_chart(sim["scenarios"], metric), use_container_width=True)
