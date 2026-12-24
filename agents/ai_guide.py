from typing import Any
from backend.llm import generate_assistant_narrative, is_gemini_configured


SUGGESTED_QUESTIONS = [
    "What happens if a dam is constructed in this region?",
    "How could urban expansion affect local water resources?",
    "What are the long-term consequences of deforestation?",
    "Which alternative is more environmentally sustainable and why?",
    "What could change between 2030 and 2060?",
    "What data is missing or uncertain in this assessment?",
]


def explain_current_view(
    question: str,
    location_name: str,
    year: int,
    scenario: str,
    sim_snapshot: dict[str, Any],
    use_llm: bool = True,
) -> dict[str, Any]:
    """
    AI Environmental Guide (backward-compatible helper): explains a simulation snapshot
    in simple educational language, distinguishing observations from modelled scenarios.
    """
    label = sim_snapshot.get("data_label", "MODELLED_SCENARIO")
    level = sim_snapshot.get("reservoir_level_pct", 0.0)
    down = sim_snapshot.get("downstream_flow_mcm", 0.0)
    evap = sim_snapshot.get("evaporation_mcm", 0.0)
    irr = sim_snapshot.get("irrigation_avail_mcm", 0.0)
    stress = sim_snapshot.get("stress_status", "Balanced")

    deterministic = (
        f"**What you are seeing ({location_name}, Year {year} · {scenario}):**\n"
        f"- **Data Category:** `{label}`\n"
        f"- **Reservoir Level:** `{level}%` (`{sim_snapshot.get('storage_mcm', 0)} MCM` stored) | "
        f"**Downstream River Flow:** `{down} MCM/yr` | **Evaporation:** `{evap} MCM/yr`.\n"
        f"- **Irrigation Availability:** `{irr} MCM/yr` | **Status:** `{stress}`.\n\n"
        f"**Why it changed & key assumptions:** Under *{scenario}*, inflow, evaporation, and irrigation "
        f"efficiency assumptions directly drive how much water remains for downstream ecology vs. storage. "
        f"Switching toward **Climate-Resilient Management** improves downstream river health and drought resilience.\n\n"
        f"*Note: Screening calculations and modelled projections explore possibilities under stated assumptions; "
        f"they are not measured future telemetry.*"
    )

    if use_llm and is_gemini_configured():
        text, used_llm = generate_assistant_narrative(
            question or f"Explain what is happening at {location_name} in {year} under {scenario}.",
            f"Location: {location_name}, Year: {year}, Scenario: {scenario}, Label: {label}",
            deterministic,
        )
    else:
        text, used_llm = deterministic, False

    return {"explanation": text, "used_llm": used_llm, "data_label": label}


def answer_environmental_question(
    question: str,
    assessment_state: dict[str, Any] | None = None,
    rag_snippets: list[dict[str, Any]] | None = None,
    use_llm: bool = True,
) -> dict[str, Any]:
    """
    Context-aware Environmental Insights Q&A.
    Uses active assessment state, simulation results, datasets, and ChromaDB snippets.
    Explicitly separates Gemini AI mode from Offline Deterministic Rule-Based Mode.
    """
    q = (question or "").strip()
    ql = q.lower()
    st_data = assessment_state or {}
    rag = rag_snippets or st_data.get("rag_snippets", []) or []
    datasets = st_data.get("datasets", []) or []
    domains = st_data.get("domain_analyses", {}) or {}
    timeline = st_data.get("timeline_series", []) or []
    sol = st_data.get("solution_output", {}) or {}
    ver = st_data.get("verification_output", {}) or {}

    project = st_data.get("project_name", "No active assessment selected")
    location = st_data.get("location", "Unspecified location")
    category = st_data.get("category", "General")

    water_m = (domains.get("water") or {}).get("metrics", {})
    land_m = (domains.get("land_use") or {}).get("metrics", {})
    climate_m = (domains.get("climate") or {}).get("metrics", {})
    forest_m = (domains.get("forestry") or {}).get("metrics", {})
    trans_m = (domains.get("transportation") or {}).get("metrics", {})

    findings: list[str] = []
    sources: list[str] = []

    for d in datasets:
        if d.get("available"):
            sources.append(f"{d['dataset_name']} ({d['source_org']}, {d['period']})")
    for s in rag[:3]:
        sources.append(f"RAG: {s.get('source_name', 'Uploaded Document')} ({s.get('format', 'DOC')})")

    # Build grounded deterministic answer tailored to question intent
    if not st_data:
        det_answer = (
            "No assessment is currently loaded. Run a **New Decision** assessment first so I can "
            "ground answers in your site's water balance, land-use, climate, forestry, and 2030–2060 scenario results.\n\n"
            "**General Environmental Guidance:**\n"
            "- **Dams & River Projects:** Balance upstream storage against dry-season downstream ecological flows (30–42%).\n"
            "- **Urban Expansion:** Increases impervious runoff and water demand; pair with recharge and transit.\n"
            "- **Deforestation:** Causes compounding biodiversity, watershed, and carbon losses over 10–30 years."
        )
        follow_ups = SUGGESTED_QUESTIONS[:3]
    elif any(k in ql for k in ("alternative", "better", "sustainable", "recommend", "option")):
        rec = sol.get("recommended_option", "Sustainable Alternative")
        why = sol.get("why_better", "Balances lower environmental impact with practical feasibility.")
        det_answer = (
            f"### Recommended Sustainable Option for *{project}*\n\n"
            f"{why}\n\n"
            f"**Key Mitigation Steps:**\n" + "\n".join(f"- {m}" for m in st_data.get("mitigations", [])[:3])
        )
        findings = [f"Top-scoring option: {rec}"]
        follow_ups = [
            "What could change between 2030 and 2060?",
            "What data is missing or uncertain in this assessment?",
        ]
    elif any(k in ql for k in ("2030", "2040", "2050", "2060", "future", "change", "timeline")):
        future_rows = [r for r in timeline if r.get("year") in (2030, 2040, 2050, 2060)]
        lines = [
            f"- **{r['year']}:** Business as Usual `{r.get('Business as Usual')}/100` | "
            f"Proposed `{r.get('Proposed Development')}/100` | "
            f"Sustainable `{r.get('Sustainable Alternative')}/100`"
            for r in future_rows
        ]
        det_answer = (
            f"### Projected 2030–2060 Divergence for *{project}*\n\n"
            + ("\n".join(lines) if lines else "Timeline series not yet computed.")
            + "\n\n*Important: These are conditional modelled scenarios based on stated assumptions — not guaranteed predictions.*"
        )
        findings = st_data.get("scenario_output", {}).get("horizon_highlights", [])
        follow_ups = [
            "Which alternative is more environmentally sustainable and why?",
            "How does water stress evolve under this project?",
        ]
    elif any(k in ql for k in ("dam", "water", "river", "urban", "drought")):
        det_answer = (
            f"### Water & Regional Resource Analysis — *{project}*\n\n"
            f"- **Annual Availability (adjusted):** `{water_m.get('annual_availability_mcm', 'N/A')} MCM/yr`\n"
            f"- **Estimated Demand:** `{water_m.get('estimated_demand_mcm', 'N/A')} MCM/yr`\n"
            f"- **Environmental Reserve Floor:** `{water_m.get('env_flow_reserve_mcm', 'N/A')} MCM/yr`\n"
            f"- **Net Balance:** `{water_m.get('net_balance_mcm', 'N/A')} MCM/yr` (`{water_m.get('water_stress_label', 'N/A')}`)\n\n"
            f"{(domains.get('water') or {}).get('plain_explanation', '')}"
        )
        findings = [f"Water stress status: {water_m.get('water_stress_label', 'Unknown')}"]
        follow_ups = [
            "Which alternative is more environmentally sustainable and why?",
            "What could change between 2030 and 2060?",
        ]
    elif any(k in ql for k in ("deforest", "forest", "tree", "biodiversity", "afforest")):
        det_answer = (
            f"### Forestry & Ecological Outlook — *{project}*\n\n"
            f"- **Starting Forest Area:** `{forest_m.get('starting_forest_ha', 'N/A')} ha`\n"
            f"- **30-Year BAU Projection:** `{forest_m.get('bau_30yr_ha', 'N/A')} ha`\n"
            f"- **30-Year Conservation + Restoration:** `{forest_m.get('restoration_30yr_ha', 'N/A')} ha` "
            f"(net difference: `{forest_m.get('net_benefit_ha', 'N/A')} ha`)\n\n"
            f"{(domains.get('forestry') or {}).get('plain_explanation', '')}"
        )
        findings = [f"30-yr restoration vs BAU delta: {forest_m.get('net_benefit_ha', 0):+,.0f} ha"]
        follow_ups = [
            "What data is missing or uncertain in this assessment?",
            "Which alternative is more environmentally sustainable and why?",
        ]
    elif any(k in ql for k in ("missing", "uncertain", "limit", "verify", "quality", "data")):
        missing = ver.get("missing_information", [])
        uncert = ver.get("uncertainty_notes", [])
        det_answer = (
            f"### Data Quality & Verification Audit — *{project}*\n\n"
            f"- **Data Quality Badge:** `{ver.get('data_quality_badge', 'Screening Model')}` "
            f"(Score: `{ver.get('data_quality_score', 'N/A')}/100`)\n\n"
            f"**Missing Information:**\n" + ("\n".join(f"- {m}" for m in missing) if missing else "- None flagged.")
            + "\n\n**Key Uncertainties:**\n" + ("\n".join(f"- {u}" for u in uncert) if uncert else "- Standard screening limits apply.")
        )
        findings = [f"Quality Score: {ver.get('data_quality_score', 'N/A')}/100"]
        follow_ups = [
            "What happens if a dam is constructed in this region?",
            "What could change between 2030 and 2060?",
        ]
    else:
        det_answer = (
            f"### Environmental Intelligence Summary — *{project}* ({category})\n\n"
            f"{st_data.get('executive_summary', '')}\n\n"
            f"- **Location:** {location}\n"
            f"- **Water Balance:** `{water_m.get('net_balance_mcm', 'N/A')} MCM/yr` ({water_m.get('water_stress_label', 'N/A')})\n"
            f"- **Land Footprint:** `{land_m.get('total_footprint_ha', 'N/A')} ha` (degradation score `{land_m.get('degradation_risk_score', 'N/A')}/100`)\n"
            f"- **Climate (NASA POWER):** `{climate_m.get('annual_precipitation_mm', 'Unavailable')} mm/yr`, `{climate_m.get('mean_temperature_c', 'Unavailable')} °C`\n"
            f"- **Transport Estimate:** `{trans_m.get('baseline_emissions_tco2e', 'N/A')} tCO₂e/yr`\n"
            f"- **Recommended Option:** {sol.get('recommended_option', 'Sustainable Alternative')}"
        )
        findings = [
            f"Water stress: {water_m.get('water_stress_label', 'N/A')}",
            f"Recommended option: {sol.get('recommended_option', 'Sustainable Alternative')}",
        ]
        follow_ups = SUGGESTED_QUESTIONS[:3]

    if rag:
        det_answer += "\n\n**Relevant Uploaded Knowledge Base Context:**\n" + "\n".join(
            f"- *[{s.get('source_name', 'Doc')}]* {str(s.get('text', ''))[:220]}..."
            for s in rag[:2]
        )

    context_summary = (
        f"Project: {project} | Category: {category} | Location: {location} | "
        f"Sources: {', '.join(sources) if sources else 'Offline screening only'}"
    )

    used_llm = False
    final_answer = det_answer
    if use_llm and is_gemini_configured():
        final_answer, used_llm = generate_assistant_narrative(q, context_summary, det_answer)

    return {
        "question": q,
        "answer": final_answer,
        "used_llm": used_llm,
        "mode_label": "Gemini AI (Grounded)" if used_llm else "Offline Deterministic Rule-Based Engine",
        "sources": sources,
        "key_findings": findings,
        "suggested_followups": follow_ups,
    }
