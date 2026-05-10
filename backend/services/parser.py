import pandas as pd

from config import REQUIRED_COLUMNS


def parse_csv(file_stream) -> pd.DataFrame:
    """Read a CSV file stream and return a validated DataFrame."""
    try:
        df = pd.read_csv(file_stream, sep=",", quotechar='"', on_bad_lines="skip")
    except Exception as e:
        raise ValueError(f"Could not read CSV: {e}")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing)}")

    df["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    df["MSRP"] = pd.to_numeric(df["MSRP"], errors="coerce")
    df["Mileage"] = pd.to_numeric(df["Mileage"], errors="coerce")

    return df
