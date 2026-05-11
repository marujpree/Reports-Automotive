import numpy as np
import pandas as pd

from services import anomaly_ml
from tests.fixtures import make_inventory


def test_attach_scores_skips_ml_below_min_samples():
    df, present = make_inventory(n=20)
    out = anomaly_ml.attach_scores(df, present)
    assert out.attrs["ml_used"] is False
    assert out["AnomalyScore"].isna().all()
    assert (out["MLAnomaly"] == False).all()


def test_attach_scores_runs_ml_above_min_samples():
    df, present = make_inventory(n=200)
    out = anomaly_ml.attach_scores(df, present)
    assert out.attrs["ml_used"] is True
    assert out["AnomalyScore"].notna().all()
    assert out["MLAnomaly"].sum() > 0


def test_iqr_detector_flags_extreme_values():
    series = pd.Series([10, 11, 9, 12, 10, 11, 9, 100, 11, 10])
    flags = anomaly_ml.detect_iqr_outliers(series, k=1.5)
    assert flags.iloc[7]
    assert flags.sum() == 1


def test_iqr_detector_handles_nan_and_small_samples():
    flags = anomaly_ml.detect_iqr_outliers(pd.Series([1.0, np.nan, 2.0]))
    assert flags.sum() == 0


def test_grouped_iqr_falls_back_for_small_groups():
    df = pd.DataFrame({
        "MakeName": ["A"] * 12 + ["B"] * 3,
        "StockType": ["New"] * 15,
        "MSRP": list(np.linspace(20_000, 25_000, 12)) + [22_000, 1_000_000, 21_000],
    })
    flags = anomaly_ml._iqr_flag_grouped(df, "MSRP", ["MakeName", "StockType"])
    # The 1_000_000 row sits in a 3-row group → falls back to global IQR, which flags it.
    assert flags.iloc[13]
