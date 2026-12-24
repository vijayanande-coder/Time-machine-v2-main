from typing import Any
import numpy as np


def simulate_water_balance(params: dict[str, Any]) -> dict[str, Any]:
    """
    Transparent annual & seasonal water-balance screening model for Water and Dams.
    Does NOT replace a full hydraulic/hydrological model (e.g. HEC-RAS / SWAT).
    """
    inflow = max(0.0, float(params.get("annual_inflow_mcm", 2170.0) or 2170.0))
    storage = max(0.0, float(params.get("proposed_storage_mcm", 1020.0) or 1020.0))
    baseline_down = max(0.0, float(params.get("baseline_downstream_mcm", 1450.0) or 1450.0))
    env_pct = min(100, max(0, int(params.get("environmental_release_pct", 30) or 30)))
    rain_shift = float(params.get("rainfall_change_pct", 0.0) or 0.0) / 100.0
    area_ha = max(0.0, float(params.get("scale_area_ha", 3500.0) or 3500.0))
    pop = max(0, int(params.get("affected_population", 4500) or 4500))

    adj_inflow = max(0.0, inflow * (1.0 + rain_shift))
    adj_base_down = max(0.0, baseline_down * (1.0 + rain_shift))

    # Seasonal split (illustrative monsoon 75% vs dry-season 25% for Indian river basins)
    dry_inflow = adj_inflow * 0.25
    env_floor_mcm = adj_inflow * (env_pct / 100.0)

    # 1. Baseline (Do nothing)
    base_flow = adj_base_down
    # 2. Original Proposal
    orig_retained = min(storage, adj_inflow * 0.48)
    orig_flow = max(0.0, adj_base_down - orig_retained)
    # 3. Modified Proposal (Alt A/B: smaller storage 70% + seasonal release floor 35%)
    mod_retained = min(storage * 0.70, adj_inflow * 0.36)
    mod_flow = max(max(0.0, adj_base_down - mod_retained), adj_inflow * max(0.35, env_pct / 100.0))
    # 4. Sustainable Alternative (Alt C/D: 50% storage + 42% eco-flow + watershed recharge)
    sust_retained = min(storage * 0.50, adj_inflow * 0.28)
    sust_flow = max(max(0.0, adj_base_down - sust_retained), adj_inflow * max(0.42, env_pct / 100.0))

    scenarios = [
        {
            "scenario": "1. Do Nothing (Baseline)",
            "downstream_flow_mcm": round(base_flow, 1),
            "retained_storage_mcm": 0.0,
            "dry_season_inflow_mcm": round(dry_inflow, 1),
            "inundation_area_ha": 0.0,
            "affected_residents": 0,
            "sustainability_index": 82.0,
            "risk_level": "Low",
        },
        {
            "scenario": "2. Original Proposal",
            "downstream_flow_mcm": round(orig_flow, 1),
            "retained_storage_mcm": round(orig_retained, 1),
            "dry_season_inflow_mcm": round(max(0.0, dry_inflow - orig_retained * 0.35), 1),
            "inundation_area_ha": round(area_ha, 1),
            "affected_residents": pop,
            "sustainability_index": round(max(15.0, min(95.0, (orig_flow / max(1.0, base_flow)) * 78.0)), 1),
            "risk_level": "High" if orig_flow < env_floor_mcm else "Moderate",
        },
        {
            "scenario": "3. Modified Proposal (Eco-Flow + 70% Storage)",
            "downstream_flow_mcm": round(mod_flow, 1),
            "retained_storage_mcm": round(max(0.0, adj_inflow - mod_flow), 1),
            "dry_season_inflow_mcm": round(max(dry_inflow * 0.85, env_floor_mcm * 0.30), 1),
            "inundation_area_ha": round(area_ha * 0.68, 1),
            "affected_residents": int(round(pop * 0.55)),
            "sustainability_index": round(max(20.0, min(96.0, (mod_flow / max(1.0, base_flow)) * 86.0)), 1),
            "risk_level": "Moderate",
        },
        {
            "scenario": "4. Sustainable Alternative (50% Storage + Recharge)",
            "downstream_flow_mcm": round(sust_flow, 1),
            "retained_storage_mcm": round(max(0.0, adj_inflow - sust_flow), 1),
            "dry_season_inflow_mcm": round(max(dry_inflow * 0.95, env_floor_mcm * 0.38), 1),
            "inundation_area_ha": round(area_ha * 0.45, 1),
            "affected_residents": int(round(pop * 0.28)),
            "sustainability_index": round(max(25.0, min(98.0, (sust_flow / max(1.0, base_flow)) * 92.0)), 1),
            "risk_level": "Low",
        },
    ]

    # Drought / flood stress check using numpy percentile
    stress_flows = np.array([adj_base_down * f for f in (0.65, 0.80, 1.0, 1.25)])
    return {
        "model_name": "Transparent Water-Balance Screening Model",
        "units": {"flow": "MCM/year", "area": "hectares (ha)", "index": "0–100"},
        "assumptions": [
            f"Annual inflow {adj_inflow:,.1f} MCM/yr (rainfall sensitivity {rain_shift*100:+.0f}%).",
            f"Minimum environmental flow target: {env_pct}% of inflow ({env_floor_mcm:,.1f} MCM/yr).",
            "Assumes 75% monsoon / 25% dry-season inflow split.",
        ],
        "scenarios": scenarios,
        "drought_p25_baseline_mcm": round(float(np.percentile(stress_flows, 25)), 1),
        "limitations": (
            "Does not replace calibrated hydrological/hydraulic models (e.g. HEC-HMS, HEC-RAS, SWAT). "
            "Excludes reservoir evaporation, sediment trapping, and groundwater-surface exchange."
        ),
    }
