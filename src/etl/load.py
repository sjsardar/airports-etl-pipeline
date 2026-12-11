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
