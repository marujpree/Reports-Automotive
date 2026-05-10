"""
Generate diagrams/fault_flow.png — AutoReport fault detection flowchart.
Run from the repo root: python diagrams/generate_diagram.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

OUT = os.path.join(os.path.dirname(__file__), "fault_flow.png")

# ── Palette ────────────────────────────────────────────────────────────────────
C_DARK     = "#1A3A5C"
C_BLUE     = "#4A90D9"
C_ORANGE   = "#F5A623"
C_AMBER    = "#E67E22"
C_RED      = "#C0392B"
C_DARK_RED = "#922B21"
C_DEEP_RED = "#641E16"
C_GREEN    = "#1ABC9C"
C_WHITE    = "#FFFFFF"
C_BG       = "#F4F6F9"

W, H = 14, 30
CX   = 4.8   # main-flow centre x
RX   = 10.6  # right-column centre x


# ── Drawing helpers ────────────────────────────────────────────────────────────
def box(ax, x, y, w, h, color, text, fs=9.5, text_color=C_WHITE, bold=True):
    r = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.12",
        facecolor=color, edgecolor=C_WHITE, linewidth=1.6, zorder=3,
    )
    ax.add_patch(r)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs,
            color=text_color, fontweight="bold" if bold else "normal",
            zorder=4, multialignment="center", linespacing=1.4)


def diamond(ax, x, y, w, h, color, text, fs=9):
    d = plt.Polygon(
        [[x, y + h / 2], [x + w / 2, y], [x, y - h / 2], [x - w / 2, y]],
        facecolor=color, edgecolor=C_WHITE, linewidth=1.6, zorder=3,
    )
    ax.add_patch(d)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs,
            color=C_WHITE, fontweight="bold", zorder=4,
            multialignment="center", linespacing=1.4)


def para(ax, x, y, w, h, color, text, fs=9.5):
    off = 0.28
    p = plt.Polygon(
        [
            [x - w / 2 + off, y + h / 2],
            [x + w / 2 + off, y + h / 2],
            [x + w / 2 - off, y - h / 2],
            [x - w / 2 - off, y - h / 2],
        ],
        facecolor=color, edgecolor=C_WHITE, linewidth=1.6, zorder=3,
    )
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs,
            color=C_WHITE, fontweight="bold", zorder=4,
            multialignment="center", linespacing=1.4)


def arr(ax, x1, y1, x2, y2, label="", lside="left", color="#444444"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5, mutation_scale=14),
        zorder=2,
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx = -0.18 if lside == "left" else 0.18
        ax.text(mx + dx, my, label, fontsize=8.5, color="#333333",
                ha="right" if lside == "left" else "left", va="center",
                fontweight="bold", zorder=5)


def elbow(ax, x1, y1, x2, y2, label="", color="#444444"):
    """Right-angle connector (exits right, arrives from above)."""
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(
                    arrowstyle="-|>", color=color, lw=1.5, mutation_scale=14,
                    connectionstyle="angle,angleA=0,angleB=90,rad=4",
                ),
                zorder=2)
    if label:
        ax.text(x1 + 0.12, y1, label, fontsize=8.5, color="#333333",
                ha="left", va="center", fontweight="bold", zorder=5)


# ── Build figure ───────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(W, H), facecolor=C_BG)
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_facecolor(C_BG)
ax.axis("off")

# ── Title ──────────────────────────────────────────────────────────────────────
ax.text(W / 2, 29.4,
        "AutoReport — Fault Detection & Isolation Pipeline",
        ha="center", va="center", fontsize=14, fontweight="bold", color=C_DARK)
ax.text(W / 2, 29.0,
        "CSV Ingestion  →  Schema Validation  →  5-Class Anomaly Detection  →  Report Generation",
        ha="center", va="center", fontsize=8.5, color="#555555")

# ── Y positions (top → bottom) ────────────────────────────────────────────────
Y = {
    "start":   28.3,
    "upload":  27.2,
    "api":     26.2,
    "parse":   25.2,
    "d_csv":   24.1,
    "d_cols":  22.9,
    "coerce":  21.8,
    "analyze": 20.7,
    # 5 fault checks
    "c1":      19.4,   # Duplicate VIN
    "c2":      18.1,   # High mileage
    "c3":      16.8,   # Pricing anomaly
    "c4":      15.5,   # Missing field
    "c5":      14.2,   # Stale inventory
    # post-detection
    "charts":  12.8,
    "pdf":     11.4,
    "end":     10.1,
    # right column
    "err_csv":  24.1,
    "err_cols": 22.9,
    "flagged":  17.5,   # collects all 5 isolation arrows
    "csv_exp":  15.9,
}

# ── Nodes — main flow ──────────────────────────────────────────────────────────
box(ax, CX, Y["start"], 2.4, 0.55, C_DARK, "START", fs=11)

para(ax, CX, Y["upload"], 3.5, 0.65,
     C_BLUE, "User: Upload CSV  |  Dealer Name  |  Threshold (days)\nReact — UploadForm.jsx", fs=8.5)

box(ax, CX, Y["api"], 3.2, 0.55, C_BLUE, "POST /api/report  (Flask — app.py)", fs=9)

box(ax, CX, Y["parse"], 3.4, 0.60,
    C_BLUE, "parse_csv()  — services/parser.py\npandas read_csv()", fs=8.8)

diamond(ax, CX, Y["d_csv"],  2.8, 0.90, C_ORANGE, "CSV\nreadable?", fs=9)
diamond(ax, CX, Y["d_cols"], 3.0, 0.90, C_ORANGE, "All 10 required\ncolumns present?", fs=8.8)

box(ax, CX, Y["coerce"], 3.5, 0.60,
    C_BLUE, "Coerce Age / MSRP / Mileage → numeric\n(NaN on failure)", fs=8.8)

box(ax, CX, Y["analyze"], 3.5, 0.65,
    C_BLUE, "analyze()  — services/analyzer.py\nCompute inventory statistics + KPIs", fs=8.8)

# 5 fault-detection diamonds
CHECKS = [
    ("c1", "Duplicate\nVIN?"),
    ("c2", f"Used vehicle\nMileage > 150,000?"),
    ("c3", "MSRP z-score\n> 3σ?"),
    ("c4", "Missing\nRequired Field?"),
    ("c5", "Stale Inventory\n(Age > threshold)?"),
]
for key, label in CHECKS:
    diamond(ax, CX, Y[key], 3.2, 1.0, C_AMBER, label, fs=8.8)

box(ax, CX, Y["charts"], 3.6, 0.82,
    C_BLUE,
    "Generate 4 Charts  (matplotlib / services/charts.py)\n"
    "• Inventory by Make   • Age Histogram\n"
    "• MSRP by Stock Type  • Top 10 Models",
    fs=8.3)

box(ax, CX, Y["pdf"], 3.6, 0.82,
    C_GREEN,
    "build_pdf()  — services/pdf_builder.py\n"
    "Page 1: Summary KPIs  |  Page 2: Charts\n"
    "Page N: Flagged Vehicles — Anomaly Report",
    fs=8.5)

box(ax, CX, Y["end"], 2.6, 0.55, C_DARK,
    "END — PDF downloaded to browser", fs=9)

# ── Nodes — right column ───────────────────────────────────────────────────────
box(ax, RX, Y["err_csv"],  3.0, 0.60, C_RED,
    "400 Error\nInvalid file format / encoding", fs=8.8)
box(ax, RX, Y["err_cols"], 3.0, 0.60, C_RED,
    "400 Error\nMissing required columns", fs=8.8)

box(ax, RX, Y["flagged"], 3.4, 0.90, C_DARK_RED,
    "ISOLATE → Flagged Vehicles\nException Table\n"
    "(FaultReasons column tracks all matched classes)",
    fs=8.3)

box(ax, RX, Y["csv_exp"], 2.8, 0.58, C_DEEP_RED,
    "GET /api/flagged-csv\n→ CSV export download", fs=8.2)

# ── Label: 5-class detection zone ─────────────────────────────────────────────
zone_top  = Y["c1"] + 0.55
zone_bot  = Y["c5"] - 0.55
zone_left = CX - 2.0
zone_right = CX + 2.0
rect = FancyBboxPatch(
    (zone_left - 0.15, zone_bot - 0.15),
    (zone_right - zone_left) + 0.30,
    (zone_top - zone_bot) + 0.30,
    boxstyle="round,pad=0.1",
    facecolor="none", edgecolor="#E67E22", linewidth=1.4,
    linestyle="--", zorder=1,
)
ax.add_patch(rect)
ax.text(zone_left - 0.1, (zone_top + zone_bot) / 2,
        "5-class\nfault\ndetection",
        fontsize=7.5, color="#E67E22", ha="right", va="center",
        fontweight="bold", rotation=90)

# ── Arrows — main flow ─────────────────────────────────────────────────────────
arr(ax, CX, Y["start"]   - 0.28, CX, Y["upload"]  + 0.38)
arr(ax, CX, Y["upload"]  - 0.38, CX, Y["api"]     + 0.28)
arr(ax, CX, Y["api"]     - 0.28, CX, Y["parse"]   + 0.32)
arr(ax, CX, Y["parse"]   - 0.32, CX, Y["d_csv"]   + 0.45)
arr(ax, CX, Y["d_csv"]   - 0.45, CX, Y["d_cols"]  + 0.45, "Yes")
arr(ax, CX, Y["d_cols"]  - 0.45, CX, Y["coerce"]  + 0.32, "Yes")
arr(ax, CX, Y["coerce"]  - 0.32, CX, Y["analyze"] + 0.35)
arr(ax, CX, Y["analyze"] - 0.35, CX, Y["c1"]      + 0.50)

# between fault checks
check_keys = [k for k, _ in CHECKS]
for i in range(len(check_keys) - 1):
    k_top = check_keys[i]
    k_bot = check_keys[i + 1]
    arr(ax, CX, Y[k_top] - 0.50, CX, Y[k_bot] + 0.50, "No")

arr(ax, CX, Y["c5"] - 0.50, CX, Y["charts"] + 0.45, "No")
arr(ax, CX, Y["charts"] - 0.45, CX, Y["pdf"]    + 0.45)
arr(ax, CX, Y["pdf"]    - 0.45, CX, Y["end"]    + 0.28)

# ── Arrows — error branches ────────────────────────────────────────────────────
elbow(ax, CX + 1.4, Y["d_csv"],  RX - 1.7, Y["err_csv"],  "No")
elbow(ax, CX + 1.5, Y["d_cols"], RX - 1.7, Y["err_cols"], "No")

# Each fault check → flagged table
for key, _ in CHECKS:
    elbow(ax, CX + 1.6, Y[key], RX - 1.7, Y["flagged"], "Yes", color="#888888")

# Flagged → csv export
arr(ax, RX, Y["flagged"] - 0.47, RX, Y["csv_exp"] + 0.30)

# Flagged → merges back into build_pdf
ax.annotate(
    "", xy=(CX + 1.8, Y["pdf"]),
    xytext=(RX - 0.2, Y["flagged"] - 0.47),
    arrowprops=dict(
        arrowstyle="-|>", color="#888888", lw=1.4, mutation_scale=13,
        connectionstyle="arc3,rad=-0.30",
    ),
    zorder=2,
)
ax.text(8.3, 12.5, "append to\nreport appendix",
        fontsize=7.5, color="#666666", ha="center", va="center",
        style="italic", zorder=5)

# ── Legend ─────────────────────────────────────────────────────────────────────
legend_items = [
    (C_BLUE,     "Process / Service call"),
    (C_ORANGE,   "Decision — Validation gate"),
    (C_AMBER,    "Decision — Fault detection check"),
    (C_GREEN,    "Output generation"),
    (C_RED,      "Error path (400 response)"),
    (C_DARK_RED, "Isolation — Flagged vehicles table"),
    (C_DEEP_RED, "CSV export endpoint"),
    (C_DARK,     "Start / End"),
]
lx, ly = 0.25, 9.0
ax.text(lx, ly + 0.3, "Legend", fontsize=9, fontweight="bold", color=C_DARK)
for i, (color, label) in enumerate(legend_items):
    yi = ly - 0.52 * (i + 1)
    r = FancyBboxPatch((lx, yi - 0.15), 0.36, 0.30,
                       boxstyle="round,pad=0.04", facecolor=color,
                       edgecolor=C_WHITE, linewidth=1, zorder=3)
    ax.add_patch(r)
    ax.text(lx + 0.52, yi, label, fontsize=8, color="#333333",
            va="center", zorder=5)

# ── Save ───────────────────────────────────────────────────────────────────────
plt.tight_layout(pad=0.3)
plt.savefig(OUT, dpi=160, bbox_inches="tight", facecolor=C_BG)
print(f"Saved → {OUT}")
