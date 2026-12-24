from datetime import datetime, timezone
from typing import Any
import requests

from backend.data_sources.cache_utils import get_cached, set_cached

BHUVAN_URL = "https://bhuvan-app1.nrsc.gov.in/mwrds/"


def fetch_bhuvan_status(basin: str) -> dict[str, Any]:
    """
    Check ISRO Bhuvan MWRDS portal for water bodies, reservoirs, and LULC layers.
    """
    cache_key = f"bhuvan_{basin}"
    cached = get_cached(cache_key, ttl_seconds=1800)
    if cached is not None:
        return {**cached, "cached": True}

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    try:
        r = requests.get(BHUVAN_URL, timeout=5, headers={"User-Agent": "TimeMachineMaharashtra/1.0"})
        if r.status_code == 200:
            status = "REACHABLE_PORTAL"
            note = (
                f"ISRO Bhuvan MWRDS portal reachable (HTTP 200) for {basin} water bodies & LULC. "
                "Interactive WMS/portal viewer; no unauthenticated REST data feed."
            )
        else:
            status = "UNAVAILABLE"
            note = f"Bhuvan returned HTTP {r.status_code}."
    except Exception as exc:
        status = "UNAVAILABLE"
        note = f"Bhuvan portal unreachable ({type(exc).__name__})."

    result = {
        "connector": "ISRO Bhuvan (MWRDS)",
        "basin": basin,
        "source_url": BHUVAN_URL,
        "status": status,
        "data_type": "Satellite Water Bodies & Land Cover",
        "timestamp": ts,
        "note": note,
        "records": [],
        "cached": False,
    }
    set_cached(cache_key, result)
    return result
