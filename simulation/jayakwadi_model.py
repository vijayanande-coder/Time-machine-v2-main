from typing import Any

# Jayakwadi Dam & Nathsagar Reservoir Screening & Scenario Engine
# All numbers are transparent screening calculations under explicit assumptions.

SCENARIO_ASSUMPTIONS = {
    "Business as Usual": {
        "inflow_drift_per_decade": -0.02,
        "demand_growth_per_decade": 0.06,
        "evap_rate": 0.14,
        "sediment_loss_per_decade": 0.025,
        "env_release_pct": 0.18,
        "irrigation_efficiency": 0.45,
        "description": "Existing operating rules, gradual demand growth (+6%/decade), and standard evaporation.",
    },
    "Environmental Stress": {
        "inflow_drift_per_decade": -0.08,
        "demand_growth_per_decade": 0.11,
        "evap_rate": 0.19,
        "sediment_loss_per_decade": 0.04,
        "env_release_pct": 0.12,
        "irrigation_efficiency": 0.42,
        "description": "Assumed drought stress (-8% inflow/decade), higher heat evaporation (19%), and +11% demand/decade.",
    },
    "Climate-Resilient Management": {
        "inflow_drift_per_decade": -0.02,
        "demand_growth_per_decade": 0.02,
        "evap_rate": 0.12,
        "sediment_loss_per_decade": 0.015,
        "env_release_pct": 0.32,
        "irrigation_efficiency": 0.68,
        "description": "Adaptive seasonal releases, drip-irrigation efficiency (68%), and protected environmental flows (32%).",
    },
}


def simulate_jayakwadi_state(
    year: int = 2026,
    scenario: str = "Business as Usual",
    base_inflow_mcm: float = 2170.0,
    base_storage_cap_mcm: float = 2171.0,
    env_release_override_pct: int | None = None,
    rainfall_shift_pct: float = 0.0,
) -> dict[str, Any]:
    """
    Compute transparent water-balance and environmental indicators for Jayakwadi / Nathsagar
    for Historical Past, Present, or 2030/2040/2050/2060 scenarios.
    """
    if year <= 2015:
        # Historical Past reference (pre-project / early basin)
        data_label = "HISTORICAL_REFERENCE"
        inflow = base_inflow_mcm * 1.06
        storage_mcm = 0.0 if year < 1976 else base_storage_cap_mcm * 0.78
        evap_mcm = 0.0 if year < 1976 else round(storage_mcm * 0.12, 1)
        sediment_pct = 0.0 if year < 1976 else 4.5
        env_release = round(inflow * 0.62, 1) if year < 1976 else round(inflow * 0.28, 1)
        downstream_mcm = round(max(0.0, inflow - evap_mcm - (storage_mcm * 0.22 if year >= 1976 else 0.0)), 1)
        outflow_mcm = downstream_mcm
        irrigation_mcm = round(storage_mcm * 0.45, 1)
        municipal_mcm = round(storage_mcm * 0.12, 1)
        level_pct = round((storage_mcm / max(1.0, base_storage_cap_mcm)) * 100.0, 1)
        veg_index = 78.0 if year < 1976 else 68.0
        stress = "Low"
    else:
        decades = max(0.0, (year - 2026) / 10.0)
        cfg = SCENARIO_ASSUMPTIONS.get(scenario, SCENARIO_ASSUMPTIONS["Business as Usual"])
        data_label = "PRESENT_BASELINE" if year <= 2026 else "MODELLED_SCENARIO (ASSUMPTIONS)"

        inflow = max(200.0, base_inflow_mcm * (1.0 + rainfall_shift_pct / 100.0) * ((1.0 + cfg["inflow_drift_per_decade"]) ** decades))
        sediment_pct = round(min(35.0, 10.0 + cfg["sediment_loss_per_decade"] * 100.0 * decades), 1)
        eff_cap = base_storage_cap_mcm * (1.0 - sediment_pct / 100.0)

        rel_frac = (env_release_override_pct / 100.0) if env_release_override_pct is not None else cfg["env_release_pct"]
        demand_mult = (1.0 + cfg["demand_growth_per_decade"]) ** decades
        irrigation_demand = 980.0 * demand_mult * (0.45 / cfg["irrigation_efficiency"])
        municipal_demand = 240.0 * demand_mult

        evap_mcm = round(min(eff_cap * 0.4, inflow * cfg["evap_rate"]), 1)
        env_release = round(inflow * rel_frac, 1)
        usable = max(0.0, inflow - evap_mcm - env_release)
        irrigation_mcm = round(min(usable * 0.78, irrigation_demand), 1)
        municipal_mcm = round(min(max(0.0, usable - irrigation_mcm), municipal_demand), 1)
        storage_mcm = round(min(eff_cap, max(120.0, usable * 0.65)), 1)
        downstream_mcm = round(env_release + max(0.0, usable - irrigation_mcm - municipal_mcm) * 0.35, 1)
        outflow_mcm = round(downstream_mcm + irrigation_mcm + municipal_mcm, 1)
        level_pct = round(min(100.0, (storage_mcm / max(1.0, base_storage_cap_mcm)) * 100.0), 1)
        veg_index = round(max(30.0, min(92.0, 64.0 + (rel_frac - 0.18) * 60.0 - decades * (3.0 if "Stress" in scenario else 0.5))), 1)

        if level_pct < 38.0 or downstream_mcm < 400.0:
            stress = "High Drought Stress"
        elif level_pct < 58.0:
            stress = "Moderate Stress"
        else:
            stress = "Balanced"

    return {
        "year": year,
        "scenario": "Historical / Present" if year <= 2026 else scenario,
        "data_label": data_label,
        "reservoir_level_pct": level_pct,
        "storage_mcm": round(storage_mcm, 1),
        "inflow_mcm": round(inflow, 1),
        "outflow_mcm": round(outflow_mcm, 1),
        "downstream_flow_mcm": downstream_mcm,
        "env_release_mcm": env_release,
        "evaporation_mcm": evap_mcm,
        "sedimentation_pct": sediment_pct,
        "irrigation_avail_mcm": irrigation_mcm,
        "municipal_avail_mcm": municipal_mcm,
        "vegetation_health_idx": veg_index,
        "stress_status": stress,
    }


def build_jayakwadi_scenario_matrix(
    base_inflow_mcm: float = 2170.0,
    rainfall_shift_pct: float = 0.0,
) -> list[dict[str, Any]]:
    """Generate 2030, 2040, 2050, 2060 rows for all 3 scenarios."""
    rows = []
    for yr in [2030, 2040, 2050, 2060]:
        for scen in ["Business as Usual", "Environmental Stress", "Climate-Resilient Management"]:
            rows.append(
                simulate_jayakwadi_state(
                    year=yr,
                    scenario=scen,
                    base_inflow_mcm=base_inflow_mcm,
                    rainfall_shift_pct=rainfall_shift_pct,
                )
            )
    return rows


def get_decision_room_alternatives(
    base_inflow_mcm: float = 2170.0,
    rainfall_shift_pct: float = 0.0,
) -> list[dict[str, Any]]:
    """Return the 5 Decision Room alternatives for Jayakwadi with calculated screening indicators."""
    configs = [
        ("1. Original Flow-Regulation Proposal", "Business as Usual", 18, "Standard canal & gate operation", "Low downstream dry-season flow; high evaporation loss", "Enforce seasonal gate monitoring"),
        ("2. Minimum Environmental-Flow Alternative", "Business as Usual", 30, "Protects river ecology with 30% flow floor", "Slight reduction in peak irrigation allocation", "Pair with farm pond storage"),
        ("3. Adaptive Seasonal Release Alternative", "Climate-Resilient Management", 28, "Dynamic monsoon/dry-season release rules", "Requires reliable seasonal inflow forecasts", "Integrate IMD & WRIS telemetry"),
        ("4. Improved Irrigation-Efficiency Alternative", "Climate-Resilient Management", 24, "Drip/sprinkler upgrades cut canal waste", "Upfront farmer & canal modernization cost", "Phased subsidy & water-user associations"),
        ("5. Combined Climate-Resilient Alternative", "Climate-Resilient Management", 32, "Balances 32% eco-flow, high irrigation efficiency & resilience", "Requires multi-agency basin coordination", "Joint WRD-GSDA-farmer governance"),
    ]
    rows = []
    for name, scen, rel_pct, irr_note, risks, mit in configs:
        sim = simulate_jayakwadi_state(
            year=2040,
            scenario=scen,
            base_inflow_mcm=base_inflow_mcm,
            env_release_override_pct=rel_pct,
            rainfall_shift_pct=rainfall_shift_pct,
        )
        rows.append(
            {
                "Alternative": name,
                "Water Availability (MCM)": sim["storage_mcm"],
                "Downstream Flow (MCM)": sim["downstream_flow_mcm"],
                "Irrigation Supply (MCM)": sim["irrigation_avail_mcm"],
                "Municipal Supply (MCM)": sim["municipal_avail_mcm"],
                "Reservoir Level (%)": sim["reservoir_level_pct"],
                "Environmental Impact": f"Vegetation Index {sim['vegetation_health_idx']}/100 ({sim['stress_status']})",
                "Irrigation Implications": irr_note,
                "Municipal Implications": "Priority drinking water allocation maintained",
                "Potential Risks": risks,
                "Mitigation Measures": mit,
                "Evidence Quality": "Screening calculation (assumptions-based, not calibrated hydraulic model)",
            }
        )
    return rows
