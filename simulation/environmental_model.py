from typing import Any
import numpy as np
from scipy.interpolate import interp1d

from backend.simulation.forestry import run_forestry_projection
from simulation.land_use_model import simulate_land_use
from simulation.transport_model import simulate_transport
from simulation.water_model import simulate_water_balance


def _normalize_cat(category: str) -> str:
    return (category or "Dam construction").strip().lower()


def _category_group(category: str) -> str:
    cat = _normalize_cat(category)
    if any(k in cat for k in ("dam", "water", "river diversion", "river")):
        return "water"
    if any(k in cat for k in ("highway", "transport", "road", "rail")):
        return "transport"
    if any(k in cat for k in ("deforest", "afforest", "forest", "conservation")):
        return "forestry"
    return "land_use"


def run_category_simulation(params: dict[str, Any]) -> dict[str, Any]:
    """Dispatch to the appropriate scientific screening model for all 12 project categories."""
    cat = str(params.get("category", "Dam construction"))
    group = _category_group(cat)

    if group == "water":
        res = simulate_water_balance(params)
        if "diversion" in cat.lower():
            res["model_name"] = "River Diversion Water-Balance Screening Model"
        return res

    if group == "transport":
        res = simulate_transport(params)
        res["model_name"] = "Highway & Transport Emissions Screening Model"
        return res

    if group == "forestry":
        is_afforest = "afforest" in cat.lower() or "conservation" in cat.lower()
        p_copy = dict(params)
        if is_afforest and not p_copy.get("annual_restoration_ha"):
            p_copy["annual_restoration_ha"] = max(250.0, float(p_copy.get("scale_area_ha", 3500.0) or 3500.0) * 0.1)
        proj = run_forestry_projection(
            p_copy,
            historical_records=p_copy.get("forest_historical_data") or None,
        )
        summaries = proj["scenario_summaries"]
        scenarios = [
            {
                "scenario": "1. Do Nothing (Current Trend)",
                "projected_10yr_ha": summaries[0]["projected_10yr_ha"],
                "projected_30yr_ha": summaries[0]["projected_30yr_ha"],
                "projected_30yr_loss_pct": summaries[0]["projected_30yr_loss_pct"],
                "sustainability_index": 40.0,
                "risk_level": "High",
            },
            {
                "scenario": "2. Original Proposal",
                "projected_10yr_ha": summaries[1]["projected_10yr_ha"] if is_afforest else summaries[0]["projected_10yr_ha"],
                "projected_30yr_ha": summaries[1]["projected_30yr_ha"] if is_afforest else summaries[0]["projected_30yr_ha"],
                "projected_30yr_loss_pct": summaries[1]["projected_30yr_loss_pct"] if is_afforest else summaries[0]["projected_30yr_loss_pct"],
                "sustainability_index": 72.0 if is_afforest else 34.0,
                "risk_level": "Moderate" if is_afforest else "High",
            },
            {
                "scenario": "3. Modified Proposal (Protection + Buffer)",
                "projected_10yr_ha": summaries[1]["projected_10yr_ha"],
                "projected_30yr_ha": summaries[1]["projected_30yr_ha"],
                "projected_30yr_loss_pct": summaries[1]["projected_30yr_loss_pct"],
                "sustainability_index": 76.0,
                "risk_level": "Moderate",
            },
            {
                "scenario": "4. Sustainable Alternative (Conservation + Restoration)",
                "projected_10yr_ha": summaries[2]["projected_10yr_ha"],
                "projected_30yr_ha": summaries[2]["projected_30yr_ha"],
                "projected_30yr_loss_pct": summaries[2]["projected_30yr_loss_pct"],
                "sustainability_index": 91.0,
                "risk_level": "Low",
            },
        ]
        return {
            "model_name": "Forest Cover & Sustainability Screening Model",
            "units": {"area": "hectares (ha)", "loss": "%", "index": "0–100"},
            "assumptions": [
                f"Starting forest area: {proj['current_forest_area_ha']:,.0f} ha (base year {proj['base_year']}).",
                f"Business-as-usual loss rate: {summaries[0]['annual_loss_rate_pct']:.2f}%/yr.",
                f"Active restoration rate (Sustainable scenario): {summaries[2]['restoration_ha_per_year']:,.0f} ha/yr.",
            ],
            "scenarios": scenarios,
            "forest_projection": proj,
            "limitations": "Synthetic compound-rate screening; excludes wildfire, edge effects, soil quality, and sapling survival.",
        }

    # Land-use model for Urban, Solar, Wind, Industrial, Mining, Agriculture, Other
    res = simulate_land_use(params)
    cat_l = cat.lower()
    if "solar" in cat_l or "wind" in cat_l:
        mw = float(params.get("capacity_mw", 150.0) or 150.0)
        res["model_name"] = "Renewable Energy Land-Use & Lifecycle Screening Model"
        res["assumptions"].append(f"Proposed generation capacity: {mw:,.1f} MW (clean energy displaces grid fossil emissions).")
        res["estimated_avoided_co2_t_yr"] = round(mw * 8760 * (0.21 if "solar" in cat_l else 0.30) * 0.72, 1)
    elif "mining" in cat_l:
        res["model_name"] = "Mining Disturbance & Land-Use Screening Model"
        res["assumptions"].append("Higher topsoil, aquifer, and particulate disturbance factors apply for extraction projects.")
        for sc in res["scenarios"]:
            if "Original" in sc["scenario"]:
                sc["sustainability_index"] = 34.0
                sc["risk_level"] = "High"
    elif "urban" in cat_l:
        u_pop = int(params.get("urban_population_added", 25000) or 25000)
        res["model_name"] = "Urban Expansion & Resource Demand Screening Model"
        res["assumptions"].append(f"Projected additional urban population: {u_pop:,} residents.")
    elif "agricultur" in cat_l:
        res["model_name"] = "Agricultural Expansion & Watershed Screening Model"
    elif "industrial" in cat_l:
        res["model_name"] = "Industrial Development & Emissions Screening Model"
    return res


def build_past_present_future_series(
    params: dict[str, Any],
    sim_result: dict[str, Any],
    rainfall_shift_pct: float | None = None,
    demand_growth_pct: float | None = None,
) -> list[dict[str, Any]]:
    """
    Build Past (1990–2020), Present (2025), and Modelled Future (2030, 2040, 2050, 2060)
    comparisons across Business as Usual, Proposed Development, Modified Proposal, and
    Sustainable Alternative using SciPy linear interpolation and transparent drift factors.
    """
    rain_shift = float(
        rainfall_shift_pct if rainfall_shift_pct is not None else (params.get("rainfall_change_pct", 0.0) or 0.0)
    )
    demand_drift = float(demand_growth_pct if demand_growth_pct is not None else 0.0)

    # Historical reference curve (illustrative basin/ecosystem health index 0-100)
    years_past = np.array([1990, 2000, 2010, 2025])
    past_vals = np.array([86.0, 83.0, 80.0, 76.0])
    f_past = interp1d(years_past, past_vals, kind="linear")

    rows: list[dict[str, Any]] = []
    for y in [1990, 2000, 2010, 2020, 2025]:
        v = round(float(f_past(y)), 1)
        rows.append(
            {
                "year": y,
                "period": "Past" if y < 2025 else "Present",
                "data_type": "Historical Reference" if y < 2025 else "Present Baseline",
                "Do Nothing": v,
                "Business as Usual": v,
                "Original Proposal": v,
                "Proposed Development": v,
                "Modified Proposal": v,
                "Sustainable Alternative": v,
                "water_avail_index": v,
                "env_pressure_index": round(100.0 - v, 1),
            }
        )

    scenarios = sim_result.get("scenarios", [])
    idx_bau = float(scenarios[0].get("sustainability_index", 76.0)) if len(scenarios) > 0 else 76.0
    idx_orig = float(scenarios[1].get("sustainability_index", 48.0)) if len(scenarios) > 1 else 48.0
    idx_mod = float(scenarios[2].get("sustainability_index", 72.0)) if len(scenarios) > 2 else 72.0
    idx_sust = float(scenarios[3].get("sustainability_index", 88.0)) if len(scenarios) > 3 else 88.0

    # Sensitivity modifier from climate & demand assumptions
    climate_mod = rain_shift * 0.22 - demand_drift * 0.30

    for idx, y in enumerate([2030, 2040, 2050, 2060]):
        weight = (idx + 1) / 4.0
        bau = round(max(12.0, min(98.0, 76.0 + (idx_bau - 76.0) * weight + climate_mod * weight * 0.8)), 1)
        prop = round(max(10.0, min(98.0, 76.0 + (idx_orig - 76.0) * weight + climate_mod * weight * 1.15)), 1)
        mod = round(max(15.0, min(98.0, 76.0 + (idx_mod - 76.0) * weight + climate_mod * weight * 0.65)), 1)
        sust = round(max(22.0, min(99.0, 76.0 + (idx_sust - 76.0) * weight + climate_mod * weight * 0.35)), 1)

        rows.append(
            {
                "year": y,
                "period": "Future (Modelled)",
                "data_type": "Modelled Scenario (Not a Prediction)",
                "Do Nothing": bau,
                "Business as Usual": bau,
                "Original Proposal": prop,
                "Proposed Development": prop,
                "Modified Proposal": mod,
                "Sustainable Alternative": sust,
                "water_avail_index": round((prop + sust) / 2.0, 1),
                "env_pressure_index": round(100.0 - prop, 1),
            }
        )
    return rows


def compute_domain_analyses(
    params: dict[str, Any],
    datasets: list[dict[str, Any]],
    sim_result: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """
    Build structured, scientifically transparent analyses for all 5 domains:
      A. water  B. land_use  C. climate  D. forestry  E. transportation
    Every domain explicitly reports metrics, plain-language explanation, assumptions,
    source & period, uncertainty, and data classification.
    """
    area_ha = max(0.0, float(params.get("scale_area_ha", 500.0) or 500.0))
    cat = str(params.get("category", "Dam construction"))
    group = _category_group(cat)
    rain_shift = float(params.get("rainfall_change_pct", 0.0) or 0.0)

    nasa = next((d for d in datasets if "NASA POWER" in d.get("dataset_name", "")), {}) or {}
    wb_forest = next((d for d in datasets if "AG.LND.FRST.ZS" in d.get("dataset_name", "")), {}) or {}
    wb_water = next((d for d in datasets if "ER.H2O.FWTL.ZS" in d.get("dataset_name", "")), {}) or {}

    # ---------------- A. WATER ANALYSIS ----------------
    inflow = max(0.0, float(params.get("annual_inflow_mcm", 2170.0) or 2170.0))
    demand = float(params.get("water_demand_mcm", 0.0) or 0.0)
    if demand <= 0:
        if group == "water":
            demand = float(params.get("proposed_storage_mcm", 1020.0) or 1020.0)
        elif "urban" in cat.lower():
            demand = round(float(params.get("urban_population_added", 25000) or 25000) * 135 * 365 / 1e9, 2)
        elif "agricultur" in cat.lower():
            demand = round(area_ha * 0.006, 2)
        else:
            demand = round(max(0.5, area_ha * 0.002), 2)

    adj_inflow = round(inflow * (1.0 + rain_shift / 100.0), 1)
    env_pct = int(params.get("environmental_release_pct", 30) or 30)
    env_floor = round(adj_inflow * (env_pct / 100.0), 1)
    water_balance = round(adj_inflow - demand - env_floor, 1)
    stress_ratio = round(demand / max(1.0, adj_inflow), 2)
    monsoon_inflow = round(adj_inflow * 0.75, 1)
    dry_inflow = round(adj_inflow * 0.25, 1)

    if stress_ratio > 0.65:
        water_stress = "High Stress"
    elif stress_ratio > 0.35:
        water_stress = "Moderate Stress"
    else:
        water_stress = "Low Stress"

    future_water = [
        {
            "year": yr,
            "Business as Usual": round(max(0.0, adj_inflow * ((0.98) ** ((yr - 2026) / 10.0)) - demand * ((1.06) ** ((yr - 2026) / 10.0))), 1),
            "Proposed Development": round(max(0.0, adj_inflow * ((0.95) ** ((yr - 2026) / 10.0)) - demand * 1.15 * ((1.08) ** ((yr - 2026) / 10.0))), 1),
            "Sustainable Alternative": round(max(0.0, adj_inflow * ((0.985) ** ((yr - 2026) / 10.0)) - demand * 0.80 * ((1.02) ** ((yr - 2026) / 10.0))), 1),
        }
        for yr in [2030, 2040, 2050, 2060]
    ]

    wb_water_note = (
        f"Country benchmark (World Bank ER.H2O.FWTL.ZS, {wb_water['latest']['year']}): "
        f"{wb_water['latest']['withdrawal_pct']}% of internal renewable resources withdrawn."
        if wb_water.get("available") and wb_water.get("latest")
        else "World Bank national water withdrawal indicator unavailable offline."
    )

    water_domain = {
        "title": "Water Analysis",
        "metrics": {
            "annual_availability_mcm": adj_inflow,
            "estimated_demand_mcm": round(demand, 2),
            "env_flow_reserve_mcm": env_floor,
            "net_balance_mcm": water_balance,
            "monsoon_availability_mcm": monsoon_inflow,
            "dry_season_availability_mcm": dry_inflow,
            "stress_ratio": stress_ratio,
            "water_stress_label": water_stress,
        },
        "future_series": future_water,
        "plain_explanation": (
            f"Under a {rain_shift:+.0f}% rainfall sensitivity assumption, annual available water is "
            f"{adj_inflow:,.1f} MCM/yr against an estimated demand of {demand:,.2f} MCM/yr and a "
            f"{env_pct}% environmental reserve ({env_floor:,.1f} MCM/yr). Dry-season flow accounts "
            f"for ~25% ({dry_inflow:,.1f} MCM/yr), making seasonal storage rules critical. {wb_water_note}"
        ),
        "assumptions": [
            f"Seasonal inflow split: 75% monsoon / 25% dry season.",
            f"Environmental flow reserve floor set at {env_pct}% of adjusted inflow.",
            f"Demand growth differs by scenario (+6%/decade BAU, +8%/decade Proposed, +2%/decade Sustainable).",
        ],
        "data_source": "User inputs + Screening Water-Balance Model" + (" + World Bank ER.H2O.FWTL.ZS" if wb_water.get("available") else ""),
        "period": "Present baseline & 2030–2060 modelled",
        "uncertainty": "Does not replace calibrated hydrological models (SWAT/HEC-RAS) or local river-gauge telemetry.",
        "data_classification": "SIMULATED_AND_USER_INPUT",
    }

    # ---------------- B. LAND-USE ANALYSIS ----------------
    if "agricultur" in cat.lower():
        ag_ha, forest_ha, urban_ha = round(area_ha * 0.70, 1), round(area_ha * 0.25, 1), round(area_ha * 0.05, 1)
    elif "urban" in cat.lower() or "industrial" in cat.lower():
        ag_ha, forest_ha, urban_ha = round(area_ha * 0.45, 1), round(area_ha * 0.15, 1), round(area_ha * 0.40, 1)
    elif group == "forestry":
        ag_ha, forest_ha, urban_ha = round(area_ha * 0.10, 1), round(area_ha * 0.85, 1), round(area_ha * 0.05, 1)
    else:
        ag_ha, forest_ha, urban_ha = round(area_ha * 0.40, 1), round(area_ha * 0.30, 1), round(area_ha * 0.10, 1)

    degrad_score = round(min(100.0, (area_ha / 5000.0) * 55.0 + (25.0 if "mining" in cat.lower() or "deforest" in cat.lower() else 10.0)), 1)
    if group == "forestry" and "afforest" in cat.lower():
        degrad_score = round(max(5.0, 22.0 - area_ha / 600.0), 1)

    land_domain = {
        "title": "Land-Use Analysis",
        "metrics": {
            "total_footprint_ha": round(area_ha, 1),
            "agricultural_land_ha": ag_ha,
            "forest_vegetation_ha": forest_ha,
            "urban_builtup_ha": urban_ha,
            "degradation_risk_score": degrad_score,
            "sustainable_footprint_ha": round(area_ha * 0.48, 1),
        },
        "breakdown": [
            {"Land Class": "Agricultural / Cropland", "Original Proposal (ha)": ag_ha, "Sustainable Alternative (ha)": round(ag_ha * 0.50, 1)},
            {"Land Class": "Forest / Native Cover", "Original Proposal (ha)": forest_ha, "Sustainable Alternative (ha)": round(forest_ha * 0.32, 1)},
            {"Land Class": "Urban / Built-up", "Original Proposal (ha)": urban_ha, "Sustainable Alternative (ha)": round(urban_ha * 0.65, 1)},
        ],
        "plain_explanation": (
            f"The project involves an estimated {area_ha:,.1f} ha footprint. Illustrative land-class "
            f"allocation indicates {ag_ha:,.1f} ha of agricultural land, {forest_ha:,.1f} ha of forest/vegetation, "
            f"and {urban_ha:,.1f} ha of built-up/other cover. Compact or phased siting can reduce direct land "
            f"conversion to roughly {area_ha * 0.48:,.1f} ha."
        ),
        "assumptions": [
            "Land-class split uses category-level screening proportions (replace with GIS/satellite polygons for site accuracy).",
            "Degradation risk score (0–100) reflects footprint scale and category disturbance intensity.",
        ],
        "data_source": "User footprint input + Land-Use Screening Model",
        "period": "Project lifetime screening",
        "uncertainty": "Site-specific cadastral, soil-quality, and satellite land-cover maps are required before permitting.",
        "data_classification": "ESTIMATED_VALUE",
    }

    # ---------------- C. CLIMATE ANALYSIS ----------------
    nasa_avail = bool(nasa.get("available"))
    climate_domain = {
        "title": "Climate Analysis",
        "metrics": {
            "annual_precipitation_mm": nasa.get("annual_precipitation_mm"),
            "mean_temperature_c": nasa.get("mean_temperature_c"),
            "mean_humidity_pct": nasa.get("mean_humidity_pct"),
            "mean_wind_ms": nasa.get("mean_wind_ms"),
            "rainfall_sensitivity_pct": rain_shift,
        },
        "monthly_precip_mm_day": nasa.get("monthly_precip_mm_day", {}),
        "monthly_temp_c": nasa.get("monthly_temp_c", {}),
        "available": nasa_avail,
        "plain_explanation": (
            f"NASA POWER 1981–2020 climatology near this location reports ~{nasa.get('annual_precipitation_mm')} mm/yr "
            f"precipitation and {nasa.get('mean_temperature_c')} °C mean temperature "
            f"(RH: {nasa.get('mean_humidity_pct')}%, wind: {nasa.get('mean_wind_ms')} m/s). "
            f"Simulation sensitivity is currently set to {rain_shift:+.0f}% rainfall shift."
            if nasa_avail
            else "NASA POWER climate climatology is unavailable in this session (offline mode). No climate values were fabricated. Upload local IMD/weather CSV data for site-specific rainfall & temperature analysis."
        ),
        "assumptions": [
            "Climatology represents 1981–2020 gridded averages, not future climate model projections (CMIP6).",
            "Rainfall sensitivity slider explores hypothetical ±35% dry/wet shifts.",
        ],
        "data_source": nasa.get("source_org", "NASA POWER (Unavailable)"),
        "period": nasa.get("period", "Unavailable"),
        "uncertainty": nasa.get("limitations", "Gridded satellite/reanalysis data; does not capture local microclimates or extremes."),
        "data_classification": "CLIMATOLOGICAL_AVERAGE" if nasa_avail else "UNAVAILABLE",
    }

    # ---------------- D. FORESTRY & ENVIRONMENT ----------------
    forest_proj = sim_result.get("forest_projection")
    if not forest_proj:
        forest_proj = run_forestry_projection(params)
    fs = forest_proj["scenario_summaries"]
    wb_f_note = (
        f"National context (World Bank AG.LND.FRST.ZS, {wb_forest['latest']['year']}): "
        f"{wb_forest['latest']['forest_pct']}% of India's land area is forested."
        if wb_forest.get("available") and wb_forest.get("latest")
        else "World Bank national forest-cover benchmark unavailable offline."
    )
    forestry_domain = {
        "title": "Forestry & Environment",
        "metrics": {
            "starting_forest_ha": forest_proj["current_forest_area_ha"],
            "historical_loss_pct": forest_proj["historical_loss_pct"],
            "bau_30yr_ha": fs[0]["projected_30yr_ha"],
            "conservation_30yr_ha": fs[1]["projected_30yr_ha"],
            "restoration_30yr_ha": fs[2]["projected_30yr_ha"],
            "net_benefit_ha": round(fs[2]["projected_30yr_ha"] - fs[0]["projected_30yr_ha"], 1),
        },
        "projection": forest_proj,
        "plain_explanation": (
            f"Starting from {forest_proj['current_forest_area_ha']:,.0f} ha, a 30-year synthetic compound screening "
            f"projects {fs[0]['projected_30yr_ha']:,.0f} ha under Business as Usual versus "
            f"{fs[2]['projected_30yr_ha']:,.0f} ha under Conservation + Restoration "
            f"(a difference of {fs[2]['projected_30yr_ha'] - fs[0]['projected_30yr_ha']:+,.0f} ha). {wb_f_note}"
        ),
        "assumptions": [
            "Formula: A(t+1) = max(0, A(t) × (1 − loss_rate) + restoration_ha/yr).",
            "Excludes wildfire, invasive species, edge degradation, and sapling mortality.",
        ],
        "data_source": "Baseline Forest Screening Model" + (" + World Bank AG.LND.FRST.ZS" if wb_forest.get("available") else ""),
        "period": f"{forest_proj['base_year']}–{forest_proj['base_year'] + 30} (synthetic projection)",
        "uncertainty": forest_proj.get("provenance", "Synthetic baseline demonstration — not a real forest forecast."),
        "data_classification": "SIMULATED_SCENARIO",
    }

    # ---------------- E. TRANSPORTATION ----------------
    vkm = max(0.0, float(params.get("annual_vehicle_km", 3200000.0) or 3200000.0))
    ef = max(0.0, float(params.get("emission_factor_kg_per_vehicle_km", 0.21) or 0.21))
    est_co2 = round((vkm * ef) / 1000.0, 1)
    est_fuel = round((vkm / 100.0) * 8.5 / 1000.0, 1)
    transport_domain = {
        "title": "Transportation & Infrastructure",
        "metrics": {
            "annual_vehicle_km": vkm,
            "emission_factor_kg_vkm": ef,
            "baseline_emissions_tco2e": est_co2,
            "electric_shift_emissions_tco2e": round(est_co2 * 0.42, 1),
            "fuel_consumption_kl": est_fuel,
            "corridor_footprint_ha": round(area_ha if group == "transport" else area_ha * 0.08, 1),
        },
        "comparison": [
            {"Option": "Do Nothing (+5% congestion)", "Annual Emissions (tCO2e)": round(est_co2 * 1.08, 1), "Fuel (kL/yr)": round(est_fuel * 1.08, 1)},
            {"Option": "Original Proposal", "Annual Emissions (tCO2e)": est_co2, "Fuel (kL/yr)": est_fuel},
            {"Option": "Eco-Routing + Wildlife Crossings", "Annual Emissions (tCO2e)": round(est_co2 * 0.82, 1), "Fuel (kL/yr)": round(est_fuel * 0.84, 1)},
            {"Option": "Electric Transit + Rail Shift", "Annual Emissions (tCO2e)": round(est_co2 * 0.42, 1), "Fuel (kL/yr)": round(est_fuel * 0.45, 1)},
        ],
        "plain_explanation": (
            f"At {vkm:,.0f} vehicle-km/yr and {ef:.3f} kg CO₂e/vkm, transport activity generates ~{est_co2:,.1f} tCO₂e/yr "
            f"and consumes ~{est_fuel:,.1f} kL/yr of fuel. Shifting freight/commuters toward electric transit and rail "
            f"could lower operational emissions by ~58% (~{est_co2 * 0.42:,.1f} tCO₂e/yr) under model assumptions."
        ),
        "assumptions": [
            f"Emission factor: {ef:.3f} kg CO₂e/vehicle-km; mixed fleet fuel use: 8.5 L / 100 km.",
            "Does not account for induced traffic demand or grid electricity generation mix.",
        ],
        "data_source": "Transport & Emissions Screening Model",
        "period": "Annualized operational estimate",
        "uncertainty": "No four-step traffic assignment or real-time telematics used.",
        "data_classification": "ESTIMATED_VALUE",
    }

    return {
        "water": water_domain,
        "land_use": land_domain,
        "climate": climate_domain,
        "forestry": forestry_domain,
        "transportation": transport_domain,
    }
