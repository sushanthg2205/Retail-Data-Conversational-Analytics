
import json
from types import SimpleNamespace

import pytest

from src.orchestration import retail_pipeline


def setup_pipeline(monkeypatch, tmp_path, scripts):
    report_dir = tmp_path / "reports"
    report_dir.mkdir()

    project_root = tmp_path / "project"
    project_root.mkdir()

    steps = []

    for name, should_exist in scripts:
        script = project_root / f"{name.replace(' ', '_')}.py"

        if should_exist:
            script.touch()

        steps.append({
            "name": name,
            "script": script
        })

    monkeypatch.setattr(retail_pipeline, "ROOT", project_root)
    monkeypatch.setattr(retail_pipeline, "REPORT_DIR", report_dir)
    monkeypatch.setattr(retail_pipeline, "PIPELINE_STEPS", steps)

    return report_dir


def test_pipeline_success(monkeypatch, tmp_path):
    report_dir = setup_pipeline(
        monkeypatch,
        tmp_path,
        [
            ("CDC Processing", True),
            ("Incremental Gold Transformation", True)
        ]
    )

    calls = []

    def mock_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(
            returncode=0,
            stdout="Step completed successfully",
            stderr=""
        )

    monkeypatch.setattr(retail_pipeline.subprocess, "run", mock_run)

    retail_pipeline.main()

    assert len(calls) == 2

    reports = list(report_dir.glob("*.json"))
    assert len(reports) == 1

    report = json.loads(reports[0].read_text(encoding="utf-8"))

    assert report["status"] == "SUCCESS"
    assert report["steps_completed"] == 2
    assert report["total_steps"] == 2
    assert all(step["status"] == "SUCCESS" for step in report["steps"])


def test_pipeline_stops_when_step_fails(monkeypatch, tmp_path):
    report_dir = setup_pipeline(
        monkeypatch,
        tmp_path,
        [
            ("CDC Processing", True),
            ("Incremental Gold Transformation", True)
        ]
    )

    calls = []

    def mock_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(
            returncode=1,
            stdout="CDC processing started",
            stderr="Simulated CDC failure"
        )

    monkeypatch.setattr(retail_pipeline.subprocess, "run", mock_run)

    with pytest.raises(SystemExit) as exc:
        retail_pipeline.main()

    assert exc.value.code == 1
    assert len(calls) == 1

    reports = list(report_dir.glob("*.json"))
    report = json.loads(reports[0].read_text(encoding="utf-8"))

    assert report["status"] == "FAILED"
    assert report["steps_completed"] == 0
    assert len(report["steps"]) == 1
    assert report["steps"][0]["status"] == "FAILED"
    assert "Simulated CDC failure" in report["steps"][0]["error"]


def test_pipeline_stops_when_script_is_missing(monkeypatch, tmp_path):
    report_dir = setup_pipeline(
        monkeypatch,
        tmp_path,
        [
            ("CDC Processing", False),
            ("Incremental Gold Transformation", True)
        ]
    )

    def mock_run(*args, **kwargs):
        pytest.fail("Subprocess should not run for a missing script")

    monkeypatch.setattr(retail_pipeline.subprocess, "run", mock_run)

    with pytest.raises(SystemExit) as exc:
        retail_pipeline.main()

    assert exc.value.code == 1

    reports = list(report_dir.glob("*.json"))
    report = json.loads(reports[0].read_text(encoding="utf-8"))

    assert report["status"] == "FAILED"
    assert report["steps_completed"] == 0
    assert report["steps"][0]["status"] == "FAILED"
    assert report["steps"][0]["error"] == "Script not found"
