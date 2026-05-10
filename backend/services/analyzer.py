import pandas as pd

from config import DAYS_THRESHOLD, HIGH_MILEAGE_THRESHOLD, PRICE_ZSCORE_THRESHOLD


# ── Fault detection ────────────────────────────────────────────────────────────

def _detect_faults(df: pd.DataFrame, threshold: int) -> pd.DataFrame:
    """
    Run 5 anomaly checks across the full DataFrame.

    Each check appends a reason string to the FaultReasons column.
    A vehicle is considered flagged if FaultReasons is non-empty.
    Checks are non-exclusive — a vehicle can fail multiple checks.
    """
    result = df.copy()
    result["FaultReasons"] = ""

    # 1 — Duplicate VINs
    dup_mask = result.duplicated(subset=["VIN"], keep=False)
    result.loc[dup_mask, "FaultReasons"] += "Duplicate VIN; "

    # 2 — High-mileage outliers (Used vehicles only)
    hi_mask = (
        (result["StockType"] == "Used")
        & (result["Mileage"] > HIGH_MILEAGE_THRESHOLD)
    )
    result.loc[hi_mask, "FaultReasons"] += f"High Mileage (>{HIGH_MILEAGE_THRESHOLD:,}); "

    # 3 — Pricing anomalies (MSRP z-score)
    prices = result["MSRP"].dropna()
    if len(prices) > 1 and prices.std(ddof=0) > 0:
        z = (result["MSRP"] - prices.mean()) / prices.std(ddof=0)
        price_mask = z.abs() > PRICE_ZSCORE_THRESHOLD
        result.loc[price_mask, "FaultReasons"] += f"Pricing Anomaly (z>{PRICE_ZSCORE_THRESHOLD}); "

    # 4 — Missing required fields (NaN in numeric cols after coercion in parser)
    missing_mask = result[["MSRP", "Mileage", "Age"]].isna().any(axis=1)
    result.loc[missing_mask, "FaultReasons"] += "Missing Required Field; "

    # 5 — Stale inventory (Age > threshold days on lot)
    stale_mask = result["Age"] > threshold
    result.loc[stale_mask, "FaultReasons"] += f"Stale Inventory (>{threshold} days); "

    result["FaultReasons"] = result["FaultReasons"].str.rstrip("; ")
    return result


# ── Public API ─────────────────────────────────────────────────────────────────

def analyze(df: pd.DataFrame, threshold: int = DAYS_THRESHOLD) -> dict:
    """Compute summary stats and run fault detection across all 5 anomaly classes."""
    stock_counts = df["StockType"].value_counts()
    new_count = int(stock_counts.get("New", 0))
    used_count = int(stock_counts.get("Used", 0))

    status_counts = df["Status"].value_counts().to_dict()
    make_counts = df["MakeName"].value_counts().to_dict()
    model_counts = df["ModelName"].value_counts().head(10).to_dict()

    has_msrp = df["MSRP"].notna().any()
    has_age = df["Age"].notna().any()
    has_mileage = df["Mileage"].notna().any()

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

    new_mask = df["StockType"] == "New"
    used_mask = df["StockType"] == "Used"
    avg_new_msrp = round(df.loc[new_mask, "MSRP"].mean(), 2) if (new_mask.any() and has_msrp) else 0.0
    avg_used_msrp = round(df.loc[used_mask, "MSRP"].mean(), 2) if (used_mask.any() and has_msrp) else 0.0

    # Run fault detection
    scored = _detect_faults(df, threshold)
    flagged_mask = scored["FaultReasons"] != ""

    flagged_cols = ["StockNo", "VIN", "Year", "MakeName", "ModelName", "Age", "MSRP", "StockType", "FaultReasons"]
    flagged = scored.loc[flagged_mask, flagged_cols].copy()
    flagged = flagged.sort_values("Age", ascending=False, na_position="last")

    pct_flagged = round(len(flagged) / len(df) * 100, 1) if len(df) > 0 else 0.0

    return {
        "total": len(df),
        "new_count": new_count,
        "used_count": used_count,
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
        "pct_flagged": pct_flagged,
        "flagged": flagged,
        "threshold": threshold,
    }
