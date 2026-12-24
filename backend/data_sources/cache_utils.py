import json
import os
import time
from typing import Any

CACHE_DIR = os.path.join("data", "cache")


def _ensure_cache_dir() -> None:
    os.makedirs(CACHE_DIR, exist_ok=True)


def get_cached(key: str, ttl_seconds: int = 3600) -> dict[str, Any] | None:
    """Read cached JSON payload if it exists and is within TTL."""
    _ensure_cache_dir()
    safe_key = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)
    path = os.path.join(CACHE_DIR, f"{safe_key}.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        saved_at = float(payload.get("_cached_at", 0))
        if (time.time() - saved_at) <= ttl_seconds:
            return payload.get("data")
    except Exception:
        return None
    return None


def set_cached(key: str, data: dict[str, Any]) -> None:
    """Persist JSON payload to local cache."""
    _ensure_cache_dir()
    safe_key = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)
    path = os.path.join(CACHE_DIR, f"{safe_key}.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"_cached_at": time.time(), "data": data}, f, indent=2)
    except Exception:
        pass
