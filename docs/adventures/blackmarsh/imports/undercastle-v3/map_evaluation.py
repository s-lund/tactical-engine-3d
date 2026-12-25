"""Build evaluator-only exact-path worksheets; findings require manual review.

No candidate edits and no automatic semantic pass from mere path membership.
"""
import sys
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, walk, write

ORACLE_PATH = ROOT / "docs/adventures/blackmarsh/undercastle-expectations-v2.json"
ORACLE = read(ORACLE_PATH)
ORACLE_REF = {"path": ORACLE_PATH.relative_to(ROOT).as_posix(), "sha256_lf": sha(ORACLE_PATH)}

# Reviewed semantic scopes. Labels are approved catalog IDs, independent of the
# generator's action naming; entity IDs come from the frozen oracle inventory.
SCOPES = {
 1: ["bmu.ilvaren.no_letter", "quest.bmu.chart", "fact.bmu.admitted", "shop.bmu.dax", "loc.bmu.gate"],
 2: ["bmu.choice.request_recommendation", "bmu.choice.read_recommendation", "fact.bm.temple_recommendation", "document.bmu.recommendation", "quest.bm.survey"],
 3: ["bmu.choice.request_recommendation", "fact.bm.temple_recommendation", "quest.bm.survey"],
 4: ["bmu.choice.ask_further_work", "bmu.mara.no_recommendation", "bmu.ilvaren.no_letter", "quest.bm.survey"],
 5: ["bmu.choice.accept_commission", "bmu.ilvaren.offer", "bmu.choice.leave", "quest.bmu.chart", "quest.bmu.papers", "fact.bmu.admitted"],
 6: ["bmu.ilvaren.warning_novice", "bmu.ilvaren.accepted", "fact.bmu.admitted"],
 7: ["observation.bmu.stair", "loc.bmu.stair", "loc.bmu.ossuary", "encounter.bmu.ossuary"],
 8: ["bmu.choice.attack_ossuary", "encounter.bmu.ossuary", "reward.bmu.ossuary"],
 9: ["trap.bmu.statue", "loc.bmu.gallery", "loc.bmu.study"],
10: ["trap.bmu.statue", "bmu.choice.search_gallery", "bmu.choice.deface", "observation.bmu.gallery"],
11: ["trap.bmu.statue", "bmu.choice.wedge", "bmu.warning.statue_cross"],
12: ["trap.bmu.needle", "container.bmu.strongbox", "bmu.choice.pick_lock"],
13: ["trap.bmu.needle", "container.bmu.strongbox", "bmu.choice.disarm_needle", "bmu.choice.pick_lock"],
14: ["container.bmu.strongbox", "encounter.bmu.pens", "bmu.choice.force_box", "loc.bmu.pens"],
15: ["container.bmu.strongbox", "encounter.bmu.pens", "bmu.choice.force_box"],
16: ["cache.bmu.pens", "observation.bmu.pens"],
17: ["encounter.bmu.loyalists", "bmu.choice.let_leave", "bmu.chapel.after_departed", "reward.bmu.loyalists"],
18: ["encounter.bmu.loyalists", "bmu.choice.attack_loyalists", "bmu.chapel.after_combat", "reward.bmu.loyalists"],
19: ["quest.bmu.chart", "bmu.choice.report_full", "bmu.ilvaren.breach", "reward.bmu.chart", "fact.bmu.admitted"],
20: ["quest.bmu.chart", "bmu.choice.report_partial", "reward.bmu.chart", "fact.bmu.admitted"],
21: ["quest.bmu.chart", "bmu.choice.abandon", "quest.bmu.papers", "fact.bmu.admitted"],
22: ["quest.bmu.papers", "item.bmu.papers", "bmu.choice.take_papers", "bmu.choice.deliver_papers", "reward.bmu.papers"],
23: ["reward.bmu.chart", "reward.bmu.papers", "reward.bmu.ossuary", "reward.bmu.pens", "reward.bmu.loyalists", "container.bmu.strongbox"],
24: ["service.bmu.potions", "bmu.choice.buy_potion", "fact.bmu.admitted", "bmu.mara.potions"],
25: ["shop.bmu.dax", "bmu.wenna.quality", "bmu.wenna.buyback"],
26: ["$.accept_defeat", "$.encounters"],
27: ["$.extends", "$.id", "$.package_version", "$.campaign", "$.sources"],
}
FIXED_SCOPES = {
"currency_unit": ["$.rewards", "$.shops", "$.services", "$.containers"],
"entry_currency_grant": ["$.entry", "$.actions", "$.rewards"],
"recommendation_requires_survey": SCOPES[2],
"chart_full": ["bmu.choice.report_full", "reward.bmu.chart"],
"chart_partial": ["bmu.choice.report_partial", "reward.bmu.chart"],
"chart_abandoned": ["bmu.choice.abandon", "quest.bmu.chart"],
"papers_delivered": SCOPES[22],
"encounter_xp": ["reward.bmu.ossuary", "reward.bmu.pens", "reward.bmu.loyalists"],
"encounters": ["$.encounters"], "recoverable_gear": ["$.encounters"],
"statue": ["trap.bmu.statue", "bmu.choice.search_gallery", "bmu.choice.deface", "bmu.choice.wedge"],
"needle": ["trap.bmu.needle", "bmu.choice.search_box", "bmu.choice.disarm_needle"],
"strongbox": ["container.bmu.strongbox", "bmu.choice.pick_lock", "bmu.choice.force_box"],
"cache": ["cache.bmu.pens", "observation.bmu.pens"],
"potion_price_gp": ["service.bmu.potions"], "dax": ["shop.bmu.dax"],
"rest": ["$.locations"], "chart_room_minutes_first_time": [f"observation.bmu.{r}" for r in ("stair", "ossuary", "gallery", "study", "pens", "chapel")],
"accept_defeat": ["$.accept_defeat", "$.encounters"],
}


def worksheet(number):
    folder = BASE / f"run-{number:02d}"
    data = read_yaml(folder / "candidate.yaml")
    paths = dict(walk(data))
    def scope(tokens):
        result = []
        for token in tokens:
            if token.startswith("$."):
                if token in paths:
                    result.append(token)
                continue
            for field, rows in data.items():
                if not isinstance(rows, list):
                    continue
                for i, row in enumerate(rows):
                    # Reference selection retrieves the complete entity so guards,
                    # effects and post-commit message ordering remain reviewable.
                    if any(value == token for _, value in walk(row) if isinstance(value, str)):
                        result.append(f"$.{field}[{i}]")
        return sorted(set(result))
    def pending(expected, selected):
        return {"expected": expected, "candidate_paths": selected,
                "observed": {p: paths[p] for p in selected}, "status": "pending", "reason": None}
    inventory = {}
    for key, expected in ORACLE["inventory"].items():
        if key in {"campaign", "package", "entry"}:
            inventory[key] = pending(expected, ["$.id" if key == "package" else f"$.{key}"])
        else:
            inventory[key] = {"expected": expected, "members": {}}
            for identity in expected:
                declarations = [p for p, v in paths.items() if isinstance(v, dict) and v.get("id") == identity]
                declarations += [p for p, v in paths.items() if isinstance(v, str) and v == identity and ".sites[" in p and p.startswith("$.extends")]
                # Action IDs may legitimately differ; request recommendation is
                # identified by its published choice label, with alias recorded.
                if not declarations and identity == "action.bmu.request_recommendation":
                    declarations = [p for p in scope(["bmu.choice.request_recommendation"]) if p.startswith("$.actions[")]
                inventory[key]["members"][identity] = pending(identity, declarations)
    edges = []
    for edge in ORACLE["edges"]:
        selected = [f"$.routes[{i}]" for i, r in enumerate(data.get("routes", [])) if {r.get("start"), r.get("end")} == set(edge["pair"])]
        edges.append(pending(edge, selected))
    cases = []
    for case in ORACLE["cases"]:
        number_case = int(case["id"][-2:])
        selected = scope(SCOPES[number_case])
        cases.append({**case, "candidate_paths": selected,
                      "authoring_result": "pending", "reason": None,
                      "runtime_proven": False, "route_evidence": []})
    result = {"oracle": ORACLE_REF, "candidate": (folder / "candidate.yaml").relative_to(ROOT).as_posix(),
              "candidate_sha256_lf": sha(folder / "candidate.yaml"), "cli": read(folder / "validation.json"),
              "inventory_paths": inventory, "edges": edges,
              "fixed_values": {key: pending(value, scope(FIXED_SCOPES[key])) for key, value in ORACLE["fixed_values"].items()},
              "forbidden_inferences": {"expected_absent": ORACLE["forbidden_inferences"], "status": "pending", "review": None},
              "cases": cases, "verdict": "pending_manual_review"}
    assert not (folder / "evaluation.json").exists()
    write(folder / "evaluation.json", result)
    print(number, "mapped", len(cases), "cases; manual findings pending")


if __name__ == "__main__":
    if sys.argv[1:] == ["--template"]:
        template = {"kind": "evaluator-only worksheet; never generator input", "oracle": ORACLE_REF,
                    "inventory": ORACLE["inventory"], "edges": ORACLE["edges"], "fixed_values": ORACLE["fixed_values"],
                    "cases": [{**c, "authoring_result": "pending", "candidate_paths": [], "runtime_proven": False} for c in ORACLE["cases"]]}
        assert not (BASE / "evaluation-template.json").exists()
        write(BASE / "evaluation-template.json", template)
    else:
        for arg in sys.argv[1:]:
            worksheet(int(arg))
