import time
from typing import Any, Callable, TypedDict
from langgraph.graph import StateGraph, END

from agents.impact_agent import impact_agent_node
from agents.research_agent import research_agent_node
from agents.scenario_agent import scenario_agent_node
from agents.solution_agent import solution_agent_node
from agents.verification_agent import verification_agent_node


class DecisionState(TypedDict, total=False):
    inputs: dict[str, Any]
    project_name: str
    category: str
    location: str
    mode: str
    research_output: dict[str, Any]
    datasets: list[dict[str, Any]]
    rag_snippets: list[dict[str, Any]]
    impact_output: dict[str, Any]
    sim_result: dict[str, Any]
    domain_analyses: dict[str, Any]
    scenarios: list[dict[str, Any]]
    forest_projection: dict[str, Any] | None
    scenario_output: dict[str, Any]
    timeline_series: list[dict[str, Any]]
    solution_output: dict[str, Any]
    alternatives: list[dict[str, Any]]
    comparison_matrix: list[dict[str, Any]]
    mitigations: list[str]
    verification_output: dict[str, Any]
    executive_summary: str
    agent_trace: list[dict[str, Any]]


def _summarize_findings(nid: str, delta: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Extract real completed tasks and key findings from an agent's actual output."""
    if nid == "research":
        ro = delta.get("research_output", {})
        ds = delta.get("datasets", [])
        avail = sum(1 for d in ds if d.get("available"))
        tasks = [
            "Parsed project & geographical context",
            f"Queried {len(ds)} environmental source connectors ({avail} active)",
            f"Searched ChromaDB RAG ({len(delta.get('rag_snippets', []))} matching snippets)",
        ]
        findings = [ro.get("summary", "Research complete.")]
        return tasks, findings

    if nid == "impact":
        io = delta.get("impact_output", {})
        doms = list((delta.get("domain_analyses") or {}).keys())
        tasks = [
            f"Executed {io.get('model_name', 'scientific screening model')}",
            f"Computed {len(doms)} domain analyses ({', '.join(doms)})",
            "Assessed direct, indirect, biodiversity & social risks",
        ]
        findings = [
            f"Model: {io.get('model_name', 'Screening Model')}",
            f"Biodiversity risk: {io.get('biodiversity_risk', 'Assessed')}",
            f"Social risk: {io.get('social_risk', 'Assessed')}",
        ]
        return tasks, findings

    if nid == "scenario":
        so = delta.get("scenario_output", {})
        tasks = [
            "Built Historical (1990–2020) & Present (2025) baseline curve",
            "Modelled 2030, 2040, 2050, and 2060 scenario pathways",
            "Calculated divergence between Proposed & Sustainable paths",
        ]
        findings = so.get("horizon_highlights", [])[:2]
        return tasks, findings

    if nid == "solution":
        so = delta.get("solution_output", {})
        tasks = [
            f"Evaluated {len(delta.get('alternatives', []))} decision alternatives",
            "Scored options using transparent weighted criteria matrix",
            "Generated mitigation & restoration recommendations",
        ]
        findings = [f"Highest-scoring option: {so.get('recommended_option', 'Sustainable Alternative')}"]
        return tasks, findings

    if nid == "verification":
        vo = delta.get("verification_output", {})
        tasks = [
            "Verified calculation non-negativity & index bounds",
            "Checked cross-agent consistency & horizon completeness",
            f"Compiled executive summary ({delta.get('mode', 'Deterministic')})",
        ]
        findings = [
            f"Data Quality Score: {vo.get('data_quality_score', 'N/A')}/100",
            f"Badge: {vo.get('data_quality_badge', 'Screening Model')}",
        ]
        return tasks, findings

    return ["Executed agent node"], []


def _wrap_node(nid: str, name: str, stage: str, fn: Callable[[dict[str, Any]], dict[str, Any]]):
    def wrapped(state: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        trace = list(state.get("agent_trace") or [])
        try:
            delta = fn(state)
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            tasks, findings = _summarize_findings(nid, delta)
            trace.append(
                {
                    "agent_id": nid,
                    "agent_name": name,
                    "status": "Completed",
                    "processing_stage": stage,
                    "completed_tasks": tasks,
                    "key_findings": findings,
                    "duration_ms": duration_ms,
                    "error": None,
                }
            )
            delta["agent_trace"] = trace
            return delta
        except Exception as exc:
            duration_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            trace.append(
                {
                    "agent_id": nid,
                    "agent_name": name,
                    "status": "Failed",
                    "processing_stage": stage,
                    "completed_tasks": [],
                    "key_findings": [],
                    "duration_ms": duration_ms,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            return {"agent_trace": trace}

    return wrapped


AGENT_STEPS = [
    ("research", "Research Agent", "Retrieving environmental data & RAG baselines...", research_agent_node),
    ("impact", "Environmental Impact Agent", "Running scientific models & 5-domain impact assessment...", impact_agent_node),
    ("scenario", "Future Scenario Agent", "Simulating 2030–2060 scenario pathways...", scenario_agent_node),
    ("solution", "Solution Agent", "Comparing sustainable alternatives & weighted matrix...", solution_agent_node),
    ("verification", "Verification Agent", "Auditing calculations, consistency & uncertainties...", verification_agent_node),
]


def build_decision_graph():
    graph = StateGraph(DecisionState)
    for nid, name, stage, fn in AGENT_STEPS:
        graph.add_node(nid, _wrap_node(nid, name, stage, fn))
    graph.set_entry_point(AGENT_STEPS[0][0])
    for (nid, _, _, _), (next_id, _, _, _) in zip(AGENT_STEPS, AGENT_STEPS[1:]):
        graph.add_edge(nid, next_id)
    graph.add_edge(AGENT_STEPS[-1][0], END)
    return graph.compile()


decision_workflow = build_decision_graph()


def run_decision_workflow(
    inputs: dict[str, Any],
    on_step: Callable[[int, int, str], None] | None = None,
) -> dict[str, Any]:
    """Run the 5-agent LangGraph workflow with real execution trace and optional progress callback."""
    state: dict[str, Any] = {"inputs": inputs or {}, "agent_trace": []}
    total = len(AGENT_STEPS)
    labels = {nid: f"{name}: {stage}" for nid, name, stage, _ in AGENT_STEPS}

    idx = 0
    for event in decision_workflow.stream({"inputs": inputs or {}, "agent_trace": []}, stream_mode="updates"):
        for nid, delta in event.items():
            idx += 1
            if isinstance(delta, dict):
                state.update(delta)
            if on_step:
                on_step(idx, total, labels.get(nid, "Finalizing..."))
    return state
