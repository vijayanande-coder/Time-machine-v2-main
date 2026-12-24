import io
import textwrap
from typing import Any
import pandas as pd


def generate_csv_bytes(state: dict[str, Any]) -> bytes:
    """Export scenario comparison table + metadata as UTF-8 CSV bytes."""
    scenarios = state.get("scenarios", [])
    if not scenarios:
        df = pd.DataFrame([{"note": "No scenarios generated yet."}])
    else:
        df = pd.DataFrame(scenarios)
        df.insert(0, "project_name", state.get("project_name", ""))
        df.insert(1, "location", state.get("location", ""))
        df.insert(2, "domain", state.get("domain", ""))
        df.insert(3, "horizon_years", state.get("horizon_years", 30))
    return df.to_csv(index=False).encode("utf-8")


def _escape_pdf_text(text: str) -> str:
    """Escape characters for PDF literal strings and normalize non-ASCII safely."""
    ascii_text = text.encode("latin-1", errors="replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_minimal_pdf(lines: list[str]) -> bytes:
    """
    Pure-Python multi-page PDF 1.4 generator (Helvetica, Letter size).
    Ensures PDF export works reliably even without reportlab/fpdf2 installed.
    """
    lines_per_page = 48
    pages_lines = [lines[i : i + lines_per_page] for i in range(0, max(1, len(lines)), lines_per_page)]

    objects: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    # Page objects start at index 4 (2 objects per page: Page + Content stream)
    page_ids = []
    for idx in range(len(pages_lines)):
        page_ids.append(4 + idx * 2)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>\nendobj\n".encode("latin-1"))
    objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")

    for idx, page_chunk in enumerate(pages_lines):
        page_obj_id = 4 + idx * 2
        content_obj_id = page_obj_id + 1

        stream_cmds = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
        for line in page_chunk:
            escaped = _escape_pdf_text(line)
            stream_cmds.append(f"({escaped}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")

        page_obj = (
            f"{page_obj_id} 0 obj\n"
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_obj_id} 0 R >>\n"
            f"endobj\n"
        ).encode("latin-1")

        content_obj = (
            f"{content_obj_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objects.append(page_obj)
        objects.append(content_obj)

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return buf.getvalue()


def generate_pdf_bytes(state: dict[str, Any]) -> bytes:
    """Generate a structured decision-simulation report as PDF bytes."""
    lines: list[str] = []

    def add_heading(title: str):
        lines.append("")
        lines.append(f"=== {title.upper()} ===")

    def add_wrapped(text: str, prefix: str = ""):
        for para in str(text).splitlines():
            clean = para.strip()
            if not clean:
                continue
            wrapped = textwrap.wrap(f"{prefix}{clean}", width=92)
            lines.extend(wrapped)

    lines.append("TIME MACHINE - AI DECISION SIMULATION & SCREENING REPORT")
    lines.append(f"Generated: {state.get('run_timestamp', 'N/A')} | Mode: {state.get('mode', 'Demo Mode')}")
    lines.append("-" * 88)

    add_heading("1. Project Overview")
    i = state.get("inputs", {})
    add_wrapped(f"Project Name: {state.get('project_name', i.get('project_name', 'N/A'))}")
    add_wrapped(f"Location: {state.get('location', i.get('location', 'N/A'))}")
    add_wrapped(f"Domain: {state.get('domain', i.get('domain', 'N/A'))}")
    add_wrapped(f"Planning Horizon: {state.get('horizon_years', i.get('horizon_years', 30))} years")
    add_wrapped(f"Proposal: {i.get('plan', '')}")

    add_heading("2. Executive Summary & Key Findings")
    add_wrapped(state.get("executive_summary", "No summary available."))
    for f in state.get("key_findings", []):
        add_wrapped(f, prefix="* ")

    add_heading("3. Scenario Comparison & Indicators")
    for s in state.get("scenarios", []):
        summary_parts = [f"{k}: {v}" for k, v in s.items()]
        add_wrapped(" | ".join(summary_parts), prefix="- ")

    add_heading("4. Historical, Present & Future Context")
    tc = state.get("temporal_context", {})
    for key, label in [("past", "PAST (1990)"), ("present", "PRESENT (2026)"), ("future_sustainable", "FUTURE (Sustainable)")]:
        snap = tc.get(key, {})
        if snap:
            add_wrapped(f"{label} [{snap.get('provenance', 'ILLUSTRATIVE')}]: {snap.get('narrative', '')}")

    add_heading("5. Alternatives & Mitigation Recommendations")
    for a in state.get("alternatives", []):
        add_wrapped(a, prefix="* ")
    for m in state.get("mitigations", []):
        add_wrapped(m, prefix="- ")

    add_heading("6. Evidence Sources, Assumptions & Limitations")
    for e in state.get("evidence_notes", []):
        add_wrapped(e, prefix="* ")
    for lim in state.get("limitations", []):
        add_wrapped(lim, prefix="! ")

    return _build_minimal_pdf(lines)
