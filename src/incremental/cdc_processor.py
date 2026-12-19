
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SILVER = ROOT / "data" / "silver"
CDC_DIR = ROOT / "data" / "cdc"
STATE_DIR = CDC_DIR / "state"

STATE_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = {
    "customers": "customer_id",
    "orders": "order_id",
    "products": "product_id"
}


def load_checkpoint():
    path = STATE_DIR / "checkpoint.json"

    if not path.exists():
        return {
            "processed_event_ids": [],
            "last_batch_id": None
        }

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_checkpoint(checkpoint):
    path = STATE_DIR / "checkpoint.json"
    temporary_path = STATE_DIR / "checkpoint.tmp"

    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(checkpoint, file, indent=4)

    temporary_path.replace(path)


def load_state(dataset):
    state_path = STATE_DIR / f"{dataset}.parquet"

    if state_path.exists():
        return pd.read_parquet(state_path)

    source_path = SILVER / f"{dataset}.parquet"

    if not source_path.exists():
        raise FileNotFoundError(
            f"Silver source not found: {source_path}"
        )

    df = pd.read_parquet(source_path)

    df.to_parquet(
        state_path,
        engine="pyarrow",
        compression="snappy",
        index=False
    )

    print(
        f"Initialized {dataset} CDC state: "
        f"{len(df)} records"
    )

    return df


def cast_value(value, dtype):
    if value is None:
        return None

    try:
        if pd.api.types.is_bool_dtype(dtype):
            if isinstance(value, str):
                return value.lower() == "true"
            return bool(value)

        if pd.api.types.is_integer_dtype(dtype):
            return int(float(value))

        if pd.api.types.is_float_dtype(dtype):
            return float(value)

        if pd.api.types.is_datetime64_any_dtype(dtype):
            return pd.to_datetime(value)

    except (ValueError, TypeError):
        return value

    return value


def normalize_for_parquet(df):
    """
    Convert mixed timestamp objects in object columns
    into consistent ISO-formatted strings.
    """
    from datetime import datetime

    for column in df.columns:
        if df[column].dtype == object:
            df[column] = df[column].map(
                lambda value: (
                    value.isoformat()
                    if isinstance(value, (pd.Timestamp, datetime))
                    else value
                )
            )

    return df


def apply_event(df, event, key):
    operation = event["operation"]
    record_id = str(event["record_id"])

    matching = df[key].astype(str) == record_id

    if operation == "INSERT":
        if matching.any():
            print(f"  SKIPPED duplicate INSERT: {record_id}")
            return df, "SKIPPED"

        after = event["after"] or {}
        new_row = {}

        for column in df.columns:
            value = after.get(column)

            new_row[column] = cast_value(
                value,
                df[column].dtype
            )

        # Add any new event columns if necessary.
        for column, value in after.items():
            if column not in new_row:
                new_row[column] = value

        updated_df = pd.concat(
            [df, pd.DataFrame([new_row])],
            ignore_index=True
        )

        return updated_df, "INSERTED"

    elif operation == "UPDATE":
        if not matching.any():
            print(f"  SKIPPED missing UPDATE: {record_id}")
            return df, "SKIPPED"

        after = event["after"] or {}

        for column, value in after.items():
            if column in df.columns:
                converted = cast_value(
                    value,
                    df[column].dtype
                )
                df.loc[matching, column] = converted

        return df, "UPDATED"

    elif operation == "DELETE":
        if not matching.any():
            print(f"  SKIPPED missing DELETE: {record_id}")
            return df, "SKIPPED"

        df = df.loc[~matching].copy()

        return df, "DELETED"

    raise ValueError(f"Unsupported CDC operation: {operation}")


def main():
    print("=" * 60)
    print("RETAIL CDC PROCESSOR")
    print("=" * 60)

    event_files = sorted(
        CDC_DIR.glob("CDC_*.json"),
        key=lambda path: path.stat().st_mtime
    )

    if not event_files:
        raise FileNotFoundError(
            "No CDC event files found. Run the event generator first."
        )

    event_file = event_files[-1]

    with open(event_file, "r", encoding="utf-8") as file:
        events = json.load(file)

    if not events:
        print("No events in the selected batch.")
        return

    batch_id = events[0]["batch_id"]

    print(f"\nBatch ID: {batch_id}")
    print(f"Event file: {event_file.name}")
    print(f"Events received: {len(events)}")

    checkpoint = load_checkpoint()
    processed_ids = set(checkpoint["processed_event_ids"])

    pending_events = [
        event for event in events
        if event["event_id"] not in processed_ids
    ]

    if not pending_events:
        print("\nAll events in this batch were already processed.")
        print("No changes made. Checkpoint prevented duplicate processing.")
        return

    states = {}
    results = []

    for dataset in DATASETS:
        states[dataset] = load_state(dataset)

    print("\nAPPLYING CDC EVENTS")
    print("-" * 60)

    for event in pending_events:
        dataset = event["dataset"]

        if dataset not in DATASETS:
            raise ValueError(f"Unknown dataset: {dataset}")

        key = DATASETS[dataset]

        states[dataset], result = apply_event(
            states[dataset],
            event,
            key
        )

        results.append({
            "event_id": event["event_id"],
            "dataset": dataset,
            "operation": event["operation"],
            "result": result
        })

        print(
            f"{dataset:12} | "
            f"{event['operation']:6} | "
            f"{event['record_id']:18} | "
            f"{result}"
        )

    # Save each CDC state table.
    
    # Save each CDC state table.
    print("\nSAVING CDC STATE")
    print("-" * 60)

    for dataset, df in states.items():
        output_path = STATE_DIR / f"{dataset}.parquet"

        df = normalize_for_parquet(df)

        df.to_parquet(
            output_path,
            engine="pyarrow",
            compression="snappy",
            index=False
        )

        print(f"{dataset}: {len(df)} records saved")
    # Save batch processing report.
    report = {
        "pipeline": "Retail CDC Processing",
        "batch_id": batch_id,
        "processed_at": datetime.now(UTC).isoformat(),
        "events_received": len(events),
        "events_processed": len(pending_events),
        "results": results,
        "state_record_counts": {
            dataset: len(df)
            for dataset, df in states.items()
        }
    }

    report_path = STATE_DIR / f"{batch_id}_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    # Save checkpoint after state tables and report are saved.
    updated_checkpoint = {
        "processed_event_ids": sorted(
            processed_ids.union(
                event["event_id"] for event in pending_events
            )
        ),
        "last_batch_id": batch_id
    }

    save_checkpoint(updated_checkpoint)

    print("\nCheckpoint saved successfully.")

    print("\n" + "=" * 60)
    print("CDC PROCESSING COMPLETED")
    print("=" * 60)

    print(f"Events processed: {len(pending_events)}")
    print(f"Checkpoint: {STATE_DIR / 'checkpoint.json'}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
