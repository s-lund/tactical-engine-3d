"""W1 strict executable IR contract tests.

Covers:
1. Both real fixtures (Drowned Mill and Hollowbeck) pass strict schema,
   AssetManifest validation, and capability audit with zero unsupported ops.
2. Unknown keys (`extra="forbid"`) are rejected across every major IR model.
3. Boolean-as-integer coercion is rejected for numeric quantities/DCs/values.
4. Valid narrative annotations survive in explicit `metadata` without allowing
   nested executable dicts inside `metadata`.
5. Unknown executable operations are rejected in conditions, effects, costs,
   creature abilities, clock thresholds, victory clauses, obstacle/container
   solutions, and services.
6. Typed conditions and effects round-trip cleanly and execute deterministically
   in `WorldSession`.
7. `audit_executable_contract` accurately distinguishes `supported`,
   `stored_only`, and `unsupported` requirements.
"""

from __future__ import annotations

from copy import deepcopy

import pytest
from pydantic import ValidationError

from adventure.derive_assets import derive_manifest
from adventure.ir import (
    AdventureIR,
    DialogueOption,
    Encounter,
    Interactable,
    ObstacleSolution,
    Outcome,
)
from adventure.ir_contract import (
    ApplyConditionEffect,
    AssetManifest,
    FlagCondition,
    GrantCurrencyEffect,
    HasClueAnyCondition,
    HasCurrencyCondition,
    HasItemTypeCondition,
    ModifyLocationEffect,
    ObstacleCost,
    RefuseEffect,
    SetFlagEffect,
    audit_executable_contract,
)
from adventure.loader import DROWNED_MILL_PATH, HOLLOWBECK_PATH, load_drowned_mill, load_hollowbeck
from adventure.text_assets import read_yaml, resolve_text_assets
from adventure.validate import validate_structure
from adventure.world import WorldSession
from srd.dice import ScriptedRng


def _minimal_ir_payload() -> dict:
    return {
        "adventure": {
            "id": "adv.w1_test",
            "title": "W1 Test Adventure",
            "entry_location": "loc.entry",
            "reward_review": "Bounded test fixture.",
        },
        "quests": [
            {
                "id": "quest.main",
                "title": "Main Quest",
                "hook": "Clear the passage.",
                "objectives": [
                    {
                        "id": "obj.open",
                        "summary": "Open the sealed door",
                        "satisfied_by": ["flag.opened"],
                    }
                ],
                "completion": {
                    "all_of": ["obj.open"],
                    "on_complete": [
                        {"op": "set_flag", "flag": "flag.done"},
                        {"op": "grant_currency", "amount": 25, "unit": "gp"},
                    ],
                },
                "failure": {"all_of": ["flag.party_wiped"]},
            }
        ],
        "locations": [
            {
                "id": "loc.entry",
                "name": "Entry Hall",
                "description_seed": "A stone hall.",
                "exits": [{"to": "loc.vault", "blocked_by": "obstacle.seal"}],
                "contains": ["actor.guide", "obstacle.seal", "interactable.lever"],
            },
            {
                "id": "loc.vault",
                "name": "Vault",
                "description_seed": "A quiet stone vault.",
                "exits": [{"to": "loc.entry"}],
                "contains": [],
            },
        ],
        "actors": [
            {
                "id": "actor.guide",
                "name": "Guide",
                "dialogue": {
                    "root": "node.root",
                    "nodes": [
                        {
                            "id": "node.root",
                            "speaker": "Guide",
                            "line": "Pay or show the pass.",
                            "options": [
                                {
                                    "id": "opt.pay",
                                    "label": "Pay 2 gp",
                                    "requires": {"op": "has_currency", "amount": 2},
                                    "effects": [
                                        {"op": "set_flag", "flag": "flag.paid"},
                                        {"op": "grant_item", "item": "item.token"},
                                    ],
                                    "leads_to": None,
                                },
                                {
                                    "id": "opt.leave",
                                    "label": "Leave",
                                    "leads_to": None,
                                },
                            ],
                        }
                    ],
                },
            }
        ],
        "obstacles": [
            {
                "id": "obstacle.seal",
                "location": "loc.entry",
                "blocks_exit": "loc.vault",
                "solutions": [
                    {
                        "id": "sol.token",
                        "method": "item",
                        "requires": {
                            "op": "all",
                            "conditions": [
                                {"op": "flag", "flag": "flag.paid"},
                                {"op": "has_item", "item": "item.token"},
                            ],
                        },
                        "outcome": "open",
                        "cost": {"consume_item": "item.token"},
                    },
                    {
                        "id": "sol.arcana",
                        "method": "skill_check",
                        "skill": "arcana",
                        "dc": 10,
                        "outcome": "open",
                        "failure_effect": {"op": "set_flag", "flag": "flag.tripped"},
                    },
                ],
                "on_open": [{"op": "set_flag", "flag": "flag.opened"}],
            }
        ],
        "items": [
            {"id": "item.token", "name": "Brass Token", "type": "key"},
        ],
        "interactables": [
            {
                "id": "interactable.lever",
                "location": "loc.entry",
                "requires": {"op": "not", "condition": {"op": "flag", "flag": "flag.opened"}},
                "on_use": [{"op": "set_flag", "flag": "flag.lever_pulled"}],
            }
        ],
        "flags": [
            "flag.paid",
            "flag.opened",
            "flag.tripped",
            "flag.lever_pulled",
            "flag.done",
            "flag.party_wiped",
        ],
    }


def test_real_fixtures_pass_strict_contract_and_audit() -> None:
    mill = load_drowned_mill()
    hb = load_hollowbeck()

    assert validate_structure(mill) == []
    assert validate_structure(hb) == []

    # Typed condition/effect normalization on real fixtures
    wren_food = mill.actor("actor.wren").dialogue.nodes[0].options[0]
    assert isinstance(wren_food.requires, HasItemTypeCondition)
    assert wren_food.requires.item_type == "food"

    sluice = mill.obstacle("obstacle.sluice")
    assert isinstance(sluice.on_open[0], SetFlagEffect)
    assert isinstance(sluice.on_open[1], ModifyLocationEffect)
    assert sluice.on_open[1].water_depth == "waist"
    force_sol = next(s for s in sluice.solutions if s.id == "sol.force")
    assert isinstance(force_sol.failure_effect, ApplyConditionEffect)
    assert force_sol.failure_effect.condition == "injured_shoulder"

    kellow_opt = hb.actor("actor.kellow").dialogue.nodes[0].options[0]
    assert isinstance(kellow_opt.requires, HasCurrencyCondition)
    assert kellow_opt.requires.amount == 1
    ilve_opt = hb.actor("actor.ilve").dialogue.nodes[0].options[0]
    assert isinstance(ilve_opt.requires, HasClueAnyCondition)
    assert ilve_opt.requires.clues == ["clue.tailings", "clue.journal"]

    roof_shore = hb.obstacle("obstacle.roof_gap").solutions[0]
    assert isinstance(roof_shore.cost, ObstacleCost)
    assert roof_shore.cost.clock_halfdays == 1

    stone_door = hb.interactable("interactable.stone_door")
    assert len(stone_door.on_use) == 1
    assert isinstance(stone_door.on_use[0], RefuseEffect)

    assert isinstance(mill.asset_manifest, AssetManifest)
    assert isinstance(hb.asset_manifest, AssetManifest)
    AssetManifest.model_validate(derive_manifest(mill))
    AssetManifest.model_validate(derive_manifest(hb))

    # Audit reports: zero unsupported; stored-only items truthfully disclosed
    mill_report = audit_executable_contract(mill)
    assert not mill_report.has_unsupported
    mill_stored_ops = {row.operation for row in mill_report.stored_only}
    assert "noise_penalty" in mill_stored_ops
    assert "apply_condition:injured_shoulder" in mill_stored_ops

    hb_report = audit_executable_contract(hb)
    assert not hb_report.has_unsupported
    hb_stored_ops = {row.operation for row in hb_report.stored_only}
    assert "socket_fits:item.sphere" in hb_stored_ops
    assert "buy_repair" in hb_stored_ops


def test_real_fixtures_round_trip_through_model_dump() -> None:
    for path in (DROWNED_MILL_PATH, HOLLOWBECK_PATH):
        resolved = resolve_text_assets(read_yaml(path))
        ir = AdventureIR.model_validate(resolved)
        dumped = ir.model_dump(by_alias=True)
        reloaded = AdventureIR.model_validate(dumped)
        assert reloaded == ir


@pytest.mark.parametrize(
    "mutator",
    [
        lambda p: p.__setitem__("mystery_section", True),
        lambda p: p["adventure"].__setitem__("unknown_meta_key", 1),
        lambda p: p["quests"][0].__setitem__("secret_reward", 500),
        lambda p: p["quests"][0]["objectives"][0].__setitem__("bonus_xp", 10),
        lambda p: p["quests"][0]["completion"].__setitem__("extra_hook", "x"),
        lambda p: p["locations"][0].__setitem__("gravity", "low"),
        lambda p: p["locations"][0]["exits"][0].__setitem__("teleport", True),
        lambda p: p["actors"][0].__setitem__("secret_faction", "guild"),
        lambda p: p["actors"][0]["dialogue"]["nodes"][0].__setitem__("mood", "sad"),
        lambda p: p["actors"][0]["dialogue"]["nodes"][0]["options"][0].__setitem__("grants_gold", 50),
        lambda p: p["obstacles"][0].__setitem__("hp_regen", 5),
        lambda p: p["obstacles"][0]["solutions"][0].__setitem__("auto_win", True),
        lambda p: p["items"][0].__setitem__("damage_dice", "2d6"),
        lambda p: p["interactables"][0].__setitem__("damage", 10),
    ],
)
def test_extra_keys_are_rejected_across_ir_models(mutator) -> None:
    payload = _minimal_ir_payload()
    mutator(payload)
    with pytest.raises(ValidationError):
        AdventureIR.model_validate(payload)


def test_boolean_is_rejected_for_integer_fields() -> None:
    payload = _minimal_ir_payload()
    payload["obstacles"][0]["solutions"][1]["dc"] = True
    with pytest.raises(ValidationError, match="boolean is not a valid integer"):
        AdventureIR.model_validate(payload)

    payload2 = _minimal_ir_payload()
    payload2["quests"][0]["completion"]["on_complete"][1]["amount"] = True
    with pytest.raises(ValidationError, match="boolean is not a valid integer"):
        AdventureIR.model_validate(payload2)


def test_narrative_metadata_preserved_but_forbids_nested_executable_dicts() -> None:
    payload = _minimal_ir_payload()
    payload["metadata"] = {"author": "Test Author", "revision": 2, "tags": ["intro", "vault"]}
    payload["locations"][0]["metadata"] = {"gm_note": "Echoes carry through the stonework."}
    payload["actors"][0]["metadata"] = {"voice": "raspy"}

    ir = AdventureIR.model_validate(payload)
    assert ir.metadata["author"] == "Test Author"
    assert ir.location("loc.entry").metadata["gm_note"] == "Echoes carry through the stonework."
    report = audit_executable_contract(ir)
    assert "adventure.metadata" in report.metadata_paths
    assert "locations[loc.entry].metadata" in report.metadata_paths

    # Smuggling an executable dict into metadata must fail validation.
    bad = deepcopy(payload)
    bad["locations"][0]["metadata"]["hidden_op"] = {"set_flag": "flag.opened"}
    with pytest.raises(ValidationError):
        AdventureIR.model_validate(bad)


@pytest.mark.parametrize(
    "bad_effect",
    [
        {"teleport_party": "loc.vault"},
        {"op": "summon_dragon", "count": 1},
        {"set_flag": "flag.a", "extra_key": 1},
        {"modify_location": "loc.entry", "unknown_prop": "lava"},
        {"modify_location": "loc.entry"},  # no actual mutation
        {},
        "set_flag: flag.a",  # clock string not valid in general effect lists
        "arbitrary_prose",
    ],
)
def test_unknown_executable_effects_are_rejected(bad_effect) -> None:
    payload = _minimal_ir_payload()
    payload["obstacles"][0]["on_open"] = [bad_effect]
    with pytest.raises(ValidationError):
        AdventureIR.model_validate(payload)


@pytest.mark.parametrize(
    "bad_condition",
    [
        "magic_affinity:fire",
        "currency:0",
        "currency:-5",
        "currency:abc",
        "clue:",
        "clue_any:",
        {"flag": "flag.paid"},  # missing 'op' discriminator
        {"op": "has_alignment", "alignment": "chaotic"},
        "",
        123,
    ],
)
def test_unknown_executable_conditions_are_rejected(bad_condition) -> None:
    with pytest.raises(ValidationError):
        DialogueOption.model_validate({"id": "opt.bad", "requires": bad_condition})


def test_unknown_outcome_cost_victory_and_ability_ops_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Outcome.model_validate({"id": "outcome.bad", "requires": ["party_likes_cats"]})

    with pytest.raises(ValidationError):
        ObstacleSolution.model_validate(
            {
                "id": "sol.bad_cost",
                "method": "labour",
                "outcome": "open",
                "cost": {"hit_dice": 2},
            }
        )

    with pytest.raises(ValidationError):
        ObstacleSolution.model_validate(
            {
                "id": "sol.bad_method",
                "method": "telekinesis",
                "outcome": "open",
            }
        )

    with pytest.raises(ValidationError):
        Encounter.model_validate(
            {
                "id": "encounter.bad_victory",
                "location": "loc.entry",
                "victory_condition": "boss_dances",
            }
        )

    with pytest.raises(ValidationError):
        Encounter.model_validate(
            {
                "id": "encounter.bad_ability",
                "location": "loc.entry",
                "combatants": [{"stat_ref": "creature.x", "count": 1}],
                "stats": {
                    "creature.x": {
                        "armour": 12,
                        "hitpoints": 10,
                        "attack_bonus": 3,
                        "damage": "1d6",
                        "abilities": [{"id": "ability.x", "effect": [{"disintegrate": True}]}],
                    }
                },
            }
        )

    with pytest.raises(ValidationError):
        Interactable.model_validate(
            {
                "id": "interactable.bad",
                "location": "loc.entry",
                "on_use": [{"explode_world": True}],
            }
        )


def test_audit_reports_unsupported_requirements_loudly() -> None:
    payload = _minimal_ir_payload()
    payload["encounters"] = [
        {
            "id": "encounter.unknown",
            "location": "loc.vault",
            "combatants": [
                {"srd_ref": "Nonexistent Dragon", "count": 1},
                {"stat_ref": "creature.custom", "count": 1},
            ],
            "stats": {
                "creature.custom": {
                    "armour": 12,
                    "hitpoints": 12,
                    "attack_bonus": 4,
                    "damage": "1d6",
                    "abilities": [{"id": "ability.web_snare", "effect": ["pull_adjacent"]}],
                }
            },
            "resolutions": [{"id": "res.sneak", "method": "stealth"}],
        }
    ]
    payload["items"].append(
        {
            "id": "item.relic",
            "name": "Odd Relic",
            "srd_ref": "Staff of Unknown Power",
            "mechanical_effect": "+10 to everything",
        }
    )
    payload["outcomes"] = [
        {
            "id": "outcome.quest_cond",
            "requires": [{"op": "quest_state", "quest": "quest.main", "state": "completed"}],
        }
    ]
    payload["interactables"][0]["on_use"].append({"op": "set_outcome", "outcome": "outcome.quest_cond"})

    ir = AdventureIR.model_validate(payload)
    report = audit_executable_contract(ir)
    assert report.has_unsupported
    unsup = {(row.category, row.operation) for row in report.unsupported}
    assert ("srd_ref", "Nonexistent Dragon") in unsup
    assert ("creature_ability", "ability.web_snare") in unsup
    assert ("encounter", "resolution:stealth") in unsup
    assert ("srd_ref", "Staff of Unknown Power") in unsup
    assert ("item", "+10 to everything") in unsup
    # W3 now executes quest_state and set_outcome genuinely:
    sup = {(row.category, row.operation) for row in report.supported}
    assert ("condition", "quest_state") in sup
    assert ("effect", "set_outcome") in sup


def test_typed_conditions_and_effects_execute_in_world_session() -> None:
    ir = AdventureIR.model_validate(_minimal_ir_payload())
    assert validate_structure(ir) == []
    assert not audit_executable_contract(ir).has_unsupported

    world = WorldSession(ir=ir, rng=ScriptedRng([15] * 20))
    # Not enough gold yet? Start gives 5 gp for non-Mill adventures.
    assert world.currency == 5

    # Interactable has `not flag.opened` — enabled before opening.
    world.do("interact:interactable.lever")
    assert "flag.lever_pulled" in world.flags

    # Dialogue option uses typed `has_currency` and typed `effects` (set_flag + grant_item).
    world.do("talk:actor.guide")
    world.do("dialogue:opt.pay")
    assert world.currency == 3
    assert "flag.paid" in world.flags
    assert world.inventory.get("item.token") == 1

    # Obstacle uses typed `all(flag, has_item)` and typed `cost.consume_item`.
    world.do("solve:obstacle.seal:sol.token")
    assert "flag.opened" in world.flags
    assert "item.token" not in world.inventory

    # Now `not flag.opened` disables the lever interactable.
    lever_action = next(
        a for a in world.to_state().world.actions if a.id == "interact:interactable.lever"
    )
    assert not lever_action.enabled

    # And the vault exit is now open!
    world.do("travel:loc.vault")
    assert world.location_id == "loc.vault"


def test_typed_skill_check_obstacle_and_failure_effect_execute() -> None:
    ir = AdventureIR.model_validate(_minimal_ir_payload())
    world = WorldSession(ir=ir, rng=ScriptedRng([1, 20]))
    world.do("solve:obstacle.seal:sol.arcana")
    assert "flag.tripped" in world.flags
    assert "flag.opened" not in world.flags

    world.do("solve:obstacle.seal:sol.arcana")
    assert "flag.opened" in world.flags


def test_ir_contract_cli_passes_fixtures_and_rejects_bad_yaml(tmp_path) -> None:
    import subprocess
    import sys
    from pathlib import Path
    import yaml

    root = Path(__file__).resolve().parents[2]
    script = root / "scripts" / "ir_contract.py"

    ok = subprocess.run(
        [sys.executable, str(script), "--json"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok.returncode == 0
    assert "adv.drowned_mill" in ok.stdout
    assert "adv.hollowbeck" in ok.stdout

    bad_path = tmp_path / "bad.yaml"
    bad = _minimal_ir_payload()
    bad["obstacles"][0]["on_open"] = [{"teleport_all": True}]
    bad_path.write_text(yaml.safe_dump(bad), encoding="utf-8")
    fail = subprocess.run(
        [sys.executable, str(script), str(bad_path)],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert fail.returncode == 1
    assert "FAIL:" in fail.stdout
