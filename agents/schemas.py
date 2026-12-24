import re
from typing import Any
from pydantic import BaseModel, Field


class ProjectInput(BaseModel):
    project_name: str = Field(default="Environmental Decision Proposal", min_length=2)
    category: str = Field(default="Dam construction")
    description: str = Field(default="")
    location: str = Field(default="Jayakwadi Dam, Paithan")
    state: str = Field(default="Maharashtra")
    district: str = Field(default="Chhatrapati Sambhajinagar (Paithan / Jayakwadi)")
    project_scale: str = Field(default="Regional / Basin")
    latitude: float = Field(default=19.4856, ge=-90.0, le=90.0)
    longitude: float = Field(default=75.3706, ge=-180.0, le=180.0)
    scale_area_ha: float = Field(default=3500.0, ge=0.0)
    start_year: int = Field(default=2026, ge=1900, le=2100)
    completion_year: int = Field(default=2031, ge=1900, le=2150)
    benefits: str = Field(default="")
    concerns: str = Field(default="")
    # Water & Dam parameters
    annual_inflow_mcm: float = Field(default=2170.0, ge=0.0)
    proposed_storage_mcm: float = Field(default=1020.0, ge=0.0)
    baseline_downstream_mcm: float = Field(default=1450.0, ge=0.0)
    environmental_release_pct: int = Field(default=30, ge=0, le=100)
    water_demand_mcm: float = Field(default=0.0, ge=0.0)
    # Transport parameters
    annual_vehicle_km: float = Field(default=3200000.0, ge=0.0)
    emission_factor_kg_per_vehicle_km: float = Field(default=0.21, ge=0.0)
    # Forestry parameters
    historical_forest_area_ha: float = Field(default=100000.0, ge=0.0)
    current_forest_area_ha: float = Field(default=76000.0, ge=0.0)
    annual_deforestation_rate_pct: float = Field(default=1.5, ge=0.0, le=50.0)
    annual_restoration_ha: float = Field(default=300.0, ge=0.0)
    # Energy / Urban / Mining parameters
    capacity_mw: float = Field(default=150.0, ge=0.0)
    urban_population_added: int = Field(default=25000, ge=0)
    mining_depth_m: float = Field(default=45.0, ge=0.0)
    # Shared parameters
    affected_population: int = Field(default=4500, ge=0)
    rainfall_change_pct: float = Field(default=0.0, ge=-60.0, le=60.0)
    demand_growth_pct: float = Field(default=0.0, ge=-20.0, le=40.0)
    use_llm: bool = Field(default=True)


class AgentTraceEntry(BaseModel):
    agent_id: str
    agent_name: str
    status: str  # Completed | Completed with Warnings | Failed
    processing_stage: str
    completed_tasks: list[str] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    duration_ms: float = 0.0
    error: str | None = None


class ResearchOutput(BaseModel):
    summary: str
    geographical_context: str = ""
    environmental_factors: list[str]
    datasets: list[dict[str, Any]]
    rag_snippets: list[dict[str, Any]] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
    source_references: list[str] = Field(default_factory=list)


class ImpactOutput(BaseModel):
    model_name: str
    direct_impacts: list[str]
    indirect_impacts: list[str]
    biodiversity_risk: str = "Moderate (screening — field survey required)"
    social_risk: str = "Moderate"
    climate_risk: str = "Moderate"
    calculated_scenarios: list[dict[str, Any]]
    units: dict[str, str]
    assumptions: list[str]
    limitations: str


class ScenarioOutput(BaseModel):
    timeline_series: list[dict[str, Any]]
    horizon_highlights: list[str]
    assumptions_used: list[str] = Field(default_factory=list)


class SolutionOutput(BaseModel):
    alternatives: list[dict[str, Any]]
    comparison_matrix: list[dict[str, Any]] = Field(default_factory=list)
    recommended_option: str = ""
    why_better: str = ""
    mitigation_measures: list[str]
    restoration_strategies: list[str] = Field(default_factory=list)


class VerificationOutput(BaseModel):
    verified_items: list[str]
    modelled_items: list[str]
    calculation_checks: list[str] = Field(default_factory=list)
    consistency_checks: list[str] = Field(default_factory=list)
    missing_information: list[str]
    uncertainty_notes: list[str]
    data_quality_badge: str
    data_quality_score: int = 70


def extract_structured_from_description(description: str) -> dict[str, Any]:
    """
    Extract suggested category, start year, and missing assumptions
    from a natural-language project description.
    """
    txt = (description or "").lower()
    if any(k in txt for k in ["diversion", "canal transfer"]):
        category = "River diversion"
        missing = ["Annual river inflow (MCM)", "Diversion volume (MCM)", "Minimum downstream release (%)"]
    elif any(k in txt for k in ["dam", "river", "reservoir", "irrigation", "hydro"]):
        category = "Water and dams"
        missing = ["Annual river inflow (MCM)", "Proposed reservoir storage (MCM)", "Minimum downstream release (%)"]
    elif any(k in txt for k in ["highway", "road", "rail", "transport", "traffic", "metro"]):
        category = "Highway development"
        missing = ["Estimated annual vehicle-km", "Corridor length / land area (ha)"]
    elif any(k in txt for k in ["solar"]):
        category = "Solar energy projects"
        missing = ["Land area required (ha)", "Expected capacity (MW)"]
    elif any(k in txt for k in ["wind"]):
        category = "Wind energy projects"
        missing = ["Land area required (ha)", "Expected capacity (MW)"]
    elif any(k in txt for k in ["deforest", "logging", "tree clearing"]):
        category = "Deforestation"
        missing = ["Current forest area (ha)", "Annual loss rate (%)"]
    elif any(k in txt for k in ["afforest", "reforest", "forest", "tree", "conservation"]):
        category = "Afforestation"
        missing = ["Current forest area (ha)", "Annual restoration target (ha/yr)"]
    elif any(k in txt for k in ["mining", "quarry", "coal", "ore"]):
        category = "Mining activities"
        missing = ["Extraction area (ha)", "Mining depth (m)", "Groundwater proximity"]
    elif any(k in txt for k in ["factory", "industrial", "plant"]):
        category = "Industrial development"
        missing = ["Site area (ha)", "Water & energy demand"]
    elif any(k in txt for k in ["city", "urban", "township", "housing"]):
        category = "Urban expansion"
        missing = ["Development footprint (ha)", "Projected population"]
    elif any(k in txt for k in ["farm", "agricult", "crop"]):
        category = "Agricultural expansion"
        missing = ["Cultivated area (ha)", "Irrigation water demand"]
    else:
        category = "Other infrastructure projects"
        missing = ["Project footprint (ha)", "Nearby population"]

    years = [int(y) for y in re.findall(r"\b(20[2-6]\d)\b", description or "")]
    start_year = min(years) if years else 2026
    return {
        "suggested_category": category,
        "suggested_start_year": start_year,
        "missing_assumptions_to_confirm": missing,
    }
