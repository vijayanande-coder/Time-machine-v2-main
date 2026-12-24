from typing import Any
import streamlit as st

from frontend.components import render_provenance_notice, render_top_banner
from visualizations.engine_adapter import CesiumJSAdapterSpec, PyDeckAdapter, ThreeJSAdapterSpec
from visualizations.world_explorer import (
    build_plotly_3d_terrain,
    build_pydeck_deck,
    build_spatial_scene_data,
)


def render_world_explorer(inputs: dict[str, Any]) -> None:
    render_top_banner(
        "3D World Explorer",
        "Interactive PyDeck geospatial digital twin & Plotly 3D valley terrain with scenario before-and-after comparison.",
        badge_text="PYDECK + PLOTLY 3D",
    )

    is_forestry = "forest" in str(inputs.get("domain", "")).lower() or "deforestation" in str(inputs.get("domain", "")).lower()
    scenario_options = (
        [
            "Business as usual",
            "Conservation",
            "Conservation + restoration",
            "Pre-Project Past (1990)",
        ]
        if is_forestry
        else [
            "Original Proposal",
            "Sustainable Alternative",
            "Reduced-Impact Alternative",
            "No-Project Baseline",
            "Pre-Project Past (1990)",
        ]
    )

    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        scenario_mode = st.selectbox(
            "Scenario / Temporal State to Visualise",
            scenario_options,
        )
    with c2:
        compare_mode = st.checkbox("Side-by-side Before / After 3D Terrain Comparison", value=False)

    # Layer toggles
    t1, t2, t3, t4, t5 = st.columns(5)
    show_layers = {
        "terrain": t1.checkbox("Terrain", value=True),
        "rivers": t2.checkbox("Rivers", value=True),
        "forests": t3.checkbox("Forests", value=True),
        "reservoir": t4.checkbox("Reservoir / Footprint", value=True),
        "markers": t5.checkbox("Infrastructure & Towns", value=True),
    }

    uploaded_records = inputs.get("uploaded_data", [])
    scene_data = build_spatial_scene_data(inputs, scenario_mode=scenario_mode, uploaded_records=uploaded_records)
    render_provenance_notice(scene_data["provenance"])
    st.caption(
        "Illustrative geospatial geometry is anchored to your reference coordinates. "
        "Upload a CSV with `lat` / `lon` columns in the Command Centre to overlay real site points."
    )

    # PyDeck interactive 3D map
    try:
        deck = build_pydeck_deck(scene_data, show_layers=show_layers)
        st.pydeck_chart(deck, use_container_width=True)
    except Exception as exc:
        st.warning(f"PyDeck map rendering fell back to 3D terrain view ({exc}).")

    # Plotly 3D terrain surface
    if compare_mode:
        left, right = st.columns(2)
        with left:
            st.plotly_chart(build_plotly_3d_terrain(inputs, "No-Project Baseline"), use_container_width=True)
        with right:
            st.plotly_chart(build_plotly_3d_terrain(inputs, scenario_mode), use_container_width=True)
    else:
        st.plotly_chart(build_plotly_3d_terrain(inputs, scenario_mode), use_container_width=True)

    with st.expander("Future-Compatible 3D Engine Architecture (CesiumJS / Three.js Specs)", expanded=False):
        engine_choice = st.radio("Inspect Scene Adapter Output", ["PyDeck", "CesiumJS Spec", "Three.js Spec"], horizontal=True)
        if engine_choice == "PyDeck":
            st.json(PyDeckAdapter().export_scene_spec(scene_data))
        elif engine_choice == "CesiumJS Spec":
            st.json(CesiumJSAdapterSpec().export_scene_spec(scene_data))
        else:
            st.json(ThreeJSAdapterSpec().export_scene_spec(scene_data))
