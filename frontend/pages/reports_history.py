from typing import Any, Callable
import pandas as pd
import streamlit as st

from backend.reports.generator import generate_csv_bytes, generate_pdf_bytes
from frontend.components import render_top_banner


def render_reports_history(
    inputs: dict[str, Any],
    result: dict[str, Any] | None,
    execute_workflow_fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    render_top_banner(
        "Reports & History",
        "Export structured PDF & CSV decision reports and inspect previous simulation runs.",
        badge_text="PDF + CSV EXPORT",
    )

    if not result:
        st.info("Run an analysis first to generate downloadable PDF and CSV reports.")
        if st.button("Generate Report Using Current Inputs", type="primary"):
            result = execute_workflow_fn(inputs)
        else:
            return

    c1, c2 = st.columns(2)
    safe_name = str(result.get("project_name", "time_machine")).lower().replace(" ", "_")

    with c1:
        pdf_bytes = generate_pdf_bytes(result)
        st.download_button(
            label="Download Full Report (PDF)",
            data=pdf_bytes,
            file_name=f"{safe_name}_report.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    with c2:
        csv_bytes = generate_csv_bytes(result)
        st.download_button(
            label="Download Scenario Matrix (CSV)",
            data=csv_bytes,
            file_name=f"{safe_name}_scenarios.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()
    st.markdown("#### Report Preview")
    with st.expander("Executive Summary & Findings", expanded=True):
        st.markdown(result.get("executive_summary", ""))
        for f in result.get("key_findings", []):
            st.markdown(f"- {f}")

    st.divider()
    st.markdown("#### Session Run History")
    history = st.session_state.get("run_history", [])
    if history:
        hist_rows = [
            {
                "timestamp": h.get("run_timestamp", ""),
                "project_name": h.get("project_name", ""),
                "location": h.get("location", ""),
                "domain": h.get("domain", ""),
                "mode": h.get("mode", ""),
                "scenarios": len(h.get("scenarios", [])),
            }
            for h in reversed(history)
        ]
        st.dataframe(pd.DataFrame(hist_rows), use_container_width=True, hide_index=True)
    else:
        st.caption("No historical runs recorded in this session yet.")
