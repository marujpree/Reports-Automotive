import pandas as pd

from config import (
    CARRYING_COST_APR,
    DAYS_THRESHOLD,
    HIGH_MILEAGE_THRESHOLD,
    PRICE_ZSCORE_THRESHOLD,
    RECOMMENDED_CUT_BANDS,
    REQUIRED_COLUMNS,
    STOCKTYPE_DEMO_VALUES,
    STOCKTYPE_NEW_VALUES,
    STOCKTYPE_USED_VALUES,
)
from services import anomaly_ml, kpis, severity


COHORT_BINS = [0, 30, 60, 90, 180, float("inf")]
COHORT_LABELS = ["0-30", "30-60", "60-90", "90-180", "180+"]


# ── Fault detection ────────────────────────────────────────────────────────────

def _detect_faults(df: pd.DataFrame, threshold: int, present: set[str]) -> pd.DataFrame:
    """Run anomaly checks across the full DataFrame.

    Each check appends a reason string to the FaultReasons column. A vehicle is
    considered flagged if FaultReasons is non-empty. Checks are non-exclusive.
    Mileage-dependent checks are skipped when the column wasn't supplied.
    """
    result = df.copy()
    result["FaultReasons"] = ""

    # 1 — Duplicate VINs (ignore blanks; many DMS exports have unfilled VINs)
    vin_nonblank = result["VIN"].notna() & (result["VIN"].astype(str).str.strip() != "")
    dup_mask = result.duplicated(subset=["VIN"], keep=False) & vin_nonblank
    result.loc[dup_mask, "FaultReasons"] += "Duplicate VIN; "

    # 2 — High-mileage outliers (only when Mileage was supplied)
    if "Mileage" in present:
        used_mask = result["StockType"].isin(STOCKTYPE_USED_VALUES)
        hi_mask = used_mask & (result["Mileage"] > HIGH_MILEAGE_THRESHOLD)
        result.loc[hi_mask, "FaultReasons"] += f"High Mileage (>{HIGH_MILEAGE_THRESHOLD:,}); "

    # 3 — Pricing anomalies (MSRP z-score)
    prices = result["MSRP"].dropna()
    if len(prices) > 1 and prices.std(ddof=0) > 0:
        z = (result["MSRP"] - prices.mean()) / prices.std(ddof=0)
        price_mask = z.abs() > PRICE_ZSCORE_THRESHOLD
        result.loc[price_mask, "FaultReasons"] += f"Pricing Anomaly (z>{PRICE_ZSCORE_THRESHOLD}); "

    # 4 — Missing required fields. Only check columns that are actually required
    # and present — otherwise an absent optional column would flag every row.
    numeric_required = [c for c in ("MSRP", "Age") if c in REQUIRED_COLUMNS]
    if "Mileage" in present:
        numeric_required.append("Mileage")
    missing_mask = result[numeric_required].isna().any(axis=1)
    result.loc[missing_mask, "FaultReasons"] += "Missing Required Field; "

    # 5 — Stale inventory (Age > threshold days on lot)
    stale_mask = result["Age"] > threshold
    result.loc[stale_mask, "FaultReasons"] += f"Stale Inventory (>{threshold} days); "

    result["FaultReasons"] = result["FaultReasons"].str.rstrip("; ")
    return result


# ── Phase 1 helpers ────────────────────────────────────────────────────────────

def _carrying_cost(msrp: pd.Series, age: pd.Series) -> pd.Series:
    """Estimated floor-plan carrying cost per row: MSRP * APR / 365 * Age."""
    return (msrp.fillna(0) * CARRYING_COST_APR / 365.0) * age.fillna(0)


def _recommended_cut_pct(age) -> float:
    """Return the recommended price cut percentage for a given age, or 0.0."""
    if pd.isna(age):
        return 0.0
    pct = 0.0
    for min_age, band_pct in RECOMMENDED_CUT_BANDS:
        if age >= min_age:
            pct = band_pct
    return pct


def _herfindahl(counts: dict) -> float:
    """Concentration index (0–1). 1.0 = single make; lower = more diverse."""
    total = sum(counts.values())
    if total == 0:
        return 0.0
    return round(sum((c / total) ** 2 for c in counts.values()), 4)


def _cohort_counts(ages: pd.Series) -> dict:
    """Bucket ages into the 5 standard aging cohorts. Skips NaN ages."""
    valid = ages.dropna()
    if valid.empty:
        return {label: 0 for label in COHORT_LABELS}
    cuts = pd.cut(valid, bins=COHORT_BINS, labels=COHORT_LABELS, right=False)
    counts = cuts.value_counts().reindex(COHORT_LABELS, fill_value=0)
    return {label: int(counts[label]) for label in COHORT_LABELS}


# ── Score orchestration (rules → severity → ML → risk) ────────────────────────

def _score_records(
    df: pd.DataFrame,
    threshold: int,
    present: set[str],
) -> pd.DataFrame:
    """Run the full scoring pipeline and return a DataFrame with all derived columns.

    Pipeline order matters:
      1. Rule-based fault detection            → FaultReasons
      2. ML/IQR anomaly scoring                → AnomalyScore, MLAnomaly, IQRFlag_MSRP
      3. Severity classification (uses 1+2)    → FaultSeverities, MaxSeverity
      4. Composite risk score (uses 1+2+3)     → RiskScore, RiskTier
    """
    scored = _detect_faults(df, threshold, present)
    scored = anomaly_ml.attach_scores(scored, present)
    scored = severity.classify(scored, threshold)
    scored = severity.compute_risk_score(scored)
    return scored


# ── Public API ─────────────────────────────────────────────────────────────────

def analyze(
    df: pd.DataFrame,
    threshold: int = DAYS_THRESHOLD,
    *,
    present: set[str] | None = None,
) -> dict:
    """Compute summary stats and run fault detection.

    `present` is the set of optional columns the user actually supplied (e.g.
    {"Status", "Mileage"}). When omitted, all optional columns are assumed
    present for backward compatibility.
    """
    if present is None:
        present = {"Status", "Mileage"}

    new_mask = df["StockType"].isin(STOCKTYPE_NEW_VALUES)
    used_mask = df["StockType"].isin(STOCKTYPE_USED_VALUES)
    demo_mask = df["StockType"].isin(STOCKTYPE_DEMO_VALUES)
    new_count = int(new_mask.sum())
    used_count = int(used_mask.sum())
    demo_count = int(demo_mask.sum())

    status_counts = (
        df["Status"].value_counts().to_dict() if "Status" in present else {}
    )
    make_counts = df["MakeName"].value_counts().to_dict()
    model_counts = df["ModelName"].value_counts().head(10).to_dict()

    has_msrp = df["MSRP"].notna().any()
    has_age = df["Age"].notna().any()
    has_mileage = "Mileage" in present and df["Mileage"].notna().any()

    avg_msrp = round(df["MSRP"].mean(), 2) if has_msrp else 0.0
    avg_mileage = round(df["Mileage"].mean(), 0) if has_mileage else 0.0
    avg_age = round(df["Age"].mean(), 1) if has_age else 0.0
    median_age = round(df["Age"].median(), 1) if has_age else 0.0
    total_value = round(df["MSRP"].sum(), 2) if has_msrp else 0.0

    if has_msrp:
        min_idx = df["MSRP"].idxmin()
        max_idx = df["MSRP"].idxmax()
        min_msrp = round(float(df.loc[min_idx, "MSRP"]), 2)
        max_msrp = round(float(df.loc[max_idx, "MSRP"]), 2)
        min_msrp_stock = str(df.loc[min_idx, "StockNo"])
        max_msrp_stock = str(df.loc[max_idx, "StockNo"])
    else:
        min_msrp = max_msrp = 0.0
        min_msrp_stock = max_msrp_stock = "N/A"

    avg_new_msrp = round(df.loc[new_mask, "MSRP"].mean(), 2) if (new_mask.any() and has_msrp) else 0.0
    avg_used_msrp = round(df.loc[used_mask, "MSRP"].mean(), 2) if (used_mask.any() and has_msrp) else 0.0
    avg_demo_msrp = round(df.loc[demo_mask, "MSRP"].mean(), 2) if (demo_mask.any() and has_msrp) else 0.0

    # Phase 1: aging cohorts, carrying cost, concentration
    cohort_counts = _cohort_counts(df["Age"])
    carrying_cost_total = round(float(_carrying_cost(df["MSRP"], df["Age"]).sum()), 2)
    hhi = _herfindahl(make_counts)

    # Full scoring pipeline: rules → ML/IQR → severity → risk
    scored = _score_records(df, threshold, present)
    scored["CarryingCost"] = _carrying_cost(scored["MSRP"], scored["Age"])
    scored["RecommendedCutPct"] = scored["Age"].apply(_recommended_cut_pct)
    scored["RecommendedCut$"] = (
        scored["MSRP"].fillna(0) * scored["RecommendedCutPct"]
    ).round(0)

    flagged_mask = (scored["FaultReasons"] != "") | scored.get(
        "MLAnomaly", pd.Series(False, index=scored.index)
    ).fillna(False).astype(bool)
    flagged_cols = [
        "StockNo", "VIN", "Year", "MakeName", "ModelName",
        "Age", "MSRP", "StockType",
        "CarryingCost", "RecommendedCut$",
        "RiskScore", "RiskTier", "MaxSeverity",
        "FaultReasons", "FaultSeverities",
    ]
    available_cols = [c for c in flagged_cols if c in scored.columns]
    flagged = scored.loc[flagged_mask, available_cols].copy()
    flagged = flagged.sort_values(
        ["RiskScore", "Age"], ascending=[False, False], na_position="last"
    )

    pct_flagged = round(len(flagged) / len(df) * 100, 1) if len(df) > 0 else 0.0
    carrying_cost_flagged = round(float(flagged["CarryingCost"].sum()), 2)

    ml_summary = kpis.summarize_ml(scored, threshold, present)

    return {
        "total": len(df),
        "new_count": new_count,
        "used_count": used_count,
        "demo_count": demo_count,
        "status_counts": status_counts,
        "make_counts": make_counts,
        "model_counts": model_counts,
        "avg_msrp": avg_msrp,
        "avg_mileage": int(avg_mileage),
        "avg_age": avg_age,
        "median_age": median_age,
        "total_value": total_value,
        "min_msrp": min_msrp,
        "max_msrp": max_msrp,
        "min_msrp_stock": min_msrp_stock,
        "max_msrp_stock": max_msrp_stock,
        "avg_new_msrp": avg_new_msrp,
        "avg_used_msrp": avg_used_msrp,
        "avg_demo_msrp": avg_demo_msrp,
        "pct_flagged": pct_flagged,
        "flagged": flagged,
        "scored": scored,
        "threshold": threshold,
        # Phase 1 additions
        "cohort_counts": cohort_counts,
        "carrying_cost_total": carrying_cost_total,
        "carrying_cost_flagged": carrying_cost_flagged,
        "hhi": hhi,
        "present": list(present),
        # Phase 2 (ML + risk + extended KPIs)
        **ml_summary,
    }
