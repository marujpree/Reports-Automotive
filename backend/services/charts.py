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


def make_msrp_by_type(avg_new_msrp: float, avg_used_msrp: float) -> bytes:
    """Return a two-bar chart (PNG bytes) comparing avg MSRP for New vs Used."""
    fig, ax = plt.subplots(figsize=(5, 4))

    categories = ["New", "Used"]
    values = [avg_new_msrp, avg_used_msrp]
    bars = ax.bar(categories, values, color=["#2563eb", "#60a5fa"], edgecolor="white", width=0.5)
    ax.bar_label(bars, labels=[f"${v:,.0f}" for v in values], padding=4, fontsize=9)
    ax.set_ylabel("Avg MSRP ($)")
    ax.set_title("Avg MSRP: New vs Used")
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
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
