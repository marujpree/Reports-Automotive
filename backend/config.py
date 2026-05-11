DAYS_THRESHOLD = 60
HIGH_MILEAGE_THRESHOLD = 150_000
PRICE_ZSCORE_THRESHOLD = 3.0

# Annual percentage rate used to estimate floor-plan/carrying cost on MSRP.
CARRYING_COST_APR = 0.09

# ── ML anomaly detection ─────────────────────────────────────────────────────
# Below this row count, IsolationForest is skipped (small-N is too noisy) and
# the risk score falls back to rule-based severity only.
ML_MIN_SAMPLES = 100
ML_CONTAMINATION = 0.05
ML_RANDOM_STATE = 42
ML_N_ESTIMATORS = 100

# IQR multiplier for non-Gaussian outlier detection (alongside z-score).
IQR_K = 1.5

# Per-row severity weight applied to the rule_score component.
SEVERITY_WEIGHTS = {
    "Low": 5,
    "Medium": 15,
    "High": 30,
    "Critical": 50,
}

# Risk-tier bucket bounds (inclusive lower, exclusive upper).
RISK_TIER_BUCKETS = [
    ("Low", 0, 25),
    ("Medium", 25, 50),
    ("High", 50, 75),
    ("Critical", 75, 101),
]

# Composite RiskScore formula constants.
ML_SCORE_SCALE = 50.0       # max ML contribution to RiskScore
CORRELATION_BONUS = 10.0    # added per extra fault when n_faults > 1

# Banded recommended price cuts for stale inventory.
# (min_age_inclusive, cut_percentage)
RECOMMENDED_CUT_BANDS = [
    (90, 0.03),
    (120, 0.05),
    (180, 0.08),
]

REQUIRED_COLUMNS = [
    "StockNo",
    "VIN",
    "Year",
    "MakeName",
    "ModelName",
    "StockType",
    "MSRP",
    "Age",
]

OPTIONAL_COLUMNS = [
    "Status",
    "Mileage",
]

# StockType values vary across DMS exports (capitalization, abbreviations).
STOCKTYPE_NEW_VALUES = {"New", "NEW", "new"}
STOCKTYPE_USED_VALUES = {"Used", "USED", "used"}
STOCKTYPE_DEMO_VALUES = {"Demo", "DEMO", "demo"}

# Header aliases for auto-detect (lowercased keys → canonical column).
HEADER_ALIASES = {
    "stock_no": "StockNo",
    "stockno": "StockNo",
    "stock": "StockNo",
    "vin": "VIN",
    "year": "Year",
    "make": "MakeName",
    "make_name": "MakeName",
    "makename": "MakeName",
    "model": "ModelName",
    "model_name": "ModelName",
    "modelname": "ModelName",
    "status": "Status",
    "stock_type": "StockType",
    "stocktype": "StockType",
    "type": "StockType",
    "msrp": "MSRP",
    "price": "MSRP",
    "list_price": "MSRP",
    "sticker": "MSRP",
    "mileage": "Mileage",
    "miles": "Mileage",
    "odometer": "Mileage",
    "age": "Age",
    "days_on_lot": "Age",
    "days": "Age",
    "dol": "Age",
}
