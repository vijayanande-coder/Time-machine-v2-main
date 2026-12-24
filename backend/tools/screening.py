from typing import Any
from backend.simulation.engine import run_simulation_suite


def run_screening(inputs: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    """Backward-compatible wrapper returning (scenario_rows, method_label)."""
    result = run_simulation_suite(inputs)
    return result["scenarios"], result["method"]
