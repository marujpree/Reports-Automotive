DAYS_THRESHOLD = 60
HIGH_MILEAGE_THRESHOLD = 150_000
PRICE_ZSCORE_THRESHOLD = 3.0

# Annual percentage rate used to estimate floor-plan/carrying cost on MSRP.
CARRYING_COST_APR = 0.09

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
