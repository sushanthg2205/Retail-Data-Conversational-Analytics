
"""
Bronze Layer Ingestion Pipeline
--------------------------------
Reads raw retail CSV files, adds ingestion metadata,
and converts them into Apache Parquet files.

Architecture:
data/raw/*.csv -> data/bronze/*.parquet
"""

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"

DATASETS = [
    "customers",
    "products",
    "orders",
    "order_items",
    "payments"
]


# --------------------------------------------------
# BRONZE INGESTION
# --------------------------------------------------

def ingest_dataset(dataset_name):

    print(f"\nProcessing dataset: {dataset_name}")

    source_file = RAW_DIR / f"{dataset_name}.csv"

    target_file = BRONZE_DIR / f"{dataset_name}.parquet"

    if not source_file.exists():
        raise FileNotFoundError(
            f"Raw dataset not found: {source_file}"
        )

    # Read raw CSV
    df = pd.read_csv(source_file)

    original_count = len(df)

    # Add ingestion metadata
    df["_ingestion_timestamp"] = datetime.now(
        UTC
    ).isoformat()

    df["_source_file"] = source_file.name

    df["_ingestion_date"] = datetime.now(
        UTC
    ).date().isoformat()

    # Write Parquet
    df.to_parquet(
        target_file,
        engine="pyarrow",
        index=False,
        compression="snappy"
    )

    # Validate Parquet output
    parquet_file = pq.ParquetFile(target_file)

    parquet_count = parquet_file.metadata.num_rows

    if original_count != parquet_count:
        raise ValueError(
            f"Record count mismatch for {dataset_name}"
        )

    print(f"Source records : {original_count:,}")
    print(f"Bronze records : {parquet_count:,}")
    print(f"Output file    : {target_file}")
    print(f"File size      : {target_file.stat().st_size:,} bytes")

    return {
        "dataset": dataset_name,
        "source_records": original_count,
        "bronze_records": parquet_count,
        "status": "SUCCESS",
        "file": str(target_file)
    }


# --------------------------------------------------
# PIPELINE EXECUTION
# --------------------------------------------------

def main():

    print("=" * 60)
    print("BRONZE DATA INGESTION PIPELINE")
    print("=" * 60)

    BRONZE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    results = []

    for dataset in DATASETS:

        result = ingest_dataset(dataset)

        results.append(result)

    # Pipeline summary
    summary = pd.DataFrame(results)

    summary_path = (
        BRONZE_DIR / "bronze_ingestion_summary.csv"
    )

    summary.to_csv(
        summary_path,
        index=False
    )

    total_records = summary["bronze_records"].sum()

    print("\n" + "=" * 60)
    print("BRONZE PIPELINE COMPLETED")
    print("=" * 60)

    print(summary.to_string(index=False))

    print(f"\nTotal Bronze records: {total_records:,}")

    print(f"Summary saved: {summary_path}")

    if not (summary["status"] == "SUCCESS").all():
        raise RuntimeError("Bronze ingestion failed")


if __name__ == "__main__":
    main()
