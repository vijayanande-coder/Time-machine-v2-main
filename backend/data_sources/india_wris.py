from datetime import datetime, timezone
from typing import Any
import requests

from backend.data_sources.cache_utils import get_cached, set_cached

INDIA_WRIS_URL = "https://indiawris.gov.in/wris/"
NWDP_URL = "https://nwdp.nwic.gov.in/"


def fetch_india_wris_and_nwdp(basin: str, location_name: str) -> dict[str, Any]:
    """
    Check India-WRIS and National Water Data Portal (NWDP) for river/reservoir data.
    Caches probe status; never fabricates live river-gauge measurements on failure.
    """
    cache_key = f"wris_nwdp_{basin}"
    cached = get_cached(cache_key, ttl_seconds=1800)
    if cached is not None:
        return {**cached, "cached": True}

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sub_sources = []

    for label, url in [("India-WRIS", INDIA_WRIS_URL), ("National Water Data Portal (NWDP)", NWDP_URL)]:
        try:
            r = requests.get(url, timeout=5, headers={"User-Agent": "TimeMachineMaharashtra/1.0"})
            if r.status_code == 200:
                sub_sources.append(
                    {
                        "source": label,
                        "url": url,
                        "status": "REACHABLE_PORTAL",
                        "note": "Web portal reachable; interactive GIS/CSV download required (no unauthenticated JSON telemetry endpoint).",
                    }
                )
            else:
                sub_sources.append(
                    {
                        "source": label,
                        "url": url,
                        "status": "UNAVAILABLE",
                        "note": f"HTTP {r.status_code} returned.",
                    }
                )
        except requests.exceptions.SSLError:
            sub_sources.append(
                {
                    "source": label,
                    "url": url,
                    "status": "UNAVAILABLE",
                    "note": "SSL certificate verification failed on government portal; upload exported WRIS CSV if available.",
                }
            )
        except requests.exceptions.Timeout:
            sub_sources.append(
                {
                    "source": label,
                    "url": url,
                    "status": "UNAVAILABLE",
                    "note": "Connection timed out from current network.",
                }
            )
        except Exception as exc:
            sub_sources.append(
                {
                    "source": label,
                    "url": url,
                    "status": "UNAVAILABLE",
                    "note": f"Offline or unreachable ({type(exc).__name__}).",
                }
            )

    overall = "PARTIAL" if any(s["status"] == "REACHABLE_PORTAL" for s in sub_sources) else "UNAVAILABLE"
    result = {
        "connector": "India-WRIS & NWDP",
        "basin": basin,
        "location": location_name,
        "status": overall,
        "data_type": "Hydrological Portal Status",
        "timestamp": ts,
        "sub_sources": sub_sources,
        "records": [],
        "cached": False,
    }
    set_cached(cache_key, result)
    return result
