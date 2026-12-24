import io
import textwrap
from datetime import datetime, timezone
from typing import Any
import pandas as pd


def generate_csv_report(state: dict[str, Any]) -> bytes:
    """Export comprehensive scenario, 2030–2060 timeline, and alternatives CSV (UTF-8)."""
    buf = io.StringIO()
    meta_rows = []
    project = state.get("project_name", "")
    category = state.get("category", "")
    location = state.get("location", "")
    mode = state.get("mode", "Offline Deterministic Engine")

    for sc in state.get("scenarios", []):
        row = {"section": "SIMULATION_SCENARIO", "project_name": project, "category": category, "location": location, "mode": mode}
        row.update(sc)
        meta_rows.append(row)

    for tl in state.get("timeline_series", []):
        row = {"section": "TIMELINE_1990_2060", "project_name": project, "category": category, "location": location, "mode": mode}
        row.update(tl)
        meta_rows.append(row)

    for alt in state.get("comparison_matrix", []):
        row = {"section": "ALTERNATIVE_COMPARISON", "project_name": project, "category": category, "location": location, "mode": mode}
        row.update(alt)
        meta_rows.append(row)

    if not meta_rows:
        df = pd.DataFrame([{"note": "No scenarios available."}])
    else:
        df = pd.DataFrame(meta_rows)
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def _esc(text: str) -> str:
    clean = str(text or "").encode("latin-1", errors="replace").decode("latin-1")
    return clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class _StyledPdfBuilder:
    """
    Pure-Python multi-page PDF 1.4 builder with forest-green editorial styling,
    header/footer chrome, section titles, wrapped body text, and vector charts.
    Requires zero external binary dependencies.
    """

    PAGE_W = 612
    PAGE_H = 792
    MARGIN_X = 46
    CONTENT_W = 520
    TOP_Y = 732
    BOTTOM_Y = 58

    def __init__(self, project_name: str, mode: str):
        self.project_name = project_name
        self.mode = mode
        self.pages: list[list[str]] = []
        self.cmds: list[str] = []
        self.y = self.TOP_Y
        self._new_page(is_cover=True)

    def _new_page(self, is_cover: bool = False) -> None:
        if self.cmds:
            self.pages.append(self.cmds)
        self.cmds = []
        if is_cover:
            # Deep forest green cover banner
            self.cmds.append("0.078 0.212 0.157 rg")  # #143628
            self.cmds.append(f"0 {self.PAGE_H - 118} {self.PAGE_W} 118 re f")
            # Emerald accent rule
            self.cmds.append("0.020 0.588 0.412 rg")  # #059669
            self.cmds.append(f"0 {self.PAGE_H - 122} {self.PAGE_W} 4 re f")
            # Title text
            self.cmds.append("1 1 1 rg")
            self.cmds.append(f"BT /F2 22 Tf {self.MARGIN_X} {self.PAGE_H - 52} Td ({_esc('TIME MACHINE')}) Tj ET")
            self.cmds.append("0.72 0.91 0.83 rg")
            self.cmds.append(
                f"BT /F1 10 Tf {self.MARGIN_X} {self.PAGE_H - 72} Td "
                f"({_esc('AI-POWERED ENVIRONMENTAL DECISION INTELLIGENCE REPORT')}) Tj ET"
            )
            self.cmds.append("0.92 0.97 0.94 rg")
            self.cmds.append(
                f"BT /F2 11 Tf {self.MARGIN_X} {self.PAGE_H - 98} Td "
                f"({_esc(self.project_name[:74])}) Tj ET"
            )
            self.y = self.PAGE_H - 148
        else:
            # Subtle running header
            self.cmds.append("0.078 0.212 0.157 rg")
            self.cmds.append(f"BT /F2 8 Tf {self.MARGIN_X} 758 Td ({_esc('TIME MACHINE  |  ENVIRONMENTAL DECISION INTELLIGENCE')}) Tj ET")
            self.cmds.append("0.32 0.38 0.36 rg")
            self.cmds.append(f"BT /F1 8 Tf 400 758 Td ({_esc(self.project_name[:38])}) Tj ET")
            self.cmds.append("0.83 0.87 0.84 RG 0.7 w")
            self.cmds.append(f"{self.MARGIN_X} 750 m {self.PAGE_W - self.MARGIN_X} 750 l S")
            self.y = 730

    def _ensure(self, needed: float) -> None:
        if self.y - needed < self.BOTTOM_Y:
            self._new_page(is_cover=False)

    def section(self, num_title: str) -> None:
        self._ensure(36)
        self.y -= 8
        # Light sage accent bar
        self.cmds.append("0.941 0.957 0.945 rg")  # #F0F4F1
        self.cmds.append(f"{self.MARGIN_X} {self.y - 6} {self.CONTENT_W} 20 re f")
        self.cmds.append("0.078 0.212 0.157 rg")  # left border
        self.cmds.append(f"{self.MARGIN_X} {self.y - 6} 4 20 re f")
        self.cmds.append(f"BT /F2 10.5 Tf {self.MARGIN_X + 12} {self.y} Td ({_esc(num_title.upper())}) Tj ET")
        self.y -= 24

    def paragraph(self, text: str, prefix: str = "", font: str = "/F1", size: float = 9.0, width: int = 98, color: str = "0.10 0.14 0.13") -> None:
        leading = size + 4.0
        for raw_para in str(text or "").splitlines():
            clean = raw_para.strip().replace("**", "").replace("`", "")
            if not clean:
                continue
            wrapped = textwrap.wrap(f"{prefix}{clean}", width=width)
            for line in wrapped:
                self._ensure(leading)
                self.cmds.append(f"{color} rg")
                self.cmds.append(f"BT {font} {size} Tf {self.MARGIN_X + 4} {self.y} Td ({_esc(line)}) Tj ET")
                self.y -= leading
        self.y -= 2

    def kv_row(self, key: str, value: str) -> None:
        self._ensure(14)
        self.cmds.append("0.24 0.42 0.35 rg")
        self.cmds.append(f"BT /F2 8.8 Tf {self.MARGIN_X + 4} {self.y} Td ({_esc(key + ':')}) Tj ET")
        self.cmds.append("0.10 0.14 0.13 rg")
        val_lines = textwrap.wrap(str(value or "N/A").replace("**", ""), width=74) or ["N/A"]
        for i, vl in enumerate(val_lines):
            if i > 0:
                self._ensure(12)
            self.cmds.append(f"BT /F1 8.8 Tf {self.MARGIN_X + 132} {self.y} Td ({_esc(vl)}) Tj ET")
            self.y -= 12.5

    def bar_chart(self, title: str, items: list[tuple[str, float, tuple[float, float, float]]], max_val: float = 100.0, unit: str = "") -> None:
        """Render a crisp vector horizontal bar chart inside the PDF."""
        if not items:
            return
        chart_h = 26 + len(items) * 20
        self._ensure(chart_h + 12)
        # Card frame
        self.cmds.append("0.985 0.99 0.985 rg")
        self.cmds.append(f"{self.MARGIN_X} {self.y - chart_h} {self.CONTENT_W} {chart_h} re f")
        self.cmds.append("0.83 0.87 0.84 RG 0.6 w")
        self.cmds.append(f"{self.MARGIN_X} {self.y - chart_h} {self.CONTENT_W} {chart_h} re S")
        # Title
        self.cmds.append("0.078 0.212 0.157 rg")
        self.cmds.append(f"BT /F2 9 Tf {self.MARGIN_X + 10} {self.y - 14} Td ({_esc(title)}) Tj ET")

        bar_x = self.MARGIN_X + 195
        max_bar_w = 265
        m_val = max(max_val, max(abs(v) for _, v, _ in items), 1.0)
        cur_y = self.y - 31
        for label, val, (r, g, b) in items:
            self.cmds.append("0.15 0.20 0.18 rg")
            self.cmds.append(f"BT /F1 8 Tf {self.MARGIN_X + 10} {cur_y + 2} Td ({_esc(label[:34])}) Tj ET")
            # Background track
            self.cmds.append("0.91 0.94 0.92 rg")
            self.cmds.append(f"{bar_x} {cur_y} {max_bar_w} 10 re f")
            # Value bar
            bw = max(2.0, min(max_bar_w, (max(0.0, val) / m_val) * max_bar_w))
            self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
            self.cmds.append(f"{bar_x} {cur_y} {bw:.1f} 10 re f")
            # Numeric label
            self.cmds.append("0.078 0.212 0.157 rg")
            self.cmds.append(f"BT /F2 7.8 Tf {bar_x + max_bar_w + 6} {cur_y + 2} Td ({_esc(f'{val:.1f}{unit}')}) Tj ET")
            cur_y -= 20

        self.y -= chart_h + 10

    def line_chart(self, title: str, timeline: list[dict[str, Any]]) -> None:
        """Render a vector multi-line chart for 1990–2060 sustainability trajectories."""
        if not timeline:
            return
        chart_h = 148
        self._ensure(chart_h + 12)
        left_box = self.MARGIN_X
        bottom_box = self.y - chart_h
        self.cmds.append("0.985 0.99 0.985 rg")
        self.cmds.append(f"{left_box} {bottom_box} {self.CONTENT_W} {chart_h} re f")
        self.cmds.append("0.83 0.87 0.84 RG 0.6 w")
        self.cmds.append(f"{left_box} {bottom_box} {self.CONTENT_W} {chart_h} re S")
        self.cmds.append("0.078 0.212 0.157 rg")
        self.cmds.append(f"BT /F2 9 Tf {left_box + 10} {self.y - 14} Td ({_esc(title)}) Tj ET")

        px0, px1 = left_box + 38, left_box + self.CONTENT_W - 22
        py0, py1 = bottom_box + 26, self.y - 34
        pw, ph = px1 - px0, py1 - py0

        # Gridlines
        for tick in (0, 25, 50, 75, 100):
            gy = py0 + (tick / 100.0) * ph
            self.cmds.append("0.88 0.91 0.89 RG 0.4 w")
            self.cmds.append(f"{px0} {gy:.1f} m {px1} {gy:.1f} l S")
            self.cmds.append("0.35 0.42 0.39 rg")
            self.cmds.append(f"BT /F1 6.8 Tf {px0 - 20} {gy - 2:.1f} Td ({tick}) Tj ET")

        years = [float(r.get("year", 2025)) for r in timeline]
        y_min, y_max = min(years), max(years)
        span = max(1.0, y_max - y_min)

        def map_pt(yr: float, val: float) -> tuple[float, float]:
            x = px0 + ((yr - y_min) / span) * pw
            y = py0 + (max(0.0, min(100.0, val)) / 100.0) * ph
            return x, y

        # X ticks
        for r in timeline:
            yr = float(r.get("year", 2025))
            if yr in (1990, 2010, 2025, 2040, 2060):
                tx, _ = map_pt(yr, 0)
                self.cmds.append("0.30 0.36 0.33 rg")
                self.cmds.append(f"BT /F1 6.8 Tf {tx - 8:.1f} {py0 - 11:.1f} Td ({int(yr)}) Tj ET")

        series_specs = [
            ("Business as Usual", (0.39, 0.45, 0.55)),
            ("Proposed Development", (0.72, 0.11, 0.11)),
            ("Sustainable Alternative", (0.02, 0.59, 0.41)),
        ]
        lx = left_box + 12
        for key, (r, g, b) in series_specs:
            pts = [map_pt(float(row["year"]), float(row.get(key, row.get("Original Proposal", 50)))) for row in timeline]
            self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} RG 1.8 w")
            move = f"{pts[0][0]:.1f} {pts[0][1]:.1f} m"
            rest = " ".join(f"{x:.1f} {y:.1f} l" for x, y in pts[1:])
            self.cmds.append(f"{move} {rest} S")
            # Legend swatch
            self.cmds.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
            self.cmds.append(f"{lx} {bottom_box + 5} 8 6 re f")
            self.cmds.append("0.18 0.24 0.22 rg")
            self.cmds.append(f"BT /F1 7 Tf {lx + 11} {bottom_box + 5} Td ({_esc(key)}) Tj ET")
            lx += 130

        self.y -= chart_h + 10

    def build(self) -> bytes:
        if self.cmds:
            self.pages.append(self.cmds)

        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        total = len(self.pages)
        objects: list[bytes] = []
        # 1: Catalog, 2: Pages, 3: Helvetica (/F1), 4: Helvetica-Bold (/F2)
        page_ids = [5 + idx * 2 for idx in range(total)]
        kids = " ".join(f"{pid} 0 R" for pid in page_ids)

        objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids}] /Count {total} >>\nendobj\n".encode("latin-1"))
        objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
        objects.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n")

        for idx, page_cmds in enumerate(self.pages):
            pid = 5 + idx * 2
            cid = pid + 1
            footer = [
                "0.83 0.87 0.84 RG 0.6 w",
                f"{self.MARGIN_X} 42 m {self.PAGE_W - self.MARGIN_X} 42 l S",
                "0.35 0.42 0.39 rg",
                f"BT /F1 7.5 Tf {self.MARGIN_X} 28 Td ({_esc(f'Mode: {self.mode}  |  Generated: {ts}')}) Tj ET",
                f"BT /F2 7.5 Tf {self.PAGE_W - self.MARGIN_X - 52} 28 Td ({_esc(f'Page {idx + 1} of {total}')}) Tj ET",
            ]
            stream = "\n".join(page_cmds + footer).encode("latin-1")
            objects.append(
                f"{pid} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.PAGE_W} {self.PAGE_H}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >>\nendobj\n".encode("latin-1")
            )
            objects.append(
                f"{cid} 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1") + stream + b"\nendstream\nendobj\n"
            )

        buf = io.BytesIO()
        buf.write(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(buf.tell())
            buf.write(obj)
        xref = buf.tell()
        buf.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
        for off in offsets[1:]:
            buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))
        buf.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("latin-1"))
        return buf.getvalue()


def generate_pdf_report(state: dict[str, Any]) -> bytes:
    """
    Generate a styled 16-section Environmental Decision Intelligence PDF report
    with embedded vector charts covering all actual simulation & verification outputs.
    """
    inp = state.get("inputs", {}) or {}
    project = str(state.get("project_name", inp.get("project_name", "Environmental Decision Assessment")))
    mode = str(state.get("mode", "Offline Deterministic Engine"))
    domains = state.get("domain_analyses", {}) or {}
    ro = state.get("research_output", {}) or {}
    io_out = state.get("impact_output", {}) or {}
    so = state.get("solution_output", {}) or {}
    vo = state.get("verification_output", {}) or {}

    pdf = _StyledPdfBuilder(project_name=project, mode=mode)

    # 1. Branding metadata strip
    pdf.kv_row("Operating Mode", mode)
    pdf.kv_row("Data Quality Badge", f"{vo.get('data_quality_badge', 'Screening Model')} (Score: {vo.get('data_quality_score', 'N/A')}/100)")
    pdf.kv_row("Generated On", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    pdf.kv_row("Disclaimer", "Screening & modelled scenario decision-support report; not statutory EIA approval.")

    # 2. Executive Summary
    pdf.section("1. Executive Summary")
    pdf.paragraph(state.get("executive_summary", "No executive summary available."))

    # 3. Project Details
    pdf.section("2. Project Details")
    pdf.kv_row("Project Name", project)
    pdf.kv_row("Decision Category", state.get("category", inp.get("category", "")))
    pdf.kv_row("Project Scale", inp.get("project_scale", "Regional / Basin"))
    pdf.kv_row("Footprint Area", f"{float(inp.get('scale_area_ha', 0) or 0):,.1f} ha")
    pdf.kv_row("Timeline", f"{inp.get('start_year', 2026)} to {inp.get('completion_year', 2031)}")
    pdf.kv_row("Description", inp.get("description", "Not provided."))

    # 4. Geographical Context
    pdf.section("3. Geographical Context")
    pdf.kv_row("Location", f"{state.get('location', inp.get('location', ''))}")
    pdf.kv_row("State / District", f"{inp.get('state', 'Maharashtra')} / {inp.get('district', 'Unspecified')}")
    pdf.kv_row("Coordinates", f"{float(inp.get('latitude', 0) or 0):.4f} N, {float(inp.get('longitude', 0) or 0):.4f} E")
    if ro.get("geographical_context"):
        pdf.paragraph(ro["geographical_context"])

    # 5. Data Sources
    pdf.section("4. Connected Data Sources")
    for ds in state.get("datasets", []):
        status = "ACTIVE" if ds.get("available") else "UNAVAILABLE"
        cls = ds.get("data_classification", "REF")
        pdf.paragraph(
            f"[{status} | {cls}] {ds.get('dataset_name', '')} - {ds.get('source_org', '')} | "
            f"Period: {ds.get('period', '')} | Retrieved: {ds.get('retrieval_date', '')}",
            prefix="- ",
            size=8.3,
        )

    # 6. Historical Environmental Context
    pdf.section("5. Historical Environmental Context (Past)")
    hist_pts = [r for r in state.get("timeline_series", []) if r.get("year", 9999) < 2025]
    if hist_pts:
        pdf.paragraph(
            "Historical reference trajectory (illustrative baseline index, 0-100): "
            + ", ".join(f"{r['year']}: {r.get('Do Nothing', '')}" for r in hist_pts)
        )
    else:
        pdf.paragraph("Historical reference series not included in this run.")

    # 7. Present Environmental Assessment
    pdf.section("6. Present Environmental Assessment")
    pdf.kv_row("Simulation Model", io_out.get("model_name", "Screening Model"))
    pdf.kv_row("Biodiversity Risk", io_out.get("biodiversity_risk", "Survey required"))
    pdf.kv_row("Social Risk", io_out.get("social_risk", "Assessed"))
    pdf.kv_row("Climate Risk", io_out.get("climate_risk", "Assessed"))
    for d in io_out.get("direct_impacts", []):
        pdf.paragraph(d, prefix="Direct: ", size=8.6)
    for ind in io_out.get("indirect_impacts", []):
        pdf.paragraph(ind, prefix="Indirect: ", size=8.6)

    # Vector chart: Scenario Sustainability Index
    scen_items = []
    palette = [(0.39, 0.45, 0.55), (0.72, 0.11, 0.11), (0.71, 0.33, 0.04), (0.02, 0.59, 0.41)]
    for i, sc in enumerate(state.get("scenarios", [])):
        scen_items.append(
            (str(sc.get("scenario", "Scenario")), float(sc.get("sustainability_index", 50.0)), palette[i % len(palette)])
        )
    pdf.bar_chart("Figure 1: Screening Sustainability Index by Scenario (0-100)", scen_items, max_val=100.0, unit="")

    # 8. Water Analysis
    pdf.section("7. Water Analysis")
    wd = domains.get("water", {})
    wm = wd.get("metrics", {})
    if wm:
        pdf.kv_row("Water Availability", f"{wm.get('annual_availability_mcm')} MCM/yr (Dry: {wm.get('dry_season_availability_mcm')} MCM)")
        pdf.kv_row("Estimated Demand", f"{wm.get('estimated_demand_mcm')} MCM/yr")
        pdf.kv_row("Environmental Reserve", f"{wm.get('env_flow_reserve_mcm')} MCM/yr")
        pdf.kv_row("Net Water Balance", f"{wm.get('net_balance_mcm')} MCM/yr ({wm.get('water_stress_label')})")
        pdf.paragraph(wd.get("plain_explanation", ""), size=8.6)
    else:
        pdf.paragraph("Water domain metrics not present.")

    # 9. Land-Use Analysis
    pdf.section("8. Land-Use Analysis")
    ld = domains.get("land_use", {})
    lm = ld.get("metrics", {})
    if lm:
        pdf.kv_row("Total Footprint", f"{lm.get('total_footprint_ha')} ha (Sustainable option: {lm.get('sustainable_footprint_ha')} ha)")
        pdf.kv_row("Agricultural / Forest / Urban", f"{lm.get('agricultural_land_ha')} / {lm.get('forest_vegetation_ha')} / {lm.get('urban_builtup_ha')} ha")
        pdf.kv_row("Degradation Risk Score", f"{lm.get('degradation_risk_score')} / 100")
        pdf.paragraph(ld.get("plain_explanation", ""), size=8.6)
    else:
        pdf.paragraph("Land-use domain metrics not present.")

    # 10. Climate and Forestry Findings
    pdf.section("9. Climate & Forestry Findings")
    cd = domains.get("climate", {})
    cm = cd.get("metrics", {})
    pdf.kv_row("NASA POWER Precip / Temp", f"{cm.get('annual_precipitation_mm', 'Unavailable')} mm/yr  |  {cm.get('mean_temperature_c', 'Unavailable')} C")
    pdf.paragraph(cd.get("plain_explanation", ""), size=8.6)
    fd = domains.get("forestry", {})
    fm = fd.get("metrics", {})
    if fm:
        pdf.kv_row("Forestry 30-Yr Outlook", f"BAU: {fm.get('bau_30yr_ha')} ha  vs  Restoration: {fm.get('restoration_30yr_ha')} ha")
        pdf.paragraph(fd.get("plain_explanation", ""), size=8.6)

    # 11. Future Scenarios (2030-2060)
    pdf.section("10. Future Scenarios (2030-2060 Modelled)")
    timeline = state.get("timeline_series", [])
    pdf.line_chart("Figure 2: Past, Present & Modelled Future Index (1990-2060)", timeline)
    for row in [r for r in timeline if r.get("year") in (2030, 2040, 2050, 2060)]:
        pdf.paragraph(
            f"{row['year']}: Business as Usual = {row.get('Business as Usual', row.get('Do Nothing'))}/100  |  "
            f"Proposed = {row.get('Proposed Development', row.get('Original Proposal'))}/100  |  "
            f"Sustainable = {row.get('Sustainable Alternative')}/100",
            prefix="- ",
            size=8.6,
        )
    pdf.paragraph("Note: Conditional modelled scenarios under explicit assumptions, not guaranteed predictions.", size=8.0, color="0.35 0.42 0.39")

    # 12. Alternative Solution Comparison
    pdf.section("11. Alternative Solution Comparison")
    alt_items = []
    for i, alt in enumerate(state.get("alternatives", [])):
        score = float(alt.get("weighted_score", 0.0))
        if score > 0:
            alt_items.append((alt.get("option", "Option")[:30], score, palette[i % len(palette)]))
        pdf.paragraph(
            f"{alt.get('option', '')} [Score: {score}/100] - {alt.get('environmental_impact', '')} "
            f"| Land: {alt.get('land_requirements', 'N/A')} | Cost: {alt.get('estimated_cost', 'Requires BOQ')}",
            prefix="* ",
            size=8.3,
        )
    if alt_items:
        pdf.bar_chart("Figure 3: Weighted Multi-Criteria Alternative Scores (0-100)", alt_items, max_val=100.0)
    if so.get("why_better"):
        pdf.paragraph(so["why_better"], prefix="Why Recommended: ", size=8.6)

    # 13. Environmental Recommendations
    pdf.section("12. Environmental Recommendations & Restoration")
    for m in state.get("mitigations", []):
        pdf.paragraph(m, prefix="- ", size=8.6)
    for r in so.get("restoration_strategies", []):
        pdf.paragraph(r, prefix="Restoration: ", size=8.6)

    # 14. Assumptions and Limitations
    pdf.section("13. Assumptions & Limitations")
    for a in io_out.get("assumptions", []):
        pdf.paragraph(a, prefix="- ", size=8.5)
    for u in vo.get("uncertainty_notes", []):
        pdf.paragraph(u, prefix="! ", size=8.5)

    # 15. Verification Findings
    pdf.section("14. Verification Agent Audit")
    for c in vo.get("calculation_checks", []):
        pdf.paragraph(c, prefix="[CALC] ", size=8.4)
    for c in vo.get("consistency_checks", []):
        pdf.paragraph(c, prefix="[CONS] ", size=8.4)
    for m in vo.get("missing_information", []):
        pdf.paragraph(m, prefix="[GAP] ", size=8.4)

    # 16. References
    pdf.section("15. References")
    for ref in ro.get("source_references", []):
        pdf.paragraph(ref, prefix="- ", size=8.2)
    if not ro.get("source_references"):
        for ds in state.get("datasets", []):
            if ds.get("source_url"):
                pdf.paragraph(f"{ds.get('dataset_name', '')}: {ds.get('source_url')}", prefix="- ", size=8.0)

    return pdf.build()
