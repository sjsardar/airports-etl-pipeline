"""Load stage: persist the result to the (host-mounted) output directory."""
from pathlib import Path

import pandas as pd

OUTPUT_NAME = "airport_counts_by_country.csv"


def load(summary: pd.DataFrame, output_dir: Path) -> Path:
    """Write the summary CSV and return its path."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / OUTPUT_NAME
    summary.to_csv(path, index=False)
    return path


def load_to_collection(summary: pd.DataFrame, collection) -> int:
    """Upsert one document per country (keyed by country_code) into a collection.

    Upserting makes reruns idempotent: no duplicate documents are created.
    Returns the number of rows sent to the collection.
    """
    from pymongo import ReplaceOne

    records = summary.where(summary.notna(), None).to_dict("records")
    if not records:
        return 0
    operations = [
        ReplaceOne({"country_code": r["country_code"]}, r, upsert=True) for r in records
    ]
    collection.bulk_write(operations)
    return len(records)


def load_to_mongo(summary: pd.DataFrame, uri: str, db_name: str, collection_name: str) -> int:
    """Connect to MongoDB using the given URI and load the summary."""
    from pymongo import MongoClient

    with MongoClient(uri, serverSelectionTimeoutMS=10000) as client:
        return load_to_collection(summary, client[db_name][collection_name])
