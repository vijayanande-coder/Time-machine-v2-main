from datetime import datetime, timezone
from typing import Any
import requests

from backend.data_sources.cache_utils import get_cached, set_cached

GSDA_URL = "https://gsda.maharashtra.gov.in/"
MWRD_URL = "https://wrd.maharashtra.gov.in/"


def fetch_maharashtra_water_status(district: str, basin: str) -> dict[str, Any]:
    """
    Check Maharashtra GSDA (groundwater) and MWRD Pravah (reservoir storage reports).
    Caches portal status and never fabricates live reservoir storage.
    """
    cache_key = f"mh_water_{district}_{basin}"
    cached = get_cached(cache_key, ttl_seconds=1800)
    if cached is not None:
        return {**cached, "cached": True}

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sources = []

    for label, url, desc in [
        ("Maharashtra GSDA", GSDA_URL, "District groundwater level & aquifer reports"),
        ("Maharashtra WRD (Pravah)", MWRD_URL, "Daily/weekly reservoir storage reports (PDF/portal)"),
    ]:
        try:
            r = requests.get(url, timeout=5, headers={"User-Agent": "TimeMachineMaharashtra/1.0"})
            if r.status_code == 200:
                sources.append(
                    {
                        "source": label,
                        "url": url,
                        "status": "REACHABLE_PORTAL",
                        "note": f"{desc} — portal online (HTML/PDF reports; no open JSON telemetry API).",
                    }
                )
            else:
                sources.append({"source": label, "url": url, "status": "UNAVAILABLE", "note": f"HTTP {r.status_code}."})
        except Exception as exc:
            sources.append(
                {
                    "source": label,
                    "url": url,
                    "status": "UNAVAILABLE",
                    "note": f"Unreachable ({type(exc).__name__}).",
                }
            )

    overall = "REACHABLE_PORTAL" if any(s["status"] == "REACHABLE_PORTAL" for s in sources) else "UNAVAILABLE"
    result = {
        "connector": "Maharashtra GSDA & WRD",
        "district": district,
        "basin": basin,
        "status": overall,
        "data_type": "Groundwater & Reservoir Storage",
        "timestamp": ts,
        "sub_sources": sources,
        "records": [],
        "cached": False,
    }
    set_cached(cache_key, result)
    return result
