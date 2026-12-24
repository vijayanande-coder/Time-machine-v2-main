import time
from typing import Any

from backend.simulation.scenario_engine import run_four_scenario_comparison


def impact_analyser_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    STAGE 2 — IMPACT ANALYSER
    Understands the proposed project, runs the domain simulation across 4 clear
    scenarios, and identifies environmental consequences, uncertainties, and data gaps.
    """
    t0 = time.perf_counter()
    inputs = state["inputs"]
    sim = run_four_scenario_comparison(inputs)

    details = sim["scenario_details"]
    orig = details[1] if len(details) > 1 else details[0]
    sust = details[2] if len(details) > 2 else details[0]

    consequences = [
        f"**Proposed project impact:** {orig.get('environmental_consequences', 'Screening assessment completed.')}",
        f"**Community & livelihood note:** {orig.get('social_economic', 'Requires local socioeconomic survey.')}",
        f"**Sustainable alternative comparison:** {sust.get('environmental_consequences', '')}",
    ]

    uncertainties = [
        orig.get("uncertainty", "Built-in calculations are screening estimates, not calibrated engineering models."),
        "Live government hydrological/weather telemetry requires portal export or registered API credentials.",
        "Local ecological flow requirements, biodiversity, and resettlement costs must be verified on-site.",
    ]

    timings = dict(state.get("stage_timings", {}))
    timings["Impact Analyser"] = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "impacts": {"method": sim["method"], "rows": sim["scenarios"]},
        "scenarios": sim["scenarios"],
        "scenario_details": details,
        "forest_projection": sim.get("forest_projection") or {},
        "consequences": consequences,
        "uncertainties": uncertainties,
        "stage_timings": timings,
    }
