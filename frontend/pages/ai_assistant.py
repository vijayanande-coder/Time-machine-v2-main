from typing import Any
import pandas as pd
import streamlit as st

from backend.assistant import answer_decision_question
from frontend.components import render_top_banner

SUGGESTED_PROMPTS = [
    "What happens if we construct this dam?",
    "What if we reduce reservoir capacity?",
    "What if rainfall decreases?",
    "What if we select another location?",
    "Which alternative is more sustainable?",
    "How can we reduce environmental damage?",
]


def render_ai_assistant(inputs: dict[str, Any], result: dict[str, Any] | None) -> None:
    render_top_banner(
        "AI Decision Assistant",
        "Ask natural-language What-If questions. The assistant runs deterministic simulations and cites assumptions—never inventing numbers.",
        badge_text="CONTEXT-AWARE ASSISTANT",
    )

    if "assistant_history" not in st.session_state:
        st.session_state["assistant_history"] = []

    st.markdown("#### Quick Hackathon Prompts")
    cols = st.columns(3)
    clicked_prompt = None
    for idx, prompt_text in enumerate(SUGGESTED_PROMPTS):
        if cols[idx % 3].button(prompt_text, key=f"chip_{idx}", use_container_width=True):
            clicked_prompt = prompt_text

    user_q = st.chat_input("Ask a question about your project, scenarios, climate stress, or mitigations...")
    active_question = clicked_prompt or user_q

    if active_question:
        with st.spinner("Consulting agents & running deterministic what-if simulation..."):
            reply = answer_decision_question(active_question, inputs, latest_state=result)
            st.session_state["assistant_history"].append(reply)

    for entry in reversed(st.session_state["assistant_history"]):
        with st.chat_message("user"):
            st.write(entry["question"])
        with st.chat_message("assistant"):
            mode_tag = "Gemini + Deterministic Engine" if entry["used_llm"] else "Deterministic Engine (Demo Mode)"
            st.caption(f"Mode: **{mode_tag}** · Agents consulted: {', '.join(entry['agents_consulted'])}")
            st.markdown(entry["answer"])
            with st.expander("Supporting Scenarios, Assumptions & Sources", expanded=False):
                st.dataframe(pd.DataFrame(entry["comparison_rows"]), use_container_width=True, hide_index=True)
                st.markdown("**Assumptions:**")
                for a in entry["assumptions"]:
                    st.markdown(f"- {a}")
                st.markdown("**Sources:**")
                for s in entry["sources"]:
                    st.markdown(f"- {s}")
