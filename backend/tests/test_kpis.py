from services import kpis
from services.analyzer import _score_records
from tests.fixtures import make_inventory


def test_health_score_is_bounded_and_labeled():
    df, present = make_inventory(n=200)
    scored = _score_records(df, threshold=60, present=present)
    result = kpis.inventory_health_score(scored, threshold=60)
    assert 0 <= result["score"] <= 100
    assert result["label"] in {"Healthy", "Watch", "At Risk", "Critical", "No Data"}
    assert set(result["sub_scores"]) >= {
        "flagged_rate", "aging", "risk_tier", "ml_anomaly", "pricing_dispersion",
    }


def test_summarize_ml_includes_expected_keys():
    df, present = make_inventory(n=200)
    scored = _score_records(df, threshold=60, present=present)
    out = kpis.summarize_ml(scored, threshold=60, present=present)
    expected = {
        "ml_used", "ml_anomaly_count", "risk_tier_distribution",
        "fault_rate_by_class", "health", "msrp_cv_by_make",
        "price_to_market_gap", "top_risk",
    }
    assert expected.issubset(out.keys())


def test_fault_rate_includes_all_classes_even_when_empty():
    df, present = make_inventory(n=200)
    scored = _score_records(df, threshold=60, present=present)
    rates = kpis.fault_rate_by_class(scored)
    expected_classes = {
        "Duplicate VIN", "High Mileage", "Pricing Anomaly",
        "Missing Required Field", "Stale Inventory", "ML Anomaly",
    }
    assert set(rates.keys()) == expected_classes
    for v in rates.values():
        assert v["count"] >= 0
        assert set(v["severity_distribution"]) == {"Low", "Medium", "High", "Critical"}


def test_price_to_market_gap_handles_sparse_groups():
    df, present = make_inventory(n=200)
    gap = kpis.price_to_market_gap(df)
    assert gap["records_with_peers"] >= 0
    assert gap["outlier_count"] >= 0


def test_top_risk_returns_at_most_n():
    df, present = make_inventory(n=200)
    scored = _score_records(df, threshold=60, present=present)
    top = kpis.top_risk_records(scored, n=10)
    assert len(top) <= 10
    if len(top) >= 2:
        assert top[0]["RiskScore"] >= top[1]["RiskScore"]
