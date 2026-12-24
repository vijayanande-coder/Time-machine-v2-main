import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from agents.ai_guide import answer_environmental_question, explain_current_view
from agents.schemas import ProjectInput, extract_structured_from_description
from config import PROJECT_CATEGORIES
from data.academy_content import JAYAKWADI_CHAPTERS, JAYAKWADI_QUIZ, WITNESS_THE_CHANGE_ACTS
from data.loaders import load_csv_bytes, load_json_bytes
from data.retrieval import EvidenceStore
from data.sources import fetch_nasa_power_climatology, fetch_world_bank_forest_context
from database.db import DatabaseManager
from reports.generate_report import generate_csv_report, generate_pdf_report
from simulation.environmental_model import build_past_present_future_series, run_category_simulation
from simulation.jayakwadi_model import (
    build_jayakwadi_scenario_matrix,
    get_decision_room_alternatives,
    simulate_jayakwadi_state,
)
from visualizations.earth_portal import build_3d_earth_portal
from visualizations.jayakwadi_twin import build_jayakwadi_plotly_3d, build_jayakwadi_pydeck
from visualizations.maps import build_folium_map
from workflow.graph import AGENT_STEPS, run_decision_workflow


def test_immersive_portal_and_jayakwadi_twin():
    earth = build_3d_earth_portal()
    assert len(earth.data) == 2

    past = simulate_jayakwadi_state(year=1955)
    present = simulate_jayakwadi_state(year=2026)
    stress = simulate_jayakwadi_state(year=2050, scenario="Environmental Stress")
    resilient = simulate_jayakwadi_state(year=2050, scenario="Climate-Resilient Management")
    assert past["data_label"] == "HISTORICAL_REFERENCE"
    assert present["data_label"] == "PRESENT_BASELINE"
    assert "ASSUMPTIONS" in stress["data_label"]
    assert resilient["downstream_flow_mcm"] > stress["downstream_flow_mcm"]

    matrix = build_jayakwadi_scenario_matrix()
    assert len(matrix) == 12
    alts = get_decision_room_alternatives()
    assert len(alts) == 5

    deck = build_jayakwadi_pydeck(water_level_pct=65.0)
    fig3d = build_jayakwadi_plotly_3d(water_level_pct=65.0)
    assert deck is not None and len(fig3d.data) == 2

    guide = explain_current_view(
        "Explain 2050", "Jayakwadi Dam", 2050, "Climate-Resilient Management", resilient, use_llm=False
    )
    assert guide["used_llm"] is False
    assert "MODELLED_SCENARIO" in guide["explanation"]


def test_academy_and_documentary():
    assert len(JAYAKWADI_CHAPTERS) == 9
    assert all("marathi" in c and "english" in c for c in JAYAKWADI_CHAPTERS)
    assert len(JAYAKWADI_QUIZ) == 3
    assert len(WITNESS_THE_CHANGE_ACTS) == 5


def test_all_12_categories_simulate():
    assert len(PROJECT_CATEGORIES) == 12
    for cat in PROJECT_CATEGORIES:
        sim = run_category_simulation({"category": cat, "scale_area_ha": 500.0})
        assert len(sim["scenarios"]) == 4
        assert "model_name" in sim


def test_end_to_end_9_workflows_offline():
    # TEST 9: Ensure Offline Deterministic Engine works cleanly without Gemini API key
    old_key = os.environ.get("GOOGLE_API_KEY")
    os.environ["GOOGLE_API_KEY"] = ""
    try:
        # TEST 2 & 3: Create Dam construction assessment and run 5-agent workflow
        ext = extract_structured_from_description("Constructing a dam on a river in 2027.")
        assert ext["suggested_category"] in ("Water and dams", "Dam construction")

        inp = ProjectInput(
            project_name="Jayakwadi E2E Test Dam",
            category="Dam construction",
            location="Jayakwadi Dam, Paithan",
            state="Maharashtra",
            district="Chhatrapati Sambhajinagar (Paithan / Jayakwadi)",
            annual_inflow_mcm=2170.0,
            proposed_storage_mcm=1020.0,
            environmental_release_pct=30,
            use_llm=False,
        ).model_dump()

        steps_seen = []
        state = run_decision_workflow(inp, on_step=lambda i, t, m: steps_seen.append((i, t, m)))
        assert len(steps_seen) == 5
        assert len(state["agent_trace"]) == 5
        assert all(t["status"] == "Completed" for t in state["agent_trace"])
        assert state["mode"] == "Offline Deterministic Engine"

        # TEST 4: 5 Environmental Analysis domains
        domains = state["domain_analyses"]
        for d_key in ("water", "land_use", "climate", "forestry", "transportation"):
            assert d_key in domains
            assert "metrics" in domains[d_key]
            assert "plain_explanation" in domains[d_key]

        # TEST 5: Future Scenarios for 2030, 2040, 2050, 2060
        years = {r["year"] for r in state["timeline_series"]}
        assert {2030, 2040, 2050, 2060}.issubset(years)

        # TEST 6: Alternative Solutions & transparent weighted matrix
        assert len(state["alternatives"]) == 4
        assert len(state["comparison_matrix"]) == 4
        assert state["solution_output"]["recommended_option"] != ""
        assert all("Requires site BOQ" in a["estimated_cost"] or "requires site BOQ" in a["estimated_cost"] for a in state["alternatives"])

        # AI Insights offline Q&A
        qa = answer_environmental_question(
            "Which alternative is more environmentally sustainable?", state, use_llm=False
        )
        assert qa["used_llm"] is False
        assert "Offline" in qa["mode_label"]

        # TEST 7: Styled PDF (multi-page with charts) & CSV report
        pdf_bytes = generate_pdf_report(state)
        assert pdf_bytes.startswith(b"%PDF-1.4")
        assert len(pdf_bytes) > 5000  # Rich multi-page report with vector charts
        assert b"Figure 1:" in pdf_bytes
        assert b"Figure 2:" in pdf_bytes
        csv_bytes = generate_csv_report(state)
        assert b"SIMULATION_SCENARIO" in csv_bytes
        assert b"TIMELINE_1990_2060" in csv_bytes
        assert b"ALTERNATIVE_COMPARISON" in csv_bytes

        # TEST 8: SQLite persistence across "restart" (new DatabaseManager instance)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db_path = os.path.join(tmpdir, "test_tm.db")
            db1 = DatabaseManager(db_path=tmp_db_path)
            run_id = db1.save_analysis(state)
            db1.record_report_export(run_id, "PDF", "e2e_report.pdf")
            assert run_id >= 1

            # Simulate restart by instantiating a brand new DatabaseManager on same file
            db2 = DatabaseManager(db_path=tmp_db_path)
            stats = db2.get_stats()
            assert stats["total_assessments"] == 1
            assert stats["total_reports"] == 1
            assert stats["total_scenarios"] == 4

            loaded = db2.get_run_detail(run_id)
            assert loaded is not None
            assert loaded["project_name"] == "Jayakwadi E2E Test Dam"
            assert len(loaded["agent_trace"]) == 5
            assert len(loaded["domain_analyses"]) == 5

            hits = db2.list_recent_runs(search="Jayakwadi", category="Dam construction")
            assert len(hits) == 1
            assert db2.delete_run(run_id) is True
            assert db2.get_stats()["total_assessments"] == 0

        # RAG loaders & map check
        store = EvidenceStore()
        csv_parsed = load_csv_bytes(b"year,flow_mcm\n2020,1200\n", "sample.csv")
        json_parsed = load_json_bytes(b'{"basin":"Godavari"}', "meta.json")
        assert store.add_chunks(csv_parsed["chunks"], "sample.csv", "CSV") >= 1
        assert store.add_chunks(json_parsed["chunks"], "meta.json", "JSON") >= 1
        assert build_folium_map(19.4856, 75.3706, "Jayakwadi", "Paithan") is not None
    finally:
        if old_key is not None:
            os.environ["GOOGLE_API_KEY"] = old_key


if __name__ == "__main__":
    test_immersive_portal_and_jayakwadi_twin()
    test_academy_and_documentary()
    test_all_12_categories_simulate()
    test_end_to_end_9_workflows_offline()
    print("ALL TESTS PASSED!")
