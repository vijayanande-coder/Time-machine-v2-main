import time
from typing import Any

from backend.data.temporal_baselines import build_temporal_snapshot
from backend.llm import generate_explanation


def future_explorer_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    STAGE 3 — FUTURE EXPLORER
    Builds Past/Present/Future context, plain-language citizen outcomes
    (What We Found, What Could Change, What Can Be Done, How Certain Are We?),
    and mitigation recommendations.
    """
    t0 = time.perf_counter()
    i = state["inputs"]
    loc = state.get("location_profile", {})
    horizon = int(i.get("horizon_years", 30))
    target_year = 2026 + horizon

    past_snap = build_temporal_snapshot(i, 1995)
    present_snap = build_temporal_snapshot(i, 2026)
    future_bau = build_temporal_snapshot(i, target_year, pathway="Original Proposal (Business-as-Usual)")
    future_sust = build_temporal_snapshot(i, target_year, pathway="Sustainable Development Pathway")

    temporal_context = {
        "past": past_snap,
        "present": present_snap,
        "future_bau": future_bau,
        "future_sustainable": future_sust,
    }

    pt = str(i.get("project_type_choice", "Dam construction")).lower()
    if "dam" in pt or "water" in pt:
        mitigations = [
            "Maintain a guaranteed minimum environmental flow (35–42%+) so downstream rivers and farmers are protected.",
            "Consider a smaller, reduced-impact reservoir paired with watershed recharge and drip-irrigation efficiency.",
            "Include fish-passage corridors, sediment-management gates, and fair community resettlement plans.",
        ]
    elif "deforest" in pt or "forest" in pt:
        mitigations = [
            "Protect core forest zones and pair conservation with native-species restoration on degraded land.",
            "Support community-led forest stewardship and agroforestry buffer zones.",
        ]
    else:
        mitigations = [
            "Avoid sensitive rivers, wetlands, and fertile farmland when choosing the final project site.",
            "Adopt cleaner technology, green buffers, and demand-management measures to shrink the project footprint.",
        ]

    what_we_found = (
        f"We analysed **{i.get('project_name')}** at **{loc.get('location_name', i.get('location'))}** "
        f"({loc.get('district', 'Maharashtra')}, {loc.get('basin', '')}). "
        f"Reference baseline inputs were combined with live Maharashtra portal checks and "
        f"{'your uploaded CSV dataset' if state.get('data_profile', {}).get('has_data') else 'reference pilot parameters'}."
    )

    findings = [
        f"Location: {loc.get('location_name', i.get('location'))} ({loc.get('river', '')}).",
        f"Project type: {i.get('project_type_choice', i.get('domain'))} over a {horizon}-year horizon.",
        f"Screening method: {state.get('impacts', {}).get('method', 'scenario comparison')}.",
    ]

    summary = what_we_found
    if i.get("use_llm"):
        summary = generate_explanation(i, state.get("scenarios", []), findings, what_we_found)

    limitations = list(state.get("uncertainties", []))
    evidence_notes = list(state.get("data_quality", []))

    timings = dict(state.get("stage_timings", {}))
    timings["Future Explorer"] = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "temporal_context": temporal_context,
        "mitigations": mitigations,
        "executive_summary": summary,
        "what_we_found": what_we_found,
        "key_findings": findings,
        "limitations": limitations,
        "evidence_notes": evidence_notes,
        "stage_timings": timings,
    }
