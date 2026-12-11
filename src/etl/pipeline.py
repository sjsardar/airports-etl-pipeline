"""Command line entry point: extract -> transform -> load, with run metrics."""
import argparse
import time
from pathlib import Path

from etl.extract import extract_airports, extract_countries
from etl.load import load
from etl.transform import transform


def run(airports_path: Path, countries_path: Path, output_dir: Path) -> dict:
    """Run the full pipeline and return run metrics."""
    start = time.perf_counter()
    airports = extract_airports(airports_path)
    countries = extract_countries(countries_path)
    summary, stats = transform(airports, countries)
    out_path = load(summary, output_dir)
    return {
        "records_read": len(airports),
        "records_rejected": stats["rejected_invalid"] + stats["rejected_unknown_country"],
        "rows_written": len(summary),
        "output_file": str(out_path),
        "elapsed_seconds": round(time.perf_counter() - start, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OurAirports ETL pipeline")
    parser.add_argument("--airports", default="data/sample_airports.csv", type=Path)
    parser.add_argument("--countries", default="data/sample_countries.csv", type=Path)
    parser.add_argument("--output", default="output", type=Path)
    args = parser.parse_args()
    metrics = run(args.airports, args.countries, args.output)
    for key, value in metrics.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
