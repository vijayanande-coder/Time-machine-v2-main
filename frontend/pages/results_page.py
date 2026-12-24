from typing import Any, Callable
import pandas as pd
import streamlit as st

from backend.reports.generator import generate_csv_bytes, generate_pdf_bytes
from frontend.components import render_location_photo_card, render_top_banner
from visualizations.charts import build_forest_projection_chart, build_scenario_bar_chart


def render_results_page(
    inputs: dict[str, Any],
    result: dict[str, Any] | None,
    execute_workflow_fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    render_top_banner(
        "Results & Recommendations",
        "Plain-language summary of what we found, what could change, scenario comparisons, solutions, and certainty.",
        badge_text="CLEAR OUTCOMES",
    )

    if not result:
        st.info("No analysis has been run yet. Click below to analyse the current Maharashtra location and decision.")
        if st.button("Run Analysis Now", type="primary"):
            result = execute_workflow_fn(inputs)
        else:
            return

    loc_profile = result.get("location_profile", {})
    img_info = result.get("location_image", {})

    # A. WHAT WE FOUND
    st.markdown("## A. What We Found")
    c_txt, c_img = st.columns([1.35, 1.0])
    with c_txt:
        st.markdown(result.get("executive_summary", result.get("what_we_found", "")))
        with st.expander("Data Sources & Observation Timestamps", expanded=False):
            for ds in result.get("data_sources", []):
                st.markdown(f"- **{ds['source']}** · Status: `{ds['status']}` · Checked: `{ds['timestamp']}`")
                if ds.get("note"):
                    st.caption(ds["note"])
                for sub in ds.get("details", []):
                    st.caption(f"  - [{sub['source']}]({sub['url']}): `{sub['status']}` — {sub['note']}")
    with c_img:
        if loc_profile:
            render_location_photo_card(loc_profile, img_info)

    st.divider()

    # B. WHAT COULD CHANGE
    st.markdown("## B. What Could Change")
    for item in result.get("consequences", []):
        st.markdown(f"- {item}")

    st.divider()

    # C. SCENARIO COMPARISON
    st.markdown("## C. Scenario Comparison")
    fp = result.get("forest_projection") or {}
    if fp:
        st.plotly_chart(
            build_forest_projection_chart(inputs.get("forest_historical_data"), fp),
            use_container_width=True,
        )

    df = pd.DataFrame(result.get("scenarios", []))
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
        numeric = [c for c in df.columns if c != "scenario" and pd.api.types.is_numeric_dtype(df[c])]
        if numeric:
            metric = st.selectbox("Compare Indicator", numeric)
            st.plotly_chart(build_scenario_bar_chart(result["scenarios"], metric), use_container_width=True)

    st.divider()

    # D. WHAT CAN BE DONE
    st.markdown("## D. What Can Be Done (Practical Solutions)")
    for m in result.get("mitigations", []):
        st.success(m)

    st.divider()

    # E. HOW CERTAIN ARE WE?
    st.markdown("## E. How Certain Are We?")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Verified vs. Modelled & Assumed**")
        st.markdown("- **Verified Location Metadata:** Coordinates, district, river/basin, and Wikimedia photograph (when online).")
        st.markdown("- **Modelled Estimates:** Scenario numbers are screening calculations based on your inputs, not calibrated engineering models.")
        for note in result.get("evidence_notes", []):
            st.markdown(f"- {note}")
    with c2:
        st.markdown("**Missing Data & Important Uncertainties**")
        for u in result.get("uncertainties", result.get("limitations", [])):
            st.warning(u)

    st.divider()
    st.markdown("### Download Report")
    d1, d2 = st.columns(2)
    safe_name = str(result.get("project_name", "time_machine")).lower().replace(" ", "_")[:40]
    with d1:
        st.download_button(
            "Download Full Report (PDF)",
            data=generate_pdf_bytes(result),
            file_name=f"{safe_name}_report.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "Download Scenario Table (CSV)",
            data=generate_csv_bytes(result),
            file_name=f"{safe_name}_scenarios.csv",
            mime="text/csv",
            use_container_width=True,
        )
