from typing import Any

ERAS = {
    "PAST": {
        "years": [1950, 1970, 1990, 2005, 2015],
        "label": "Historical Context (1950–2015)",
        "description": (
            "Explore pre-project basin/forest conditions. Upload historical CSVs to replace "
            "illustrative trajectories with observed or test-pack records."
        ),
    },
    "PRESENT": {
        "years": [2020, 2024, 2025, 2026],
        "label": "Present Baseline (2020–2026)",
        "description": "Current operating conditions, forest cover, and user-entered baseline indicators.",
    },
    "FUTURE": {
        "years": [2030, 2040, 2050, 2065, 2075],
        "label": "Future Scenario Horizon (2030–2075)",
        "description": (
            "Conditional synthetic projections across development and conservation pathways. "
            "Not a deterministic forecast."
        ),
    },
}

FUTURE_PATHWAYS = {
    "Original Proposal (Business-as-Usual)": {
        "flow_factor": 0.90,
        "forest_drift_per_decade": -3.2,
        "loss_rate": 0.015,
        "restoration_ha": 0.0,
        "emissions_factor": 1.05,
        "resilience_score": 48,
        "notes": "Higher land-use pressure / baseline deforestation rate with no active restoration.",
    },
    "Sustainable Development Pathway": {
        "flow_factor": 1.00,
        "forest_drift_per_decade": 1.4,
        "loss_rate": 0.003,
        "restoration_ha": 300.0,
        "emissions_factor": 0.72,
        "resilience_score": 81,
        "notes": "Combines conservation protection, active restoration, and demand efficiency.",
    },
    "Climate-Stress Scenario (Low Rainfall)": {
        "flow_factor": 0.76,
        "forest_drift_per_decade": -4.5,
        "loss_rate": 0.020,
        "restoration_ha": 0.0,
        "emissions_factor": 1.12,
        "resilience_score": 35,
        "notes": "Assumes elevated drought/fire stress and higher annual forest loss.",
    },
    "No-Project Baseline": {
        "flow_factor": 0.96,
        "forest_drift_per_decade": -0.8,
        "loss_rate": 0.005,
        "restoration_ha": 0.0,
        "emissions_factor": 0.95,
        "resilience_score": 64,
        "notes": "Conservation baseline without new infrastructure disturbance.",
    },
}


def get_era_for_year(year: int) -> str:
    if year <= 2015:
        return "PAST"
    if year <= 2026:
        return "PRESENT"
    return "FUTURE"


def build_temporal_snapshot(
    inputs: dict[str, Any],
    year: int,
    pathway: str = "Original Proposal (Business-as-Usual)",
) -> dict[str, Any]:
    """
    Build a transparent, provenance-tagged snapshot for any selected year (1950–2075).
    Supports both Forestry/Deforestation and Water/Transport/Urban domains.
    """
    era = get_era_for_year(year)
    domain = str(inputs.get("domain", ""))
    is_forestry = "forest" in domain.lower() or "deforestation" in domain.lower()

    inflow = float(inputs.get("annual_inflow_mcm", 1000.0) or 1000.0)
    downstream = float(inputs.get("baseline_downstream_mcm", 800.0) or 800.0)
    area_ha = float(inputs.get("land_area_ha", 450.0) or 450.0)
    pop = int(inputs.get("affected_population", 1200) or 1200)
    vkm = float(inputs.get("annual_vehicle_km", 100000.0) or 100000.0)
    ef = float(inputs.get("emission_factor_kg_per_vehicle_km", 0.2) or 0.2)
    base_emissions_t = (vkm * ef) / 1000.0

    hist_forest = float(inputs.get("historical_forest_area_ha", 100000.0) or 100000.0)
    curr_forest = float(inputs.get("current_forest_area_ha", 76000.0) or 76000.0)
    base_year = int(inputs.get("forest_base_year", 2025) or 2025)

    if era == "PAST":
        years_before = max(0, 2026 - year)
        decades = years_before / 10.0
        forest_cover_pct = min(92.0, round(58.0 + decades * 2.8, 1))
        forest_area_ha = round(curr_forest + (hist_forest - curr_forest) * min(1.3, decades / 2.5), 1)
        river_flow_mcm = round(downstream * (1.0 + min(0.18, decades * 0.022)), 1)
        settlement_pop = max(120, int(round(pop * max(0.32, 1.0 - decades * 0.09))))
        emissions_t = round(base_emissions_t * max(0.20, 1.0 - decades * 0.11), 2)
        water_quality_idx = min(95, int(round(68 + decades * 3.1)))
        provenance = "ILLUSTRATIVE_BASELINE"
        narrative = (
            f"In {year}, illustrative historical forest area is ~{forest_area_ha:,.0f} ha "
            f"(canopy index ~{forest_cover_pct}%) with ~{settlement_pop:,} corridor residents. "
            "Upload historical CSV records to display site-specific measurements."
        )
        conditions = {
            "geographical": "Intact valley/forest morphology with lower fragmentation.",
            "land_cover": f"Illustrative forest area: {forest_area_ha:,.0f} ha (~{forest_cover_pct}% cover).",
            "river": f"Unregulated seasonal pulse; illustrative annual flow ~{river_flow_mcm} MCM.",
            "population": f"Sparse dispersed settlements (~{settlement_pop:,} corridor residents).",
            "environmental": f"Illustrative water/habitat quality index: {water_quality_idx}/100.",
        }
    elif era == "PRESENT":
        offset = (2026 - year) / 10.0
        forest_cover_pct = round(58.0 + offset * 1.5, 1)
        forest_area_ha = round(curr_forest, 1)
        river_flow_mcm = round(downstream, 1)
        settlement_pop = pop
        emissions_t = round(base_emissions_t, 2)
        water_quality_idx = 68
        provenance = "USER_INPUT / ILLUSTRATIVE_BASELINE"
        narrative = (
            f"Present-day baseline ({year}) anchored to user-supplied inputs: "
            + (
                f"current forest area {forest_area_ha:,.0f} ha (vs. {hist_forest:,.0f} ha historical)."
                if is_forestry
                else f"downstream flow {river_flow_mcm} MCM/yr, footprint {area_ha:.0f} ha."
            )
        )
        conditions = {
            "geographical": f"Active study region ({inputs.get('location', 'Unspecified Region')}).",
            "land_cover": f"Current forest area: {forest_area_ha:,.0f} ha (~{forest_cover_pct}% reference canopy).",
            "river": f"Baseline downstream flow: {river_flow_mcm} MCM/yr (inflow {inflow:.0f} MCM/yr).",
            "population": f"Current corridor population estimate: {settlement_pop:,} residents.",
            "environmental": f"Baseline emissions: {emissions_t:,.2f} tCO₂e/yr; WQI ~{water_quality_idx}/100.",
        }
    else:
        cfg = FUTURE_PATHWAYS.get(pathway, FUTURE_PATHWAYS["Original Proposal (Business-as-Usual)"])
        decades_ahead = max(0.0, (year - 2026) / 10.0)
        years_ahead = max(0, year - base_year)
        a = curr_forest
        for _ in range(years_ahead):
            a = max(0.0, a * (1.0 - cfg["loss_rate"]) + cfg["restoration_ha"])
        forest_area_ha = round(a, 1)
        forest_cover_pct = round(max(12.0, min(90.0, 58.0 * (forest_area_ha / max(1.0, curr_forest)))), 1)
        river_flow_mcm = round(downstream * (cfg["flow_factor"] ** min(2.0, decades_ahead * 0.5 + 0.5)), 1)
        settlement_pop = int(round(pop * (1.0 + 0.08 * decades_ahead)))
        emissions_t = round(base_emissions_t * cfg["emissions_factor"], 2)
        water_quality_idx = max(25, min(95, int(round(cfg["resilience_score"] + 12))))
        provenance = "SIMULATED_SCENARIO_NOT_A_FORECAST"
        narrative = (
            f"Synthetic {year} projection under **{pathway}**: {cfg['notes']} "
            + (
                f"Projected forest area is ~{forest_area_ha:,.0f} ha (synthetic screening, not a real forecast)."
                if is_forestry
                else f"Simulated downstream flow is ~{river_flow_mcm} MCM/yr with canopy at {forest_cover_pct}%."
            )
        )
        conditions = {
            "geographical": f"Projected {year} landscape under {pathway}.",
            "land_cover": f"Simulated forest area: {forest_area_ha:,.0f} ha (~{forest_cover_pct}% canopy).",
            "river": f"Simulated downstream flow: {river_flow_mcm} MCM/yr.",
            "population": f"Projected corridor population: ~{settlement_pop:,} residents.",
            "environmental": f"Resilience score: {cfg['resilience_score']}/100 | Emissions: {emissions_t:,.2f} tCO₂e/yr.",
        }

    return {
        "year": int(year),
        "era": era,
        "pathway": pathway if era == "FUTURE" else "Historical / Present Baseline",
        "provenance": provenance,
        "narrative": narrative,
        "metrics": {
            "forest_area_ha": forest_area_ha,
            "river_flow_mcm": river_flow_mcm,
            "forest_cover_pct": forest_cover_pct,
            "population": settlement_pop,
            "emissions_tco2e": emissions_t,
            "water_quality_index": water_quality_idx,
        },
        "conditions": conditions,
    }


def build_timeline_series(
    inputs: dict[str, Any],
    pathway: str = "Original Proposal (Business-as-Usual)",
) -> list[dict[str, Any]]:
    """Return a full 1950–2075 series for interactive timeline charts."""
    years = [1950, 1970, 1990, 2005, 2015, 2020, 2025, 2030, 2040, 2050, 2065, 2075]
    rows = []
    for y in years:
        snap = build_temporal_snapshot(inputs, y, pathway=pathway)
        rows.append(
            {
                "year": y,
                "era": snap["era"],
                "provenance": snap["provenance"],
                **snap["metrics"],
            }
        )
    return rows
