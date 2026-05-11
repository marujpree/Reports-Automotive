"""New KPIs and ML/risk summary aggregates for the dashboard and PDF.

Everything here operates on the scored DataFrame produced by
`analyzer._score_records` — i.e. rows already carry FaultReasons,
FaultSeverities, MaxSeverity, AnomalyScore, MLAnomaly, IQRFlag_MSRP,
RiskScore, RiskTier, CarryingCost columns.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import RISK_TIER_BUCKETS
from services.severity import FAULT_KEYS


def inventory_health_score(scored: pd.DataFrame, threshold: int) -> dict:
    """Composite 0-100 health score (higher = healthier inventory).

    Combines five normalized sub-scores. Each maps a stress signal to [0, 1]
    where 1 = healthy. Equal weights — the simplest defensible choice without
    a labeled dataset to calibrate against.
    """
    n = len(scored)
    if n == 0:
        return {
            "score": 0,
            "label": "No Data",
            "sub_scores": {},
        }

    flagged_rate = (scored["FaultReasons"] != "").mean()
    flagged_sub = 1.0 - min(flagged_rate / 0.30, 1.0)

    avg_age = pd.to_numeric(scored["Age"], errors="coerce").mean()
    if pd.isna(avg_age):
        aging_sub = 0.5
    else:
        aging_sub = 1.0 - min(avg_age / (threshold * 3.0), 1.0)

    critical_rate = (scored["RiskTier"] == "Critical").mean()
    risk_sub = 1.0 - min(critical_rate / 0.10, 1.0)

    if "MLAnomaly" in scored.columns and scored.attrs.get("ml_used", False):
        ml_rate = scored["MLAnomaly"].mean()
        ml_sub = 1.0 - min(ml_rate / 0.10, 1.0)
    else:
        ml_sub = 0.7  # neutral when ML didn't run

    msrp = pd.to_numeric(scored["MSRP"], errors="coerce")
    if msrp.notna().sum() >= 2 and msrp.mean() > 0:
        cv = msrp.std(ddof=0) / msrp.mean()
        pricing_sub = 1.0 - min(cv / 1.0, 1.0)
    else:
        pricing_sub = 0.5

    weights = {
        "flagged_rate": 0.30,
        "aging": 0.25,
        "risk_tier": 0.20,
        "ml_anomaly": 0.15,
        "pricing_dispersion": 0.10,
    }
    weighted = (
        flagged_sub * weights["flagged_rate"]
        + aging_sub * weights["aging"]
        + risk_sub * weights["risk_tier"]
        + ml_sub * weights["ml_anomaly"]
        + pricing_sub * weights["pricing_dispersion"]
    )
    score_0_100 = int(round(weighted * 100))

    if score_0_100 >= 80:
        label = "Healthy"
    elif score_0_100 >= 60:
        label = "Watch"
    elif score_0_100 >= 40:
        label = "At Risk"
    else:
        label = "Critical"

    return {
        "score": score_0_100,
        "label": label,
        "sub_scores": {
            "flagged_rate": round(flagged_sub, 3),
            "aging": round(aging_sub, 3),
            "risk_tier": round(risk_sub, 3),
            "ml_anomaly": round(ml_sub, 3),
            "pricing_dispersion": round(pricing_sub, 3),
        },
    }


def fault_rate_by_class(scored: pd.DataFrame) -> dict:
    """Count + percentage of records exhibiting each fault class."""
    n = max(len(scored), 1)
    reasons = scored["FaultReasons"].fillna("")
    severities = scored["FaultSeverities"].fillna("")
    out = {}
    for key in FAULT_KEYS:
        if key == "ML Anomaly":
            mask = scored.get("MLAnomaly", pd.Series(False, index=scored.index)).fillna(False).astype(bool)
        else:
            mask = reasons.str.contains(key, regex=False)
        count = int(mask.sum())
        sev_dist = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
        for sev_str in severities[mask]:
            for pair in sev_str.split(" | "):
                if pair.startswith(f"{key}:"):
                    tier = pair.split(":", 1)[1].strip()
                    if tier in sev_dist:
                        sev_dist[tier] += 1
        out[key] = {
            "count": count,
            "pct": round(count / n * 100, 1),
            "severity_distribution": sev_dist,
        }
    return out


def risk_tier_distribution(scored: pd.DataFrame) -> dict:
    """Histogram of records per RiskTier bucket."""
    counts = scored["RiskTier"].value_counts().to_dict()
    return {label: int(counts.get(label, 0)) for label, _, _ in RISK_TIER_BUCKETS}


def msrp_cv_by_make(df: pd.DataFrame, min_group_size: int = 5) -> dict:
    """Coefficient of variation of MSRP per make. Higher = more price dispersion.

    Skips makes with fewer than `min_group_size` rows or zero mean.
    """
    out = {}
    for make, group in df.groupby("MakeName"):
        msrp = pd.to_numeric(group["MSRP"], errors="coerce").dropna()
        if len(msrp) < min_group_size or msrp.mean() <= 0:
            continue
        cv = msrp.std(ddof=0) / msrp.mean()
        out[str(make)] = round(float(cv), 3)
    return dict(sorted(out.items(), key=lambda x: x[1], reverse=True))


def price_to_market_gap(df: pd.DataFrame, min_peers: int = 3) -> dict:
    """Summary of MSRP deviation vs (Make, Model, Year) peer-group median.

    Returns: {"records_with_peers": N, "median_gap_pct": float, "outlier_count": int}
    Outlier = abs(gap_pct) > 20%.
    """
    msrp = pd.to_numeric(df["MSRP"], errors="coerce")
    peer_median = df.groupby(["MakeName", "ModelName", "Year"])["MSRP"].transform("median")
    peer_size = df.groupby(["MakeName", "ModelName", "Year"])["MSRP"].transform("size")

    valid = msrp.notna() & peer_median.notna() & (peer_median > 0) & (peer_size >= min_peers)
    if valid.sum() == 0:
        return {"records_with_peers": 0, "median_gap_pct": 0.0, "outlier_count": 0}

    gap_pct = (msrp[valid] - peer_median[valid]) / peer_median[valid] * 100.0
    return {
        "records_with_peers": int(valid.sum()),
        "median_gap_pct": round(float(gap_pct.abs().median()), 2),
        "outlier_count": int((gap_pct.abs() > 20.0).sum()),
    }


def mileage_per_year(df: pd.DataFrame, present: set[str]) -> dict:
    """Avg mileage-per-vehicle-year (used cars only). Sanity-check KPI for odometer rollback / data-entry errors."""
    if "Mileage" not in present:
        return {"avg_mi_per_year": 0.0, "high_ratio_count": 0}
    used = df[df["StockType"].astype(str).str.lower() == "used"].copy()
    if used.empty:
        return {"avg_mi_per_year": 0.0, "high_ratio_count": 0}
    current_year = pd.Timestamp.now().year
    age_years = (current_year - pd.to_numeric(used["Year"], errors="coerce") + 1).clip(lower=1)
    mileage = pd.to_numeric(used["Mileage"], errors="coerce")
    ratio = mileage / age_years
    avg = float(ratio.mean()) if ratio.notna().any() else 0.0
    high = int((ratio > 30_000).sum())
    return {"avg_mi_per_year": round(avg, 0), "high_ratio_count": high}


def top_risk_records(scored: pd.DataFrame, n: int = 10) -> list[dict]:
    """Top-N highest-RiskScore vehicles for the dashboard table + PDF."""
    cols = [
        "StockNo", "VIN", "Year", "MakeName", "ModelName",
        "Age", "MSRP", "StockType",
        "RiskScore", "RiskTier", "MaxSeverity", "FaultReasons",
    ]
    available = [c for c in cols if c in scored.columns]
    top = (
        scored.sort_values("RiskScore", ascending=False)
        .head(n)[available]
        .copy()
    )
    return top.replace({np.nan: None}).to_dict(orient="records")


def summarize_ml(scored: pd.DataFrame, threshold: int, present: set[str]) -> dict:
    """One-stop aggregate dict for the API + PDF + dashboard layers."""
    return {
        "ml_used": bool(scored.attrs.get("ml_used", False)),
        "ml_skip_reason": scored.attrs.get("ml_skip_reason", None),
        "ml_anomaly_count": int(scored.get("MLAnomaly", pd.Series(False)).fillna(False).sum()),
        "iqr_msrp_outlier_count": int(scored.get("IQRFlag_MSRP", pd.Series(False)).fillna(False).sum()),
        "risk_tier_distribution": risk_tier_distribution(scored),
        "fault_rate_by_class": fault_rate_by_class(scored),
        "health": inventory_health_score(scored, threshold),
        "msrp_cv_by_make": msrp_cv_by_make(scored),
        "price_to_market_gap": price_to_market_gap(scored),
        "mileage_per_year": mileage_per_year(scored, present),
        "top_risk": top_risk_records(scored, n=10),
    }
