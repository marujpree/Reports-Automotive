import pandas as pd

from services import severity


def _scored_row(**overrides) -> pd.DataFrame:
    base = {
        "FaultReasons": [""],
        "MSRP": [30_000.0],
        "Age": [30],
        "Mileage": [0.0],
        "IQRFlag_MSRP": [False],
        "MLAnomaly": [False],
        "AnomalyScore": [float("nan")],
    }
    base.update({k: [v] for k, v in overrides.items()})
    return pd.DataFrame(base)


def test_no_fault_yields_zero_risk():
    df = _scored_row()
    df = severity.classify(df, threshold=60)
    df = severity.compute_risk_score(df)
    assert df.loc[0, "RiskScore"] == 0
    assert df.loc[0, "RiskTier"] == "Low"


def test_stale_severity_scales_with_age_ratio():
    # Age=130 → 130/60 = 2.16 → "High" tier (>=2.0 but <3.0)
    df = _scored_row(FaultReasons="Stale Inventory (>60 days)", Age=130)
    df = severity.classify(df, threshold=60)
    assert df.loc[0, "MaxSeverity"] == "High"


def test_critical_stale_at_extreme_age():
    df = _scored_row(FaultReasons="Stale Inventory (>60 days)", Age=240)
    df = severity.classify(df, threshold=60)
    assert df.loc[0, "MaxSeverity"] == "Critical"


def test_pricing_iqr_agreement_bumps_severity():
    # Need a population so z-score is meaningfully > 3 for the high MSRP row.
    df = pd.DataFrame({
        "FaultReasons": ["Pricing Anomaly (z>3.0)"] + [""] * 19,
        "MSRP": [200_000.0] + [30_000.0] * 19,
        "Age": [30] * 20,
        "Mileage": [0.0] * 20,
        "IQRFlag_MSRP": [True] + [False] * 19,
        "MLAnomaly": [False] * 20,
        "AnomalyScore": [float("nan")] * 20,
    })
    df = severity.classify(df, threshold=60)
    # z is high (≈4.4σ above mean) AND IQR agrees → should be High or Critical.
    assert df.loc[0, "MaxSeverity"] in {"High", "Critical"}


def test_risk_score_is_bounded_0_to_100():
    df = pd.DataFrame({
        "FaultReasons": ["Stale Inventory; Pricing Anomaly; Duplicate VIN; Missing Required Field"],
        "MSRP": [200_000.0],
        "Age": [400],
        "Mileage": [0.0],
        "IQRFlag_MSRP": [True],
        "MLAnomaly": [True],
        "AnomalyScore": [-0.5],
        "FaultSeverities": ["Stale Inventory:Critical | Pricing Anomaly:Critical | Duplicate VIN:High | Missing Required Field:Medium | ML Anomaly:Medium"],
    })
    df = severity.compute_risk_score(df)
    assert 0 <= df.loc[0, "RiskScore"] <= 100
    assert df.loc[0, "RiskTier"] == "Critical"
