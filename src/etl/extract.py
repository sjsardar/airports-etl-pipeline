"""Extract stage: read the raw CSV files into DataFrames."""
from pathlib import Path

import pandas as pd

AIRPORT_COLUMNS = [
    "id", "type", "name", "elevation_ft", "continent",
    "iso_country", "municipality", "scheduled_service", "latitude_deg", "longitude_deg",
]
COUNTRY_COLUMNS = ["code", "name", "continent"]


def read_csv_safe(path: Path, usecols: list[str]) -> pd.DataFrame:
    """Read a CSV without letting pandas turn the string "NA" into NaN.

    "NA" is both Namibia's country code and North America's continent code,
    so only truly empty fields are treated as missing.
    """
    return pd.read_csv(
        path, usecols=usecols, dtype=str, keep_default_na=False, na_values=[""]
    )


def extract_airports(path: Path) -> pd.DataFrame:
    """Read the airports CSV (all values as strings; typed later in transform)."""
    return read_csv_safe(Path(path), AIRPORT_COLUMNS)


def extract_countries(path: Path) -> pd.DataFrame:
    """Read the countries CSV."""
    return read_csv_safe(Path(path), COUNTRY_COLUMNS)
