# OurAirports ETL Pipeline

A containerized ETL pipeline that reads the OurAirports `airports.csv` and `countries.csv`, cleans and joins them, and saves airport counts per country (by type) as a CSV.

## Data source
[OurAirports](https://ourairports.com/data/) (public domain). The files are updated daily; the full files used for development were downloaded on **2026-12-01**. The repo ships a small hand-made sample in `data/sample_*.csv` (14 airports, including a closed airport, a duplicate, a blank elevation, an invalid latitude, a missing/unknown country, and Namibia, whose code `NA` pandas would otherwise read as missing).

## Architecture
![Architecture](assets/architecture.svg)

## What the pipeline does
- **Extract** (`src/etl/extract.py`): reads both CSVs with `keep_default_na=False` so `NA` (Namibia / North America) is preserved.
- **Transform** (`src/etl/transform.py`): converts numeric types; rejects closed airports, duplicate ids, unknown types, missing country and out-of-range coordinates (blank elevation is kept); joins country names (unknown country codes are rejected); summarizes counts by country and airport type, scheduled-service airports, and mean elevation.
- **Load** (`src/etl/load.py`): writes `output/airport_counts_by_country.csv`.

Each run prints metrics: records read, rejected, rows written, elapsed seconds.

## Build
```bash
docker build -t airports-etl .
```

## Run (sample data)
```bash
docker run --rm -v "$(pwd)/output:/app/output" airports-etl
```
Result: `output/airport_counts_by_country.csv` on your machine. Expected result: [`expected/airport_counts_by_country.csv`](expected/airport_counts_by_country.csv).

## Run on the full dataset
Put `airports.csv` and `countries.csv` in `data/full/` (git-ignored), then:
```bash
docker run --rm -v "$(pwd)/data/full:/app/full" -v "$(pwd)/output:/app/output" airports-etl \
  python -m etl.pipeline --airports full/airports.csv --countries full/countries.csv
```

## Test
```bash
docker run --rm airports-etl python -m pytest -v
```
Exits non-zero if any test fails.

## Optional: also load into MongoDB
Copy `.env.example` to `.env` (git-ignored), fill in your MongoDB Atlas URI, then:
```bash
docker run --rm --env-file .env -v "$(pwd)/output:/app/output" airports-etl
```
Documents are upserted by `country_code`, so reruns don't create duplicates. Without `MONGODB_URI`, only the CSV is written.

## Run the published image (no build)
```bash
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/sjsardar/airports-etl-pipeline:v1.0.0
```

## Configuration
Paths are CLI arguments (`--airports`, `--countries`, `--output`). Optional environment variables (see `.env.example`): `MONGODB_URI`, `MONGODB_DB`, `MONGODB_COLLECTION`.

## Credits
Data: OurAirports, https://ourairports.com/data/. Code: MIT licensed (see `LICENSE`).
