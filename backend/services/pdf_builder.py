import io
from datetime import date

import pandas as pd
from fpdf import FPDF

from config import DAYS_THRESHOLD


class _ReportPDF(FPDF):
    def __init__(self, dealer_name=None, **kwargs):
        super().__init__(**kwargs)
        self.dealer_name = dealer_name

    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(100, 100, 100)
        header_text = (
            f"{self.dealer_name} - AutoReport" if self.dealer_name
            else "AutoReport - Car Inventory Analysis"
        )
        self.cell(0, 8, header_text, align="R")
        self.ln(2)
        self.set_draw_color(200, 200, 200)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 8, f"Page {self.page_no()}/{{nb}}", align="C")


def _hhi_label(hhi: float) -> str:
    if hhi >= 0.5:
        return "severe single-make concentration"
    if hhi >= 0.25:
        return "high concentration"
    if hhi >= 0.15:
        return "moderate concentration"
    return "diversified portfolio"


_TIER_RGB = {
    "Low": (22, 163, 74),
    "Medium": (234, 179, 8),
    "High": (249, 115, 22),
    "Critical": (220, 38, 38),
    "": (120, 120, 120),
}


def _health_color(score: int) -> tuple[int, int, int]:
    if score >= 80:
        return (22, 163, 74)
    if score >= 60:
        return (234, 179, 8)
    if score >= 40:
        return (249, 115, 22)
    return (220, 38, 38)


def build_pdf(
    stats: dict,
    flagged_df: pd.DataFrame,
    chart_bytes: bytes,
    *,
    age_hist_bytes: bytes = None,
    msrp_type_bytes: bytes = None,
    top_models_bytes: bytes = None,
    cohort_bytes: bytes = None,
    risk_hist_bytes: bytes = None,
    risk_scatter_bytes: bytes = None,
    severity_bytes: bytes = None,
    threshold: int = DAYS_THRESHOLD,
    dealer_name: str = None,
    present: set[str] | None = None,
) -> bytes:
    if present is None:
        present = set(stats.get("present", ["Status", "Mileage"]))

    pdf = _ReportPDF(dealer_name=dealer_name, orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    usable_width = pdf.w - pdf.l_margin - pdf.r_margin

    # ── Title ────────────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 12, "AutoReport", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, f"Generated {date.today().strftime('%B %d, %Y')}", ln=True)
    if dealer_name:
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(37, 99, 235)
        pdf.cell(0, 7, dealer_name, ln=True)
    pdf.ln(6)

    # ── Table of Contents ─────────────────────────────────────────────────────
    sections = ["Inventory Health Score", "Executive Summary", "Summary"]
    if "Status" in present:
        sections.append("Inventory Status")
    sections.append("Aging & Carrying Cost")
    sections.append("Software Fault Detection")
    if risk_hist_bytes:
        sections.append("Risk Tier Distribution")
    if severity_bytes:
        sections.append("Fault Class Breakdown by Severity")
    if risk_scatter_bytes:
        sections.append("Risk Distribution: MSRP vs Age")
    sections.append("Top 10 Highest-Risk Vehicles")
    sections.append("Inventory by Make")
    if cohort_bytes:
        sections.append("Inventory Aging Cohorts")
    if age_hist_bytes:
        sections.append("Days on Lot Distribution")
    if msrp_type_bytes:
        sections.append("Avg MSRP by Stock Type")
    if top_models_bytes:
        sections.append("Top 10 Models")
    sections.append(f"Flagged Vehicles (>{threshold} days)")

    _section_heading(pdf, "Report Contents")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(60, 60, 60)
    for name in sections:
        pdf.cell(0, 6, f"  -  {name}", ln=True)
    pdf.ln(6)

    # ── Inventory Health Score banner ────────────────────────────────────────
    health = stats.get("health", {}) or {}
    health_score = int(health.get("score", 0))
    health_label = health.get("label", "Unknown")

    _section_heading(pdf, "Inventory Health Score")
    r, g, b = _health_color(health_score)
    pdf.set_fill_color(r, g, b)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 28)
    pdf.cell(40, 18, f"{health_score}", border=0, fill=True, align="C")
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(60, 18, f" {health_label}", border=0, fill=True)
    pdf.set_fill_color(245, 245, 245)
    pdf.set_text_color(80, 80, 80)
    pdf.set_font("Helvetica", "", 9)
    ml_used_flag = stats.get("ml_used", False)
    ml_label = "ML active" if ml_used_flag else "ML skipped (n<100)"
    pdf.cell(0, 18, f"  Composite 0-100 score | {ml_label}", border=0, fill=True)
    pdf.ln(22)
    sub = health.get("sub_scores", {}) or {}
    if sub:
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(100, 100, 100)
        sub_line = "  |  ".join(
            f"{k.replace('_', ' ').title()}: {int(v * 100)}"
            for k, v in sub.items()
        )
        pdf.multi_cell(0, 5, sub_line)
        pdf.ln(2)
    pdf.ln(4)

    # ── Executive Summary ─────────────────────────────────────────────────────
    _section_heading(pdf, "Executive Summary")
    num_makes = len(stats.get("make_counts", {}))
    total = stats["total"]
    flagged_count = len(flagged_df)
    pct = stats.get("pct_flagged", 0.0)
    vehicle_word = "vehicle" if flagged_count == 1 else "vehicles"
    hhi = stats.get("hhi", 0.0)
    carrying_total = stats.get("carrying_cost_total", 0.0)

    exec_text = (
        f"This inventory contains {total:,} vehicles across {num_makes} make"
        f"{'s' if num_makes != 1 else ''}. "
        f"{flagged_count} {vehicle_word} ({pct}%) have exceeded the "
        f"{threshold}-day flagging threshold. "
        f"Total inventory value is ${stats.get('total_value', 0):,.2f}, "
        f"with an estimated ${carrying_total:,.2f} in cumulative carrying cost. "
        f"Make-concentration index (HHI) is {hhi:.2f} - {_hhi_label(hhi)}."
    )
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(50, 50, 50)
    pdf.multi_cell(0, 6, exec_text)
    pdf.ln(6)

    # ── Summary stats ────────────────────────────────────────────────────────
    _section_heading(pdf, "Summary")

    summary_rows = [
        ("Total vehicles", str(stats["total"])),
        ("New", str(stats["new_count"])),
        ("Used", str(stats["used_count"])),
    ]
    if stats.get("demo_count", 0) > 0:
        summary_rows.append(("Demo", str(stats["demo_count"])))
    summary_rows += [
        ("Avg MSRP", f"${stats['avg_msrp']:,.2f}"),
        ("Min MSRP", f"${stats.get('min_msrp', 0):,.2f}  (#{stats.get('min_msrp_stock', 'N/A')})"),
        ("Max MSRP", f"${stats.get('max_msrp', 0):,.2f}  (#{stats.get('max_msrp_stock', 'N/A')})"),
        ("Total Inventory Value", f"${stats.get('total_value', 0):,.2f}"),
    ]
    if "Mileage" in present:
        summary_rows.append(("Avg Mileage", f"{stats['avg_mileage']:,} mi"))
    summary_rows += [
        ("Avg Age (days on lot)", f"{stats['avg_age']} days"),
        ("Median Age (days on lot)", f"{stats.get('median_age', 'N/A')} days"),
        (f"Flagged (>{threshold} days)", f"{len(flagged_df)}  ({stats.get('pct_flagged', 0.0)}%)"),
    ]
    _two_col_table(pdf, summary_rows)
    pdf.ln(6)

    # ── Inventory Status (only when Status column was supplied) ───────────────
    if "Status" in present:
        _section_heading(pdf, "Inventory Status")
        status_rows = [(k, str(v)) for k, v in stats.get("status_counts", {}).items()]
        if status_rows:
            _two_col_table(pdf, status_rows)
        else:
            pdf.set_font("Helvetica", "I", 10)
            pdf.set_text_color(120, 120, 120)
            pdf.cell(0, 8, "No status data available.", ln=True)
        pdf.ln(6)

    # ── Aging & Carrying Cost ─────────────────────────────────────────────────
    _section_heading(pdf, "Aging & Carrying Cost")
    cohort_counts = stats.get("cohort_counts", {})
    aging_rows = [(label, str(count)) for label, count in cohort_counts.items()]
    aging_rows.append(("Total carrying cost", f"${stats.get('carrying_cost_total', 0):,.2f}"))
    aging_rows.append(("Carrying cost (flagged only)", f"${stats.get('carrying_cost_flagged', 0):,.2f}"))
    aging_rows.append(("Make-concentration (HHI)", f"{hhi:.4f} - {_hhi_label(hhi)}"))
    _two_col_table(pdf, aging_rows)
    pdf.ln(6)

    # ── Software Fault Detection (rule-based + ML) ────────────────────────────
    _section_heading(pdf, "Software Fault Detection")
    fault_rates = stats.get("fault_rate_by_class", {}) or {}
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(50, 50, 50)
    detection_text = (
        f"Detection combines five rule-based checks with an unsupervised "
        f"IsolationForest model trained on engineered numeric features "
        f"(Year, Age, MSRP, Mileage, price-per-year, MSRP residual vs make "
        f"median). Each record receives a 0-100 RiskScore and a severity tier."
    )
    if not stats.get("ml_used", False):
        skip = stats.get("ml_skip_reason") or "n below threshold"
        detection_text += f" ML scoring was skipped this run ({skip}); risk falls back to rule-based severity."
    pdf.multi_cell(0, 6, detection_text)
    pdf.ln(2)

    fault_rows = []
    for name, data in fault_rates.items():
        sev_dist = data.get("severity_distribution", {})
        sev_summary = "  ".join(
            f"{tier[0]}:{sev_dist.get(tier, 0)}" for tier in ("Low", "Medium", "High", "Critical")
        )
        fault_rows.append((name, f"{data['count']}  ({data['pct']}%)   [{sev_summary}]"))
    if fault_rows:
        _two_col_table(pdf, fault_rows)
    pdf.ln(4)

    # ── Chart: Risk tier distribution ─────────────────────────────────────────
    if risk_hist_bytes:
        _section_heading(pdf, "Risk Tier Distribution")
        pdf.image(io.BytesIO(risk_hist_bytes), x=pdf.l_margin, w=usable_width * 0.75)
        pdf.ln(4)

    # ── Chart: Severity stacked bar ───────────────────────────────────────────
    if severity_bytes:
        _section_heading(pdf, "Fault Class Breakdown by Severity")
        pdf.image(io.BytesIO(severity_bytes), x=pdf.l_margin, w=usable_width)
        pdf.ln(4)

    # ── Chart: MSRP vs Age scatter colored by RiskTier ────────────────────────
    if risk_scatter_bytes:
        _section_heading(pdf, "Risk Distribution: MSRP vs Age")
        pdf.image(io.BytesIO(risk_scatter_bytes), x=pdf.l_margin, w=usable_width)
        pdf.ln(4)

    # ── Top 10 Highest-Risk Vehicles ──────────────────────────────────────────
    _section_heading(pdf, "Top 10 Highest-Risk Vehicles")
    top_risk = stats.get("top_risk", []) or []
    if not top_risk:
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(120, 120, 120)
        pdf.cell(0, 8, "No high-risk vehicles detected.", ln=True)
    else:
        _top_risk_table(pdf, top_risk)
    pdf.ln(4)

    # ── Chart: Inventory by Make ──────────────────────────────────────────────
    _section_heading(pdf, "Inventory by Make")
    pdf.image(io.BytesIO(chart_bytes), x=pdf.l_margin, w=usable_width)
    pdf.ln(4)

    # ── Chart: Aging cohorts ──────────────────────────────────────────────────
    if cohort_bytes:
        _section_heading(pdf, "Inventory Aging Cohorts")
        pdf.image(io.BytesIO(cohort_bytes), x=pdf.l_margin, w=usable_width * 0.85)
        pdf.ln(4)

    # ── Chart: Age histogram ──────────────────────────────────────────────────
    if age_hist_bytes:
        _section_heading(pdf, "Days on Lot Distribution")
        pdf.image(io.BytesIO(age_hist_bytes), x=pdf.l_margin, w=usable_width)
        pdf.ln(4)

    # ── Chart: MSRP by type ───────────────────────────────────────────────────
    if msrp_type_bytes:
        _section_heading(pdf, "Avg MSRP by Stock Type")
        pdf.image(io.BytesIO(msrp_type_bytes), x=pdf.l_margin, w=usable_width * 0.6)
        pdf.ln(4)

    # ── Chart: Top 10 Models ──────────────────────────────────────────────────
    if top_models_bytes:
        _section_heading(pdf, "Top 10 Models")
        pdf.image(io.BytesIO(top_models_bytes), x=pdf.l_margin, w=usable_width)
        pdf.ln(4)

    # ── Flagged vehicles ──────────────────────────────────────────────────────
    _section_heading(pdf, "Flagged Vehicles - Anomaly Report")

    if flagged_df.empty:
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(120, 120, 120)
        pdf.cell(0, 8, "No flagged vehicles.", ln=True)
    else:
        display_cols = [
            "StockNo", "VIN", "Year", "MakeName", "ModelName",
            "Age", "MSRP", "StockType",
            "RiskScore", "RiskTier",
            "CarryingCost", "RecommendedCut$",
            "FaultReasons",
        ]
        available = [c for c in display_cols if c in flagged_df.columns]
        col_widths_map = {
            "StockNo": 13, "VIN": 22, "Year": 8, "MakeName": 16,
            "ModelName": 20, "Age": 8, "MSRP": 14, "StockType": 11,
            "RiskScore": 11, "RiskTier": 14,
            "CarryingCost": 14, "RecommendedCut$": 16,
            "FaultReasons": 24,
        }
        widths = [col_widths_map[c] for c in available]
        _flagged_table(pdf, available, flagged_df[available], widths)

    return bytes(pdf.output())


# ── Helpers ───────────────────────────────────────────────────────────────────

def _section_heading(pdf: FPDF, title: str):
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 8, title, ln=True)
    pdf.set_draw_color(220, 220, 220)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(3)


def _two_col_table(pdf: FPDF, rows: list[tuple[str, str]]):
    pdf.set_font("Helvetica", "", 10)
    row_h = 7
    label_w = 60
    value_w = 100
    for label, value in rows:
        pdf.set_fill_color(245, 245, 245)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(label_w, row_h, label, border=0, fill=True)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(value_w, row_h, value, border=0)
        pdf.ln(row_h)
        pdf.set_font("Helvetica", "", 10)


def _data_table(pdf: FPDF, headers: list[str], df: pd.DataFrame, col_widths: list[int]):
    row_h = 6

    pdf.set_fill_color(37, 99, 235)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    for header, w in zip(headers, col_widths):
        pdf.cell(w, row_h + 1, header, border=0, fill=True)
    pdf.ln(row_h + 1)

    pdf.set_font("Helvetica", "", 8)
    for i, (_, row) in enumerate(df.iterrows()):
        fill = i % 2 == 0
        pdf.set_fill_color(250, 250, 250) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(40, 40, 40)
        for col, w in zip(headers, col_widths):
            val = str(row[col]) if pd.notna(row[col]) else ""
            pdf.cell(w, row_h, val, border=0, fill=True)
        pdf.ln(row_h)


def _top_risk_table(pdf: FPDF, rows: list[dict]):
    """Compact table of top-N risk records with a colored severity badge column."""
    headers = ["#", "Stock", "Year", "Make", "Model", "Age", "MSRP", "Risk", "Tier", "Faults"]
    widths  = [   8,      18,     11,     22,      30,    11,     18,     12,     20,      40]
    row_h = 6

    pdf.set_fill_color(37, 99, 235)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    for header, w in zip(headers, widths):
        pdf.cell(w, row_h + 1, header, border=0, fill=True)
    pdf.ln(row_h + 1)

    pdf.set_font("Helvetica", "", 7)
    for i, rec in enumerate(rows):
        tier = rec.get("RiskTier") or ""
        if i % 2 == 0:
            pdf.set_fill_color(250, 250, 250)
        else:
            pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(40, 40, 40)

        stock = str(rec.get("StockNo") or "")
        year = "" if rec.get("Year") is None else str(int(rec.get("Year"))) if str(rec.get("Year")).replace(".0", "").isdigit() else str(rec.get("Year"))
        make = str(rec.get("MakeName") or "")
        model = str(rec.get("ModelName") or "")
        age = "" if rec.get("Age") is None else f"{int(rec['Age'])}"
        msrp = "" if rec.get("MSRP") is None else f"${float(rec['MSRP']):,.0f}"
        risk = str(rec.get("RiskScore") or 0)
        faults = (rec.get("FaultReasons") or "").replace("; ", ", ")
        if len(faults) > 38:
            faults = faults[:35] + "..."

        cells = [str(i + 1), stock, year, make, model, age, msrp, risk]
        for val, w in zip(cells, widths[:8]):
            pdf.cell(w, row_h, val, border=0, fill=True)

        r, g, b = _TIER_RGB.get(tier, _TIER_RGB[""])
        prev_fill = pdf.fill_color if hasattr(pdf, "fill_color") else None
        pdf.set_fill_color(r, g, b)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 7)
        pdf.cell(widths[8], row_h, tier, border=0, fill=True, align="C")

        if i % 2 == 0:
            pdf.set_fill_color(250, 250, 250)
        else:
            pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(40, 40, 40)
        pdf.set_font("Helvetica", "", 7)
        pdf.cell(widths[9], row_h, faults, border=0, fill=True)
        pdf.ln(row_h)


def _flagged_table(pdf: FPDF, headers: list[str], df: pd.DataFrame, col_widths: list[int]):
    """Like _data_table but formats currency columns and highlights 90+ day rows in red."""
    row_h = 6
    high_age = 90
    currency_cols = {"MSRP", "CarryingCost", "RecommendedCut$"}

    pdf.set_fill_color(37, 99, 235)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    for header, w in zip(headers, col_widths):
        pdf.cell(w, row_h + 1, header, border=0, fill=True)
    pdf.ln(row_h + 1)

    pdf.set_font("Helvetica", "", 7)
    for i, (_, row) in enumerate(df.iterrows()):
        age_val = row.get("Age", 0)
        if pd.notna(age_val) and age_val > high_age:
            base_fill = (254, 226, 226)
        elif i % 2 == 0:
            base_fill = (250, 250, 250)
        else:
            base_fill = (255, 255, 255)
        pdf.set_fill_color(*base_fill)
        pdf.set_text_color(40, 40, 40)

        for col, w in zip(headers, col_widths):
            if col == "RiskTier":
                tier = str(row[col]) if pd.notna(row[col]) else ""
                r, g, b = _TIER_RGB.get(tier, _TIER_RGB[""])
                pdf.set_fill_color(r, g, b)
                pdf.set_text_color(255, 255, 255)
                pdf.set_font("Helvetica", "B", 7)
                pdf.cell(w, row_h, tier, border=0, fill=True, align="C")
                pdf.set_fill_color(*base_fill)
                pdf.set_text_color(40, 40, 40)
                pdf.set_font("Helvetica", "", 7)
                continue
            if pd.notna(row[col]):
                if col in currency_cols:
                    val = f"${float(row[col]):,.0f}"
                elif col == "RiskScore":
                    val = str(int(row[col]))
                else:
                    val = str(row[col])
            else:
                val = ""
            pdf.cell(w, row_h, val, border=0, fill=True)
        pdf.ln(row_h)
