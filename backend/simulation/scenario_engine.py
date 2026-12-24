from typing import Any
from backend.simulation.engine import run_simulation_suite
from backend.tools.data_loader import normalize_inputs


def run_four_scenario_comparison(raw_inputs: dict[str, Any]) -> dict[str, Any]:
    """
    Run the 4 required decision comparison scenarios in plain language:
    1. Existing condition — no proposed project
    2. Original proposed project
    3. Sustainable alternative
    4. Reduced-impact alternative
    Supports Dam construction (flagship), Road, Urbanisation, Deforestation,
    Industrial, Transport, Renewable energy, and Other.
    """
    i = normalize_inputs(raw_inputs)
    project_type = str(raw_inputs.get("project_type_choice") or i.get("domain") or "Dam construction")

    # Map simplified project types to internal simulation domains
    pt_lower = project_type.lower()
    if "dam" in pt_lower or "water" in pt_lower:
        i["domain"] = "Water / dam / river"
    elif "deforest" in pt_lower or "forest" in pt_lower:
        i["domain"] = "Deforestation / Forestry"
    elif "transport" in pt_lower or "road" in pt_lower:
        i["domain"] = "Transport"
    else:
        i["domain"] = "Urban development / land use"

    suite = run_simulation_suite(i)
    details = suite["scenario_details"]

    # Map to the 4 clean user-facing scenarios
    if i["domain"] == "Deforestation / Forestry":
        # Reorder/label forestry scenarios into the 4 clean slots
        by_name = {d["scenario"]: d for d in details}
        bau = by_name.get("Business as usual", details[0])
        cons = by_name.get("Conservation", details[min(1, len(details) - 1)])
        rest = by_name.get("Conservation + restoration", details[-1])
        ordered = [
            {**cons, "scenario": "1. Existing condition — conservation baseline"},
            {**bau, "scenario": "2. Original proposed project (Business as usual)"},
            {**rest, "scenario": "3. Sustainable alternative (Conservation + restoration)"},
            {**cons, "scenario": "4. Reduced-impact alternative (Conservation)"},
        ]
    else:
        by_prefix = {d["scenario"][0]: d for d in details if d.get("scenario")}
        ordered = [
            {**by_prefix.get("4", details[-1]), "scenario": "1. Existing condition — no proposed project"},
            {**by_prefix.get("1", details[0]), "scenario": "2. Original proposed project"},
            {**by_prefix.get("2", details[1]), "scenario": "3. Sustainable alternative"},
            {**by_prefix.get("3", details[2]), "scenario": "4. Reduced-impact alternative"},
        ]

    summary_rows = []
    for d in ordered:
        row = {"scenario": d["scenario"]}
        for k, v in d.items():
            if k in (
                "estimated_downstream_flow_mcm",
                "assumed_retained_volume_mcm",
                "estimated_inundation_ha",
                "illustrative_displaced_pop",
                "ecosystem_continuity_index",
                "estimated_emissions_tonnes_co2e",
                "estimated_footprint_ha",
                "sustainability_score",
                "projected_5yr_ha",
                "projected_10yr_ha",
                "projected_30yr_ha",
                "projected_30yr_loss_pct",
            ):
                row[k] = v
        summary_rows.append(row)

    return {
        "inputs": i,
        "project_type": project_type,
        "method": suite["method"],
        "scenarios": summary_rows,
        "scenario_details": ordered,
        "forest_projection": suite.get("forest_projection"),
    }
