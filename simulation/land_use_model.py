from typing import Any


def simulate_land_use(params: dict[str, Any]) -> dict[str, Any]:
    """
    Screening model for Construction, Urbanisation, Industrial, Energy, and Agriculture.
    Calculates land conversion, vegetation loss, soil disturbance, and construction emissions.
    """
    area_ha = max(0.0, float(params.get("scale_area_ha", 320.0) or 320.0))
    pop = max(0, int(params.get("affected_population", 500) or 500))
    category = str(params.get("category", "Construction and infrastructure"))

    # Illustrative screening factors (tonnes CO2e per ha cleared/built)
    co2_per_ha = 14.0 if "industrial" in category.lower() or "urban" in category.lower() else 8.5

    scenarios = [
        {
            "scenario": "1. Do Nothing (Baseline)",
            "land_converted_ha": 0.0,
            "vegetation_disturbed_ha": 0.0,
            "construction_emissions_tco2e": 0.0,
            "affected_residents": 0,
            "sustainability_index": 80.0,
            "risk_level": "Low",
        },
        {
            "scenario": "2. Original Proposal",
            "land_converted_ha": round(area_ha, 1),
            "vegetation_disturbed_ha": round(area_ha * 0.85, 1),
            "construction_emissions_tco2e": round(area_ha * co2_per_ha, 1),
            "affected_residents": pop,
            "sustainability_index": 46.0,
            "risk_level": "High" if area_ha > 500 else "Moderate",
        },
        {
            "scenario": "3. Modified Proposal (Phased + Buffers)",
            "land_converted_ha": round(area_ha * 0.72, 1),
            "vegetation_disturbed_ha": round(area_ha * 0.50, 1),
            "construction_emissions_tco2e": round(area_ha * 0.72 * co2_per_ha * 0.85, 1),
            "affected_residents": int(round(pop * 0.60)),
            "sustainability_index": 68.0,
            "risk_level": "Moderate",
        },
        {
            "scenario": "4. Sustainable Alternative (Compact + Green Design)",
            "land_converted_ha": round(area_ha * 0.48, 1),
            "vegetation_disturbed_ha": round(area_ha * 0.25, 1),
            "construction_emissions_tco2e": round(area_ha * 0.48 * co2_per_ha * 0.65, 1),
            "affected_residents": int(round(pop * 0.30)),
            "sustainability_index": 86.0,
            "risk_level": "Low",
        },
    ]

    return {
        "model_name": "Land-Use & Construction Screening Model",
        "units": {"area": "hectares (ha)", "emissions": "tonnes CO2e"},
        "assumptions": [
            f"Project footprint: {area_ha:,.1f} ha | Category: {category}.",
            f"Screening construction/clearing emission factor: {co2_per_ha} tCO2e/ha.",
        ],
        "scenarios": scenarios,
        "limitations": "Excludes site-specific soil carbon tests, biodiversity surveys, and embodied material LCA.",
    }
