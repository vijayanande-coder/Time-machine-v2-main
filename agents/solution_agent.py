from typing import Any
from agents.schemas import SolutionOutput

CRITERIA_WEIGHTS = {
    "env_impact_score": 0.25,
    "water_efficiency_score": 0.20,
    "land_efficiency_score": 0.15,
    "social_equity_score": 0.15,
    "sustainability_score": 0.15,
    "feasibility_score": 0.10,
}


def _weighted_total(row: dict[str, Any]) -> float:
    return round(
        sum(float(row.get(k, 50.0)) * w for k, w in CRITERIA_WEIGHTS.items()), 1
    )


def solution_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    Agent 4: Solution Agent
    Generates transparent decision comparisons across Original Proposed Decision,
    Alternative 1, Alternative 2, and Sustainable Alternative, with explicit criteria weights.
    Never invents financial cost estimates.
    """
    inp = state["inputs"]
    cat = str(inp.get("category", "Dam construction")).lower()
    area = float(inp.get("scale_area_ha", 3500.0) or 3500.0)
    pop = int(inp.get("affected_population", 0) or 0)
    cost_note = "Not estimated (requires site BOQ & feasibility study)"

    if any(k in cat for k in ("water", "dam", "river")):
        inflow = float(inp.get("annual_inflow_mcm", 2170.0) or 2170.0)
        alternatives = [
            {
                "option": "Original Proposed Decision",
                "environmental_impact": "High downstream flow alteration & valley inundation",
                "water_requirements": f"Stores up to {inp.get('proposed_storage_mcm', 1020):,.0f} MCM/yr",
                "land_requirements": f"{area:,.0f} ha inundation footprint",
                "estimated_cost": cost_note,
                "social_impact": f"Higher displacement risk (~{pop:,} residents)",
                "sustainability_outlook": "Weak dry-season resilience under climate drift",
                "feasibility": "Standard engineering",
                "remaining_risks": "Downstream dry-season shortages & siltation",
                "env_impact_score": 38, "water_efficiency_score": 52, "land_efficiency_score": 40,
                "social_equity_score": 42, "sustainability_score": 44, "feasibility_score": 78,
            },
            {
                "option": "Alternative 1: Minimum Environmental Flow",
                "environmental_impact": "Moderate — protects aquatic ecosystems year-round",
                "water_requirements": f"Reserves {max(30, int(inp.get('environmental_release_pct', 30)))}% inflow ({inflow*0.30:,.0f} MCM/yr)",
                "land_requirements": f"{area:,.0f} ha (same footprint)",
                "estimated_cost": cost_note,
                "social_impact": f"Protects downstream farmers & fisheries; ~{pop:,} upstream affected",
                "sustainability_outlook": "Moderate-Good",
                "feasibility": "High (operational gate rule)",
                "remaining_risks": "Lower peak storage during severe drought years",
                "env_impact_score": 66, "water_efficiency_score": 72, "land_efficiency_score": 48,
                "social_equity_score": 68, "sustainability_score": 70, "feasibility_score": 88,
            },
            {
                "option": "Alternative 2: Scaled Storage + Seasonal Releases",
                "environmental_impact": "Low-Moderate — smaller reservoir mimics monsoon pulses",
                "water_requirements": f"70% storage + 35% ecological release floor",
                "land_requirements": f"{area*0.68:,.0f} ha (-32% inundation)",
                "estimated_cost": cost_note,
                "social_impact": f"~{int(pop*0.55):,} affected (-45% vs original)",
                "sustainability_outlook": "Good",
                "feasibility": "Moderate-High (telemetry gate ops)",
                "remaining_risks": "Needs reliable seasonal inflow forecasting",
                "env_impact_score": 76, "water_efficiency_score": 79, "land_efficiency_score": 72,
                "social_equity_score": 76, "sustainability_score": 78, "feasibility_score": 74,
            },
            {
                "option": "Sustainable Alternative: Compact Storage + Drip + Recharge",
                "environmental_impact": "Low — restores watershed & sustains river ecology",
                "water_requirements": "50% storage + 42% eco-flow + demand efficiency",
                "land_requirements": f"{area*0.45:,.0f} ha (-55% inundation)",
                "estimated_cost": cost_note,
                "social_impact": f"~{int(pop*0.28):,} affected (-72% vs original)",
                "sustainability_outlook": "Strong long-term drought & ecological resilience",
                "feasibility": "High over 5–10 year phased rollout",
                "remaining_risks": "Requires multi-agency governance & farmer adoption",
                "env_impact_score": 89, "water_efficiency_score": 90, "land_efficiency_score": 86,
                "social_equity_score": 88, "sustainability_score": 92, "feasibility_score": 72,
            },
        ]
        mitigations = [
            "Enforce a guaranteed minimum environmental flow downstream (35–42% of inflow), especially in dry months.",
            "Adopt adaptive seasonal gate release schedules aligned with monsoon and downstream farming calendars.",
            "Pair scaled reservoir storage with drip/sprinkler irrigation modernization and watershed recharge.",
            "Establish sediment-bypass protocols, fish passages, and participatory resettlement safeguards.",
        ]
        restorations = [
            "Riparian buffer plantation along reservoir margins and downstream banks.",
            "Check-dams, contour trenching, and farm-pond recharge in the upper catchment.",
        ]
    elif any(k in cat for k in ("highway", "transport", "road")):
        vkm = float(inp.get("annual_vehicle_km", 3200000.0) or 3200000.0)
        alternatives = [
            {
                "option": "Original Proposed Decision",
                "environmental_impact": "Higher land clearing, edge fragmentation & vehicle emissions",
                "water_requirements": "Construction dust-suppression demand",
                "land_requirements": f"{area:,.0f} ha corridor",
                "estimated_cost": cost_note,
                "social_impact": "Noise & community severance along alignment",
                "sustainability_outlook": "Weak if traffic grows unimpeded",
                "feasibility": "Standard highway engineering",
                "remaining_risks": "Induced traffic demand over 10–20 years",
                "env_impact_score": 42, "water_efficiency_score": 60, "land_efficiency_score": 48,
                "social_equity_score": 52, "sustainability_score": 45, "feasibility_score": 82,
            },
            {
                "option": "Alternative 1: Eco-Routing + Stormwater Bioswales",
                "environmental_impact": "Moderate — avoids intact forest patches",
                "water_requirements": "Reduced runoff pollution via bioswales",
                "land_requirements": f"{area*0.82:,.0f} ha",
                "estimated_cost": cost_note,
                "social_impact": "Lower settlement disruption",
                "sustainability_outlook": "Moderate",
                "feasibility": "High",
                "remaining_risks": "Tailpipe emissions remain with ICE fleet",
                "env_impact_score": 64, "water_efficiency_score": 74, "land_efficiency_score": 68,
                "social_equity_score": 68, "sustainability_score": 64, "feasibility_score": 80,
            },
            {
                "option": "Alternative 2: Wildlife Crossings + Upgraded Alignment",
                "environmental_impact": "Low-Moderate — preserves corridor connectivity",
                "water_requirements": "Standard + permeable shoulders",
                "land_requirements": f"{area*0.75:,.0f} ha",
                "estimated_cost": cost_note,
                "social_impact": "Reduced human–wildlife conflict & roadkill",
                "sustainability_outlook": "Good",
                "feasibility": "Moderate-High (overpass/underpass structures)",
                "remaining_risks": "Requires ongoing maintenance of crossings",
                "env_impact_score": 74, "water_efficiency_score": 76, "land_efficiency_score": 74,
                "social_equity_score": 74, "sustainability_score": 72, "feasibility_score": 74,
            },
            {
                "option": "Sustainable Alternative: Electric Transit + Rail Freight Shift",
                "environmental_impact": f"Low — cuts operational CO₂e (~58% reduction on {vkm:,.0f} vkm/yr)",
                "water_requirements": "Low",
                "land_requirements": f"{area*0.55:,.0f} ha (-45% footprint)",
                "estimated_cost": cost_note,
                "social_impact": "Cleaner air & equitable public mobility",
                "sustainability_outlook": "Strong long-term decarbonization alignment",
                "feasibility": "Moderate (phased grid/rail investment)",
                "remaining_risks": "Requires last-mile feeder integration",
                "env_impact_score": 90, "water_efficiency_score": 86, "land_efficiency_score": 88,
                "social_equity_score": 88, "sustainability_score": 92, "feasibility_score": 66,
            },
        ]
        mitigations = [
            "Construct wildlife underpasses/overpasses where alignments intersect ecological corridors.",
            "Install vegetated stormwater bioswales and noise barriers near settlements.",
            "Co-invest in electrified bus/freight lanes and rail modal-shift infrastructure.",
        ]
        restorations = [
            "Native roadside shelterbelts to stabilize slopes and absorb particulates.",
            "Compensatory native corridor restoration linked to fragmented habitats.",
        ]
    elif any(k in cat for k in ("forest", "conservation")):
        alternatives = [
            {
                "option": "Original Proposed Decision",
                "environmental_impact": "Baseline trajectory per project description",
                "water_requirements": "Low (watershed retention sensitive)",
                "land_requirements": f"{area:,.0f} ha project scope",
                "estimated_cost": cost_note,
                "social_impact": "Depends on local community access rights",
                "sustainability_outlook": "Moderate" if "afforest" in cat else "High loss risk",
                "feasibility": "Standard forest administration",
                "remaining_risks": "Wildfire, grazing pressure, sapling mortality",
                "env_impact_score": 68 if "afforest" in cat else 28,
                "water_efficiency_score": 70 if "afforest" in cat else 35,
                "land_efficiency_score": 65 if "afforest" in cat else 32,
                "social_equity_score": 62 if "afforest" in cat else 38,
                "sustainability_score": 70 if "afforest" in cat else 30,
                "feasibility_score": 78,
            },
            {
                "option": "Alternative 1: Protected Buffer Zones",
                "environmental_impact": "Moderate-High protection against encroachment",
                "water_requirements": "Improves local infiltration",
                "land_requirements": "Core + buffer zoning",
                "estimated_cost": cost_note,
                "social_impact": "Needs fair livelihood alternatives for buffer users",
                "sustainability_outlook": "Good",
                "feasibility": "High",
                "remaining_risks": "Enforcement funding continuity",
                "env_impact_score": 78, "water_efficiency_score": 78, "land_efficiency_score": 74,
                "social_equity_score": 70, "sustainability_score": 78, "feasibility_score": 82,
            },
            {
                "option": "Alternative 2: Agroforestry & Sustainable Harvest",
                "environmental_impact": "Balances tree cover with rural income",
                "water_requirements": "Moderate soil moisture conservation",
                "land_requirements": "Mixed-use mosaic",
                "estimated_cost": cost_note,
                "social_impact": "Strong rural livelihood co-benefits",
                "sustainability_outlook": "Good-Strong",
                "feasibility": "High",
                "remaining_risks": "Longer maturation timeline for canopy",
                "env_impact_score": 82, "water_efficiency_score": 82, "land_efficiency_score": 80,
                "social_equity_score": 86, "sustainability_score": 84, "feasibility_score": 80,
            },
            {
                "option": "Sustainable Alternative: Native Restoration + Community Stewardship",
                "environmental_impact": "Highest biodiversity, carbon & watershed recovery",
                "water_requirements": "Enhances groundwater recharge",
                "land_requirements": "Priority degraded watershed corridors",
                "estimated_cost": cost_note,
                "social_impact": "Community-owned forest governance & jobs",
                "sustainability_outlook": "Strongest 30-year ecological trajectory",
                "feasibility": "Moderate-High with long-term financing",
                "remaining_risks": "Climate-induced drought stress on saplings",
                "env_impact_score": 94, "water_efficiency_score": 92, "land_efficiency_score": 90,
                "social_equity_score": 90, "sustainability_score": 95, "feasibility_score": 74,
            },
        ]
        mitigations = [
            "Prioritize native multi-species planting instead of monoculture plantations.",
            "Establish community firebreaks, grazing agreements, and drought-year watering.",
            "Track survival rates annually using satellite imagery and ground plots.",
        ]
        restorations = [
            "Assisted natural regeneration (ANR) along degraded stream catchments.",
            "Native seed-bank nurseries managed by local village committees.",
        ]
    else:
        alternatives = [
            {
                "option": "Original Proposed Decision",
                "environmental_impact": f"Full site conversion ({area:,.0f} ha) & resource demand",
                "water_requirements": "Unoptimized operational demand",
                "land_requirements": f"{area:,.0f} ha",
                "estimated_cost": cost_note,
                "social_impact": f"Local disturbance (~{pop:,} estimated affected)",
                "sustainability_outlook": "Moderate-Weak",
                "feasibility": "Standard delivery",
                "remaining_risks": "Habitat fragmentation, runoff & resource stress",
                "env_impact_score": 44, "water_efficiency_score": 48, "land_efficiency_score": 45,
                "social_equity_score": 52, "sustainability_score": 46, "feasibility_score": 82,
            },
            {
                "option": "Alternative 1: Phased Rollout + Green Buffers",
                "environmental_impact": "Moderate — 28% smaller initial conversion",
                "water_requirements": "Basic rainwater harvesting & reuse",
                "land_requirements": f"{area*0.72:,.0f} ha",
                "estimated_cost": cost_note,
                "social_impact": f"~{int(pop*0.60):,} affected (-40%)",
                "sustainability_outlook": "Moderate-Good",
                "feasibility": "High",
                "remaining_risks": "Requires phased zoning compliance",
                "env_impact_score": 66, "water_efficiency_score": 68, "land_efficiency_score": 68,
                "social_equity_score": 68, "sustainability_score": 68, "feasibility_score": 80,
            },
            {
                "option": "Alternative 2: Brownfield / Degraded-Site Relocation",
                "environmental_impact": "Low-Moderate — avoids intact agricultural/forest land",
                "water_requirements": "Closed-loop recycling target",
                "land_requirements": f"{area*0.60:,.0f} ha (reused land)",
                "estimated_cost": cost_note,
                "social_impact": "Lower displacement of active farms",
                "sustainability_outlook": "Good",
                "feasibility": "Moderate (site remediation checks)",
                "remaining_risks": "Possible legacy contamination assessment needed",
                "env_impact_score": 78, "water_efficiency_score": 78, "land_efficiency_score": 82,
                "social_equity_score": 76, "sustainability_score": 78, "feasibility_score": 68,
            },
            {
                "option": "Sustainable Alternative: Compact Dual-Use + Zero-Discharge Design",
                "environmental_impact": "Low — integrates native cover, water recycling & clean power",
                "water_requirements": "Dry-cooling / closed-loop water reuse",
                "land_requirements": f"{area*0.48:,.0f} ha (-52% footprint)",
                "estimated_cost": cost_note,
                "social_impact": f"~{int(pop*0.30):,} affected (-70%) with livelihood co-benefits",
                "sustainability_outlook": "Strongest long-term environmental performance",
                "feasibility": "Moderate-High with upfront design standards",
                "remaining_risks": "Requires continuous compliance monitoring",
                "env_impact_score": 88, "water_efficiency_score": 88, "land_efficiency_score": 86,
                "social_equity_score": 84, "sustainability_score": 90, "feasibility_score": 72,
            },
        ]
        mitigations = [
            "Prioritize degraded or brownfield land over intact agricultural or forest parcels.",
            "Integrate closed-loop water recycling, rainwater harvesting, and permeable drainage.",
            "Maintain native perimeter vegetation buffers and continuous post-project monitoring.",
        ]
        restorations = [
            "Topsoil stockpiling and phased native re-vegetation of disturbed edges.",
            "Community green-space and groundwater recharge ponds within project boundaries.",
        ]

    # Attach transparent weighted score to every option
    matrix = []
    for alt in alternatives:
        score = _weighted_total(alt)
        alt["weighted_score"] = score
        matrix.append(
            {
                "Option": alt["option"],
                "Weighted Score (0–100)": score,
                "Environmental Impact (25%)": alt["env_impact_score"],
                "Water Efficiency (20%)": alt["water_efficiency_score"],
                "Land Efficiency (15%)": alt["land_efficiency_score"],
                "Social Equity (15%)": alt["social_equity_score"],
                "Long-term Sustainability (15%)": alt["sustainability_score"],
                "Feasibility (10%)": alt["feasibility_score"],
                "Estimated Cost": alt["estimated_cost"],
            }
        )

    best = max(alternatives, key=lambda a: a["weighted_score"])
    orig = alternatives[0]
    delta = round(best["weighted_score"] - orig["weighted_score"], 1)
    why_better = (
        f"**{best['option']}** achieves the highest transparent weighted score "
        f"(**{best['weighted_score']}/100**, **{delta:+.1f}** points above the Original Proposed Decision) "
        f"under weights: Environmental Impact 25%, Water Efficiency 20%, Land Efficiency 15%, "
        f"Social Equity 15%, Long-term Sustainability 15%, and Implementation Feasibility 10%. "
        f"It reduces direct footprint/resource pressure while keeping implementation feasible. "
        f"No financial cost estimates are invented — site BOQ and engineering studies are required."
    )

    out = SolutionOutput(
        alternatives=alternatives,
        comparison_matrix=matrix,
        recommended_option=best["option"],
        why_better=why_better,
        mitigation_measures=mitigations,
        restoration_strategies=restorations,
    )
    return {
        "solution_output": out.model_dump(),
        "alternatives": alternatives,
        "comparison_matrix": matrix,
        "mitigations": mitigations,
    }
