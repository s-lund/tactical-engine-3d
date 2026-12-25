"""Hand-authored contract probes, NOT independent imports or a Blackmarsh golden.

Variant provenance: SRD 5.2 Monsters → Bandits and Equipment → Weapons,
rules/SRD_CC_v5.2.pdf; see NOTICE. No actual combat/rules resolver runs here.
"""
from copy import deepcopy
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from adventure.candidate import Candidate
from adventure.candidate_validation import CandidateError, validate_candidate
from adventure.loader import load_candidate, load_drowned_mill, load_hollowbeck, load_ir
from adventure.text_assets import TextCatalog


def text(key="label"):
    return {"text_id": key}


def entity(key, **fields):
    return {"id": key, "evidence": [{"source": "input", "anchor": "hand-authored probe",
                                    "derivation": "authored"}], **fields}


def always():
    return {"op": "always"}


def action(key, effects, *, where="hub", requires=None, **fields):
    return entity(key, location=where, label=text(), requires=requires or always(),
                  duration_rounds=0, resolution={"kind": "fixed", "result": {"effects": effects}}, **fields)


def transition(quest, start, end):
    return {"op": "transition_quest", "quest": quest, "from_states": [start], "to_state": end}


def catalog():
    data = {"schema_version": 1, "id": "probe", "source_locale": "en", "assets": [
        {"id": key, "kind": kind, "text": f"Test {key}.", "context": "Ephemeral validator probe.",
         "source": "Hand-authored test, no player-facing content.",
         "review": {"status": "draft", "record": "tests/test_candidate.py"}}
        for key, kind in [("label", "label"), ("description", "narration"), ("message", "message"),
                          ("document", "document"), ("ending", "ending")]
    ]}
    cat = TextCatalog.model_validate(data)
    for asset in cat.assets:
        asset.review.status = "approved"
        asset.review.digest = cat.digest(asset)
    return cat


def package():
    """Two independent quests, an item transaction and a door dependency."""
    return {
        "format": "adventure-candidate", "schema_version": 1, "profile": "authored-district-v1",
        "id": "probe", "campaign": "probe_campaign", "package_version": 1,
        "title": text(), "text_catalog": "probe", "rules_pdf": "rules/SRD_CC_v5.2.pdf",
        "sources": [{"id": "input", "path": "story/probe.md", "sha256_lf": "a" * 64}],
        "entry": "hub", "party_size": 4, "entry_level": 1, "reward_review": "Test-only reward pacing.",
        "sites": [entity("site", name=text(), source_key="test", map_asset="map")],
        "assets": [entity("map", role="site_map", status="pending_visual_review", subjects=["site"], visibility="exterior")],
        "locations": [entity(key, site="site", name=text(), description={"fallback": text("description")},
                             lighting="bright", map_layer="exterior") for key in ["hub", "room"]],
        "routes": [entity("door", start="hub", end="room", outbound_label=text(), return_label=text(),
                          kind="local", duration_rounds=10, requires={"op": "flag", "flag": "open", "value": True})],
        "actors": [entity("giver", name=text(), location="hub")],
        "quests": [entity(key, title=text(), objective=text(), giver="giver",
                          states=["offered", "active", "done", "partial"], initial="offered",
                          terminal=["done", "partial"], required_success=["done"]) for key in ["survey", "supplies"]],
        "flags": [entity("open", initial=False)], "facts": [entity("observation", text=text("message"))],
        "items": [entity("bundle", name=text(), weight_lb=5.0, kind="quest_bundle")],
        "item_sources": [entity("bundle_source", location="room", item="bundle", initially_revealed=True)],
        "rewards": [entity("survey_reward", quest="survey", variants=[
            {"id": "full", "quest_status": "done", "gp": 40, "party_xp": 1200},
            {"id": "partial", "quest_status": "partial", "gp": 15, "party_xp": 400}]),
            entity("supplies_reward", quest="supplies", consumes_source="bundle_source", variants=[
                {"id": "delivered", "quest_status": "done", "gp": 8, "party_xp": 100}])],
        "actions": [
            action("accept", [transition("survey", "offered", "active"),
                              transition("supplies", "offered", "active"), {"op": "set_flag", "flag": "open", "value": True}], once=True),
            action("observe", [{"op": "learn", "fact": "observation"}], where="room", once=True),
            action("take", [{"op": "take_source", "source": "bundle_source"}], where="room"),
            action("report", [transition("survey", "active", "done"),
                              {"op": "claim_reward", "event": "survey_reward", "variant": "full"}],
                   requires={"op": "facts", "facts": ["observation"], "minimum": 1, "maximum": 1}),
            action("partial", [transition("survey", "active", "partial"),
                               {"op": "claim_reward", "event": "survey_reward", "variant": "partial"}],
                   requires={"op": "facts", "facts": ["observation"], "minimum": 0, "maximum": 0}, confirmation=text("message")),
            action("deliver", [{"op": "consume_source", "source": "bundle_source"},
                               transition("supplies", "active", "done"),
                               {"op": "claim_reward", "event": "supplies_reward", "variant": "delivered"}]),
        ],
    }


def validate(data):
    ir = Candidate.model_validate(data)
    validate_candidate(ir, catalog())
    return ir


def test_two_quest_contract_loads_with_shared_survey_event_and_separate_delivery():
    ir = validate(package())
    assert ir.quests[0].id != ir.quests[1].id
    assert ir.rewards[1].consumes_source == "bundle_source"
    assert ir.rewards[0].variants[0].party_xp == 1200


@pytest.mark.parametrize("mutate", [
    lambda p: p.update(schema_version=True),
    lambda p: p.update(schema_version=2),
    lambda p: p.update(party_size="4"),
    lambda p: p.update(runtime_script="run()"),
    lambda p: p["actions"][0].update(grant_currency=100),
    lambda p: p["actions"][0]["resolution"]["result"]["effects"].append({"op": "grant_currncy", "gp": 50}),
    lambda p: p["routes"][0].update(duration_rounds=-1),
    lambda p: p["routes"][0].update(bidirectional=1),
    lambda p: p["actions"][0].update(requires="flag.open"),
    lambda p: p["items"][0].update(weight_lb=float("nan")),
    lambda p: p["quests"][0].update(title="Inline player copy"),
])
def test_unknown_operations_fields_scalar_coercion_and_inline_text_fail(mutate):
    data = package()
    mutate(data)
    with pytest.raises(ValidationError):
        validate(data)


@pytest.mark.parametrize("mutate,match", [
    (lambda p: p["locations"].append(deepcopy(p["locations"][0])), "duplicate ID"),
    (lambda p: p.update(entry="missing"), "unknown locations"),
    (lambda p: p["actors"][0].update(location="missing"), "unknown locations"),
    (lambda p: p["routes"][0].update(end="missing"), "unknown locations"),
    (lambda p: p["quests"][0].update(giver="missing"), "unknown actors"),
    (lambda p: p["actions"][0]["resolution"]["result"]["effects"][0].update(quest="missing"), "unknown quests"),
    (lambda p: p["actions"][0]["resolution"]["result"]["effects"][0].update(to_state="typo"), "unknown status"),
    (lambda p: p["actions"][0]["resolution"]["result"]["effects"][0].update(from_states=["done"]), "terminal quest"),
    (lambda p: p["actions"][0]["resolution"]["result"]["effects"].append(transition("survey", "offered", "partial")), "duplicate writes"),
    (lambda p: p["rewards"][0]["variants"][0].update(quest_status="active"), "terminal status"),
    (lambda p: p["actions"][3]["resolution"]["result"]["effects"][1].update(variant="typo"), "unknown reward variant"),
    (lambda p: p["actions"][3]["resolution"]["result"]["effects"].pop(0), "atomically transition"),
    (lambda p: p["actions"][5]["resolution"]["result"]["effects"].pop(0), "atomically consume"),
    (lambda p: p["item_sources"][0].update(item="missing"), "unknown items"),
    (lambda p: p["actions"][2].update(location="hub"), "pickup must be local"),
    (lambda p: p["locations"][0].update(description={"fallback": text("label")}), "text kind"),
    (lambda p: p.update(title=text("missing")), "unknown text ID"),
    (lambda p: p["locations"][1].update(map_layer="interior", initially_known=True), "interior requires visit"),
    (lambda p: p["sources"][0].update(path="../outside.md"), "repository-relative"),
])
def test_semantic_errors_name_the_offending_path(mutate, match):
    data = package()
    mutate(data)
    with pytest.raises(CandidateError, match=match) as error:
        validate(data)
    assert all(issue.startswith("$.") for issue in error.value.issues)


def test_circular_gate_and_missing_item_producer_rejected():
    data = package()
    data["actions"][0]["location"] = "room"  # Unlocker itself is behind its locked door.
    with pytest.raises(CandidateError, match="circular gate"):
        validate(data)
    data = package()
    data["actions"] = [a for a in data["actions"] if a["id"] != "take"]
    with pytest.raises(CandidateError, match="required_success"):
        validate(data)


def add_encounter(data):
    data["actors"].extend([entity(key, name=text(), location="room") for key in ["scavenger_a", "scavenger_b"]])
    data["rewards"].append(entity("approach_reward", variants=[{"id": "resolved", "gp": 0, "party_xp": 100}]))
    data["encounters"] = [entity("encounter", location="room", width=15, height=15, deployment="attacking", approach="S",
        combatants=[{"actor": key, "creature": {"kind": "variant", "variant": "bandit_shortsword_v1"},
                     "x": x, "y": 4, "facing": "S", "recoverable_gear": ["leather", "shortsword"]}
                    for key, x in [("scavenger_a", 5), ("scavenger_b", 9)]],
        trigger="explicit_confirmed_action", salvage="dead_actors_declared_gear_only", reward_event="approach_reward",
        reward_variant="resolved", recovery="explicit_precombat_campaign_and_party_checkpoint")]
    data["actions"].extend([
        action("fight", [{"op": "start_encounter", "encounter": "encounter"}], where="room", confirmation=text("message")),
        action("peace", [{"op": "resolve_encounter", "encounter": "encounter", "method": "peaceful"}], where="room"),
        action("victory", [{"op": "resolve_encounter", "encounter": "encounter", "method": "combat"}],
               where="room", trigger="combat_resolved", encounter="encounter"),
    ])


def test_declared_bandit_variant_deployment_and_encounter_owned_reward():
    data = package()
    add_encounter(data)
    validate(data)
    unit = data["encounters"][0]["combatants"][0]
    unit["creature"] = {"kind": "srd", "srd_ref": "Bandit"}
    with pytest.raises(CandidateError, match="unresolved exact SRD reference"):
        validate(data)


@pytest.mark.parametrize("change,match", [
    (lambda p: p["encounters"][0]["combatants"][0].update(x=7, y=13), "deployment zone"),
    (lambda p: p["encounters"][0]["combatants"][1].update(x=5), "overlapping"),
    (lambda p: p["encounters"][0]["combatants"][0].update(recoverable_gear=["scimitar"]), "reviewed creature variant"),
    (lambda p: p["actions"][-1].update(trigger="player", encounter=None), "engine callback"),
    (lambda p: p["actions"][-3].update(confirmation=None), "confirmed fixed player action"),
    (lambda p: p["actions"][-2]["resolution"]["result"]["effects"].append({"op": "claim_reward", "event": "approach_reward", "variant": "resolved"}), "encounter owns"),
])
def test_encounter_validation_rejects_false_mapping_and_premature_resolution(change, match):
    data = package()
    add_encounter(data)
    change(data)
    with pytest.raises(CandidateError, match=match):
        validate(data)


def add_check_cache_and_presentation(data):
    data["flags"].append(entity("rack_clear"))
    data["caches"] = [entity("cache", location="room", perception_dc=12,
        policy="first_lit_inspection_each_living_member_no_retry", gear_pool=["studded_leather", "shortbow", "thieves_tools"],
        selection="one_missing_usable_or_none_frozen_on_discovery", reward_note="Optional mundane tools, not essential item.")]
    probe = action("rack", [], where="room", requires={"op": "attempted", "attempt": "rack_attempt", "value": False})
    probe["duration_rounds"] = 10
    probe["resolution"] = {"kind": "skill_check", "attempt": "rack_attempt", "ability": "intelligence", "skill": "investigation",
                           "dc": 10, "policy": "selected_living_hero_once_per_party",
                           "success": {"effects": [{"op": "set_flag", "flag": "rack_clear", "value": True}]},
                           "failure": {"effects": [], "messages": [{"when": always(), "text": text("message")}]}}
    data["actions"].append(probe)
    manual = action("manual", [{"op": "set_flag", "flag": "rack_clear", "value": True}], where="room")
    manual["duration_rounds"] = 100
    data["actions"].append(manual)
    data["obstacles"] = [entity("rack_obstacle", location="room", cleared_flag="rack_clear", actions=["rack", "manual"])]
    inspect = action("inspect", [{"op": "inspect_cache", "cache": "cache"}], where="room",
                     requires={"op": "carried_light", "minimum_rounds": 10, "active": True}, once=True)
    inspect["duration_rounds"] = 10
    data["actions"].append(inspect)
    data["locations"][1]["description"]["variants"] = [{"when": {"op": "flag", "flag": "rack_clear", "value": True}, "text": text("description")}]
    data["documents"] = [entity("note", location="hub", text=text("document"))]
    data["scenes"] = [entity("greeting", location="hub", speaker="giver", requires=always(), paragraphs=[text("message")], actions=["accept"])]


def test_check_cache_document_and_conditional_text_are_typed_without_running_them():
    data = package()
    add_check_cache_and_presentation(data)
    validate(data)
    data["actions"][-3]["resolution"]["skill"] = "athletics"
    with pytest.raises(CandidateError, match="ability/skill pairing"):
        validate(data)


def test_missing_attempt_and_unreviewed_catalog_rejected():
    data = package()
    data["actions"][0]["requires"] = {"op": "attempted", "attempt": "missing", "value": False}
    with pytest.raises(CandidateError, match="unknown attempt"):
        validate(data)
    cat = catalog()
    cat.assets[0].text = "Changed without review"
    with pytest.raises(CandidateError, match="stale text review"):
        validate_candidate(Candidate.model_validate(package()), cat)


@pytest.mark.parametrize("condition", [
    always(),
    {"op": "carried_light", "minimum_rounds": 9, "active": True},
    {"op": "carried_light", "minimum_rounds": 10, "active": False},
    {"op": "any", "conditions": [always(), {"op": "carried_light", "minimum_rounds": 10}]},
])
def test_cache_inspection_cannot_bypass_light_or_fuel_precondition(condition):
    data = package()
    add_check_cache_and_presentation(data)
    data["actions"][-1]["requires"] = condition
    with pytest.raises(CandidateError, match="carried light for its duration"):
        validate(data)


def test_nested_light_guard_and_post_commit_conditional_message():
    data = package()
    add_check_cache_and_presentation(data)
    inspect = data["actions"][-1]
    inspect["requires"] = {"op": "all", "conditions": [always(), {"op": "carried_light", "minimum_rounds": 10}]}
    inspect["resolution"]["result"]["messages"] = [{"when": {"op": "cache_revealed", "cache": "cache", "value": True}, "text": text("message")}]
    validate(data)
    inspect["resolution"]["result"]["messages"][0]["when"]["cache"] = "missing"
    with pytest.raises(CandidateError, match="unknown caches"):
        validate(data)


def test_dark_source_reveal_requires_light_but_carrying_is_not_discovery():
    data = package()
    data["locations"][1]["lighting"] = "dark"
    data["item_sources"][0]["initially_revealed"] = False
    data["actions"].append(action("reveal", [{"op": "reveal_source", "source": "bundle_source"}], where="room"))
    with pytest.raises(CandidateError, match="dark visual discovery"):
        validate(data)
    data["actions"][-1].update(duration_rounds=10, once=True,
                              requires={"op": "carried_light", "minimum_rounds": 10})
    validate(data)


def test_unknown_nested_condition_and_fact_bounds_are_not_metadata():
    data = package()
    data["actions"][0]["requires"] = {"op": "all", "conditions": [{"op": "unimplemented_spell", "spell": "light"}]}
    with pytest.raises(ValidationError, match="union_tag_invalid"):
        validate(data)
    data = package()
    data["actions"][3]["requires"]["minimum"] = 2
    with pytest.raises(ValidationError, match="minimum"):
        validate(data)


def test_relaxation_does_not_claim_complete_solvability():
    data = package()
    # Each quest can use the bundle independently, but the two consuming success
    # routes cannot coexist. The abstraction does not prove joint solvability.
    data["actions"][3]["resolution"]["result"]["effects"].append({"op": "consume_source", "source": "bundle_source"})
    validate(data)


def test_explicit_contradictory_quest_guard_rejected():
    data = package()
    data["actions"][5]["requires"] = {"op": "all", "conditions": [
        {"op": "quest_status", "quest": "survey", "states": ["done"]},
        {"op": "quest_status", "quest": "survey", "states": ["partial"]}]}
    with pytest.raises(CandidateError, match="contradictory conditions"):
        validate(data)


def test_loader_validates_and_legacy_runtime_rejects_candidate(tmp_path):
    path = tmp_path / "candidate.yaml"
    path.write_text(yaml.safe_dump(package()), encoding="utf-8")
    (tmp_path / "probe.yaml").write_text(yaml.safe_dump(catalog().model_dump(by_alias=True)), encoding="utf-8")
    assert load_candidate(path, text_root=tmp_path).id == "probe"
    with pytest.raises(ValueError, match="authoring-only"):
        load_ir(path)
    path.write_text(path.read_text(encoding="utf-8") + "\nentry: overwritten\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate YAML key"):
        load_candidate(path, text_root=tmp_path)


def test_existing_fixture_loaders_still_work():
    assert load_drowned_mill().adventure.id
    assert load_hollowbeck().adventure.id


@pytest.mark.parametrize("operation", ["reveal_source", "inspect_cache"])
def test_duplicate_discovery_writes_are_rejected_at_real_result_path(operation):
    data = package()
    add_check_cache_and_presentation(data)
    effect = ({"op": operation, "source": "bundle_source"} if operation == "reveal_source"
              else {"op": operation, "cache": "cache"})
    data["actions"][-1]["resolution"]["result"]["effects"] = [effect, deepcopy(effect)]
    with pytest.raises(CandidateError, match="duplicate writes") as caught:
        validate(data)
    assert caught.value.issues == ["$.actions[8].resolution.result: conflicting duplicate writes in one atomic result"]


def test_dialogue_requires_the_declared_actor_speaker():
    payload = catalog().model_dump(by_alias=True)
    payload["speakers"] = [{"id": "giver", "role": "character", "characterization": "Test giver",
                            "voice": {"register": "Plain", "cadence": "Brief"}}]
    payload["assets"].append({"id": "speech", "kind": "dialogue", "text": "Test speech.",
        "speaker": "giver", "delivery": {"intention": "Test", "direction": "Brief"},
        "context": "Ephemeral probe", "source": "Test only",
        "review": {"status": "draft", "record": "tests/test_candidate.py"}})
    cat = TextCatalog.model_validate(payload)
    cat.assets[-1].review.status = "approved"
    cat.assets[-1].review.digest = cat.digest(cat.assets[-1])
    data = package()
    data["scenes"] = [entity("greeting", location="hub", speaker="giver", requires=always(),
                             paragraphs=[text("speech")], actions=["accept"])]
    validate_candidate(Candidate.model_validate(data), cat)
    data["scenes"][0]["speaker"] = None
    with pytest.raises(CandidateError, match="dialogue speaker giver does not match None"):
        validate_candidate(Candidate.model_validate(data), cat)
