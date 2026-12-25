"""Retain raw candidate validation and a read-only inspection index. No repairs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

root = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(root / "engine-backend"))
from adventure.text_assets import read_yaml

def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()

def walk(value, path="$"):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, f"{path}[{i}]")

for arg in sys.argv[1:]:
    n = int(arg)
    folder = root / f"docs/adventures/blackmarsh/imports/v2/run-{n:02d}"
    candidate = folder / "candidate.yaml"
    record_path = folder / "record.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert candidate.is_file() and (folder / "generation-report.md").is_file()
    assert record["candidate_sha256_lf"] is None, "Raw evidence already retained; do not overwrite"
    record["candidate_sha256_lf"] = digest(candidate)
    record["candidate_sha256_bytes"] = hashlib.sha256(candidate.read_bytes()).hexdigest()
    record["generation_report_sha256_lf"] = digest(folder / "generation-report.md")
    record["output_retained_at"] = datetime.now(timezone.utc).isoformat()
    command = [sys.executable, str(root / "scripts/adventure_candidates.py"), "validate", str(candidate),
               "--input-freeze", str(root / "docs/adventures/blackmarsh/opening-freeze.json"),
               "--contract-freeze", str(root / "docs/adventures/blackmarsh/imports/v2/procedure-freeze.json")]
    checked = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60)
    validation = {"command": command, "exit_code": checked.returncode,
                  "stdout": checked.stdout, "stderr": checked.stderr}
    (folder / "validation.json").write_text(json.dumps(validation, indent=2) + "\n", encoding="utf-8", newline="\n")
    record["status"] = "raw_output_retained_pending_semantic_review"
    record["validator_exit_code"] = checked.returncode
    record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    try:
        data = read_yaml(candidate)
        index = {"declared_ids": {}, "text_references": {}, "actions": [], "routes": [], "tables": {}}
        for path, value in walk(data):
            if isinstance(value, dict) and "id" in value:
                index["declared_ids"].setdefault(value["id"], []).append(path)
            if isinstance(value, dict) and "text_id" in value:
                index["text_references"].setdefault(value["text_id"], []).append(path)
        for field in ("actions", "routes"):
            for i, row in enumerate(data.get(field, [])):
                index[field].append({"path": f"$.{field}[{i}]", **row})
        for field in ("sites", "locations", "actors", "quests", "facts", "flags", "items", "item_sources",
                      "caches", "rewards", "encounters", "scenes", "obstacles", "documents", "assets"):
            index["tables"][field] = [{"path": f"$.{field}[{i}]", **row} for i, row in enumerate(data.get(field, []))]
        catalog = read_yaml(root / "content/text/blackmarsh_opening.yaml")
        index["unused_reviewed_text"] = sorted({a["id"] for a in catalog["assets"]} - set(index["text_references"]))
        (folder / "inspection.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"Run {n:02d}: CLI {checked.returncode}; {len(data.get('actions', []))} actions; {len(index['unused_reviewed_text'])} unreferenced text assets")
    except ValueError as exc:
        print(f"Run {n:02d}: unreadable YAML: {exc}")
    assert digest(candidate) == record["candidate_sha256_lf"], "Inspection changed raw candidate"
