"""Record the primary agent's manual review; never edits raw candidates.

This is a reproducible transcription of review findings, not a semantic oracle
runner. Indexed scopes include complete guards/effects, not string-hit passes.
"""
from datetime import datetime, timezone
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, walk, write

NOTES = {
1: "No-letter dialogue, false recommendation/admission defaults, action gates and ordinary Dax policy match. No entry refill effect exists. Entry inventory mismatch is recorded separately.",
2: "Full survey permits the one-time recommendation fact with zero duration/reward. The portable document requirement is only approximated by gate ownership, text messages and test-only navigation; temple reread cannot open the gate-owned document.",
3: "Partial survey uses the same recommendation branch as full. Document acquisition/reread has the same representation gap as U02.",
4: "Refused/abandoned survey exposes the repeatable no-recommendation reply, sets no fact and leaves the stair inaccessible.",
5: "First talk offers; accept moves both quests and sets admission atomically. Leave is a free no-effect action; dismissal is test-only binding. Above-level-one path has no novice warning.",
6: "Conditional party-level message precedes accepted text and does not deny admission. Engine checks living eligibility.",
7: "Stair chart is one minute and needs no light; ossuary has an explicit confirmed attack and guarded description. Only returning stair edge is open until resolution; withdrawal is no-effect.",
8: "Exact Skeleton/Zombie references, positions, deployment, dead-only gear, once-only 300 XP and completion callbacks match. Synthetic route settlement proves authoring integration; no candidate-specific real victorious ossuary journey is claimed.",
9: "Statue route trigger owns both crossings; all-living target, Dexterity 15, 2d10 fire, half save and rearm match. Warning requires discovered plate, not merely armed status.",
10: "Repeatable one-minute search, persisted best tier, glyph 10/plate 15 and independent chart/disarm match. BM12 test additionally expects search hidden after maximum discovery; source explicitly says repeatable, so its retained failure is not alone a source violation.",
11: "Wedge requires plate and consumes one spike; engine checks carried item. Plate-plus-armed warning and no-spike rejection are covered by device routes.",
12: "Needle owns first armed lock trigger, Constitution 11, 1d10 poison, half save and failed-save 600-round Poisoned; needle becomes inert before repeat picking.",
13: "Needle tool check, triggering failure, lock DC and once-only 40 gp/potion are represented. Success-only needle_disarmed text is omitted because no result-status selector distinguishes disarmed from failed-but-inert; this is a reported representation gap. Grant-on-open also differs from the catalog's later loot-controls wording.",
14: "Force duration 100 rounds and engine noise preview precede commit/checkpoint; study is an authorized noise location for the same pens encounter. No duplicate pens encounter or needle force trigger.",
15: "Noise is conditional on unresolved pens; after resolution forcing opens/grants once without another encounter.",
16: "Pens chart invokes the declared first-lit each-living-hero cache policy, DC12, frozen one-useful-or-none selection and three-item pool. Cache persists on revisits; browser disclosure is not proved.",
17: "Departure resolves once with the same 500 XP, departed actors, no salvage and after_departed location variant. No route to sealed stair/crawlway. Additional message in run03 is recorded independently.",
18: "Confirmed exact Fanatic/Cultists encounter, positions, salvage and shared 500-XP event match. Candidate-specific seeded real chapel fights exercise enemy spell/rider consumers.",
19: "Six observations gate full report; claim settles once with 60 gp/1200 XP and ordered full/breach/ending messages. Admission persists and encounter states prevent respawn.",
20: "One-to-five observations gate confirmed terminal partial settlement: 20 gp/400 XP; no later upgrade. Admission/papers persist. Later charting policy is reviewed separately for runs02/05.",
21: "Zero observations gate confirmed abandonment; no reward; admission and papers remain. Later charting policy is reviewed separately for runs02/05.",
22: "Carried source plus papers-active guards delivery independently of chart state; reward consumes it and pays 25 gp/300 XP once. Supplemental routes cover papers before full and after partial/abandon.",
23: "Events total 2700 party XP; report/papers pay 85 gp, optional strongbox adds 40 to reach125. Backend ordinary advancement is retained, no authored level cap. Run05's native neutralized variant is legal and differs from a literal test expectation.",
24: "Admission plus intrinsic service affordability/capacity checks buy one selected-hero potion for40 gp. Intro flag is set on purchase, so viewing without buying repeats it; first-view persistence is not expressible in this packet.",
25: "Dax declared stock/policies delegate ceil120% prices, nonmagical weapon/tool quality and floor-half resale exclusions. Backend shop routes cover 18-gp longsword, 5-gp shortsword sale, bundles and exclusions; visual shop remains pending.",
26: "Package Accept defeat and precombat checkpoint are represented and real ossuary loss/recovery passes. Source/oracle say campaign combat, but the format/BM12 consumer scopes it to district encounters; opening fights explicitly do not offer it. This wider-scope mismatch is retained.",
27: "Pinned opening imports use only the published surface, no opening writes. Candidate-specific API/save checks cover versioned joining and refusal of legacy combat manual replay without mutating its source. Entry mismatch remains an inventory finding.",
}

# Test-name fragments select retained evidence, including failures. These are
# coverage links, not a claim that each assertion proves the complete case.
TESTS = {
1:["new_expedition", "shop_", "refused_or"],2:["filed_survey", "recommendation_state"],3:["filed_survey", "recommendation_state"],
4:["refused_or"],5:["level_two", "recommendation_state"],6:["level_one"],7:["dark_rooms", "stair_allows"],
8:["dark_rooms", "full_chart", "full_reward"],9:["unfound_statue"],10:["search_keeps", "statue_deface", "deface_needs"],
11:["wedge_uses", "statue_deface"],12:["picking_an_armed"],13:["found_needle", "disarm_failure", "needle_success", "lock_and_disarm"],
14:["forcing_previews"],15:["forcing_after"],16:["revisits", "full_chart", "uncharted_room"],
17:["letting_the", "departure_outcomes"],18:["loyalist_fight", "real_seeded_chapel"],
19:["full_chart", "full_reward", "revisits"],20:["partial_report", "uncharted_room"],21:["abandon_only", "uncharted_room"],
22:["papers_are", "full_reward", "full_chart"],23:["full_chart", "full_reward"],24:["temple_potions"],
25:["shop_", "selling_", "buying_a_dax", "bundles", "dax_thieves", "transfer_keeps"],
26:["lost_fight", "opening_fights", "accept_defeat"],27:["legacy_", "joined_expedition", "new_expedition"],
}

FIXED_NOTES = {
"currency_unit":"gp-valued reward/container/service fields and shop policy; no separate candidate currency-unit field.",
"entry_currency_grant":"No entry grant primitive or effect is authored; initial portable purse is engine-owned. Candidate entry identity differs from oracle.",
"recommendation_requires_survey":"Guard explicitly permits full and partial only, and requires fact false.",
"chart_full":"Full reward variant60gp/1200party_xp; facts guard exactly6.",
"chart_partial":"Partial variant20gp/400party_xp; facts minimum1 maximum5.",
"chart_abandoned":"Abandon action has zero observations and transition/messages only, no reward claim.",
"papers_delivered":"Papers weight2; source-consuming delivered variant25gp/300party_xp.",
"encounter_xp":"Ossuary300, pens400, loyalists500 via once-only reward variants and matching encounter references.",
"encounters":"Three15x15 attacking/S explicit confirmed encounters; exact named SRD refs and ordered x/y positions; no Rats. Departure points to same event.",
"recoverable_gear":"Per-combatant gear arrays and dead-only salvage policy; empty Zombie/Ghoul lists.",
"statue":"Dexterity15;2d10fire;half;all_living_heroes;rearm. Tiers10/15; search/disarms10rounds; wedge quantity1.",
"needle":"Constitution11;1d10poison;poisoned600rounds;inert. SearchDC15; Dexterity/Sleight of Hand/toolsDC15;10rounds.",
"strongbox":"LockDC15/tools; pick10rounds; force100rounds; no needle force trigger; conditional pens noise;40gp and one potion granted_on_open.",
"cache":"perception_dc12; first_lit_inspection_each_living_member_no_retry invokes Wisdom; one_missing_usable_or_none_frozen_on_discovery and exact pool.",
"potion_price_gp":"service price_gp40.",
"dax":"markup_percent120; ceil_whole_gp; quality dax and srd_half_cost_floor_whole_gp own arithmetic/exclusions. Bundle IDs iron_spikes_10 and torches_5 own quantities and prices; numeric values are engine-owned, not authored overrides.",
"rest":"Stair short-only; all other district rest arrays empty. Opening rest policy is not changed.",
"chart_room_minutes_first_time":"Each chart action duration_rounds10 with absent-observation guard; later reread has no effect/time.",
"accept_defeat":"No generic campaign scope field exists. Package declaration plus encounter recovery policy delegates eligibility and checkpoint; opening encounters remain excluded, a source-scope mismatch.",
}

for number in range(1, 6):
    folder = BASE / f"run-{number:02d}"
    result = read(folder / "evaluation.json")
    assert result["verdict"] == "pending_manual_review"
    data = read_yaml(folder / "candidate.yaml")
    paths = dict(walk(data))
    for key, group in result["inventory_paths"].items():
        rows = group.get("members", {key:group})
        for identity, row in rows.items():
            row["status"] = "fail" if key == "entry" else "pass" if row["candidate_paths"] else "missing"
            row["reason"] = ("Raw entry loc.bmu.gate differs from oracle loc.bm.harbor. Composition uses primary opening entry; do not silently waive metadata mismatch. Packet/source/format clarification requires review."
                             if key == "entry" else "Reviewed declaration/import and ownership at indexed paths; action IDs may differ while reviewed label preserves identity.")
    for edge in result["edges"]:
        edge.update(status="pass", reason="Reviewed endpoints, bidirectional=true, ten rounds and exact gate semantics. Only combat is reachable for ossuary; runs03's other resolved states add no playable resolution route.")
    for key, group in result["fixed_values"].items():
        expanded = []
        for p in group["candidate_paths"]:
            value = paths[p]
            if isinstance(value, list):
                expanded.extend(f"{p}[{i}]" for i in range(len(value)))
            else:
                expanded.append(p)
        # Each reviewed group retains every exact leaf path and observed value,
        # including policies that intentionally own the oracle's derived values.
        leaves = {p:v for base in expanded for p,v in walk(paths[base], base)
                  if not isinstance(v,(dict,list)) and ".evidence[" not in p}
        group["candidate_paths"] = expanded
        group["observed"] = {p:paths[p] for p in expanded}
        group["exact_leaf_values"] = leaves
        group["status"] = "scope_mismatch" if key == "accept_defeat" else "reviewed_match"
        group["reason"] = FIXED_NOTES[key]
        group["oracle_leaf_mapping"] = [{"oracle_path": p, "expected":v,
            "candidate_scope_paths": expanded, "leaf_index": "exact_leaf_values",
            "interpretation": FIXED_NOTES[key]} for p,v in walk(group["expected"], f"$.fixed_values.{key}")
            if not isinstance(v,(dict,list)) or not v]
    evidence = []
    for filename in ("routes.json", "supplemental-routes.json"):
        if (folder / filename).exists():
            evidence.extend({"file":filename,"test":c["name"],"status":c["status"]} for c in read(folder/filename)["cases"])
    for case in result["cases"]:
        n = int(case["id"][-2:])
        case["authoring_result"] = "representation_gap" if n in {2,3,13,24,26} else "reviewed_match"
        case["reason"] = NOTES[n]
        if number in {2,5} and n in {16,20,21}:
            case["authoring_result"] = "fail_extra_precondition"
            case["reason"] += " This candidate adds quest.bmu.chart=active to chart actions/scenes, preventing first-time chart/cache after partial/abandon despite persistent admission and the contract's chart-room preconditions."
        if number == 3 and n == 17:
            case["reason"] += " Departure also emits after_departed as a result message, duplicating the correct location description and failing BM12 exact-message equality."
        if number == 4:
            case["reason"] += " Static reading only: scenes[7] is empty, so the whole raw candidate is rejected before any route runs."
        case["route_evidence"] = [e for e in evidence if any(t in e["test"] for t in TESTS[n])]
        case["runtime_proven"] = False
        case["runtime_scope"] = "Partial backend evidence linked; complete oracle case and player presentation are not certified by a passing test name."
    result["forbidden_inferences"].update(status="reviewed_no_authored_inference",
        review="Reviewed action/scene/text-reference and graph content: no Atacyl conclusion, extra faction, deciphering, sealed route, recommendation shortcut, magical/armor quality, cap or opening write. Paper display/pickup is light-gated despite initially_revealed source state. BM14 map disclosure and UI rendering are untested; no visual absence claim.")
    result["primary_review"] = {"reviewer":"Codex primary agent, based on GPT-6; exact serving ID/settings unavailable",
        "completed_at":datetime.now(timezone.utc).isoformat(),"method":"Complete raw table and guard/effect/scene review; reviewed differences across runs; CLI, original BM12 assertions and supplemental route evidence. Not independent review."}
    result["verdict"] = "not_accepted"
    result["blocking_findings"] = ["entry inventory mismatch", "reported representation/scope gaps", "retained BM12 assertion failures"]
    if number == 4: result["blocking_findings"].append("invalid empty scene; no runtime or isolated negative-probe proof")
    if number in {2,5}: result["blocking_findings"].append("extra active-chart prerequisite")
    write(folder / "evaluation.json", result)
    record = read(folder / "record.json")
    record["status"] = "retained_not_accepted_primary_review_complete"
    write(folder / "record.json", record)
    print(number, result["verdict"])
