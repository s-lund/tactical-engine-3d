"""Evaluator-only mutations of valid candidates. Originals are never written."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(root / "engine-backend"))
from adventure.candidate import Candidate
from adventure.candidate_validation import validate_candidate
from adventure.text_assets import load_catalog, read_yaml

def check(payload):
    model = Candidate.model_validate(payload)
    validate_candidate(model, load_catalog(model.text_catalog))

for arg in sys.argv[1:]:
    folder = root / f"docs/adventures/blackmarsh/imports/v2/run-{int(arg):02d}"
    path = folder / "candidate.yaml"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    original = read_yaml(path)
    output = {"candidate_sha256_bytes": digest, "runtime_proven": False, "probes": []}
    try:
        check(original)
    except ValueError:
        output["status"] = "skipped_baseline_invalid; rejection would not isolate each mutation"
    else:
        mutations = {}
        changed = deepcopy(original)
        first_fixed = next(a for a in changed["actions"] if a["resolution"]["kind"] == "fixed")
        first_fixed["resolution"]["result"].setdefault("effects", []).append({"op": "grant_currncy", "gp": 50})
        mutations["unknown_operation"] = changed
        changed = deepcopy(original)
        changed["quests"][0]["giver"] = "missing.actor"
        mutations["missing_actor"] = changed
        changed = deepcopy(original)
        next(r for r in changed["rewards"] if r.get("quest"))["quest"] = "missing.quest"
        mutations["missing_quest"] = changed
        changed = deepcopy(original)
        changed["title"] = {"text_id": "missing.text"}
        mutations["missing_text"] = changed
        changed = deepcopy(original)
        changed["encounters"][0]["combatants"][0]["creature"] = {"kind": "srd", "srd_ref": "Bandit"}
        mutations["false_exact_bandit"] = changed
        changed = deepcopy(original)
        route = next(r for r in changed["routes"] if r["kind"] == "charter")
        def flags(condition):
            if condition["op"] == "flag":
                yield condition["flag"]
            for child in condition.get("conditions", []):
                yield from flags(child)
        declared_flags = list(flags(route["requires"]))
        assert len(declared_flags) == 1, "Charter gate needs explicit evaluator mapping"
        flag = declared_flags[0]
        moved = []
        for action in changed["actions"]:
            if action["resolution"]["kind"] != "fixed":
                continue
            effects = action["resolution"]["result"].get("effects", [])
            moved.extend(e for e in effects if e["op"] == "set_flag" and e["flag"] == flag)
            action["resolution"]["result"]["effects"] = [e for e in effects if not (e["op"] == "set_flag" and e["flag"] == flag)]
        observe = next(a for a in changed["actions"] if a["location"] == "loc.bm.landing"
                       and a["resolution"]["kind"] == "fixed"
                       and any(e["op"] == "learn" for e in a["resolution"]["result"].get("effects", [])))
        assert moved, "No charter unlock producer found; explicit mapping required"
        observe["resolution"]["result"]["effects"].extend(moved)
        mutations["charter_unlock_behind_its_own_route"] = changed
        for name, changed in mutations.items():
            try:
                check(changed)
            except ValueError as exc:
                output["probes"].append({"mutation": name, "rejected": True, "error": str(exc)})
            else:
                output["probes"].append({"mutation": name, "rejected": False})
        output["status"] = "pass" if all(p["rejected"] for p in output["probes"]) else "fail"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    target = folder / "negative-validation.json"
    assert not target.exists(), "Refusing to overwrite retained probe evidence"
    target.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(arg, output["status"])
