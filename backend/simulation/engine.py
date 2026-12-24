from typing import Any
from backend.simulation.forestry import run_forestry_projection
from backend.tools.data_loader import normalize_inputs


def _water_scenarios(i: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Compute 5 transparent screening scenarios for Water / dam / river projects.
    Returns (summary_rows, detailed_scenarios).
    """
    inflow_raw = float(i["annual_inflow_mcm"])
    rain_delta = float(i.get("rainfall_change_pct", 0.0)) / 100.0
    inflow = max(0.0, inflow_raw * (1.0 + rain_delta))
    storage = float(i["proposed_storage_mcm"])
    baseline = max(0.0, float(i["baseline_downstream_mcm"]) * (1.0 + rain_delta))
    release_pct = int(i["environmental_release_pct"])
    area_ha = float(i["land_area_ha"])
    pop = int(i["affected_population"])

    custom_scale = int(i.get("custom_storage_scale_pct", 75)) / 100.0
    custom_rel_pct = int(i.get("custom_release_pct", 40))
    custom_demand_red = int(i.get("custom_demand_reduction_pct", 15)) / 100.0

    orig_retained = min(storage, inflow * 0.45)
    orig_flow = max(0.0, baseline - orig_retained)
    orig_flow_eff = max(0.0, orig_flow)
    orig_ecosystem_idx = round(max(10.0, min(95.0, (orig_flow_eff / max(1.0, baseline)) * 78.0)), 1)

    sust_storage = storage * 0.50
    sust_retained = min(sust_storage, inflow * 0.30)
    sust_floor = inflow * (max(release_pct, 42) / 100.0)
    sust_flow = max(max(0.0, baseline - sust_retained), sust_floor)
    sust_area = round(area_ha * 0.45, 1)
    sust_pop = int(round(pop * 0.28))
    sust_ecosystem_idx = round(max(10.0, min(98.0, (sust_flow / max(1.0, baseline)) * 88.0 + 6.0)), 1)

    red_storage = storage * 0.70
    red_retained = min(red_storage, inflow * 0.38)
    red_floor = inflow * (max(release_pct, 35) / 100.0)
    red_flow = max(max(0.0, baseline - red_retained), red_floor)
    red_area = round(area_ha * 0.68, 1)
    red_pop = int(round(pop * 0.55))
    red_ecosystem_idx = round(max(10.0, min(95.0, (red_flow / max(1.0, baseline)) * 84.0)), 1)

    nop_flow = baseline
    nop_ecosystem_idx = 86.0

    usr_storage = storage * custom_scale * (1.0 - custom_demand_red * 0.4)
    usr_retained = min(usr_storage, inflow * 0.42)
    usr_floor = inflow * (custom_rel_pct / 100.0)
    usr_flow = max(max(0.0, baseline - usr_retained), usr_floor)
    usr_area = round(area_ha * custom_scale * (1.0 - custom_demand_red * 0.25), 1)
    usr_pop = int(round(pop * min(1.3, custom_scale)))
    usr_ecosystem_idx = round(max(10.0, min(98.0, (usr_flow / max(1.0, baseline)) * 85.0)), 1)

    specs = [
        {
            "scenario": "1. Original Proposal",
            "estimated_downstream_flow_mcm": round(orig_flow_eff, 2),
            "assumed_retained_volume_mcm": round(orig_retained, 2),
            "estimated_inundation_ha": round(area_ha, 1),
            "illustrative_displaced_pop": pop,
            "ecosystem_continuity_index": orig_ecosystem_idx,
            "assumptions": [
                f"Full proposed storage ({storage:.1f} MCM) with {rain_delta*100:+.0f}% inflow sensitivity.",
                f"Nominal environmental release target {release_pct}% (not enforced as hard floor if deficit occurs).",
            ],
            "environmental_consequences": (
                f"Reduces downstream annual flow to {orig_flow_eff:.1f} MCM/yr (~{orig_flow_eff/max(1.0,baseline)*100:.0f}% "
                f"of baseline) and alters {area_ha:.0f} ha of valley habitat."
            ),
            "social_economic": (
                f"Maximizes nominal storage ({orig_retained:.1f} MCM) for irrigation/hydropower, "
                f"but exposes ~{pop:,} residents to resettlement/land-use disruption."
            ),
            "uncertainty": "No river-routing, sediment trapping, evaporation, or seasonal peak-flow model included.",
            "mitigations": [
                "Enforce seasonal environmental flow releases.",
                "Add fish passage and sediment bypass infrastructure.",
            ],
        },
        {
            "scenario": "2. Sustainable Alternative",
            "estimated_downstream_flow_mcm": round(sust_flow, 2),
            "assumed_retained_volume_mcm": round(max(0.0, inflow - sust_flow), 2),
            "estimated_inundation_ha": sust_area,
            "illustrative_displaced_pop": sust_pop,
            "ecosystem_continuity_index": sust_ecosystem_idx,
            "assumptions": [
                "50% smaller storage footprint paired with watershed restoration & demand-side efficiency.",
                f"Enforced minimum environmental release floor of {max(release_pct, 42)}% of inflow.",
            ],
            "environmental_consequences": (
                f"Preserves {sust_flow:.1f} MCM/yr downstream flow and cuts land inundation by ~55% ({sust_area:.0f} ha)."
            ),
            "social_economic": (
                f"Reduces estimated affected population to ~{sust_pop:,} while delivering distributed water security."
            ),
            "uncertainty": "Requires demand-management adoption and off-stream/conjunctive groundwater validation.",
            "mitigations": [
                "Pair with check-dams, wetland buffers, and drip-irrigation efficiency incentives.",
            ],
        },
        {
            "scenario": "3. Reduced-Impact Alternative",
            "estimated_downstream_flow_mcm": round(red_flow, 2),
            "assumed_retained_volume_mcm": round(max(0.0, inflow - red_flow), 2),
            "estimated_inundation_ha": red_area,
            "illustrative_displaced_pop": red_pop,
            "ecosystem_continuity_index": red_ecosystem_idx,
            "assumptions": [
                "70% of original storage capacity with a 35%+ environmental release floor.",
            ],
            "environmental_consequences": (
                f"Maintains {red_flow:.1f} MCM/yr downstream and limits land footprint to {red_area:.0f} ha."
            ),
            "social_economic": (
                f"Balances moderate water storage with ~45% lower population displacement (~{red_pop:,} residents)."
            ),
            "uncertainty": "Hydropower peaking economics vs. release floor compliance require basin-specific study.",
            "mitigations": [
                "Dynamic gate operation aligned with monsoon/dry-season ecological triggers.",
            ],
        },
        {
            "scenario": "4. No-Project Baseline",
            "estimated_downstream_flow_mcm": round(nop_flow, 2),
            "assumed_retained_volume_mcm": 0.0,
            "estimated_inundation_ha": 0.0,
            "illustrative_displaced_pop": 0,
            "ecosystem_continuity_index": nop_ecosystem_idx,
            "assumptions": [
                "No dam constructed; river corridor remains in current state under selected climate sensitivity.",
            ],
            "environmental_consequences": (
                f"Zero new inundation; natural flow regime ({nop_flow:.1f} MCM/yr) remains intact."
            ),
            "social_economic": (
                "Zero construction displacement, but foregoes new centralized water storage and hydro generation."
            ),
            "uncertainty": "Existing seasonal drought/flood variability remains unmanaged without non-structural measures.",
            "mitigations": [
                "Invest in floodplain zoning, rainwater harvesting, and early-warning systems.",
            ],
        },
        {
            "scenario": "5. User-Defined Alternative",
            "estimated_downstream_flow_mcm": round(usr_flow, 2),
            "assumed_retained_volume_mcm": round(max(0.0, inflow - usr_flow), 2),
            "estimated_inundation_ha": usr_area,
            "illustrative_displaced_pop": usr_pop,
            "ecosystem_continuity_index": usr_ecosystem_idx,
            "assumptions": [
                f"Custom storage scale: {int(custom_scale*100)}% | Release floor: {custom_rel_pct}% | "
                f"Demand reduction: {int(custom_demand_red*100)}% | Mitigation: {i.get('custom_mitigation_investment')}.",
            ],
            "environmental_consequences": (
                f"Delivers {usr_flow:.1f} MCM/yr downstream flow across an illustrative {usr_area:.0f} ha footprint."
            ),
            "social_economic": (
                f"Estimated {usr_pop:,} affected residents under user-tuned engineering and conservation levers."
            ),
            "uncertainty": "Sensitivity reflects user-adjusted screening levers; site calibration still required.",
            "mitigations": [
                "Validate custom release floor against critical dry-season aquatic habitat thresholds.",
            ],
        },
    ]

    summary_rows = [
        {
            "scenario": s["scenario"],
            "estimated_downstream_flow_mcm": s["estimated_downstream_flow_mcm"],
            "assumed_retained_volume_mcm": s["assumed_retained_volume_mcm"],
            "estimated_inundation_ha": s["estimated_inundation_ha"],
            "illustrative_displaced_pop": s["illustrative_displaced_pop"],
            "ecosystem_continuity_index": s["ecosystem_continuity_index"],
        }
        for s in specs
    ]
    return summary_rows, specs


def _transport_scenarios(i: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    vkm = float(i["annual_vehicle_km"])
    ef = float(i["emission_factor_kg_per_vehicle_km"])
    base_t = (vkm * ef) / 1000.0
    area_ha = float(i["land_area_ha"])
    custom_red = int(i.get("custom_demand_reduction_pct", 15)) / 100.0

    specs = [
        {
            "scenario": "1. Original Proposal",
            "estimated_emissions_tonnes_co2e": round(base_t, 2),
            "annual_vehicle_km": round(vkm, 0),
            "estimated_land_take_ha": round(area_ha, 1),
            "sustainability_score": 45.0,
            "assumptions": [f"Baseline {vkm:,.0f} vehicle-km/yr at {ef:.3f} kg CO₂e/vkm."],
            "environmental_consequences": f"Generates ~{base_t:,.2f} tCO₂e/yr operational tailpipe emissions.",
            "social_economic": "Maintains conventional corridor throughput with higher local air-quality burden.",
            "uncertainty": "Lifecycle vehicle manufacturing and grid electricity mix not modeled.",
            "mitigations": ["Electrify fleet and enforce low-emission zones."],
        },
        {
            "scenario": "2. Sustainable Alternative",
            "estimated_emissions_tonnes_co2e": round(base_t * 0.48, 2),
            "annual_vehicle_km": round(vkm * 0.65, 0),
            "estimated_land_take_ha": round(area_ha * 0.70, 1),
            "sustainability_score": 86.0,
            "assumptions": ["35% mode shift to rail/active transit + 25% cleaner fleet factor."],
            "environmental_consequences": f"Cuts operational emissions by ~52% to {base_t * 0.48:,.2f} tCO₂e/yr.",
            "social_economic": "Improves equitable access and reduces urban congestion & noise.",
            "uncertainty": "Mode-shift elasticity depends on last-mile connectivity and pricing.",
            "mitigations": ["Integrate bike-share, bus feeder lines, and transit-oriented zoning."],
        },
        {
            "scenario": "3. Reduced-Impact Alternative",
            "estimated_emissions_tonnes_co2e": round(base_t * 0.75, 2),
            "annual_vehicle_km": round(vkm * 0.85, 0),
            "estimated_land_take_ha": round(area_ha * 0.85, 1),
            "sustainability_score": 68.0,
            "assumptions": ["15% demand reduction + 12% efficiency gain."],
            "environmental_consequences": f"Lowers emissions to {base_t * 0.75:,.2f} tCO₂e/yr.",
            "social_economic": "Moderate capex with incremental congestion relief.",
            "uncertainty": "Induced demand could erode gains without demand pricing.",
            "mitigations": ["Pair with staggered work hours and congestion management."],
        },
        {
            "scenario": "4. No-Project Baseline",
            "estimated_emissions_tonnes_co2e": round(base_t * 1.05, 2),
            "annual_vehicle_km": round(vkm * 1.05, 0),
            "estimated_land_take_ha": 0.0,
            "sustainability_score": 40.0,
            "assumptions": ["No corridor upgrade; 5% background traffic growth."],
            "environmental_consequences": f"Emissions drift upward to ~{base_t * 1.05:,.2f} tCO₂e/yr.",
            "social_economic": "Zero construction disruption, but worsening travel times.",
            "uncertainty": "Fuel price and EV adoption trends could alter baseline trajectory.",
            "mitigations": ["Low-cost signal optimization and bus priority lanes."],
        },
        {
            "scenario": "5. User-Defined Alternative",
            "estimated_emissions_tonnes_co2e": round(base_t * (1.0 - custom_red), 2),
            "annual_vehicle_km": round(vkm * (1.0 - custom_red), 0),
            "estimated_land_take_ha": round(area_ha * (1.0 - custom_red * 0.3), 1),
            "sustainability_score": round(min(95.0, 50.0 + custom_red * 60.0), 1),
            "assumptions": [f"User-defined {int(custom_red*100)}% vehicle-km demand reduction."],
            "environmental_consequences": f"Reduces emissions to {base_t * (1.0 - custom_red):,.2f} tCO₂e/yr.",
            "social_economic": "Reflects user-configured demand management target.",
            "uncertainty": "Requires behavioral and policy validation.",
            "mitigations": ["Monitor corridor VKT quarterly and adjust transit frequency."],
        },
    ]

    summary_rows = [
        {
            "scenario": s["scenario"],
            "estimated_emissions_tonnes_co2e": s["estimated_emissions_tonnes_co2e"],
            "annual_vehicle_km": s["annual_vehicle_km"],
            "estimated_land_take_ha": s["estimated_land_take_ha"],
            "sustainability_score": s["sustainability_score"],
        }
        for s in specs
    ]
    return summary_rows, specs


def _forestry_scenarios(i: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    proj = run_forestry_projection(
        i,
        historical_records=i.get("forest_historical_data") or None,
        scenario_assumptions=i.get("forest_scenario_assumptions") or None,
    )
    summary_rows = []
    specs = []
    for s in proj["scenario_summaries"]:
        summary_rows.append(
            {
                "scenario": s["scenario"],
                "projected_5yr_ha": s["projected_5yr_ha"],
                "projected_10yr_ha": s["projected_10yr_ha"],
                "projected_20yr_ha": s["projected_20yr_ha"],
                "projected_30yr_ha": s["projected_30yr_ha"],
                "projected_30yr_loss_pct": s["projected_30yr_loss_pct"],
            }
        )
        specs.append(
            {
                **s,
                "assumptions": [
                    f"Annual deforestation rate: {s['annual_loss_rate_pct']}%/yr | "
                    f"Annual restoration: {s['restoration_ha_per_year']:,.0f} ha/yr.",
                    s["notes"],
                    f"Provenance: {proj['provenance']}",
                ],
                "environmental_consequences": (
                    f"Projected forest cover at 30 years: {s['projected_30yr_ha']:,.1f} ha "
                    f"({s['projected_30yr_loss_pct']:+.2f}% net loss vs. {proj['base_year']} baseline)."
                ),
                "social_economic": (
                    "Conservation & restoration pathways preserve watershed regulation, carbon stocks, "
                    "and forest-dependent livelihoods relative to Business as usual."
                ),
                "uncertainty": (
                    "Synthetic compound-rate screening only; excludes wildfire, edge-effects, "
                    "survival rates, spatial fragmentation, and climate feedbacks."
                ),
                "mitigations": [
                    "Pair protected-area enforcement with community forestry and native-species restoration.",
                    "Calibrate annual loss rates with satellite tree-cover monitoring (e.g. Hansen/Sentinel-2).",
                ],
            }
        )
    return summary_rows, specs, proj


def _general_scenarios(i: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    area_ha = float(i["land_area_ha"])
    pop = int(i["affected_population"])
    custom_scale = int(i.get("custom_storage_scale_pct", 75)) / 100.0
    custom_red = int(i.get("custom_demand_reduction_pct", 15)) / 100.0

    specs = [
        {
            "scenario": "1. Original Proposal",
            "estimated_footprint_ha": round(area_ha, 1),
            "illustrative_affected_pop": pop,
            "sustainability_score": 48.0,
            "assumptions": [f"Full {area_ha:.1f} ha development footprint."],
            "environmental_consequences": f"Direct land-use change across {area_ha:.1f} ha.",
            "social_economic": f"Impacts ~{pop:,} local residents; delivers full proposed capacity.",
            "uncertainty": "Site-specific biodiversity, soil carbon, and socioeconomic surveys needed.",
            "mitigations": ["Avoid high-conservation-value habitats and buffer riparian zones."],
        },
        {
            "scenario": "2. Sustainable Alternative",
            "estimated_footprint_ha": round(area_ha * 0.55, 1),
            "illustrative_affected_pop": int(round(pop * 0.35)),
            "sustainability_score": 84.0,
            "assumptions": ["Compact mixed-use / nature-based design (-45% land take)."],
            "environmental_consequences": f"Limits footprint to {area_ha * 0.55:.1f} ha with green corridors.",
            "social_economic": f"Reduces affected population to ~{int(round(pop * 0.35)):,}.",
            "uncertainty": "Requires zoning flexibility and green-infrastructure maintenance funding.",
            "mitigations": ["Incorporate permeable surfaces, native restoration, and community co-design."],
        },
        {
            "scenario": "3. Reduced-Impact Alternative",
            "estimated_footprint_ha": round(area_ha * 0.75, 1),
            "illustrative_affected_pop": int(round(pop * 0.65)),
            "sustainability_score": 69.0,
            "assumptions": ["25% footprint reduction via phased implementation."],
            "environmental_consequences": f"Moderate land disturbance ({area_ha * 0.75:.1f} ha).",
            "social_economic": f"Affects ~{int(round(pop * 0.65)):,} residents.",
            "uncertainty": "Phased delivery may increase short-term construction coordination costs.",
            "mitigations": ["Enforce strict construction runoff and dust controls."],
        },
        {
            "scenario": "4. No-Project Baseline",
            "estimated_footprint_ha": 0.0,
            "illustrative_affected_pop": 0,
            "sustainability_score": 76.0,
            "assumptions": ["Site remains in current land-use condition."],
            "environmental_consequences": "No new construction footprint.",
            "social_economic": "No project-induced displacement; foregoes proposed project benefits.",
            "uncertainty": "Background urban/climate pressures may still alter site over time.",
            "mitigations": ["Continue baseline conservation and hazard monitoring."],
        },
        {
            "scenario": "5. User-Defined Alternative",
            "estimated_footprint_ha": round(area_ha * custom_scale * (1.0 - custom_red * 0.3), 1),
            "illustrative_affected_pop": int(round(pop * custom_scale)),
            "sustainability_score": round(min(94.0, 52.0 + (1.0 - custom_scale) * 35.0 + custom_red * 25.0), 1),
            "assumptions": [f"User-defined scale {int(custom_scale*100)}% and demand reduction {int(custom_red*100)}%."],
            "environmental_consequences": "Footprint scaled to user-defined planning parameters.",
            "social_economic": "Community impact scaled proportionally to footprint.",
            "uncertainty": "Screening-level proportionality; requires local EIA.",
            "mitigations": ["Conduct participatory stakeholder review before finalizing site boundaries."],
        },
    ]
    summary_rows = [
        {
            "scenario": s["scenario"],
            "estimated_footprint_ha": s["estimated_footprint_ha"],
            "illustrative_affected_pop": s["illustrative_affected_pop"],
            "sustainability_score": s["sustainability_score"],
        }
        for s in specs
    ]
    return summary_rows, specs


def run_simulation_suite(raw_inputs: dict[str, Any]) -> dict[str, Any]:
    """Run the domain-appropriate deterministic screening simulation."""
    i = normalize_inputs(raw_inputs)
    domain = i["domain"]
    forest_projection = None

    if domain.startswith("Water"):
        rows, details = _water_scenarios(i)
        method = "water balance & environmental-flow screening"
    elif domain.startswith(("Transport", "Logistics")):
        rows, details = _transport_scenarios(i)
        method = "transport activity & CO2e screening"
    elif domain.lower().startswith("deforestation") or "forest" in domain.lower():
        rows, details, forest_projection = _forestry_scenarios(i)
        method = "synthetic forest-cover loss & restoration screening (not a forecast)"
    else:
        rows, details = _general_scenarios(i)
        method = "land-use & sustainability screening framework"

    return {
        "inputs": i,
        "method": method,
        "scenarios": rows,
        "scenario_details": details,
        "forest_projection": forest_projection,
    }
