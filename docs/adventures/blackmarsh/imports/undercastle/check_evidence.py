"""Check BM13 retained evidence integrity, including failures; no acceptance claim."""
import hashlib
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, walk

packet = BASE / "packet"
manifest = read(packet / "manifest.json")
expected = {r["path"] for r in manifest["files"]}
actual = {p.relative_to(packet).as_posix() for p in packet.rglob("*") if p.is_file()}
assert len(expected) == 9 and actual == expected | {"manifest.json"}
for row in manifest["files"]:
    assert sha(packet/row["path"]) == sha(ROOT/row["path"]) == row["sha256_lf"]
for freeze in (BASE/"procedure-freeze.json", ROOT/"docs/adventures/blackmarsh/candidate-contract-v2-freeze.json"):
    for row in read(freeze)["files"]:
        assert sha(ROOT/row["path"]) == row["sha256_lf"], row["path"]
freeze = read(ROOT/"docs/adventures/blackmarsh/undercastle-freeze.json")
for row in [*freeze["generation_inputs"],freeze["withheld_oracle"]]:
    assert sha(ROOT/row["path"]) == row["sha256_lf"]
template = read(BASE/"evaluation-template.json")
assert sha(ROOT/template["oracle"]["path"]) == template["oracle"]["sha256_lf"]
oracle = read(ROOT/template["oracle"]["path"])
assert len(template["cases"]) == 27
probes = isolated = passed = failed = supplemental_passed = supplemental_failed = 0
for n in range(1,6):
    folder = BASE/f"run-{n:02d}"
    record = read(folder/"record.json")
    assert sha(folder/"candidate.yaml") == record["candidate_sha256_lf"]
    assert hashlib.sha256((folder/"candidate.yaml").read_bytes()).hexdigest() == record["candidate_sha256_bytes"]
    assert sha(folder/"generation-report.md") == record["generation_report_sha256_lf"]
    assert sha(folder/"prompt.md") == record["prompt_sha256_lf"]
    assert sha(packet/"manifest.json") == record["packet_manifest_sha256_lf"]
    assert sha(BASE/"procedure-freeze.json") == record["procedure_freeze_sha256_lf"]
    launch = read(folder/"launch.json")
    assert launch["fork_turns"] == "none" and "model" not in launch and "reasoning_effort" not in launch
    assert record["agent_task"] == "/root/" + launch["task_name"]
    data = read_yaml(folder/"candidate.yaml")
    paths = dict(walk(data))
    review = read(folder/"evaluation.json")
    cli = read(folder/"validation.json")
    assert review["cli"] == cli and cli["exit_code"] == record["validator_exit_code"]
    assert review["candidate_sha256_lf"] == record["candidate_sha256_lf"]
    assert review["oracle"] == template["oracle"] and review["verdict"] == "not_accepted"
    assert {c["id"] for c in review["cases"]} == {c["id"] for c in oracle["cases"]}
    assert len(review["edges"]) == len(oracle["edges"]) == 8
    assert set(review["fixed_values"]) == set(oracle["fixed_values"])
    groups = review["edges"] + list(review["fixed_values"].values()) + review["cases"]
    for group in review["inventory_paths"].values():
        groups.extend(group.get("members",{"scalar":group}).values())
    for group in groups:
        assert group["candidate_paths"] and all(p in paths for p in group["candidate_paths"])
        assert group.get("status",group.get("authoring_result")) != "pending"
    for group in review["fixed_values"].values():
        assert group["oracle_leaf_mapping"]
        assert all(p in paths and paths[p] == v for p,v in group["exact_leaf_values"].items())
    negative = read(folder/"negative-validation.json")
    assert len(negative["probes"]) == 6
    assert negative["candidate_sha256_bytes"] == record["candidate_sha256_bytes"]
    probes += len(negative["probes"])
    isolated += sum(p["isolated_rejection"] for p in negative["probes"])
    assert all(p["rejected"] for p in negative["probes"])
    assert all(p["isolated_rejection"] == (n != 4) for p in negative["probes"])
    for filename, count in (("routes.json",50),("supplemental-routes.json",8)):
        result = read(folder/filename)
        assert result["candidate_sha256_bytes"] == record["candidate_sha256_bytes"]
        assert len(result["cases"]) == count
        assert result["passed"] + result["failed"] + result["skipped"] == count
        if filename == "routes.json": passed += result["passed"]; failed += result["failed"]
        else: supplemental_passed += result["passed"]; supplemental_failed += result["failed"]
    mapping = read(folder/"action-map.json")
    for action in mapping["actions"]:
        assert paths[action["candidate_path"]]["id"] == action["candidate_id"]
    for case in review["cases"]:
        for evidence in case["route_evidence"]:
            assert any(c["name"] == evidence["test"] and c["status"] == evidence["status"]
                       for c in read(folder/evidence["file"])["cases"])
assert (BASE/"independent-review.md").is_file()
independent = read(BASE/"review-launch.json")
assert independent["fork_turns"] == "none"
assert sha(BASE/"independent-review.md") == independent["report_sha256_lf"]
for item in independent["primary_evaluations"]:
    assert sha(BASE/item["path"]) == item["sha256_lf"]
verification = read(BASE/"verification-record.json")
assert sha(BASE/verification["log"]) == verification["log_sha256_lf"]
print("PASS evidence integrity: nine frozen packet files; content/oracle/contract/procedure unchanged; five raw outputs/reports; 135 mapped cases.")
print(f"Retained negative attempts: {probes}; isolated rejections: {isolated}; baseline-invalid: {probes-isolated}.")
print(f"Retained BM12 routes: {passed} pass/{failed} failure-or-error; supplementary: {supplemental_passed} pass/{supplemental_failed} failure-or-error.")
print("Five not_accepted verdicts preserved. Evidence-integrity PASS is not BM13 acceptance.")
