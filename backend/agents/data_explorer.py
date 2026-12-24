import time
from datetime import datetime, timezone
from typing import Any

from backend.data_sources.bhuvan import fetch_bhuvan_status
from backend.data_sources.imd import fetch_imd_weather_status
from backend.data_sources.india_wris import fetch_india_wris_and_nwdp
from backend.data_sources.location_images import fetch_location_image
from backend.data_sources.maharashtra_locations import get_location_profile
from backend.data_sources.maharashtra_water import fetch_maharashtra_water_status
from backend.llm import is_gemini_configured
from backend.tools.data_loader import normalize_inputs, profile_uploaded_data


def data_explorer_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    STAGE 1 — DATA EXPLORER
    Collects Maharashtra geographical metadata, real location photograph & attribution,
    external portal/API status (with caching & graceful fallback), and validates uploaded CSVs.
    """
    t0 = time.perf_counter()
    raw_inputs = dict(state.get("inputs") or {})
    loc_key = str(raw_inputs.get("maharashtra_location") or "Jayakwadi Dam, Paithan (Godavari Basin)")
    loc_profile = get_location_profile(loc_key)

    # Populate location coordinates & defaults if not overridden
    raw_inputs.setdefault("location", f"{loc_profile['location_name']}, {loc_profile['district']}, Maharashtra")
    raw_inputs.setdefault("latitude", loc_profile["latitude"])
    raw_inputs.setdefault("longitude", loc_profile["longitude"])
    raw_inputs.setdefault("annual_inflow_mcm", loc_profile["default_inflow_mcm"])
    raw_inputs.setdefault("proposed_storage_mcm", loc_profile["default_storage_mcm"])
    raw_inputs.setdefault("baseline_downstream_mcm", loc_profile["default_downstream_mcm"])
    raw_inputs.setdefault("land_area_ha", loc_profile["default_land_ha"])
    raw_inputs.setdefault("affected_population", loc_profile["default_pop"])

    i = normalize_inputs(raw_inputs)
    i["maharashtra_location"] = loc_key
    i["project_type_choice"] = raw_inputs.get("project_type_choice", "Dam construction")

    # Fetch real location image (cached)
    location_image = fetch_location_image(loc_profile["wiki_title"], loc_profile["location_name"])

    # Query Maharashtra connectors (cached, never fabricating live data)
    wris_status = fetch_india_wris_and_nwdp(loc_profile["basin"], loc_profile["location_name"])
    imd_status = fetch_imd_weather_status(loc_profile["district"])
    mh_water_status = fetch_maharashtra_water_status(loc_profile["district"], loc_profile["basin"])
    bhuvan_status = fetch_bhuvan_status(loc_profile["basin"])

    data_sources = [
        {
            "source": "India-WRIS & NWDP",
            "status": wris_status["status"],
            "timestamp": wris_status["timestamp"],
            "data_type": "River & Reservoir Telemetry Portals",
            "details": wris_status["sub_sources"],
        },
        {
            "source": "IMD (India Meteorological Department)",
            "status": imd_status["status"],
            "timestamp": imd_status["timestamp"],
            "data_type": "Weather & District Rainfall",
            "url": imd_status["source_url"],
            "note": imd_status["note"],
        },
        {
            "source": "Maharashtra GSDA & WRD (Pravah)",
            "status": mh_water_status["status"],
            "timestamp": mh_water_status["timestamp"],
            "data_type": "Groundwater & Reservoir Reports",
            "details": mh_water_status["sub_sources"],
        },
        {
            "source": "ISRO Bhuvan (MWRDS)",
            "status": bhuvan_status["status"],
            "timestamp": bhuvan_status["timestamp"],
            "data_type": "Water Bodies & Land Cover",
            "url": bhuvan_status["source_url"],
            "note": bhuvan_status["note"],
        },
    ]

    # Profile any uploaded CSV
    csv_profile = profile_uploaded_data(i.get("uploaded_data", []), i.get("uploaded_columns", []))

    mode = "Live AI (Gemini)" if (i.get("use_llm") and is_gemini_configured()) else "Offline / Demo Mode"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "inputs": i,
        "project_name": i["project_name"],
        "location": i["location"],
        "domain": i["domain"],
        "horizon_years": i["horizon_years"],
        "run_timestamp": ts,
        "mode": mode,
        "location_profile": loc_profile,
        "location_image": location_image,
        "data_sources": data_sources,
        "data_profile": csv_profile,
        "data_quality": csv_profile["notes"],
        "stage_timings": {"Data Explorer": elapsed_ms},
    }
