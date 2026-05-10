import pandas as pd

from config import HEADER_ALIASES, OPTIONAL_COLUMNS, REQUIRED_COLUMNS


class CSVValidationError(ValueError):
    """Raised when a CSV is missing required columns. Carries structured detail."""

    def __init__(self, missing: list[str], found: list[str]):
        self.missing = missing
        self.found = found
        msg = f"CSV is missing required columns: {', '.join(missing)}"
        super().__init__(msg)


def _normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    """Map common header aliases to canonical column names. Idempotent.

    If the canonical column already exists, or another column was already
    renamed to it in this pass, the alias is left alone so we never end up
    with two columns sharing the same name.
    """
    existing = set(df.columns)
    claimed = set()
    rename = {}
    for col in df.columns:
        key = str(col).strip().lower().replace(" ", "_").replace("-", "_")
        canonical = HEADER_ALIASES.get(key)
        if not canonical or canonical == col:
            continue
        if canonical in existing or canonical in claimed:
            continue
        rename[col] = canonical
        claimed.add(canonical)
    return df.rename(columns=rename) if rename else df


def parse_csv(file_stream) -> tuple[pd.DataFrame, set[str]]:
    """Read a CSV file stream and return a validated DataFrame plus the set of
    optional columns that were actually present in the input."""
    try:
        df = pd.read_csv(file_stream, sep=",", quotechar='"', on_bad_lines="skip")
    except Exception as e:
        raise ValueError(f"Could not read CSV: {e}")

    df = _normalize_headers(df)

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise CSVValidationError(missing=missing, found=list(df.columns))

    present_optional: set[str] = {col for col in OPTIONAL_COLUMNS if col in df.columns}

    # Insert NA for any optional column the user didn't supply, so downstream
    # code can index uniformly.
    for col in OPTIONAL_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA

    df["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    df["MSRP"] = pd.to_numeric(df["MSRP"], errors="coerce")
    if "Mileage" in present_optional:
        df["Mileage"] = pd.to_numeric(df["Mileage"], errors="coerce")

    return df, present_optional
