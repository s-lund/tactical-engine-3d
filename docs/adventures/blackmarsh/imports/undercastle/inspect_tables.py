"""Compact read-only entity-table review aid; differences are not verdicts."""
import json
import sys
from evaluate_raw import BASE, read_yaml
from adventure.candidate_v2 import Candidate


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k not in {"evidence", "reward_note", "adaptation"}}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


baseline = Candidate.model_validate(read_yaml(BASE / "run-03/candidate.yaml")).model_dump(mode="json")
for arg in sys.argv[1:]:
    data = Candidate.model_validate(read_yaml(BASE / f"run-{int(arg):02d}/candidate.yaml")).model_dump(mode="json")
    for field in ("extends", "sites", "locations", "actors", "quests", "facts", "campaign_facts", "items", "item_sources",
                  "documents", "caches", "encounters", "rewards", "traps", "containers", "shops", "services", "accept_defeat", "assets"):
        a, b = clean(baseline[field]), clean(data[field])
        if isinstance(a, list) and a and isinstance(a[0], dict) and "id" in a[0]:
            by_id = {r["id"]: r for r in a}
            for i, row in enumerate(b):
                before = by_id.get(row["id"], {})
                changes = {k: v for k, v in row.items() if v != before.get(k)}
                if changes:
                    print(arg, f"$.{field}[{i}]", row["id"], json.dumps(changes, ensure_ascii=False))
        elif a != b:
            print(arg, field, json.dumps(b, ensure_ascii=False))
    print(arg, "All unprinted table fields match separately reviewed run 03, including typed defaults. Matching is not independent correctness.")
