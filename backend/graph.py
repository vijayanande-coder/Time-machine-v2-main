from typing import Any, Callable
from langgraph.graph import StateGraph, END

from backend.agents.data_explorer import data_explorer_node
from backend.agents.impact_analyser import impact_analyser_node
from backend.agents.future_explorer import future_explorer_node
from backend.state import TimeMachineState

# Three clean user-facing stages with plain-language progress labels
STAGE_SEQUENCE = [
    ("data_explorer", "Collecting location data...", data_explorer_node),
    ("impact_analyser", "Analysing the proposed decision...", impact_analyser_node),
    ("future_explorer", "Comparing possible futures...", future_explorer_node),
]


def build_graph():
    """Compile the 3-stage LangGraph workflow."""
    graph = StateGraph(TimeMachineState)
    for node_id, _, fn in STAGE_SEQUENCE:
        graph.add_node(node_id, fn)
    graph.set_entry_point(STAGE_SEQUENCE[0][0])
    for (node_id, _, _), (next_id, _, _) in zip(STAGE_SEQUENCE, STAGE_SEQUENCE[1:]):
        graph.add_edge(node_id, next_id)
    graph.add_edge(STAGE_SEQUENCE[-1][0], END)
    return graph.compile()


workflow = build_graph()


def run_workflow(inputs: dict[str, Any]) -> dict[str, Any]:
    """Execute the 3-stage LangGraph workflow and return final state."""
    return workflow.invoke({"inputs": inputs or {}})


def run_workflow_stream(
    inputs: dict[str, Any],
    on_step: Callable[[int, int, str, dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Stream the 3-stage LangGraph workflow with simple progress messages."""
    state: dict[str, Any] = {"inputs": inputs or {}}
    total = len(STAGE_SEQUENCE)
    label_map = {node_id: label for node_id, label, _ in STAGE_SEQUENCE}

    step_idx = 0
    for event in workflow.stream({"inputs": inputs or {}}, stream_mode="updates"):
        for node_id, delta in event.items():
            step_idx += 1
            if isinstance(delta, dict):
                state.update(delta)
            if on_step:
                on_step(step_idx, total, label_map.get(node_id, "Preparing your results..."), state)
    return state
