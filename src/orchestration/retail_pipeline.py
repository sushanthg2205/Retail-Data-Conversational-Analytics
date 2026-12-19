
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = ROOT / "logs"
REPORT_DIR = ROOT / "data" / "pipeline"

LOG_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


PIPELINE_STEPS = [
    {
        "name": "CDC Processing",
        "script": ROOT / "src" / "incremental" / "cdc_processor.py"
    },
    {
        "name": "Incremental Gold Transformation",
        "script": ROOT / "src" / "incremental" / "incremental_gold.py"
    }
]


def run_step(name, script):

    print("\n" + "=" * 65)
    print(f"STARTING: {name}")
    print("=" * 65)

    start_time = datetime.now(UTC)

    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True
    )

    end_time = datetime.now(UTC)

    print(result.stdout)

    if result.stderr:
        print("ERROR OUTPUT:")
        print(result.stderr)

    status = "SUCCESS" if result.returncode == 0 else "FAILED"

    return {
        "step": name,
        "script": str(script.relative_to(ROOT)),
        "status": status,
        "started_at": start_time.isoformat(),
        "completed_at": end_time.isoformat(),
        "duration_seconds": round(
            (end_time - start_time).total_seconds(), 2
        ),
        "return_code": result.returncode,
        "error": result.stderr[-3000:] if result.returncode != 0 else None
    }


def main():

    pipeline_id = datetime.now().strftime(
        "RETAIL_PIPELINE_%Y%m%d_%H%M%S"
    )

    print("=" * 65)
    print("RETAIL DATA PIPELINE ORCHESTRATOR")
    print("=" * 65)

    pipeline_start = datetime.now(UTC)
    results = []

    for step in PIPELINE_STEPS:

        if not step["script"].exists():
            print(f"Missing script: {step['script']}")
            results.append({
                "step": step["name"],
                "status": "FAILED",
                "error": "Script not found"
            })
            break

        result = run_step(
            step["name"],
            step["script"]
        )

        results.append(result)

        if result["status"] == "FAILED":
            print(f"\nPipeline stopped: {step['name']} failed.")
            break

    pipeline_end = datetime.now(UTC)

    overall_status = (
        "SUCCESS"
        if len(results) == len(PIPELINE_STEPS)
        and all(r["status"] == "SUCCESS" for r in results)
        else "FAILED"
    )

    report = {
        "pipeline_id": pipeline_id,
        "pipeline_name": "Retail Data Conversational Analytics",
        "started_at": pipeline_start.isoformat(),
        "completed_at": pipeline_end.isoformat(),
        "duration_seconds": round(
            (pipeline_end - pipeline_start).total_seconds(), 2
        ),
        "status": overall_status,
        "steps_completed": sum(
            1 for r in results if r["status"] == "SUCCESS"
        ),
        "total_steps": len(PIPELINE_STEPS),
        "steps": results
    }

    report_path = REPORT_DIR / f"{pipeline_id}.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 65)
    print("PIPELINE EXECUTION SUMMARY")
    print("=" * 65)

    for result in results:
        print(
            f"{result['step']}: {result['status']}"
        )

    print(f"\nOverall status: {overall_status}")
    print(f"Execution report: {report_path}")

    if overall_status != "SUCCESS":
        sys.exit(1)


if __name__ == "__main__":
    main()
