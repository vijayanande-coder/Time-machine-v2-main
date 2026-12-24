from typing import Any
from agents.schemas import ScenarioOutput
from simulation.environmental_model import build_past_present_future_series


def scenario_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    Agent 3: Future Scenario Agent
    Generates modelled 2030, 2040, 2050, and 2060 scenarios comparing
    Business as Usual, Proposed Development, Modified Proposal, and Sustainable Alternative.
    """
    inp = state["inputs"]
    sim_result = state["sim_result"]
    rain_shift = float(inp.get("rainfall_change_pct", 0.0) or 0.0)
    demand_drift = float(inp.get("demand_growth_pct", 0.0) or 0.0)

    series = build_past_present_future_series(
        inp, sim_result, rainfall_shift_pct=rain_shift, demand_growth_pct=demand_drift
    )

    f_2030 = next((r for r in series if r["year"] == 2030), series[-1])
    f_2060 = next((r for r in series if r["year"] == 2060), series[-1])
    delta_2060 = round(f_2060["Sustainable Alternative"] - f_2060["Proposed Development"], 1)

    highlights = [
        f"2030 early divergence: Proposed Development {f_2030['Proposed Development']}/100 vs. Sustainable Alternative {f_2030['Sustainable Alternative']}/100.",
        f"2060 long-term gap: {delta_2060:+.1f} sustainability index points in favor of the Sustainable Alternative.",
        "All 2030–2060 outputs are conditional modelled scenarios under explicit assumptions — not guaranteed predictions.",
    ]

    assumptions_used = [
        f"Rainfall sensitivity shift: {rain_shift:+.0f}%.",
        f"Demand growth adjustment: {demand_drift:+.0f}%.",
        "Linear decade-wise divergence weighted from 2025 present baseline (76/100 index) toward simulated scenario endpoints.",
    ]

    out = ScenarioOutput(
        timeline_series=series,
        horizon_highlights=highlights,
        assumptions_used=assumptions_used,
    )
    return {
        "scenario_output": out.model_dump(),
        "timeline_series": series,
    }
