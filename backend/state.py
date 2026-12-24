from typing import TypedDict, Any


class TimeMachineState(TypedDict, total=False):
    """Shared workflow state passed across the 3-stage LangGraph pipeline."""

    inputs: dict[str, Any]

    # Project & location metadata
    project_name: str
    location: str
    domain: str
    horizon_years: int
    run_timestamp: str
    mode: str
    location_profile: dict[str, Any]
    location_image: dict[str, Any]

    # Stage 1: Data Explorer
    data_sources: list[dict[str, Any]]
    data_profile: dict[str, Any]
    data_quality: list[str]

    # Stage 2: Impact Analyser
    impacts: dict[str, Any]
    scenarios: list[dict[str, Any]]
    scenario_details: list[dict[str, Any]]
    forest_projection: dict[str, Any]
    consequences: list[str]
    uncertainties: list[str]

    # Stage 3: Future Explorer
    temporal_context: dict[str, Any]
    mitigations: list[str]
    what_we_found: str
    executive_summary: str
    key_findings: list[str]
    limitations: list[str]
    evidence_notes: list[str]

    # Diagnostics
    stage_timings: dict[str, float]
    warnings: list[str]
