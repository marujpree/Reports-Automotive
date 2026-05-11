"""Shared fixture builders for tests."""
import numpy as np
import pandas as pd


def make_inventory(n: int = 120, seed: int = 0) -> tuple[pd.DataFrame, set[str]]:
    """Realistic-looking dealer inventory DataFrame plus the `present` column set."""
    rng = np.random.default_rng(seed)
    makes = rng.choice(["Ford", "Toyota", "Honda", "Chevrolet", "Nissan"], size=n)
    models = [f"{m}-Model{rng.integers(1, 6)}" for m in makes]
    types = rng.choice(["New", "Used", "Demo"], p=[0.55, 0.40, 0.05], size=n)
    years = rng.integers(2018, 2026, size=n)
    msrp = rng.normal(35_000, 8_000, size=n).clip(8_000, 90_000)
    age = rng.integers(1, 200, size=n)
    mileage = np.where(types == "Used", rng.integers(1_000, 180_000, size=n), 0)
    vins = [f"VIN{i:05d}" for i in range(n)]
    df = pd.DataFrame({
        "StockNo": [f"S{i:04d}" for i in range(n)],
        "VIN": vins,
        "Year": years,
        "MakeName": makes,
        "ModelName": models,
        "StockType": types,
        "MSRP": msrp,
        "Age": age,
        "Mileage": mileage,
        "Status": rng.choice(["Available", "Pending"], size=n),
    })
    return df, {"Status", "Mileage"}
