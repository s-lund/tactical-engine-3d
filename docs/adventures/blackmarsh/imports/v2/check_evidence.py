"""Check retained revision-2 evidence integrity; this does not evaluate gameplay.

Use --inputs-only before generation/review is complete. The complete check
requires five retained outputs, CLI results and mapped semantic reviews. It
does not reinterpret a failing candidate as a passing one.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "engine-backend"))
from adventure.text_assets import read_yaml


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def walk(value, path="$"):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, f"{path}[{i}]")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--inputs-only", action="store_true")
args = parser.parse_args()
packet = BASE / "packet"
manifest = read(packet / "manifest.json")
expected = {r["path"] for r in manifest["files"]}
actual = {p.relative_to(packet).as_posix() for p in packet.rglob("*") if p.is_file()}
assert len(expected) == 7 and actual == expected | {"manifest.json"}
for row in manifest["files"]:
    assert sha(packet / row["path"]) == sha(ROOT / row["path"]) == row["sha256_lf"]
for row in read(BASE / "procedure-freeze.json")["files"]:
    assert sha(ROOT / row["path"]) == row["sha256_lf"]
template = read(BASE / "evaluation-template.json")
assert sha(ROOT / template["oracle"]["path"]) == template["oracle"]["sha256_lf"]
expected_cases = {c["id"] for c in template["cases"]}
assert len(expected_cases) == 22
assert all(c["authoring_result"] == "pending" for c in template["cases"])
verdicts = []
for n in range(1, 6):
    folder = BASE / f"run-{n:02d}"
    record = read(folder / "record.json")
    assert sha(folder / "prompt.md") == record["prompt_sha256_lf"]
    assert sha(packet / "manifest.json") == record["packet_manifest_sha256_lf"]
    assert sha(BASE / "procedure-freeze.json") == record["procedure_freeze_sha256_lf"]
    launch = read(folder / "launch.json")
    assert launch["fork_turns"] == "none" and "model" not in launch and "reasoning_effort" not in launch
    if args.inputs_only:
        continue
    assert record["agent_task"] == "/root/" + launch["task_name"]
    assert sha(folder / "candidate.yaml") == record["candidate_sha256_lf"]
    assert hashlib.sha256((folder / "candidate.yaml").read_bytes()).hexdigest() == record["candidate_sha256_bytes"]
    assert sha(folder / "generation-report.md") == record["generation_report_sha256_lf"]
    review = read(folder / "evaluation.json")
    cli = read(folder / "validation.json")
    assert review["cli"] == cli and record["validator_exit_code"] == cli["exit_code"]
    assert review["candidate_sha256_lf"] == record["candidate_sha256_lf"]
    assert review["oracle"] == template["oracle"]
    assert len(review["cases"]) == 22 and {c["id"] for c in review["cases"]} == expected_cases
    paths = set(dict(walk(read_yaml(folder / "candidate.yaml"))))
    groups = list(review["inventory_paths"].values()) + review["edges"] + list(review["fixed_values"].values()) + review["cases"]
    for row in groups:
        assert row["candidate_paths"] and all(p in paths for p in row["candidate_paths"])
        assert row.get("status", row.get("authoring_result")) != "pending"
    assert all(c["runtime_proven"] is False for c in review["cases"])
    negative = read(folder / "negative-validation.json")
    assert negative["candidate_sha256_bytes"] == record["candidate_sha256_bytes"]
    if cli["exit_code"] == 0:
        assert negative["status"] == "pass" and len(negative["probes"]) == 6
        assert all(p["rejected"] for p in negative["probes"])
    else:
        assert negative["status"].startswith("skipped_baseline_invalid")
    verdicts.append(review["verdict"])

print("PASS: seven frozen inputs, procedure/validator freeze, unchanged oracle and five prompt/launch records")
if not args.inputs_only:
    print("PASS: five unchanged raw outputs/reports, 110 mapped cases and retained CLI/probe evidence; no runtime proof")
    print("Retained review verdicts:", verdicts)
