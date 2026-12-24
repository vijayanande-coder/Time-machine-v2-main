from datetime import datetime, timezone
from typing import Any
import requests

from backend.data_sources.cache_utils import get_cached, set_cached

IMD_REF_URL = "https://api.imd.gov.in/public/api_reference.html"


def fetch_imd_weather_status(district: str) -> dict[str, Any]:
    """
    Check IMD public API documentation / availability for district rainfall and weather.
    IMD operational JSON endpoints require IP whitelisting; returns honest status without faking live weather.
    """
    cache_key = f"imd_{district}"
    cached = get_cached(cache_key, ttl_seconds=1800)
    if cached is not None:
        return {**cached, "cached": True}

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    try:
        r = requests.get(IMD_REF_URL, timeout=5, headers={"User-Agent": "TimeMachineMaharashtra/1.0"})
        if r.status_code == 200:
            status = "REQUIRES_REGISTRATION"
            note = (
                f"IMD portal reachable (HTTP 200). District weather/rainfall APIs for {district} "
                "require IMD IP-whitelisted credentials; upload IMD CSV or use reference baseline."
            )
        else:
            status = "UNAVAILABLE"
            note = f"IMD endpoint returned HTTP {r.status_code}."
    except Exception as exc:
        status = "UNAVAILABLE"
        note = f"IMD portal unreachable ({type(exc).__name__})."

    result = {
        "connector": "IMD (India Meteorological Department)",
        "district": district,
        "source_url": IMD_REF_URL,
        "status": status,
        "data_type": "Weather & District Rainfall",
        "timestamp": ts,
        "note": note,
        "records": [],
        "cached": False,
    }
    set_cached(cache_key, result)
    return result
