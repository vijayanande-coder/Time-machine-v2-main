from typing import Any
from agents.schemas import ResearchOutput
from data.retrieval import EvidenceStore
from data.sources import gather_all_traceable_sources


def research_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    Agent 1: Research Agent
    Retrieves environmental datasets (NASA POWER, World Bank forest & water indicators,
    India/Maharashtra portal checks) and queries ChromaDB RAG for uploaded evidence.
    """
    inp = state["inputs"]
    lat = float(inp.get("latitude", 19.4856) or 19.4856)
    lon = float(inp.get("longitude", 75.3706) or 75.3706)
    loc = str(inp.get("location", "Maharashtra, India"))
    district = str(inp.get("district", "Maharashtra"))
    state_name = str(inp.get("state", "Maharashtra"))
    cat = str(inp.get("category", "Dam construction"))

    datasets = gather_all_traceable_sources(
        lat=lat, lon=lon, location=loc, district=district, state=state_name
    )

    rag_snippets: list[dict[str, Any]] = []
    try:
        store = EvidenceStore()
        if store.count() > 0:
            rag_snippets = store.query(f"{cat} {loc} {district} {inp.get('description', '')}", n_results=4)
    except Exception:
        rag_snippets = []

    cat_l = cat.lower()
    if any(k in cat_l for k in ("dam", "water", "river")):
        factors = [
            "River flow & seasonal water availability",
            "Downstream communities, irrigation & aquatic ecology",
            "Rainfall climatology & evaporation losses",
            "Reservoir inundation & siltation",
        ]
    elif any(k in cat_l for k in ("highway", "transport")):
        factors = [
            "Tailpipe emissions & local air quality",
            "Wildlife corridor fragmentation",
            "Fuel demand & logistics efficiency",
            "Stormwater runoff & noise",
        ]
    elif any(k in cat_l for k in ("forest", "conservation")):
        factors = [
            "Canopy cover & native biodiversity",
            "Carbon sequestration & storage",
            "Watershed recharge & soil retention",
            "Community stewardship & livelihoods",
        ]
    else:
        factors = [
            "Land conversion & soil disturbance",
            "Local vegetation & biodiversity exposure",
            "Water & energy resource demand",
            "Settlement & livelihood implications",
        ]

    available_count = sum(1 for d in datasets if d.get("available"))
    missing_data = [
        f"{d['dataset_name']} ({d.get('limitations', 'Unavailable')})"
        for d in datasets
        if not d.get("available")
    ]
    if not rag_snippets:
        missing_data.append("No site-specific EIA PDF or gauge CSV found in ChromaDB knowledge base.")

    source_refs = [
        f"{d['dataset_name']} — {d['source_org']} [{d.get('data_classification', 'REF')}]"
        for d in datasets
        if d.get("available")
    ]
    for s in rag_snippets:
        source_refs.append(f"RAG Document: {s.get('source_name', 'Uploaded Source')} ({s.get('format', 'DOC')})")

    nasa = datasets[0] if datasets else {}
    nasa_line = (
        f"NASA POWER climatology at ({lat:.2f}, {lon:.2f}): ~{nasa.get('annual_precipitation_mm')} mm/yr rainfall, "
        f"mean temperature {nasa.get('mean_temperature_c')} °C."
        if nasa.get("available")
        else "NASA POWER climatology unavailable in this session (offline mode)."
    )

    geo_ctx = f"{loc}, {district}, {state_name} (Coordinates: {lat:.4f}°N, {lon:.4f}°E; Scale: {inp.get('project_scale', 'Regional / Basin')})"

    out = ResearchOutput(
        summary=(
            f"Retrieved {available_count} of {len(datasets)} environmental sources and {len(rag_snippets)} "
            f"RAG document snippet(s) for {loc}. {nasa_line}"
        ),
        geographical_context=geo_ctx,
        environmental_factors=factors,
        datasets=datasets,
        rag_snippets=rag_snippets,
        missing_data=missing_data,
        source_references=source_refs,
    )
    return {
        "research_output": out.model_dump(),
        "datasets": datasets,
        "rag_snippets": rag_snippets,
    }
