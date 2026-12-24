from datetime import datetime, timezone
from typing import Any
import requests

from backend.data_sources.cache_utils import get_cached, set_cached
from backend.data_sources.imd import fetch_imd_weather_status
from backend.data_sources.india_wris import fetch_india_wris_and_nwdp
from backend.data_sources.maharashtra_water import fetch_maharashtra_water_status

CONNECTOR_CATALOG = [
    {"name": "NASA POWER Climatology", "scope": "Point (0.5°×0.625° grid)", "auth": "Open API"},
    {"name": "World Bank Open Data", "scope": "Country-level indicators", "auth": "Open API"},
    {"name": "India-WRIS & NWDP", "scope": "India river basins", "auth": "Portal / CSV upload"},
    {"name": "IMD District Weather", "scope": "India districts", "auth": "IP-whitelisted API / CSV"},
    {"name": "Maharashtra GSDA & WRD", "scope": "Maharashtra groundwater & dams", "auth": "Portal / PDF-CSV upload"},
    {"name": "ChromaDB RAG Store", "scope": "Uploaded PDF/CSV/JSON/Web", "auth": "Local vector store"},
]


def fetch_nasa_power_climatology(lat: float, lon: float) -> dict[str, Any]:
    """
    Retrieve real historical climatology (precipitation, 2m temperature, relative humidity,
    wind speed) from NASA POWER API. Caches results and never fabricates data on failure.
    """
    cache_key = f"nasa_power_v2_{round(lat, 2)}_{round(lon, 2)}"
    cached = get_cached(cache_key, ttl_seconds=86400)
    if cached is not None:
        return {**cached, "cached": True}

    url = (
        "https://power.larc.nasa.gov/api/temporal/climatology/point"
        f"?parameters=PRECTOTCORR,T2M,RH2M,WS2M&community=AG"
        f"&longitude={lon:.4f}&latitude={lat:.4f}&format=JSON"
    )
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "TimeMachineEnvIntel/2.0"})
        r.raise_for_status()
        data = r.json()
        params = (data.get("properties") or {}).get("parameter") or {}
        precip = params.get("PRECTOTCORR", {}) or {}
        temp = params.get("T2M", {}) or {}
        rh = params.get("RH2M", {}) or {}
        ws = params.get("WS2M", {}) or {}

        ann_precip_mm_day = precip.get("ANN")
        ann_temp_c = temp.get("ANN")
        ann_rh = rh.get("ANN")
        ann_ws = ws.get("ANN")
        ann_precip_mm_yr = round(float(ann_precip_mm_day) * 365.25, 1) if ann_precip_mm_day is not None else None

        result = {
            "available": True,
            "data_classification": "CLIMATOLOGICAL_AVERAGE",
            "dataset_name": "NASA POWER Agroclimatology Climatology",
            "source_org": "NASA Langley Research Center (POWER)",
            "source_url": url,
            "geographic_coverage": f"Grid cell near ({lat:.3f}, {lon:.3f})",
            "period": "1981–2020 Climatology",
            "units": "mm/year (precip), °C (temp), % (RH), m/s (wind)",
            "retrieval_date": ts,
            "limitations": (
                "Gridded 0.5°×0.625° satellite/reanalysis climatological average; "
                "not a live station gauge or extreme-event record."
            ),
            "annual_precipitation_mm": ann_precip_mm_yr,
            "mean_temperature_c": round(float(ann_temp_c), 2) if ann_temp_c is not None else None,
            "mean_humidity_pct": round(float(ann_rh), 1) if ann_rh is not None else None,
            "mean_wind_ms": round(float(ann_ws), 2) if ann_ws is not None else None,
            "monthly_precip_mm_day": {k: v for k, v in precip.items() if k != "ANN"},
            "monthly_temp_c": {k: v for k, v in temp.items() if k != "ANN"},
            "cached": False,
        }
        set_cached(cache_key, result)
        return result
    except Exception as exc:
        return {
            "available": False,
            "data_classification": "UNAVAILABLE",
            "dataset_name": "NASA POWER Agroclimatology Climatology",
            "source_org": "NASA Langley Research Center (POWER)",
            "source_url": url,
            "geographic_coverage": f"Point ({lat:.3f}, {lon:.3f})",
            "period": "Unavailable",
            "units": "mm/year, °C",
            "retrieval_date": ts,
            "limitations": f"Could not retrieve NASA POWER data ({type(exc).__name__}). Running offline without fabricated climate data.",
            "annual_precipitation_mm": None,
            "mean_temperature_c": None,
            "mean_humidity_pct": None,
            "mean_wind_ms": None,
            "monthly_precip_mm_day": {},
            "monthly_temp_c": {},
            "cached": False,
        }


def fetch_world_bank_forest_context(country_code: str = "IND") -> dict[str, Any]:
    """Retrieve real national forest-area % indicator from World Bank Open Data API."""
    cache_key = f"wb_forest_{country_code}"
    cached = get_cached(cache_key, ttl_seconds=86400)
    if cached is not None:
        return {**cached, "cached": True}

    url = f"https://api.worldbank.org/v2/country/{country_code}/indicator/AG.LND.FRST.ZS?format=json&per_page=10"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "TimeMachineEnvIntel/2.0"})
        r.raise_for_status()
        payload = r.json()
        records = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        valid = [
            {"year": rec["date"], "forest_pct": round(float(rec["value"]), 2)}
            for rec in records
            if rec.get("value") is not None
        ]
        latest = valid[0] if valid else None
        result = {
            "available": bool(valid),
            "data_classification": "COUNTRY_LEVEL_INDICATOR",
            "dataset_name": "Forest area (% of land area) — AG.LND.FRST.ZS",
            "source_org": "World Bank Open Data / FAO",
            "source_url": url,
            "geographic_coverage": f"Country-level: {country_code} (NOT local project measurement)",
            "period": f"{valid[-1]['year']}–{valid[0]['year']}" if valid else "N/A",
            "units": "% of land area",
            "retrieval_date": ts,
            "limitations": "National-level FAO/World Bank aggregate; does not capture local district canopy loss.",
            "latest": latest,
            "series": valid,
            "cached": False,
        }
        set_cached(cache_key, result)
        return result
    except Exception as exc:
        return {
            "available": False,
            "data_classification": "UNAVAILABLE",
            "dataset_name": "Forest area (% of land area) — AG.LND.FRST.ZS",
            "source_org": "World Bank Open Data / FAO",
            "source_url": url,
            "geographic_coverage": f"Country: {country_code}",
            "period": "Unavailable",
            "units": "% of land area",
            "retrieval_date": ts,
            "limitations": f"Could not retrieve World Bank forest data ({type(exc).__name__}).",
            "latest": None,
            "series": [],
            "cached": False,
        }


def fetch_world_bank_water_context(country_code: str = "IND") -> dict[str, Any]:
    """Retrieve national annual freshwater withdrawals (% of internal resources) from World Bank."""
    cache_key = f"wb_water_{country_code}"
    cached = get_cached(cache_key, ttl_seconds=86400)
    if cached is not None:
        return {**cached, "cached": True}

    url = f"https://api.worldbank.org/v2/country/{country_code}/indicator/ER.H2O.FWTL.ZS?format=json&per_page=10"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "TimeMachineEnvIntel/2.0"})
        r.raise_for_status()
        payload = r.json()
        records = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
        valid = [
            {"year": rec["date"], "withdrawal_pct": round(float(rec["value"]), 2)}
            for rec in records
            if rec.get("value") is not None
        ]
        latest = valid[0] if valid else None
        result = {
            "available": bool(valid),
            "data_classification": "COUNTRY_LEVEL_INDICATOR",
            "dataset_name": "Freshwater withdrawals (% of internal resources) — ER.H2O.FWTL.ZS",
            "source_org": "World Bank Open Data / AQUASTAT",
            "source_url": url,
            "geographic_coverage": f"Country-level: {country_code} (NOT local basin measurement)",
            "period": f"{valid[-1]['year']}–{valid[0]['year']}" if valid else "N/A",
            "units": "% of internal renewable water resources",
            "retrieval_date": ts,
            "limitations": "National aggregate indicator; local basin water stress may differ substantially.",
            "latest": latest,
            "series": valid,
            "cached": False,
        }
        set_cached(cache_key, result)
        return result
    except Exception as exc:
        return {
            "available": False,
            "data_classification": "UNAVAILABLE",
            "dataset_name": "Freshwater withdrawals (% of internal resources) — ER.H2O.FWTL.ZS",
            "source_org": "World Bank Open Data / AQUASTAT",
            "source_url": url,
            "geographic_coverage": f"Country: {country_code}",
            "period": "Unavailable",
            "units": "% of internal renewable water resources",
            "retrieval_date": ts,
            "limitations": f"Could not retrieve World Bank water data ({type(exc).__name__}).",
            "latest": None,
            "series": [],
            "cached": False,
        }


def gather_all_traceable_sources(
    lat: float,
    lon: float,
    location: str,
    district: str = "Maharashtra",
    basin: str = "Godavari Basin",
    state: str = "Maharashtra",
) -> list[dict[str, Any]]:
    """Collect metadata and live status from NASA POWER, World Bank, and India/Maharashtra portals."""
    nasa = fetch_nasa_power_climatology(lat, lon)
    wb_forest = fetch_world_bank_forest_context("IND")
    wb_water = fetch_world_bank_water_context("IND")
    wris = fetch_india_wris_and_nwdp(basin, location)
    imd = fetch_imd_weather_status(district)
    mh = fetch_maharashtra_water_status(district, basin)

    datasets = [nasa, wb_forest, wb_water]
    datasets.append(
        {
            "available": wris["status"] != "UNAVAILABLE",
            "data_classification": "PORTAL_CHECK",
            "dataset_name": "India-WRIS & NWDP Hydrological Portals",
            "source_org": "Central Water Commission / NWIC",
            "source_url": "https://indiawris.gov.in/wris/",
            "geographic_coverage": basin,
            "period": "Live Portal Check",
            "units": "MCM / m (manual CSV export)",
            "retrieval_date": wris["timestamp"],
            "limitations": f"Portal status: {wris['status']}. Upload exported CSV for site-level river series.",
        }
    )
    datasets.append(
        {
            "available": imd["status"] == "LIVE_API",
            "data_classification": "PORTAL_CHECK",
            "dataset_name": "IMD District Weather & Rainfall",
            "source_org": "India Meteorological Department",
            "source_url": imd["source_url"],
            "geographic_coverage": f"{district}, {state}",
            "period": "Live Portal Check",
            "units": "mm, °C",
            "retrieval_date": imd["timestamp"],
            "limitations": imd["note"],
        }
    )
    datasets.append(
        {
            "available": mh["status"] == "REACHABLE_PORTAL",
            "data_classification": "PORTAL_CHECK",
            "dataset_name": "Maharashtra GSDA & WRD Pravah",
            "source_org": "Govt. of Maharashtra (GSDA / WRD)",
            "source_url": "https://wrd.maharashtra.gov.in/",
            "geographic_coverage": f"{district}, {state}",
            "period": "Live Portal Check",
            "units": "MCM / m bgl",
            "retrieval_date": mh["timestamp"],
            "limitations": "Portal reports require manual CSV/PDF upload for automated numeric ingestion.",
        }
    )
    return datasets
