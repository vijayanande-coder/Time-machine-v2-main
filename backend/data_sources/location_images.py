from datetime import datetime, timezone
from typing import Any
import requests

from backend.data_sources.cache_utils import get_cached, set_cached


def fetch_location_image(wiki_title: str, location_name: str) -> dict[str, Any]:
    """
    Fetch an actual photograph and attribution for a Maharashtra location using
    the official Wikimedia/Wikipedia REST summary API.
    Never generates a fake photo or labels an illustration as a real photograph.
    """
    cache_key = f"wiki_img_{wiki_title}"
    cached = get_cached(cache_key, ttl_seconds=86400)
    if cached is not None:
        return {**cached, "cached": True}

    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{wiki_title}"
    try:
        resp = requests.get(url, timeout=6, headers={"User-Agent": "TimeMachineMaharashtra/1.0"})
        if resp.status_code == 200:
            data = resp.json()
            thumb = (data.get("originalimage") or data.get("thumbnail") or {}).get("source")
            page_url = (data.get("content_urls") or {}).get("desktop", {}).get("page", "")
            if thumb:
                result = {
                    "available": True,
                    "image_url": thumb,
                    "caption": data.get("description") or location_name,
                    "attribution": "Wikimedia Commons / Wikipedia",
                    "source_url": page_url or url,
                    "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                    "cached": False,
                }
                set_cached(cache_key, result)
                return result
        return {
            "available": False,
            "image_url": None,
            "caption": f"No verified photograph returned for {location_name} (HTTP {resp.status_code}).",
            "attribution": "Wikimedia Commons / Wikipedia",
            "source_url": url,
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "cached": False,
        }
    except Exception as exc:
        return {
            "available": False,
            "image_url": None,
            "caption": f"Real photograph unavailable offline ({type(exc).__name__}).",
            "attribution": "Wikimedia Commons / Wikipedia",
            "source_url": url,
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "cached": False,
        }
