import copy
from typing import Any

from backend.llm import generate_assistant_narrative
from backend.simulation.engine import run_simulation_suite
from backend.tools.data_loader import normalize_inputs


def answer_decision_question(
    question: str,
    project_inputs: dict[str, Any],
    latest_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Context-aware AI Decision Assistant.
    1. Identifies relevant agents and what-if parameter shifts from the question.
    2. Runs deterministic simulations (never lets the LLM invent numbers).
    3. Optionally polishes the narrative with Gemini while preserving exact figures.
    """
    q_lower = (question or "").lower()
    base_inputs = normalize_inputs(project_inputs)
    base_sim = run_simulation_suite(base_inputs)

    modified_inputs = copy.deepcopy(base_inputs)
    what_if_label = "Current Baseline Parameters"
    agents_consulted = ["Planner Agent", "Impact Agent", "Simulation Agent", "Verification Agent"]

    if any(k in q_lower for k in ["reduce", "smaller", "capacity", "reservoir", "storage"]):
        modified_inputs["proposed_storage_mcm"] = round(base_inputs["proposed_storage_mcm"] * 0.60, 1)
        modified_inputs["custom_storage_scale_pct"] = 60
        modified_inputs["custom_release_pct"] = max(40, base_inputs["environmental_release_pct"])
        what_if_label = "What-If: 40% Smaller Reservoir Capacity + 40% Eco-Release Floor"
        agents_consulted.extend(["Alternatives Agent", "Mitigation Agent"])
    elif any(k in q_lower for k in ["rain", "drought", "climate", "inflow", "dry"]):
        modified_inputs["rainfall_change_pct"] = -20.0
        what_if_label = "What-If: -20% Rainfall / Inflow Climate Stress"
        agents_consulted.extend(["Future Agent", "Mitigation Agent"])
    elif any(k in q_lower for k in ["location", "site", "relocat", "another"]):
        what_if_label = "Site & Location Alternative Screening"
        agents_consulted.extend(["Alternatives Agent", "Data Agent", "Verification Agent"])
    elif any(k in q_lower for k in ["sustainab", "best", "which alternative", "compare"]):
        what_if_label = "5-Scenario Sustainability Comparison"
        agents_consulted.extend(["Alternatives Agent", "Future Agent"])
    elif any(k in q_lower for k in ["mitigat", "damage", "reduce environmental", "protect"]):
        what_if_label = "Environmental Mitigation & Safeguard Analysis"
        agents_consulted.extend(["Mitigation Agent", "Verification Agent"])
    else:
        what_if_label = "Full Proposal Impact & Trade-Off Screening"
        agents_consulted.extend(["Alternatives Agent", "Mitigation Agent", "Report Agent"])

    # Deduplicate preserving order
    agents_consulted = list(dict.fromkeys(agents_consulted))
    what_if_sim = run_simulation_suite(modified_inputs)

    # Build deterministic comparison summary
    base_orig = base_sim["scenarios"][0]
    base_sust = base_sim["scenarios"][1]
    what_if_orig = what_if_sim["scenarios"][0]

    lines = [
        f"**Analysis Mode:** {what_if_label}",
        f"**Project:** {base_inputs['project_name']} ({base_inputs['domain']}) — *{base_inputs['location']}*",
        "",
        "### Deterministic Screening Results",
    ]

    if base_inputs["domain"].startswith("Water"):
        lines.extend([
            f"- **Original Proposal (Baseline):** Downstream flow `{base_orig['estimated_downstream_flow_mcm']} MCM/yr`, "
            f"Retained `{base_orig['assumed_retained_volume_mcm']} MCM/yr`, "
            f"Ecosystem continuity `{base_orig['ecosystem_continuity_index']}/100`, "
            f"Illustrative inundation `{base_orig['estimated_inundation_ha']} ha`.",
            f"- **Sustainable Alternative:** Downstream flow `{base_sust['estimated_downstream_flow_mcm']} MCM/yr`, "
            f"Ecosystem continuity `{base_sust['ecosystem_continuity_index']}/100`, "
            f"Inundation `{base_sust['estimated_inundation_ha']} ha` (~{base_sust['illustrative_displaced_pop']:,} affected).",
        ])
        if what_if_inputs_changed := (modified_inputs != base_inputs):
            lines.append(
                f"- **What-If Sensitivity ({what_if_label}):** Downstream flow shifts to "
                f"`{what_if_orig['estimated_downstream_flow_mcm']} MCM/yr`, "
                f"Retained `{what_if_orig['assumed_retained_volume_mcm']} MCM/yr`, "
                f"Ecosystem continuity `{what_if_orig['ecosystem_continuity_index']}/100`."
            )
    elif base_inputs["domain"].startswith(("Transport", "Logistics")):
        lines.extend([
            f"- **Original Proposal:** `{base_orig['estimated_emissions_tonnes_co2e']} tCO₂e/yr` "
            f"(Sustainability score `{base_orig['sustainability_score']}/100`).",
            f"- **Sustainable Alternative:** `{base_sust['estimated_emissions_tonnes_co2e']} tCO₂e/yr` "
            f"(Sustainability score `{base_sust['sustainability_score']}/100`).",
        ])
    else:
        lines.extend([
            f"- **Original Proposal:** Footprint `{base_orig['estimated_footprint_ha']} ha`, "
            f"Sustainability score `{base_orig['sustainability_score']}/100`.",
            f"- **Sustainable Alternative:** Footprint `{base_sust['estimated_footprint_ha']} ha`, "
            f"Sustainability score `{base_sust['sustainability_score']}/100`.",
        ])

    # Mitigation & location recommendations
    mitigations = (latest_state or {}).get("mitigations") or [
        "Enforce minimum environmental flow or low-emission thresholds.",
        "Evaluate alternative sites/alignments with lower habitat fragmentation and displacement.",
        "Pair infrastructure with demand-side management and nature-based buffers.",
    ]
    lines.extend(["", "### Recommended Actions & Safeguards"])
    for m in mitigations[:3]:
        lines.append(f"- {m}")

    deterministic_text = "\n".join(lines)

    context_summary = (
        f"Project: {base_inputs['project_name']}, Location: {base_inputs['location']}, "
        f"Domain: {base_inputs['domain']}, Horizon: {base_inputs['horizon_years']} years."
    )

    if base_inputs.get("use_llm", True):
        final_text, used_llm = generate_assistant_narrative(question, context_summary, deterministic_text)
    else:
        final_text, used_llm = deterministic_text, False

    assumptions = [
        f"Screening method: {what_if_sim['method']}.",
        f"Horizon: {base_inputs['horizon_years']} years | Rainfall sensitivity: {modified_inputs['rainfall_change_pct']:+.0f}%.",
        "All numbers are deterministic screening estimates, not calibrated engineering forecasts.",
    ]
    sources = [
        "User-entered project parameters & assumptions",
        "Deterministic screening engine (backend/simulation/engine.py)",
    ]
    if latest_state and latest_state.get("web_results"):
        sources.append(f"Tavily web leads ({len(latest_state['web_results'])} retrieved)")
    if latest_state and latest_state.get("data_profile", {}).get("has_data"):
        sources.append(f"Uploaded CSV ({latest_state['data_profile']['row_count']} rows)")

    return {
        "question": question,
        "what_if_label": what_if_label,
        "answer": final_text,
        "used_llm": used_llm,
        "agents_consulted": agents_consulted,
        "comparison_rows": what_if_sim["scenarios"],
        "assumptions": assumptions,
        "sources": sources,
    }
