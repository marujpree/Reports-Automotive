"""Unsupervised ML anomaly detection layered on top of rule-based fault checks.

Two detectors live here:
  * IsolationForest over engineered numeric features (per-record AnomalyScore)
  * IQR-based outlier detection per (MakeName, StockType) group with global fallback

Both are pure functions: pass in a DataFrame, get a DataFrame back with new columns.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from config import (
    IQR_K,
    ML_CONTAMINATION,
    ML_MIN_SAMPLES,
    ML_N_ESTIMATORS,
    ML_RANDOM_STATE,
)

# Current year used to derive `price_per_year`. Recomputed at import time so the
# feature stays sensible without a real `datetime.now()` per call.
_CURRENT_YEAR = pd.Timestamp.now().year


def _build_feature_matrix(df: pd.DataFrame, present: set[str]) -> tuple[pd.DataFrame, list[str]]:
    """Engineer the numeric feature set fed to IsolationForest.

    Returns the feature DataFrame plus the list of columns used (for debugging).
    Categoricals like MakeName/ModelName are not one-hot encoded — instead we
    use a target-encoded `msrp_residual_vs_make_median` to keep dimensionality
    sane on small datasets.
    """
    feats = pd.DataFrame(index=df.index)

    feats["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    feats["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    feats["MSRP"] = pd.to_numeric(df["MSRP"], errors="coerce")

    if "Mileage" in present:
        mileage = pd.to_numeric(df["Mileage"], errors="coerce")
        feats["Mileage"] = mileage
        feats["log_mileage"] = np.log1p(mileage.fillna(0))
        feats["Mileage_was_missing"] = mileage.isna().astype(int)

    feats["price_per_year"] = feats["MSRP"] / (_CURRENT_YEAR - feats["Year"] + 1).replace(0, 1)

    make_median = df.groupby("MakeName")["MSRP"].transform("median")
    feats["msrp_residual_vs_make_median"] = feats["MSRP"] - make_median

    feats["MSRP_was_missing"] = feats["MSRP"].isna().astype(int)
    feats["Age_was_missing"] = feats["Age"].isna().astype(int)

    stocktype = df["StockType"].astype(str).str.strip().str.title()
    feats["is_New"] = (stocktype == "New").astype(int)
    feats["is_Used"] = (stocktype == "Used").astype(int)
    feats["is_Demo"] = (stocktype == "Demo").astype(int)

    for col in ("Year", "Age", "MSRP", "Mileage", "log_mileage",
                "price_per_year", "msrp_residual_vs_make_median"):
        if col in feats.columns:
            median = feats[col].median()
            if pd.isna(median):
                median = 0.0
            feats[col] = feats[col].fillna(median)

    nonzero_var = feats.loc[:, feats.var(ddof=0) > 0].columns.tolist()
    return feats[nonzero_var], nonzero_var


def attach_scores(df: pd.DataFrame, present: set[str]) -> pd.DataFrame:
    """Run IsolationForest + IQR outlier detection and attach result columns.

    Adds:
      * AnomalyScore (float, NaN when ML skipped) — score_samples output; lower = more anomalous
      * MLAnomaly (bool) — predicted anomaly by IsolationForest
      * IQRFlag_MSRP (bool) — MSRP outlier within (MakeName, StockType) group
      * ml_used (attribute on returned df via `df.attrs`) — whether ML ran
    """
    result = df.copy()
    n = len(result)

    if n < ML_MIN_SAMPLES:
        result["AnomalyScore"] = np.nan
        result["MLAnomaly"] = False
        result.attrs["ml_used"] = False
        result.attrs["ml_skip_reason"] = f"n={n} < ML_MIN_SAMPLES ({ML_MIN_SAMPLES})"
    else:
        feats, used_cols = _build_feature_matrix(result, present)
        if not used_cols:
            result["AnomalyScore"] = np.nan
            result["MLAnomaly"] = False
            result.attrs["ml_used"] = False
            result.attrs["ml_skip_reason"] = "no usable features (all zero-variance)"
        else:
            scaler = StandardScaler()
            X = scaler.fit_transform(feats.values)

            model = IsolationForest(
                n_estimators=ML_N_ESTIMATORS,
                contamination=ML_CONTAMINATION,
                random_state=ML_RANDOM_STATE,
            )
            model.fit(X)
            result["AnomalyScore"] = model.score_samples(X)
            result["MLAnomaly"] = model.predict(X) == -1
            result.attrs["ml_used"] = True
            result.attrs["ml_features"] = used_cols

    result["IQRFlag_MSRP"] = _iqr_flag_grouped(result, "MSRP", group_cols=["MakeName", "StockType"])

    return result


def detect_iqr_outliers(series: pd.Series, k: float = IQR_K) -> pd.Series:
    """Return a boolean mask flagging IQR-based outliers in `series`.

    An outlier is any value outside [Q1 - k*IQR, Q3 + k*IQR]. NaN inputs are
    never flagged (returned as False). With fewer than 4 non-NaN values, no
    flagging is performed.
    """
    s = pd.to_numeric(series, errors="coerce")
    valid = s.dropna()
    if len(valid) < 4:
        return pd.Series(False, index=series.index)

    q1, q3 = valid.quantile(0.25), valid.quantile(0.75)
    iqr = q3 - q1
    if iqr <= 0:
        return pd.Series(False, index=series.index)

    lower, upper = q1 - k * iqr, q3 + k * iqr
    return ((s < lower) | (s > upper)).fillna(False)


def _iqr_flag_grouped(
    df: pd.DataFrame,
    target: str,
    group_cols: list[str],
    min_group_size: int = 10,
) -> pd.Series:
    """IQR detector that runs per-group when groups are large enough, else global.

    Records in groups with fewer than `min_group_size` rows are evaluated
    against the global IQR. This prevents one-of-a-kind makes from being
    flagged just because they have no peers.
    """
    if target not in df.columns:
        return pd.Series(False, index=df.index)

    flags = pd.Series(False, index=df.index)
    grouped = df.groupby(group_cols, dropna=False)

    small_indices = []
    for _, group in grouped:
        if len(group) < min_group_size:
            small_indices.extend(group.index)
            continue
        group_flags = detect_iqr_outliers(group[target])
        flags.loc[group.index] = group_flags

    if small_indices:
        # Evaluate small-group rows against the *global* distribution so that
        # a tiny same-make cohort can't hide an extreme outlier within itself.
        global_flags = detect_iqr_outliers(df[target])
        flags.loc[small_indices] = global_flags.loc[small_indices]

    return flags
