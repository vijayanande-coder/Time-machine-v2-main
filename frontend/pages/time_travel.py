from typing import Any
import streamlit as st

from backend.data.temporal_baselines import ERAS, FUTURE_PATHWAYS, build_temporal_snapshot, build_timeline_series
from frontend.components import render_kpi_card, render_provenance_notice, render_top_banner
from visualizations.charts import build_timeline_chart


def render_time_travel(inputs: dict[str, Any]) -> None:
    render_top_banner(
        "Time Travel Experience",
        "Navigate across Past (1950–2015), Present (2020–2026), and Future (2030–2075) conditions and compare any two eras.",
        badge_text="TEMPORAL DIGITAL TWIN",
    )

    era_choice = st.radio(
        "Select Temporal Mode",
        ["PAST", "PRESENT", "FUTURE"],
        horizontal=True,
        format_func=lambda k: f"{k} — {ERAS[k]['label']}",
    )

    col_ctrl1, col_ctrl2 = st.columns([1.2, 1.0])
    with col_ctrl1:
        selected_year = st.select_slider(
            "Interactive Timeline (1950–2075)",
            options=[1950, 1970, 1990, 2005, 2015, 2020, 2024, 2026, 2030, 2040, 2050, 2065, 2075],
            value=1990 if era_choice == "PAST" else (2026 if era_choice == "PRESENT" else 2050),
        )
    with col_ctrl2:
        pathway = st.selectbox(
            "Future Development / Climate Pathway",
            list(FUTURE_PATHWAYS.keys()),
            index=1,
            help="Applies to Future years (2030–2075).",
        )

    snapshot = build_temporal_snapshot(inputs, selected_year, pathway=pathway)
    render_provenance_notice(snapshot["provenance"])
    st.markdown(f"> {snapshot['narrative']}")

    m = snapshot["metrics"]
    is_forestry = "forest" in str(inputs.get("domain", "")).lower() or "deforestation" in str(inputs.get("domain", "")).lower()
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        if is_forestry:
            render_kpi_card("Forest Area", f"{m['forest_area_ha']:,.0f} ha", f"Year {selected_year}")
        else:
            render_kpi_card("River Flow", f"{m['river_flow_mcm']} MCM", f"Year {selected_year}")
    with k2:
        render_kpi_card("Forest Cover", f"{m['forest_cover_pct']}%", snapshot["era"])
    with k3:
        render_kpi_card("Population", f"{m['population']:,}", "Corridor estimate")
    with k4:
        render_kpi_card("Emissions", f"{m['emissions_tco2e']} t", "CO₂e / year")
    with k5:
        render_kpi_card("Water Quality", f"{m['water_quality_index']}/100", "Illustrative index")

    st.markdown("#### Era Conditions Breakdown")
    cond = snapshot["conditions"]
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"- **Geographical:** {cond['geographical']}")
        st.markdown(f"- **Land Cover & Forests:** {cond['land_cover']}")
        st.markdown(f"- **River & Water Bodies:** {cond['river']}")
    with c2:
        st.markdown(f"- **Population & Settlements:** {cond['population']}")
        st.markdown(f"- **Environmental Records:** {cond['environmental']}")

    # Interactive timeline chart
    series = build_timeline_series(inputs, pathway=pathway)
    metric_choice = st.selectbox(
        "Timeline Indicator",
        ["forest_area_ha", "river_flow_mcm", "forest_cover_pct", "population", "emissions_tco2e", "water_quality_index"],
        index=0 if is_forestry else 1,
        format_func=lambda s: s.replace("_", " ").title(),
    )
    fig = build_timeline_chart(series, metric_choice, selected_year)
    st.plotly_chart(fig, use_container_width=True)

    # Compare two time periods side-by-side
    st.divider()
    st.markdown("#### Compare Two Time Periods")
    all_years = [1950, 1970, 1990, 2005, 2015, 2020, 2024, 2026, 2030, 2040, 2050, 2065, 2075]
    p1_col, p2_col = st.columns(2)
    with p1_col:
        year_a = st.selectbox("Period A", all_years, index=2)
    with p2_col:
        year_b = st.selectbox("Period B", all_years, index=10)

    snap_a = build_temporal_snapshot(inputs, year_a, pathway=pathway)
    snap_b = build_temporal_snapshot(inputs, year_b, pathway=pathway)

    ca, cb, cc = st.columns(3)
    with ca:
        delta_flow = snap_b["metrics"]["river_flow_mcm"] - snap_a["metrics"]["river_flow_mcm"]
        st.metric(f"River Flow ({year_a} → {year_b})", f"{snap_b['metrics']['river_flow_mcm']} MCM", f"{delta_flow:+.1f} MCM")
    with cb:
        delta_for = snap_b["metrics"]["forest_cover_pct"] - snap_a["metrics"]["forest_cover_pct"]
        st.metric(f"Forest Cover ({year_a} → {year_b})", f"{snap_b['metrics']['forest_cover_pct']}%", f"{delta_for:+.1f}%")
    with cc:
        delta_pop = snap_b["metrics"]["population"] - snap_a["metrics"]["population"]
        st.metric(f"Population ({year_a} → {year_b})", f"{snap_b['metrics']['population']:,}", f"{delta_pop:+,}")
