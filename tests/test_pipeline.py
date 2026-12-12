"""Automated tests using small fixed inputs from data/sample_*.csv."""
from pathlib import Path

import pandas as pd

from etl.extract import extract_airports, extract_countries
from etl.load import OUTPUT_NAME, load
from etl.pipeline import run
from etl.transform import clean_airports, join_countries, summarize_by_country, transform

ROOT = Path(__file__).resolve().parent.parent
AIRPORTS = ROOT / "data" / "sample_airports.csv"
COUNTRIES = ROOT / "data" / "sample_countries.csv"
EXPECTED = ROOT / "expected" / "airport_counts_by_country.csv"


def test_extract_reads_all_rows_and_keeps_namibia_code():
    """14 sample rows are read; the string "NA" stays "NA" and is not NaN."""
    airports = extract_airports(AIRPORTS)
    countries = extract_countries(COUNTRIES)
    assert len(airports) == 14
    assert {"id", "type", "iso_country", "elevation_ft"} <= set(airports.columns)
    assert "NA" in set(airports["iso_country"])
    assert "NA" in set(countries["code"])


def test_transform_counts_and_average_elevation():
    """US has 4 open airports, 2 scheduled, mean elevation (100+2000+11)/3 = 703.7."""
    summary, _ = transform(extract_airports(AIRPORTS), extract_countries(COUNTRIES))
    us = summary[summary["country_code"] == "US"].iloc[0]
    assert us["total_airports"] == 4
    assert us["heliports"] == 1
    assert us["scheduled_service"] == 2
    assert us["avg_elevation_ft"] == 703.7


def test_invalid_rows_are_rejected_and_blank_elevation_kept():
    """Closed (x2 incl. duplicate), bad latitude and missing country are rejected;
    a blank elevation is kept as NaN."""
    cleaned, rejected = clean_airports(extract_airports(AIRPORTS))
    assert rejected == 4
    assert 4 in cleaned["id"].astype(int).tolist()  # blank-elevation airport kept
    assert cleaned.loc[cleaned["id"] == "4", "elevation_ft"].isna().all()
    assert "closed" not in set(cleaned["type"])


def test_unknown_country_code_is_rejected_by_join():
    """Airport with country code ZZ has no match in countries.csv and is rejected."""
    cleaned, _ = clean_airports(extract_airports(AIRPORTS))
    joined, rejected = join_countries(cleaned, extract_countries(COUNTRIES))
    assert rejected == 1
    assert "ZZ" not in set(joined["iso_country"])


def test_load_writes_expected_columns_and_values(tmp_path):
    """The saved CSV has the summary columns and values."""
    summary = pd.DataFrame(
        [{"country_code": "AA", "country_name": "Aland", "total_airports": 2}]
    )
    path = load(summary, tmp_path)
    assert path.name == OUTPUT_NAME
    saved = pd.read_csv(path, keep_default_na=False)
    assert list(saved.columns) == ["country_code", "country_name", "total_airports"]
    assert saved.loc[0, "total_airports"] == 2


def test_complete_pipeline_matches_expected_output(tmp_path):
    """Extract -> transform -> load on the sample equals expected/ file and metrics."""
    metrics = run(AIRPORTS, COUNTRIES, tmp_path)
    assert metrics["records_read"] == 14
    assert metrics["records_rejected"] == 5
    assert metrics["rows_written"] == 4
    actual = (tmp_path / OUTPUT_NAME).read_text()
    assert actual == EXPECTED.read_text()


def test_summarize_namibia_is_not_dropped():
    """Namibia (code NA) appears in the final summary."""
    summary, _ = transform(extract_airports(AIRPORTS), extract_countries(COUNTRIES))
    assert "NA" in set(summary["country_code"])


class FakeCollection:
    """Stands in for a MongoDB collection so tests need no database."""

    def __init__(self):
        self.operations = []

    def bulk_write(self, operations):
        self.operations.extend(operations)


def test_load_to_collection_upserts_one_document_per_country():
    """4 sample countries -> 4 upsert operations keyed by country_code."""
    from etl.load import load_to_collection

    summary, _ = transform(extract_airports(AIRPORTS), extract_countries(COUNTRIES))
    collection = FakeCollection()
    assert load_to_collection(summary, collection) == 4
    keys = sorted(op._filter["country_code"] for op in collection.operations)
    assert keys == ["CA", "GB", "NA", "US"]
    assert all(op._upsert for op in collection.operations)
