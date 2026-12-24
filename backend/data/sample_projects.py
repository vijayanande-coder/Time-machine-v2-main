from typing import Any

SAMPLE_PROJECTS: dict[str, dict[str, Any]] = {
    "Deforestation & Forest Future Prediction (Illustrative Preset)": {
        "project_name": "Illustrative Forest Loss Prediction",
        "location": "Example Forest Region (fictional)",
        "domain": "Deforestation / Forestry",
        "plan": "Compare business-as-usual forest loss with conservation and restoration scenarios.",
        "horizon_years": 30,
        "historical_forest_area_ha": 100000.0,
        "current_forest_area_ha": 76000.0,
        "annual_forest_loss_ha": 920.0,
        "annual_deforestation_rate_pct": 1.5,
        "annual_restoration_ha": 300.0,
        "forest_base_year": 2025,
        "land_area_ha": 76000.0,
        "affected_population": 2400,
        "latitude": 12.1500,
        "longitude": 76.2500,
        "rainfall_change_pct": 0.0,
    },
    "River Dam & Reservoir Proposal (Illustrative Basin)": {
        "project_name": "Upper Basin Multi-Purpose Dam",
        "location": "Himalayan Foothills Basin (Illustrative Coordinates)",
        "domain": "Water / dam / river",
        "plan": (
            "Construct a medium-head storage dam to regulate seasonal river flow for irrigation, "
            "municipal water supply, and peak hydropower generation while maintaining downstream ecological flows."
        ),
        "horizon_years": 30,
        "annual_inflow_mcm": 1200.0,
        "proposed_storage_mcm": 360.0,
        "baseline_downstream_mcm": 950.0,
        "environmental_release_pct": 30,
        "annual_vehicle_km": 50000.0,
        "emission_factor_kg_per_vehicle_km": 0.22,
        "land_area_ha": 620.0,
        "affected_population": 1850,
        "latitude": 30.3753,
        "longitude": 78.4804,
        "rainfall_change_pct": 0.0,
    },
    "Clean Transit Corridor (Urban Mobility)": {
        "project_name": "East-West Electric Bus & Rail Corridor",
        "location": "Metropolitan Valley Corridor (Illustrative)",
        "domain": "Transport",
        "plan": (
            "Replace high-congestion diesel commuter corridors with dedicated electric rapid transit "
            "and last-mile pedestrian/cycling infrastructure."
        ),
        "horizon_years": 20,
        "annual_inflow_mcm": 0.0,
        "proposed_storage_mcm": 0.0,
        "baseline_downstream_mcm": 0.0,
        "environmental_release_pct": 30,
        "annual_vehicle_km": 4500000.0,
        "emission_factor_kg_per_vehicle_km": 0.19,
        "land_area_ha": 85.0,
        "affected_population": 420,
        "latitude": 28.6139,
        "longitude": 77.2090,
        "rainfall_change_pct": 0.0,
    },
    "Urban Riverfront & Wetland Restoration": {
        "project_name": "Floodplain Sponge Park & Urban Renewal",
        "location": "Lower Delta Urban Floodplain (Illustrative)",
        "domain": "Urban development / land use",
        "plan": (
            "Convert 320 hectares of vulnerable peri-urban floodplain into restored wetlands, "
            "bioswales, and elevated green transit corridors instead of concrete embankments."
        ),
        "horizon_years": 30,
        "annual_inflow_mcm": 600.0,
        "proposed_storage_mcm": 90.0,
        "baseline_downstream_mcm": 540.0,
        "environmental_release_pct": 45,
        "annual_vehicle_km": 120000.0,
        "emission_factor_kg_per_vehicle_km": 0.18,
        "land_area_ha": 320.0,
        "affected_population": 350,
        "latitude": 22.5726,
        "longitude": 88.3639,
        "rainfall_change_pct": 0.0,
    },
}
