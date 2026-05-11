import io

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")


def make_inventory_by_make(make_counts: dict) -> bytes:
    """Return a horizontal bar chart (PNG bytes) of vehicle count per make."""
    sorted_makes = sorted(make_counts.items(), key=lambda x: x[1], reverse=True)
    makes = [item[0] for item in sorted_makes]
    counts = [item[1] for item in sorted_makes]

    fig_height = max(4, len(makes) * 0.4)
    fig, ax = plt.subplots(figsize=(9, fig_height))

    bars = ax.barh(makes, counts, color="#2563eb", edgecolor="white")
    ax.bar_label(bars, padding=4, fontsize=9)
    ax.set_xlabel("Vehicle Count")
    ax.set_title("Inventory by Make")
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def make_age_histogram(ages_series: pd.Series) -> bytes:
    """Return a histogram (PNG bytes) of days-on-lot distribution."""
    fig, ax = plt.subplots(figsize=(9, 4))

    ax.hist(ages_series, bins=20, color="#2563eb", edgecolor="white")
    ax.set_xlabel("Days on Lot")
    ax.set_ylabel("Vehicles")
    ax.set_title("Days on Lot Distribution")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def make_msrp_by_type(
    avg_new_msrp: float,
    avg_used_msrp: float,
    avg_demo_msrp: float = 0.0,
) -> bytes:
    """Return a bar chart (PNG bytes) comparing avg MSRP across stock types.

    Demo is included only when avg_demo_msrp > 0 (i.e. the dataset has Demo rows).
    """
    fig, ax = plt.subplots(figsize=(6, 4))

    categories = ["New", "Used"]
    values = [avg_new_msrp, avg_used_msrp]
    colors = ["#2563eb", "#60a5fa"]
    if avg_demo_msrp > 0:
        categories.append("Demo")
        values.append(avg_demo_msrp)
        colors.append("#93c5fd")

    bars = ax.bar(categories, values, color=colors, edgecolor="white", width=0.5)
    ax.bar_label(bars, labels=[f"${v:,.0f}" for v in values], padding=4, fontsize=9)
    ax.set_ylabel("Avg MSRP ($)")
    ax.set_title("Avg MSRP by Stock Type")
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def make_age_cohorts(cohort_counts: dict) -> bytes:
    """Return a bar chart (PNG bytes) of vehicle counts by aging cohort."""
    labels = list(cohort_counts.keys())
    values = list(cohort_counts.values())

    # Color ramp: green → yellow → orange → red as age increases.
    colors = ["#16a34a", "#84cc16", "#eab308", "#f97316", "#dc2626"][: len(labels)]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(labels, values, color=colors, edgecolor="white", width=0.6)
    ax.bar_label(bars, padding=4, fontsize=9)
    ax.set_xlabel("Days on Lot")
    ax.set_ylabel("Vehicles")
    ax.set_title("Inventory Aging Cohorts")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


_TIER_COLORS = {
    "Low": "#16a34a",
    "Medium": "#eab308",
    "High": "#f97316",
    "Critical": "#dc2626",
}


def make_risk_histogram(risk_tier_dist: dict) -> bytes:
    """Bar chart of vehicle counts per RiskTier."""
    labels = ["Low", "Medium", "High", "Critical"]
    values = [int(risk_tier_dist.get(l, 0)) for l in labels]
    colors = [_TIER_COLORS[l] for l in labels]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(labels, values, color=colors, edgecolor="white", width=0.6)
    ax.bar_label(bars, padding=4, fontsize=9)
    ax.set_xlabel("Risk Tier")
    ax.set_ylabel("Vehicles")
    ax.set_title("Risk Tier Distribution")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def make_risk_scatter(scored: pd.DataFrame) -> bytes:
    """Scatter of MSRP vs Age, point color = RiskTier."""
    df = scored.dropna(subset=["MSRP", "Age"]).copy()
    fig, ax = plt.subplots(figsize=(9, 5))

    if df.empty:
        ax.text(0.5, 0.5, "Insufficient data for scatter plot",
                ha="center", va="center", transform=ax.transAxes,
                color="#9ca3af", fontsize=11)
    else:
        for tier in ["Low", "Medium", "High", "Critical"]:
            sub = df[df["RiskTier"] == tier]
            if sub.empty:
                continue
            ax.scatter(
                sub["Age"], sub["MSRP"],
                color=_TIER_COLORS[tier],
                label=tier,
                alpha=0.65,
                edgecolor="white",
                s=28,
            )
        ax.legend(title="Risk Tier", loc="upper right", frameon=False, fontsize=9)
        ax.yaxis.set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda x, _: f"${x:,.0f}")
        )

    ax.set_xlabel("Days on Lot")
    ax.set_ylabel("MSRP ($)")
    ax.set_title("Risk Distribution: MSRP vs Days on Lot")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def make_severity_stacked(fault_rate_by_class: dict) -> bytes:
    """Horizontal stacked bar — one row per fault class, segments by severity."""
    classes = list(fault_rate_by_class.keys())
    tiers = ["Low", "Medium", "High", "Critical"]

    data = {tier: [fault_rate_by_class[c]["severity_distribution"].get(tier, 0) for c in classes]
            for tier in tiers}

    fig, ax = plt.subplots(figsize=(9, max(4, len(classes) * 0.5)))
    left = [0] * len(classes)
    for tier in tiers:
        values = data[tier]
        ax.barh(classes, values, left=left, color=_TIER_COLORS[tier],
                edgecolor="white", label=tier)
        left = [l + v for l, v in zip(left, values)]

    ax.set_xlabel("Vehicles")
    ax.set_title("Fault Class Breakdown by Severity")
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(title="Severity", loc="lower right", frameon=False, fontsize=9)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def make_top_models(model_counts: dict) -> bytes:
    """Return a horizontal bar chart (PNG bytes) of the top 10 models by count."""
    sorted_models = sorted(model_counts.items(), key=lambda x: x[1], reverse=True)
    models = [item[0] for item in sorted_models]
    counts = [item[1] for item in sorted_models]

    fig_height = max(4, len(models) * 0.4)
    fig, ax = plt.subplots(figsize=(9, fig_height))

    bars = ax.barh(models, counts, color="#2563eb", edgecolor="white")
    ax.bar_label(bars, padding=4, fontsize=9)
    ax.set_xlabel("Vehicle Count")
    ax.set_title("Top 10 Models by Count")
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.read()
