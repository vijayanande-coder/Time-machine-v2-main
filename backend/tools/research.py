import os
from typing import Any


def tavily_search(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Optional web research. Returns empty list if key/package unavailable or on error."""
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        return []
    try:
        from langchain_tavily import TavilySearch

        tool = TavilySearch(max_results=max_results)
        result = tool.invoke({"query": query})
        if isinstance(result, list):
            return [r for r in result if isinstance(r, dict)]
        if isinstance(result, dict):
            items = result.get("results", [])
            return [r for r in items if isinstance(r, dict)]
        return []
    except Exception:
        return []
