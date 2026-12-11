"""Transform stage: clean, validate, join and summarize."""
import pandas as pd

AIRPORT_TYPES = {
    "large_airport": "large_airports",
    "medium_airport": "medium_airports",
    "small_airport": "small_airports",
    "heliport": "heliports",
    "seaplane_base": "seaplane_bases",
    "balloonport": "balloonports",
}


def clean_airports(airports: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Fix types and reject invalid rows.

    Rejected: closed airports, duplicate ids, unknown types, missing country,
    and coordinates outside valid ranges. A blank elevation is NOT a reason to
    reject: elevation becomes NaN and is ignored when averaging.
    Returns (clean_df, rejected_count).
    """
    df = airports.copy()
    df["elevation_ft"] = pd.to_numeric(df["elevation_ft"], errors="coerce")
    df["latitude_deg"] = pd.to_numeric(df["latitude_deg"], errors="coerce")
    df["longitude_deg"] = pd.to_numeric(df["longitude_deg"], errors="coerce")

    valid = (
        df["type"].isin(AIRPORT_TYPES)  # also excludes "closed"
        & df["iso_country"].notna()
        & df["latitude_deg"].between(-90, 90)
        & df["longitude_deg"].between(-180, 180)
    )
    df = df[valid].drop_duplicates(subset="id")
    return df.reset_index(drop=True), len(airports) - len(df)


def join_countries(airports: pd.DataFrame, countries: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Attach country names; airports with an unknown country code are rejected."""
    countries = countries.rename(columns={"code": "iso_country", "name": "country_name"})
    countries = countries[["iso_country", "country_name"]].drop_duplicates("iso_country")
    joined = airports.merge(countries, on="iso_country", how="inner")
    return joined, len(airports) - len(joined)


def summarize_by_country(airports: pd.DataFrame) -> pd.DataFrame:
    """One row per country: counts by airport type, scheduled service, mean elevation."""
    df = airports.copy()
    df["scheduled"] = (df["scheduled_service"] == "yes").astype(int)
    grouped = df.groupby(["iso_country", "country_name"])
    summary = grouped.agg(
        total_airports=("id", "count"),
        scheduled_service=("scheduled", "sum"),
        avg_elevation_ft=("elevation_ft", "mean"),
    )
    for raw_type, column in AIRPORT_TYPES.items():
        summary[column] = grouped["type"].apply(lambda s, t=raw_type: (s == t).sum())
    summary["avg_elevation_ft"] = summary["avg_elevation_ft"].round(1)
    ordered = ["total_airports", *AIRPORT_TYPES.values(), "scheduled_service", "avg_elevation_ft"]
    summary = summary[ordered].reset_index()
    summary = summary.rename(columns={"iso_country": "country_code"})
    return summary.sort_values("country_code").reset_index(drop=True)


def transform(airports: pd.DataFrame, countries: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run all transformations; return the summary and rejection counts."""
    cleaned, rejected_invalid = clean_airports(airports)
    joined, rejected_unmatched = join_countries(cleaned, countries)
    stats = {"rejected_invalid": rejected_invalid, "rejected_unknown_country": rejected_unmatched}
    return summarize_by_country(joined), stats
