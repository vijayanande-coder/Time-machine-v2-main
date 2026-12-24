from typing import Any, Callable
import streamlit as st

from backend.data_sources.location_images import fetch_location_image
from backend.data_sources.maharashtra_locations import MAHARASHTRA_LOCATIONS, get_location_profile
from frontend.components import render_location_photo_card, render_top_banner

PROJECT_TYPES = [
    "Dam construction",
    "Road construction",
    "Urbanisation",
    "Deforestation",
    "Industrial development",
    "Transport development",
    "Renewable energy",
    "Other user-defined project",
]


def render_home_page(
    inputs: dict[str, Any],
    execute_workflow_fn: Callable[[dict[str, Any]], dict[str, Any]],
    navigate_fn: Callable[[str], None],
) -> None:
    render_top_banner(
        "🌍 TIME MACHINE — Maharashtra Digital Twin",
        "Travel through a real place across Past, Present, and Future — and see how today's decisions shape tomorrow.",
        badge_text="MAHARASHTRA PILOT",
    )

    st.markdown(
        "**Journey:** `1. Select Location` → `2. Explore Time` → `3. Enter Decision` → `4. See Consequences` → `5. Discover Solutions`"
    )

    left, right = st.columns([1.25, 1.0])

    with left:
        st.markdown("### 1. Select a Location in Maharashtra")
        loc_keys = list(MAHARASHTRA_LOCATIONS.keys())
        current_loc = inputs.get("maharashtra_location", loc_keys[0])
        idx_loc = loc_keys.index(current_loc) if current_loc in loc_keys else 0

        selected_loc = st.selectbox(
            "Pilot Location (Godavari Basin first, plus Krishna & Tapi)",
            loc_keys,
            index=idx_loc,
        )
        loc_profile = get_location_profile(selected_loc)
        st.caption(f"*{loc_profile['summary']}*")

        st.markdown("### 2. Choose a Project Type")
        current_pt = inputs.get("project_type_choice", PROJECT_TYPES[0])
        idx_pt = PROJECT_TYPES.index(current_pt) if current_pt in PROJECT_TYPES else 0
        selected_pt = st.selectbox("What are you planning?", PROJECT_TYPES, index=idx_pt)

        # Update inputs when selection changes
        if selected_loc != inputs.get("maharashtra_location") or selected_pt != inputs.get("project_type_choice"):
            inputs["maharashtra_location"] = selected_loc
            inputs["location"] = f"{loc_profile['location_name']}, {loc_profile['district']}, Maharashtra"
            inputs["latitude"] = loc_profile["latitude"]
            inputs["longitude"] = loc_profile["longitude"]
            inputs["annual_inflow_mcm"] = loc_profile["default_inflow_mcm"]
            inputs["proposed_storage_mcm"] = loc_profile["default_storage_mcm"]
            inputs["baseline_downstream_mcm"] = loc_profile["default_downstream_mcm"]
            inputs["land_area_ha"] = loc_profile["default_land_ha"]
            inputs["affected_population"] = loc_profile["default_pop"]
            inputs["project_type_choice"] = selected_pt
            inputs["project_name"] = f"{selected_pt} near {loc_profile['location_name']}"
            st.session_state["project_inputs"] = inputs

        st.markdown("### 3. Explore or Analyse")
        b1, b2, b3 = st.columns(3)
        if b1.button("Explore Past, Present & Future", use_container_width=True):
            navigate_fn("Time Travel")
        if b2.button("Explore in 3D", use_container_width=True):
            navigate_fn("Explore in 3D")
        if b3.button("Simulate a Decision", use_container_width=True):
            navigate_fn("Decision Simulator")

        if st.button("Run Quick Analysis for This Location", type="primary", use_container_width=True):
            execute_workflow_fn(st.session_state["project_inputs"])
            navigate_fn("Results")

    with right:
        st.markdown("### Real Location View")
        img_info = fetch_location_image(loc_profile["wiki_title"], loc_profile["location_name"])
        render_location_photo_card(loc_profile, img_info)

    history = st.session_state.get("run_history", [])
    if history:
        st.divider()
        st.markdown("### Recent Analyses")
        for item in reversed(history[-3:]):
            st.markdown(
                f"- **{item.get('project_name')}** · {item.get('location')} · "
                f"`{item.get('run_timestamp', '')}` ({item.get('mode', '')})"
            )
