from typing import Any
from agents.schemas import ImpactOutput
from simulation.environmental_model import compute_domain_analyses, run_category_simulation


def impact_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    Agent 2: Environmental Impact Agent
    Runs scientific screening models and produces structured domain analyses covering
    Water, Land-Use, Climate, Forestry & Environment, and Transportation.
    """
    inp = state["inputs"]
    datasets = state.get("datasets", [])
    sim = run_category_simulation(inp)
    domains = compute_domain_analyses(inp, datasets, sim)

    cat = str(inp.get("category", "Dam construction")).lower()
    pop = int(inp.get("affected_population", 0) or 0)
    area = float(inp.get("scale_area_ha", 0.0) or 0.0)

    if any(k in cat for k in ("water", "dam", "river")):
        direct = [
            "Flow regulation or diversion alters downstream water volume, especially during dry-season months.",
            f"Reservoir/project footprint (~{area:,.0f} ha) inundates valley land and may displace local homes or farmland.",
        ]
        indirect = [
            "Reduced seasonal river pulses can stress aquatic habitats, wetlands, and downstream groundwater recharge.",
            "Stored water improves regional irrigation reliability and municipal water security if managed fairly.",
        ]
        bio_risk = "High (aquatic & riparian habitat alteration — field ecology survey required)"
    elif any(k in cat for k in ("highway", "transport", "road")):
        direct = [
            f"Corridor development (~{area:,.0f} ha) clears edge vegetation and raises noise/particulate levels.",
            "Operational vehicle movement produces continuous CO2e emissions based on fleet efficiency.",
        ]
        indirect = [
            "Linear corridors fragment wildlife migration paths unless crossings are integrated.",
            "Improved freight speed can lower idling emissions and expand rural market access.",
        ]
        bio_risk = "High near forest corridors (fragmentation risk)" if area >= 200 else "Moderate"
    elif "deforest" in cat:
        direct = [
            "Tree clearing directly removes standing biomass, habitat cover, and carbon storage.",
            "Exposed soil accelerates erosion, siltation, and localized warming.",
        ]
        indirect = [
            "Loss of watershed retention increases flash-runoff and dry-season water scarcity.",
            "Biodiversity declines disproportionately where intact canopy corridors are broken.",
        ]
        bio_risk = "High (direct habitat and canopy loss)"
    elif "afforest" in cat or "conservation" in cat:
        direct = [
            "Native canopy restoration improves soil organic matter, shade, and groundwater infiltration.",
            "Long-term sequestration builds terrestrial carbon stocks if sapling survival is maintained.",
        ]
        indirect = [
            "Restored corridors reconnect fragmented habitats and buffer agricultural land from erosion.",
            "Community stewardship creates local livelihood co-benefits.",
        ]
        bio_risk = "Low / Positive ecological trajectory"
    elif "mining" in cat:
        direct = [
            "Open extraction removes topsoil and overburden, causing heavy land disturbance and dust emissions.",
            "Dewatering activities can lower local water tables and alter drainage patterns.",
        ]
        indirect = [
            "Runoff carrying sediments or minerals threatens nearby streams and farmlands.",
            "Post-mining reclamation is costly and requires long-term monitoring.",
        ]
        bio_risk = "High (habitat clearing, noise, runoff exposure)"
    else:
        direct = [
            f"Developing ~{area:,.0f} ha converts existing land and disturbs topsoil and vegetative cover.",
            "Construction and operations increase local water, energy, and material demand.",
        ]
        indirect = [
            "Impervious surfaces and drainage changes can alter local flood runoff and urban heat.",
            "Local economic activity and infrastructure access may improve alongside resource pressure.",
        ]
        bio_risk = "Moderate (depends on site ecological sensitivity — survey required)"

    social_risk = "High" if pop >= 2500 else ("Moderate" if pop >= 500 else "Low–Moderate")
    rain_shift = abs(float(inp.get("rainfall_change_pct", 0.0) or 0.0))
    climate_risk = "High sensitivity" if rain_shift >= 15 else ("Moderate sensitivity" if rain_shift >= 5 else "Baseline sensitivity")

    out = ImpactOutput(
        model_name=sim["model_name"],
        direct_impacts=direct,
        indirect_impacts=indirect,
        biodiversity_risk=bio_risk,
        social_risk=f"{social_risk} (~{pop:,} estimated affected residents)",
        climate_risk=climate_risk,
        calculated_scenarios=sim["scenarios"],
        units=sim["units"],
        assumptions=sim["assumptions"],
        limitations=sim["limitations"],
    )
    return {
        "impact_output": out.model_dump(),
        "sim_result": sim,
        "scenarios": sim["scenarios"],
        "domain_analyses": domains,
        "forest_projection": sim.get("forest_projection"),
    }
