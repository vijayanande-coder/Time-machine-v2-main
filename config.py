import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "TIME MACHINE"
APP_TAGLINE = "AI-Powered Environmental Decision Intelligence"
APP_SUBTITLE = (
    "Understand the environmental consequences of today's decisions. "
    "Explore yesterday, measure today and simulate tomorrow."
)
CTA_TEXT = "Start New Environmental Assessment"

# All 12 supported decision categories
PROJECT_CATEGORIES = [
    "Dam construction",
    "Highway development",
    "Urban expansion",
    "Deforestation",
    "Afforestation",
    "Solar energy projects",
    "Wind energy projects",
    "Industrial development",
    "Mining activities",
    "River diversion",
    "Agricultural expansion",
    "Other infrastructure projects",
]

# Category aliases for backward compatibility with older saved runs or tests
CATEGORY_NORMALIZE = {
    "water and dams": "Dam construction",
    "transportation": "Highway development",
    "urban development": "Urban expansion",
    "environmental conservation": "Afforestation",
    "energy": "Solar energy projects",
    "agriculture": "Agricultural expansion",
    "construction and infrastructure": "Other infrastructure projects",
    "other": "Other infrastructure projects",
}

PROJECT_SCALES = [
    "Local / Community",
    "District / Municipal",
    "Regional / Basin",
    "State / Multi-District",
    "National Corridor",
]

# Factual reference coordinates for Indian states & major districts (for map & form defaults)
STATE_DISTRICT_COORDS: dict[str, dict[str, tuple[float, float]]] = {
    "Maharashtra": {
        "Chhatrapati Sambhajinagar (Paithan / Jayakwadi)": (19.4856, 75.3706),
        "Nashik (Gangapur / Igatpuri)": (19.9975, 73.7898),
        "Pune": (18.5204, 73.8567),
        "Nagpur": (21.1458, 79.0882),
        "Mumbai Suburban": (19.0760, 72.8777),
        "Solapur (Ujani)": (17.6599, 75.9064),
        "Satara (Koyna)": (17.4008, 73.7506),
        "Ahmednagar (Bhandardara)": (19.5469, 73.7636),
        "Jalgaon (Hatnur)": (21.0077, 75.5626),
        "Ratnagiri": (16.9902, 73.3120),
        "Gadchiroli": (20.1809, 80.0044),
        "Kolhapur": (16.7050, 74.2433),
    },
    "Karnataka": {
        "Bengaluru Urban": (12.9716, 77.5946),
        "Uttara Kannada (Karwar)": (14.8136, 74.1297),
        "Mysuru": (12.2958, 76.6394),
        "Ballari": (15.1394, 76.9214),
    },
    "Gujarat": {
        "Narmada (Kevadia)": (21.8380, 73.7481),
        "Kachchh (Bhuj)": (23.2420, 69.6669),
        "Ahmedabad": (23.0225, 72.5714),
    },
    "Madhya Pradesh": {
        "Indore": (22.7196, 75.8577),
        "Bhopal": (23.2599, 77.4126),
        "Hoshangabad (Narmadapuram)": (22.7478, 77.7270),
    },
    "Tamil Nadu": {
        "Chennai": (13.0827, 80.2707),
        "Coimbatore": (11.0168, 76.9558),
        "Tirunelveli": (8.7139, 77.7567),
    },
    "Uttarakhand": {
        "Tehri Garhwal": (30.3781, 78.4803),
        "Dehradun": (30.3165, 78.0322),
    },
    "Odisha": {
        "Sambalpur (Hirakud)": (21.5229, 83.8712),
        "Koraput": (18.8135, 82.7123),
    },
    "Rajasthan": {
        "Jaisalmer": (26.9157, 70.9083),
        "Jaipur": (26.9124, 75.7873),
    },
    "Other / Custom": {
        "Custom Location": (19.4856, 75.3706),
    },
}

EXAMPLE_DECISIONS: dict[str, dict] = {
    "Jayakwadi Dam Multi-Purpose Project (Godavari Basin)": {
        "project_name": "Jayakwadi Multi-Purpose Dam & Flow Regulation",
        "category": "Dam construction",
        "description": (
            "Proposal to regulate and expand reservoir storage at Jayakwadi Dam on the Godavari River "
            "at Paithan to strengthen Marathwada irrigation and municipal water supply while evaluating "
            "downstream dry-season flow, evaporation, and displacement risks."
        ),
        "location": "Jayakwadi Dam, Paithan",
        "state": "Maharashtra",
        "district": "Chhatrapati Sambhajinagar (Paithan / Jayakwadi)",
        "latitude": 19.4856,
        "longitude": 75.3706,
        "scale_area_ha": 3500.0,
        "project_scale": "Regional / Basin",
        "start_year": 2026,
        "completion_year": 2031,
        "benefits": "Irrigation water security for Marathwada, municipal drinking water supply, hydropower potential.",
        "concerns": "Reduced dry-season downstream river flow, evaporation loss, siltation, and community resettlement.",
        "annual_inflow_mcm": 2170.0,
        "proposed_storage_mcm": 1020.0,
        "baseline_downstream_mcm": 1450.0,
        "environmental_release_pct": 30,
        "water_demand_mcm": 980.0,
        "affected_population": 4500,
    },
    "Western Ghats Four-Lane Highway Expansion": {
        "project_name": "Western Ghats Four-Lane Highway Corridor",
        "category": "Highway development",
        "description": (
            "Widening a 45 km regional freight corridor near forested hills to reduce travel time "
            "and congestion while assessing canopy clearing, wildlife fragmentation, and emissions."
        ),
        "location": "Nashik–Igatpuri Corridor",
        "state": "Maharashtra",
        "district": "Nashik (Gangapur / Igatpuri)",
        "latitude": 19.6967,
        "longitude": 73.5625,
        "scale_area_ha": 280.0,
        "project_scale": "Regional / Basin",
        "start_year": 2026,
        "completion_year": 2029,
        "benefits": "Faster freight logistics, reduced idling, improved rural emergency access.",
        "concerns": "Forest edge clearing, wildlife corridor fragmentation, stormwater runoff, noise.",
        "annual_vehicle_km": 3200000.0,
        "emission_factor_kg_per_vehicle_km": 0.21,
        "affected_population": 850,
    },
    "Solapur Utility-Scale Solar & Agrivoltaics Park": {
        "project_name": "Solapur 150 MW Solar & Agrivoltaics Park",
        "category": "Solar energy projects",
        "description": (
            "Develop a 150 MW utility-scale solar facility on semi-arid land paired with dual-use "
            "shade-tolerant crops to displace coal-based grid electricity."
        ),
        "location": "Solapur Solar Zone",
        "state": "Maharashtra",
        "district": "Solapur (Ujani)",
        "latitude": 17.6599,
        "longitude": 75.9064,
        "scale_area_ha": 320.0,
        "project_scale": "District / Municipal",
        "start_year": 2026,
        "completion_year": 2028,
        "benefits": "Clean renewable electricity, lower carbon intensity, rural employment.",
        "concerns": "Land conversion, dry-season panel-washing water demand, heat-island effect.",
        "capacity_mw": 150.0,
        "water_demand_mcm": 1.8,
        "affected_population": 120,
    },
    "Gadchiroli Forest Restoration & Conservation": {
        "project_name": "Gadchiroli Watershed Afforestation Corridor",
        "category": "Afforestation",
        "description": (
            "Restore degraded forest edges with native mixed species, strengthen firebreaks, and "
            "support community-led watershed protection over a 30-year horizon."
        ),
        "location": "Gadchiroli Forest Division",
        "state": "Maharashtra",
        "district": "Gadchiroli",
        "latitude": 20.1809,
        "longitude": 80.0044,
        "scale_area_ha": 4500.0,
        "project_scale": "District / Municipal",
        "start_year": 2026,
        "completion_year": 2036,
        "benefits": "Biodiversity recovery, groundwater recharge, carbon sequestration, tribal livelihoods.",
        "concerns": "Sapling survival in drought years, long-term community stewardship funding.",
        "current_forest_area_ha": 76000.0,
        "historical_forest_area_ha": 100000.0,
        "annual_deforestation_rate_pct": 1.2,
        "annual_restoration_ha": 450.0,
        "affected_population": 600,
    },
    "Pune Peri-Urban Expansion Zone": {
        "project_name": "Pune Eastern Peri-Urban Residential Township",
        "category": "Urban expansion",
        "description": (
            "Planned urban residential and commercial expansion on agricultural fringe land "
            "including transit links, drainage infrastructure, and municipal water supply."
        ),
        "location": "Pune Eastern Fringe",
        "state": "Maharashtra",
        "district": "Pune",
        "latitude": 18.5204,
        "longitude": 73.8567,
        "scale_area_ha": 640.0,
        "project_scale": "District / Municipal",
        "start_year": 2026,
        "completion_year": 2032,
        "benefits": "Planned housing supply, transit-oriented employment, modern sewage infrastructure.",
        "concerns": "Loss of fertile farmland, increased urban water demand, impervious runoff.",
        "urban_population_added": 45000,
        "water_demand_mcm": 12.5,
        "affected_population": 2200,
    },
}

# Design tokens — Premium Editorial Off-White + Deep Forest Green + Emerald + Charcoal
COLORS = {
    "bg": "#F6F8F6",
    "surface": "#FFFFFF",
    "surface_alt": "#F0F4F1",
    "primary": "#143628",
    "secondary": "#1F513B",
    "emerald": "#059669",
    "emerald_light": "#10B981",
    "accent": "#3D6B59",
    "muted_bg": "#E6EFEA",
    "text": "#1A2421",
    "muted_text": "#52625B",
    "border": "#D4DDD7",
    "border_strong": "#B6C6BC",
    "green": "#15803D",
    "amber": "#B45309",
    "red": "#B91C1C",
    "blue": "#0369A1",
    "grey": "#64748B",
}

DB_PATH = os.getenv("TM_DB_PATH", os.path.join("data", "time_machine.db"))
CHROMA_DIR = os.getenv("TM_CHROMA_DIR", os.path.join("data", "chroma_db"))
