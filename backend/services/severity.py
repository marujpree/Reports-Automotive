"""Per-fault severity classification + composite RiskScore.

Each rule-based fault is mapped to a severity tier (Low / Medium / High /
Critical) that scales with the magnitude of the violation. Severities are then
summed into a 0-100 RiskScore with an ML contribution and a multi-signal
correlation bonus.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import (
    CORRELATION_BONUS,
    HIGH_MILEAGE_THRESHOLD,
    ML_SCORE_SCALE,
    PRICE_ZSCORE_THRESHOLD,
    RISK_TIER_BUCKETS,
    SEVERITY_WEIGHTS,
)


FAULT_KEYS = [
    "Duplicate VIN",
    "High Mileage",
    "Pricing Anomaly",
    "Missing Required Field",
    "Stale Inventory",
    "ML Anomaly",
]


def _bump_tier(tier: str) -> str:
    """Bump severity one tier up; Critical stays Critical."""
    order = ["Low", "Medium", "High", "Critical"]
    idx = order.index(tier) if tier in order else 0
    return order[min(idx + 1, len(order) - 1)]


def _stale_severity(age: float, threshold: int) -> str:
    if pd.isna(age) or age <= threshold:
        return "Low"
    ratio = age / max(threshold, 1)
    if ratio >= 3.0:
        return "Critical"
    if ratio >= 2.0:
        return "High"
    if ratio >= 1.5:
        return "Medium"
    return "Low"


def _pricing_severity(z: float, iqr_agrees: bool) -> str:
    if pd.isna(z):
        return "Low"
    abs_z = abs(z)
    tier = "Low"
    if abs_z >= 5.0:
        tier = "Critical"
    elif abs_z >= 4.0:
        tier = "High"
    elif abs_z > PRICE_ZSCORE_THRESHOLD:
        tier = "Medium"
    if iqr_agrees and tier != "Critical":
        tier = _bump_tier(tier)
    return tier


def _mileage_severity(mileage: float) -> str:
    if pd.isna(mileage):
        return "Low"
    ratio = mileage / HIGH_MILEAGE_THRESHOLD
    if ratio >= 2.0:
        return "Critical"
    if ratio >= 1.5:
        return "High"
    return "Medium"


def classify(scored: pd.DataFrame, threshold: int) -> pd.DataFrame:
    """Attach per-fault severity tiers to each row.

    Reads:
      - FaultReasons (string from _detect_faults)
      - Age, MSRP, Mileage (for magnitude scaling)
      - IQRFlag_MSRP, MLAnomaly (from anomaly_ml.attach_scores)
    Writes:
      - FaultSeverities (pipe-delimited "Fault:Tier" pairs, '' when none)
      - MaxSeverity (worst tier across this row's faults; "" when none)
    """
    df = scored.copy()
    reasons = df["FaultReasons"].fillna("")

    msrp = pd.to_numeric(df["MSRP"], errors="coerce")
    msrp_mean = msrp.mean()
    msrp_std = msrp.std(ddof=0)
    if msrp_std and msrp_std > 0:
        z = (msrp - msrp_mean) / msrp_std
    else:
        z = pd.Series(0.0, index=df.index)

    iqr_agrees = df.get("IQRFlag_MSRP", pd.Series(False, index=df.index)).fillna(False)
    ml_flag = df.get("MLAnomaly", pd.Series(False, index=df.index)).fillna(False)
    age = pd.to_numeric(df["Age"], errors="coerce")
    mileage = pd.to_numeric(df.get("Mileage", pd.Series(np.nan, index=df.index)), errors="coerce")

    severities_col = []
    max_tier_col = []
    tier_rank = {"": -1, "Low": 0, "Medium": 1, "High": 2, "Critical": 3}

    for i, reason_str in reasons.items():
        pairs: list[tuple[str, str]] = []
        if "Duplicate VIN" in reason_str:
            pairs.append(("Duplicate VIN", "High"))
        if "High Mileage" in reason_str:
            pairs.append(("High Mileage", _mileage_severity(mileage.loc[i])))
        if "Pricing Anomaly" in reason_str:
            pairs.append(("Pricing Anomaly", _pricing_severity(z.loc[i], bool(iqr_agrees.loc[i]))))
        if "Missing Required Field" in reason_str:
            pairs.append(("Missing Required Field", "Medium"))
        if "Stale Inventory" in reason_str:
            pairs.append(("Stale Inventory", _stale_severity(age.loc[i], threshold)))
        if bool(ml_flag.loc[i]):
            pairs.append(("ML Anomaly", "Medium"))

        if pairs:
            severities_col.append(" | ".join(f"{f}:{t}" for f, t in pairs))
            max_tier_col.append(max((t for _, t in pairs), key=lambda t: tier_rank[t]))
        else:
            severities_col.append("")
            max_tier_col.append("")

    df["FaultSeverities"] = severities_col
    df["MaxSeverity"] = max_tier_col
    return df


def _risk_tier(score: float) -> str:
    for label, lo, hi in RISK_TIER_BUCKETS:
        if lo <= score < hi:
            return label
    return "Critical"


def compute_risk_score(df: pd.DataFrame) -> pd.DataFrame:
    """Combine rule-based severity + ML score + multi-signal bonus into 0-100.

    Adds RiskScore (int) and RiskTier (str) columns.
    """
    result = df.copy()
    sev_strings = result["FaultSeverities"].fillna("")

    def rule_score(s: str) -> int:
        if not s:
            return 0
        total = 0
        n_faults = 0
        for pair in s.split(" | "):
            if ":" in pair:
                _, tier = pair.split(":", 1)
                total += SEVERITY_WEIGHTS.get(tier.strip(), 0)
                n_faults += 1
        bonus = max(0, (n_faults - 1)) * CORRELATION_BONUS
        return total + int(bonus)

    rule = sev_strings.apply(rule_score)

    if "AnomalyScore" in result.columns and result["AnomalyScore"].notna().any():
        raw = result["AnomalyScore"].copy()
        # IsolationForest.score_samples → more negative = more anomalous.
        # Normalize to 0-1 via min-max (lower score → higher ml component).
        valid = raw.dropna()
        if not valid.empty and valid.max() != valid.min():
            normalized = (valid.max() - raw) / (valid.max() - valid.min())
            normalized = normalized.fillna(0).clip(0, 1)
        else:
            normalized = pd.Series(0.0, index=raw.index)
        ml_component = (normalized * ML_SCORE_SCALE).round().astype(int)
    else:
        ml_component = pd.Series(0, index=result.index)

    raw_score = rule + ml_component
    result["RiskScore"] = raw_score.clip(upper=100).astype(int)
    result["RiskTier"] = result["RiskScore"].apply(_risk_tier)
    return result
