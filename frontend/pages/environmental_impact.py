from typing import Any, Callable
import streamlit as st

from frontend.components import render_agent_pipeline, render_top_banner


def render_environmental_impact(
    inputs: dict[str, Any],
    result: dict[str, Any] | None,
    execute_workflow_fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    render_top_banner(
        "Environmental Impact & Agent Audit",
        "Inspect impact findings, mitigation safeguards, data verification checks, and all 10 LangGraph agent logs.",
        badge_text="VERIFICATION & MITIGATION",
    )

    if not result:
        st.info("No 10-agent workflow has been executed yet for the current session.")
        if st.button("Run 10-Agent Analysis Now", type="primary"):
            result = execute_workflow_fn(inputs)
        else:
            return

    tabs = st.tabs(["Mitigations & Alternatives", "Evidence & Verification", "Limitations", "10-Agent Logs", "Web Leads"])

    with tabs[0]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### Recommended Mitigation Measures")
            for m in result.get("mitigations", []):
                st.markdown(f"- {m}")
        with c2:
            st.markdown("#### Strategic Alternatives to Evaluate")
            for a in result.get("alternatives", []):
                st.markdown(f"- {a}")

    with tabs[1]:
        st.markdown("#### Data Quality & Verification Audit")
        for note in result.get("evidence_notes", []):
            st.markdown(f"- {note}")

    with tabs[2]:
        st.markdown("#### Scientific Scope & Limitations")
        for lim in result.get("limitations", []):
            st.warning(lim)

    with tabs[3]:
        render_agent_pipeline(result)
        st.divider()
        for agent_name, payload in result.get("agent_log", {}).items():
            with st.expander(agent_name, expanded=False):
                st.json(payload)

    with tabs[4]:
        web_results = result.get("web_results", [])
        if web_results:
            for item in web_results:
                st.markdown(f"- [{item.get('title', 'Search result')}]({item.get('url', '#')})")
                st.caption(str(item.get("content", ""))[:450])
        else:
            st.info("No Tavily web leads retrieved (offline mode or web search disabled).")
