"""Retain evaluator ID bindings and verification provenance without raw edits."""
from datetime import datetime, timezone
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, write

old = read_yaml(ROOT / "engine-backend/adventure/fixtures/development/blackmarsh_undercastle.yaml")
for n in range(1, 6):
    folder = BASE / f"run-{n:02d}"
    data = read_yaml(folder / "candidate.yaml")
    mappings = []
    for row in old["actions"]:
        if row.get("trigger", "player") != "player":
            continue
        found = [(i,a) for i,a in enumerate(data["actions"]) if a.get("trigger","player") == "player"
                 and a["location"] == row["location"] and a["label"] == row["label"]]
        if len(found) == 1:
            i, a = found[0]
            mappings.append({"driver_id":row["id"],"candidate_id":a["id"],"candidate_path":f"$.actions[{i}]",
                "location":a["location"],"reviewed_label":a["label"]["text_id"]})
    target = folder / "action-map.json"
    assert not target.exists()
    write(target, {"candidate_sha256_lf":sha(folder/"candidate.yaml"),
        "scope":"Test driver ID translation only; raw candidate is executed. Run04 map is static only because loading fails.",
        "actions":mappings,
        "routes":[{"candidate_path":f"$.routes[{i}]","id":r["id"],"start":r["start"],"end":r["end"]} for i,r in enumerate(data["routes"])],
        "encounter_variants":[{"candidate_path":f"$.encounters[{i}]","id":e["id"],"reward_event":e["reward_event"],"reward_variant":e["reward_variant"]} for i,e in enumerate(data["encounters"])]})

log = ROOT / "tmp/bm13-verify.log"
assert "Verification PASSED" in log.read_text(encoding="utf-8")
(BASE / "root-verify.log").write_text(log.read_text(encoding="utf-8"),encoding="utf-8",newline="\n")
write(BASE/"verification-record.json", {"recorded_at":datetime.now(timezone.utc).isoformat(),
    "base_commit":"99cd3ba0ec18e8545a11dc53a0b59eb385e55b33",
    "command":"uv run --project engine-backend --locked python scripts/verify.py",
    "exit_code":0,"log":"root-verify.log","log_sha256_lf":sha(BASE/"root-verify.log"),
    "backend_passed":1611,"backend_skipped":3,"images_decoded":842,
    "browser_scope":"No browser run requested by this command; no runtime/UI files changed. Hosted Verify has its own browser jobs. No BM14/BM15 visual or journey acceptance.",
    "bm12_followup":{"commit":"113353c6ce615a3dd2ee799d6b3dd38fb7dd2896","conclusion":"success","run_url":"https://github.com/s-lund/tactical-engine/actions/runs/36317085161"}})
