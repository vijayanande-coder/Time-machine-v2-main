import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from config import DB_PATH

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    SQLite persistence layer for projects, simulation runs, full serialized assessment states,
    scenarios, retrieved sources, recommendations, and report export metadata.
    Supports safe schema migration, search, filtering, and reopening historical assessments.
    """

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    location TEXT NOT NULL,
                    latitude REAL,
                    longitude REAL,
                    description TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS simulation_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER NOT NULL,
                    inputs_json TEXT NOT NULL,
                    full_state_json TEXT,
                    summary TEXT,
                    mode TEXT,
                    data_quality_badge TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS scenario_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    scenario_name TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES simulation_runs(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS retrieved_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    dataset_name TEXT NOT NULL,
                    source_org TEXT NOT NULL,
                    source_url TEXT,
                    period TEXT,
                    units TEXT,
                    retrieved_at TEXT,
                    limitations TEXT,
                    FOREIGN KEY (run_id) REFERENCES simulation_runs(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    recommendation_text TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES simulation_runs(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    format TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (run_id) REFERENCES simulation_runs(id) ON DELETE CASCADE
                );
                """
            )
            # Safe migration for existing databases created with an earlier schema
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(simulation_runs);").fetchall()
            }
            if "full_state_json" not in cols:
                conn.execute("ALTER TABLE simulation_runs ADD COLUMN full_state_json TEXT;")
            if "data_quality_badge" not in cols:
                conn.execute("ALTER TABLE simulation_runs ADD COLUMN data_quality_badge TEXT;")

    @staticmethod
    def _compact_for_json(obj: Any) -> Any:
        """Strip large binary blobs before serializing state to SQLite JSON."""
        if isinstance(obj, dict):
            return {
                k: DatabaseManager._compact_for_json(v)
                for k, v in obj.items()
                if k not in ("uploaded_data", "forest_historical_data", "raw_bytes")
            }
        if isinstance(obj, list):
            return [DatabaseManager._compact_for_json(v) for v in obj]
        return obj

    def save_analysis(self, state: dict[str, Any]) -> int:
        """Persist a completed 5-agent analysis run and return run_id."""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        inp = state.get("inputs", {})
        ver = state.get("verification_output", {}) or {}
        badge = str(ver.get("data_quality_badge", "Screening Model"))
        compact_inputs = self._compact_for_json(inp)
        compact_state = self._compact_for_json(state)

        try:
            with self._connect() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO projects (project_name, category, location, latitude, longitude, description, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(state.get("project_name", inp.get("project_name", "Untitled"))),
                        str(state.get("category", inp.get("category", "Other infrastructure projects"))),
                        str(state.get("location", inp.get("location", "Unspecified"))),
                        float(inp.get("latitude", 19.4856) or 19.4856),
                        float(inp.get("longitude", 75.3706) or 75.3706),
                        str(inp.get("description", "")),
                        now,
                    ),
                )
                project_id = int(cur.lastrowid)

                cur_run = conn.execute(
                    """
                    INSERT INTO simulation_runs
                    (project_id, inputs_json, full_state_json, summary, mode, data_quality_badge, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        json.dumps(compact_inputs, default=str),
                        json.dumps(compact_state, default=str),
                        str(state.get("executive_summary", ""))[:2000],
                        str(state.get("mode", "Offline Deterministic Engine")),
                        badge,
                        now,
                    ),
                )
                run_id = int(cur_run.lastrowid)

                for sc in state.get("scenarios", []):
                    conn.execute(
                        "INSERT INTO scenario_results (run_id, scenario_name, data_json) VALUES (?, ?, ?)",
                        (run_id, str(sc.get("scenario", "Scenario")), json.dumps(sc, default=str)),
                    )

                for src in state.get("datasets", []):
                    conn.execute(
                        """
                        INSERT INTO retrieved_sources
                        (run_id, dataset_name, source_org, source_url, period, units, retrieved_at, limitations)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            run_id,
                            str(src.get("dataset_name", "")),
                            str(src.get("source_org", "")),
                            str(src.get("source_url", "")),
                            str(src.get("period", "")),
                            str(src.get("units", "")),
                            str(src.get("retrieval_date", "")),
                            str(src.get("limitations", "")),
                        ),
                    )

                for rec in state.get("mitigations", []):
                    conn.execute(
                        "INSERT INTO recommendations (run_id, recommendation_text) VALUES (?, ?)",
                        (run_id, str(rec)),
                    )

            return run_id
        except sqlite3.Error as exc:
            logger.exception("Failed to save analysis run: %s", exc)
            raise RuntimeError(f"Database write failed: {exc}") from exc

    def record_report_export(self, run_id: int | None, fmt: str, filename: str) -> None:
        if run_id is None:
            return
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        try:
            with self._connect() as conn:
                exists = conn.execute(
                    "SELECT 1 FROM simulation_runs WHERE id = ?", (int(run_id),)
                ).fetchone()
                if not exists:
                    return
                conn.execute(
                    "INSERT INTO reports (run_id, format, filename, created_at) VALUES (?, ?, ?, ?)",
                    (int(run_id), fmt.upper(), filename, now),
                )
        except sqlite3.Error as exc:
            logger.warning("Could not record report export: %s", exc)

    def list_recent_runs(
        self,
        limit: int = 50,
        search: str = "",
        category: str = "",
    ) -> list[dict[str, Any]]:
        try:
            clauses = []
            params: list[Any] = []
            if search.strip():
                like = f"%{search.strip()}%"
                clauses.append("(p.project_name LIKE ? OR p.location LIKE ? OR p.description LIKE ?)")
                params.extend([like, like, like])
            if category.strip() and category != "All":
                clauses.append("p.category = ?")
                params.append(category.strip())
            where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            params.append(int(limit))
            with self._connect() as conn:
                rows = conn.execute(
                    f"""
                    SELECT
                        r.id AS run_id,
                        p.project_name,
                        p.category,
                        p.location,
                        r.mode,
                        COALESCE(r.data_quality_badge, 'Screening Model') AS data_quality_badge,
                        r.created_at,
                        r.summary,
                        (SELECT COUNT(*) FROM scenario_results s WHERE s.run_id = r.id) AS scenario_count,
                        (SELECT COUNT(*) FROM reports rep WHERE rep.run_id = r.id) AS report_count
                    FROM simulation_runs r
                    JOIN projects p ON p.id = r.project_id
                    {where_sql}
                    ORDER BY r.id DESC
                    LIMIT ?
                    """,
                    params,
                ).fetchall()
                return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            logger.warning("Failed to list runs: %s", exc)
            return []

    def get_run_detail(self, run_id: int) -> dict[str, Any] | None:
        """Load full assessment state for reopening a historical analysis."""
        try:
            with self._connect() as conn:
                row = conn.execute(
                    """
                    SELECT r.*, p.project_name, p.category, p.location, p.latitude, p.longitude, p.description
                    FROM simulation_runs r
                    JOIN projects p ON p.id = r.project_id
                    WHERE r.id = ?
                    """,
                    (int(run_id),),
                ).fetchone()
                if not row:
                    return None

                if row["full_state_json"]:
                    try:
                        state = json.loads(row["full_state_json"])
                        state["run_id"] = int(row["id"])
                        state["created_at"] = row["created_at"]
                        return state
                    except json.JSONDecodeError:
                        pass

                # Fallback reconstruction for older rows without full_state_json
                inputs = json.loads(row["inputs_json"] or "{}")
                scenarios = [
                    json.loads(s["data_json"])
                    for s in conn.execute(
                        "SELECT data_json FROM scenario_results WHERE run_id = ? ORDER BY id ASC",
                        (int(run_id),),
                    ).fetchall()
                ]
                sources = [
                    dict(s)
                    for s in conn.execute(
                        "SELECT * FROM retrieved_sources WHERE run_id = ? ORDER BY id ASC",
                        (int(run_id),),
                    ).fetchall()
                ]
                mitigations = [
                    m["recommendation_text"]
                    for m in conn.execute(
                        "SELECT recommendation_text FROM recommendations WHERE run_id = ? ORDER BY id ASC",
                        (int(run_id),),
                    ).fetchall()
                ]
                return {
                    "run_id": int(row["id"]),
                    "created_at": row["created_at"],
                    "project_name": row["project_name"],
                    "category": row["category"],
                    "location": row["location"],
                    "inputs": inputs,
                    "executive_summary": row["summary"] or "",
                    "mode": row["mode"] or "Offline Deterministic Engine",
                    "scenarios": scenarios,
                    "datasets": [
                        {
                            "dataset_name": s.get("dataset_name", ""),
                            "source_org": s.get("source_org", ""),
                            "source_url": s.get("source_url", ""),
                            "period": s.get("period", ""),
                            "units": s.get("units", ""),
                            "retrieval_date": s.get("retrieved_at", ""),
                            "limitations": s.get("limitations", ""),
                            "available": s.get("period") not in ("Unavailable", "Portal Check", ""),
                        }
                        for s in sources
                    ],
                    "mitigations": mitigations,
                }
        except sqlite3.Error as exc:
            logger.warning("Failed to load run %s: %s", run_id, exc)
            return None

    def list_reports(self, limit: int = 30) -> list[dict[str, Any]]:
        try:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT rep.id, rep.run_id, p.project_name, rep.format, rep.filename, rep.created_at
                    FROM reports rep
                    JOIN simulation_runs r ON r.id = rep.run_id
                    JOIN projects p ON p.id = r.project_id
                    ORDER BY rep.id DESC
                    LIMIT ?
                    """,
                    (int(limit),),
                ).fetchall()
                return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            logger.warning("Failed to list reports: %s", exc)
            return []

    def delete_run(self, run_id: int) -> bool:
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT project_id FROM simulation_runs WHERE id = ?", (int(run_id),)
                ).fetchone()
                if not row:
                    return False
                conn.execute("DELETE FROM simulation_runs WHERE id = ?", (int(run_id),))
                conn.execute("DELETE FROM projects WHERE id = ?", (int(row["project_id"]),))
                return True
        except sqlite3.Error as exc:
            logger.warning("Failed to delete run %s: %s", run_id, exc)
            return False

    def get_stats(self) -> dict[str, Any]:
        """Return actual database counts. Never invents statistics."""
        try:
            with self._connect() as conn:
                assessments = int(conn.execute("SELECT COUNT(*) FROM simulation_runs").fetchone()[0])
                scenarios = int(conn.execute("SELECT COUNT(*) FROM scenario_results").fetchone()[0])
                reports = int(conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0])
                sources_logged = int(conn.execute("SELECT COUNT(DISTINCT dataset_name) FROM retrieved_sources").fetchone()[0])
                latest = conn.execute(
                    "SELECT created_at FROM simulation_runs ORDER BY id DESC LIMIT 1"
                ).fetchone()
                return {
                    "total_assessments": assessments,
                    "total_scenarios": scenarios,
                    "total_reports": reports,
                    "unique_sources_logged": sources_logged,
                    "last_run_at": latest[0] if latest else None,
                }
        except sqlite3.Error as exc:
            logger.warning("Failed to read DB stats: %s", exc)
            return {
                "total_assessments": 0,
                "total_scenarios": 0,
                "total_reports": 0,
                "unique_sources_logged": 0,
                "last_run_at": None,
            }
