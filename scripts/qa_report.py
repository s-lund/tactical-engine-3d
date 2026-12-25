"""Durable, bounded QA evidence, including failures before a browser exists."""
import hashlib
import json
from pathlib import Path
import subprocess
import re


def new_report(root: Path, output: Path, port: int, case: str = "smoke") -> dict:
    if not re.fullmatch(r"[a-z0-9-]+", case):
        raise ValueError("Case name must contain only lowercase letters, digits and hyphens")
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": 1, "case": "mill-explore-travel", "fixture": "drowned_mill",
        "status": "blocked", "stage": "setup", "steps": [], "console_errors": [],
        "viewport": {"width": 1400, "height": 900},
        "camera": {"yaw": None, "zoom": None, "reason": "Exploration still; no combat camera in this case."},
        "seed": None, "seed_note": "No random checks in exploration travel; seeded combat fixtures remain pending.",
        "expected": {"mode": "explore", "location_name": "Mill Loft"}, "actual": None,
        "requests": [], "responses": [], "artifact_errors": [], "provenance_errors": [],
        "screenshot": None, "screenshot_target": str(output / f"qa-{port}-{case}.png"),
        "report_path": str(output / f"qa-{port}-{case}.json"),
        "evidence": {category: {"status": "blocked", "notes": "Not exercised in this run."}
                     for category in ("hud_interaction", "visual_inspection", "canvas_visual", "pointer_hit_testing")},
        "logs": [str(output / f"qa-{port}-{name}.log") for name in ("backend", "frontend")],
    }
    # Never leave yesterday's screenshot beside today's blocked case.
    Path(report["screenshot_target"]).unlink(missing_ok=True)
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE, timeout=20)
    try:
        report["revision"] = git("rev-parse", "HEAD").decode().strip()
        diff = output / f"qa-{port}-{case}-working-tree.diff"
        diff.write_bytes(git("diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD"))
        report["diff"] = str(diff)
        report["diff_sha256"] = hashlib.sha256(diff.read_bytes()).hexdigest()
        report["untracked"] = {}
        for name in git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"):
            if name and not name.startswith(("tmp/", ".playwright-mcp/")):
                path = root / name
                if path.is_file():
                    report["untracked"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
    except (OSError, subprocess.SubprocessError) as exc:
        report["provenance_errors"].append(str(exc))
    return report


def record_evidence(report: dict, category: str, status: str, notes: str, *, driver: str, inspected: bool = False) -> None:
    """An explicit operator record; setup/API checks never certify a UI action."""
    if category not in report["evidence"] or status not in {"pass", "fail", "blocked"} or not notes.strip():
        raise ValueError("Evidence needs a known category, pass/fail/blocked status and concrete notes")
    if status == "pass":
        if category in {"hud_interaction", "pointer_hit_testing"} and driver not in {"playwright_mcp", "playwright_python", "repo_fallback"}:
            raise ValueError("API setup/readback cannot certify UI interaction")
        if category in {"visual_inspection", "canvas_visual"} and (
                not inspected or not report.get("screenshot") or not Path(report["screenshot"]).is_file()):
            raise ValueError("Visual evidence needs an existing screenshot and explicit inspection")
    report["evidence"][category] = {"status": status, "notes": notes, "driver": driver}


def write_report(report: dict) -> None:
    path = Path(report["report_path"])
    pending = path.with_suffix(".json.tmp")
    pending.write_text(json.dumps(report, indent=2), encoding="utf-8")
    pending.replace(path)


def finish_report(report: dict, error: Exception | None = None) -> None:
    if error is not None:
        report["status"] = "blocked" if report["stage"] == "setup" else "fail"
        report["error"] = f"{type(error).__name__}: {error}"
    elif (report["artifact_errors"] or report["provenance_errors"]
          or any(item["status"] == "fail" for item in report.get("evidence", {}).values())):
        report["status"] = "fail"
    else:
        report["status"] = "pass"
    write_report(report)
