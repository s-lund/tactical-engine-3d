import importlib.util
import json
from pathlib import Path
import subprocess
import pytest

spec = importlib.util.spec_from_file_location("qa_report", Path(__file__).resolve().parents[2] / "scripts/qa_report.py")
reports = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reports)


def test_startup_failure_replaces_stale_screenshot_and_records_blocked(tmp_path, monkeypatch):
    def no_git(*args, **kwargs):
        raise subprocess.CalledProcessError(1, "git")
    monkeypatch.setattr(reports.subprocess, "check_output", no_git)
    (tmp_path / "qa-3031-smoke.png").write_bytes(b"yesterday")
    report = reports.new_report(tmp_path, tmp_path, 3031)
    reports.finish_report(report, OSError("port occupied"))
    saved = json.loads((tmp_path / "qa-3031-smoke.json").read_text())
    assert saved["status"] == "blocked"
    assert "port occupied" in saved["error"]
    assert saved["screenshot"] is None
    assert not (tmp_path / "qa-3031-smoke.png").exists()
    assert saved["expected"]["location_name"] == "Mill Loft"


def test_journey_failure_retains_original_error_and_secondary_artifact_failure(tmp_path):
    report = {"report_path": str(tmp_path / "report.json"), "stage": "journey",
              "artifact_errors": ["Screenshot timed out"], "provenance_errors": []}
    reports.finish_report(report, AssertionError("wrong location"))
    saved = json.loads((tmp_path / "report.json").read_text())
    assert saved["status"] == "fail"
    assert saved["error"] == "AssertionError: wrong location"
    assert saved["artifact_errors"] == ["Screenshot timed out"]


def test_incomplete_evidence_cannot_pass(tmp_path):
    report = {"report_path": str(tmp_path / "report.json"), "stage": "journey",
              "artifact_errors": [], "provenance_errors": ["git unavailable"]}
    reports.finish_report(report)
    assert report["status"] == "fail"
    report["provenance_errors"] = []
    reports.finish_report(report)
    assert report["status"] == "pass"


def test_api_checks_cannot_certify_ui_or_promote_pointer_coverage(tmp_path):
    report = {"evidence": {name: {"status": "blocked"} for name in
                          ("hud_interaction", "pointer_hit_testing", "canvas_visual")}}
    with pytest.raises(ValueError, match="API"):
        reports.record_evidence(report, "hud_interaction", "pass", "API travel succeeded", driver="api")
    reports.record_evidence(report, "hud_interaction", "pass", "Clicked HUD travel", driver="playwright_mcp")
    assert report["evidence"]["pointer_hit_testing"]["status"] == "blocked"
    with pytest.raises(ValueError, match="inspection"):
        reports.record_evidence(report, "canvas_visual", "pass", "Looks correct", driver="playwright_mcp")


def test_failed_visual_evidence_prevents_overall_pass(tmp_path):
    report = {"report_path": str(tmp_path / "report.json"), "stage": "journey",
              "artifact_errors": [], "provenance_errors": [],
              "evidence": {"visual_inspection": {"status": "blocked"}}}
    reports.record_evidence(report, "visual_inspection", "fail", "Wrong room image", driver="playwright_mcp")
    reports.finish_report(report)
    assert report["status"] == "fail"
