"""Six BM13 evaluator mutations per raw candidate; never repair the baseline."""
from copy import deepcopy
import hashlib
import sys
from evaluate_raw import BASE, ROOT, read, write

sys.path.insert(0, str(ROOT / "engine-backend"))
from adventure.candidate_v2 import Candidate
from adventure.candidate_v2_validation import validate_candidate_v2
from adventure.composition import Package, compose
from adventure.text_assets import load_catalog, read_yaml
from campaign_packages import primary_package


def check(payload):
    model = Candidate.model_validate(payload)
    catalog = load_catalog(model.text_catalog)
    validate_candidate_v2(model, catalog)
    compose([primary_package(), Package.of(model, catalog)])


def mutations(original):
    changed = deepcopy(original)
    first = next(a for a in changed["actions"] if a["resolution"]["kind"] == "fixed")
    first["resolution"]["result"].setdefault("effects", []).append({"op": "grant_currncy", "gp": 50})
    yield "unknown_operation", changed, "Unknown effect discriminator grant_currncy"
    changed = deepcopy(original)
    first = next(a for a in changed["actions"] if a["resolution"]["kind"] == "fixed")
    first["resolution"]["result"].setdefault("effects", []).append(
        {"op": "transition_quest", "quest": "quest.bm.survey", "from_states": ["active"], "to_state": "full"})
    yield "cross_package_write", changed, "Imported opening quest is read-only"
    changed = deepcopy(original)
    changed["extends"][0]["sites"].append("site.bm.nonexistent")
    yield "unknown_extension_target", changed, "Composition must reject undeclared opening site"
    changed = deepcopy(original)
    changed["traps"][0]["save"]["dc"] = 13
    yield "wrong_srd_trap_value", changed, "Save DC disagrees with exact reviewed SRD trap"
    changed = deepcopy(original)
    changed["shops"][0]["stock"].append({"item": "holy_symbol"})
    yield "unpriced_shop_item", changed, "Holy Symbol has no single supported SRD price"
    changed = deepcopy(original)
    changed["encounters"][0]["combatants"][0]["creature"] = {"kind": "srd", "srd_ref": "Specter"}
    yield "creature_without_exact_stat_block", changed, "Specter has no implemented exact SRD block"


for arg in sys.argv[1:]:
    folder = BASE / f"run-{int(arg):02d}"
    path = folder / "candidate.yaml"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    original = read_yaml(path)
    output = {"candidate_sha256_bytes": digest, "probes": []}
    try:
        check(original)
    except ValueError as exc:
        baseline = str(exc)
    else:
        baseline = None
    output["baseline_error"] = baseline
    for name, changed, expected in mutations(original):
        try:
            check(changed)
        except ValueError as exc:
            output["probes"].append({"mutation": name, "expected": expected, "rejected": True,
                                     "error": str(exc), "isolated_rejection": baseline is None})
        else:
            output["probes"].append({"mutation": name, "expected": expected, "rejected": False,
                                     "isolated_rejection": False})
    output["status"] = ("baseline_invalid_not_isolated" if baseline else
                        "pass" if all(p["rejected"] for p in output["probes"]) else "fail")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    assert not (folder / "negative-validation.json").exists()
    write(folder / "negative-validation.json", output)
    print(arg, output["status"])
