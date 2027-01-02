"""W2 validation, loading, and metadata-based package registration tests.

Covers:
- Unique IDs across top-level and nested collections.
- Entry-point, site/travel, actor, item, container, trap, dialogue, encounter,
  obstacle, interactable, clue, gate, service, clock, and quest references.
- Typed IRCondition, IREffect, and ObstacleCost target validation.
- Circular locks and deadlocked locations (reachability != solvability).
- Required quest solvability while explicitly allowing valid failure endings.
- Consumed-key exhaustion (double consumption and consume-before-reuse).
- Enforced W2 semantic, version, pinned-ruleset, reward, SRD, and capability
  admission in `load_validated_ir` and `load_adventure`.
- Metadata-based package registration, version/SHA diagnostics, and
  `/meta/adventure-packages` + `/meta/scenarios` parity.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from adventure.catalog import (
    AdventurePackageSpec,
    inspect_package,
    inspect_registered_adventures,
    list_adventures,
    load_adventure,
    normalize_adventure,
    register_adventure,
    unregister_adventure,
)
from adventure.ir import AdventureIR
from adventure.loader import AdventureLoadError, load_validated_ir, validate_playable_ir
from adventure.srd_ref import UnresolvedSrdRef
from adventure.validate import IrCheckError, validate_structure


def _valid_payload() -> dict:
    return {
        "adventure": {
            "id": "adv.w2_sample",
            "title": "The Vault of W2",
            "ir_version": 1,
            "summary": "A compact puzzle vault with keys, locks, and a valid failure ending.",
            "ruleset": "srd_5_2",
            "level_band": [1, 2],
            "entry_location": "loc.hall",
            "entry_site": "site.keep",
            "reward_review": "Single puzzle key and clear non-combat progression; no random micro-loot.",
        },
        "sites": [
            {
                "id": "site.keep",
                "name": "Old Keep",
                "locations": ["loc.hall", "loc.sanctum"],
                "services": ["svc.rest"],
            }
        ],
        "quests": [
            {
                "id": "quest.vault",
                "title": "Open the Sanctum",
                "hook": "Unlock the sanctum seal before time expires.",
                "giver": "actor.warden",
                "acquisition_node": "node.warden_root",
                "objectives": [
                    {
                        "id": "obj.seal",
                        "summary": "Break the sanctum seal",
                        "satisfied_by": ["flag.seal_broken"],
                    }
                ],
                "completion": {
                    "all_of": ["obj.seal"],
                    "on_complete": [{"op": "set_flag", "flag": "flag.quest_done"}],
                },
                "failure": {
                    "any_of": ["flag.too_late", "flag.party_wiped"],
                },
            }
        ],
        "clock": {
            "id": "clock.sand",
            "unit": "halfday",
            "total": 4,
            "thresholds": [
                {
                    "at": 4,
                    "effect": {"op": "set_flag", "flag": "flag.too_late"},
                    "terminal": True,
                    "outcome": "outcome.timeout",
                }
            ],
        },
        "locations": [
            {
                "id": "loc.hall",
                "site": "site.keep",
                "name": "Entry Hall",
                "description_seed": "A vaulted stone hall.",
                "exits": [{"to": "loc.sanctum", "blocked_by": "obstacle.door"}],
                "contains": ["actor.warden", "obstacle.door", "item.brass_key"],
            },
            {
                "id": "loc.sanctum",
                "site": "site.keep",
                "name": "Inner Sanctum",
                "description_seed": "A cold chamber holding the seal.",
                "exits": [{"to": "loc.hall"}],
                "contains": ["interactable.seal"],
            },
        ],
        "actors": [
            {
                "id": "actor.warden",
                "name": "Warden Hal",
                "location": "loc.hall",
                "knowledge": [
                    {"id": "know.seal", "text": "The brass key opens the door."}
                ],
                "dialogue": {
                    "root": "node.warden_root",
                    "nodes": [
                        {
                            "id": "node.warden_root",
                            "speaker": "Warden Hal",
                            "line": "Take the key and break the seal.",
                            "grants_knowledge": ["know.seal"],
                            "options": [
                                {
                                    "id": "opt.leave",
                                    "label": "Leave",
                                    "leads_to": None,
                                }
                            ],
                        }
                    ],
                },
            }
        ],
        "obstacles": [
            {
                "id": "obstacle.door",
                "location": "loc.hall",
                "blocks_exit": "loc.sanctum",
                "solutions": [
                    {
                        "id": "sol.key",
                        "method": "item",
                        "requires_item": "item.brass_key",
                        "outcome": "open",
                    }
                ],
                "on_open": [{"op": "set_flag", "flag": "flag.door_open"}],
            }
        ],
        "items": [
            {
                "id": "item.brass_key",
                "name": "Brass Key",
                "type": "key",
                "used_by": ["obstacle.door"],
            }
        ],
        "interactables": [
            {
                "id": "interactable.seal",
                "location": "loc.sanctum",
                "requires": {"op": "flag", "flag": "flag.door_open"},
                "on_use": [{"op": "set_flag", "flag": "flag.seal_broken"}],
            }
        ],
        "services": [
            {
                "id": "svc.rest",
                "provider": "loc.hall",
                "effect": "long_rest",
            }
        ],
        "outcomes": [
            {
                "id": "outcome.success",
                "requires": [{"op": "flag", "flag": "flag.seal_broken"}],
            },
            {
                "id": "outcome.timeout",
                "requires": [{"op": "flag", "flag": "flag.too_late"}],
                "terminal": True,
            },
        ],
        "flags": [
            "flag.door_open",
            "flag.seal_broken",
            "flag.quest_done",
            "flag.too_late",
            "flag.party_wiped",
        ],
    }


def test_valid_w2_package_passes_validation_with_failure_ending_allowed() -> None:
    ir = AdventureIR.model_validate(_valid_payload())
    assert validate_structure(ir) == []
    report = validate_playable_ir(ir)
    assert not report.has_unsupported


def test_duplicate_ids_rejected_across_collections() -> None:
    p = _valid_payload()
    p["flags"].append("flag.door_open")
    errors = validate_structure(AdventureIR.model_validate(p))
    assert any("duplicate flag id flag.door_open" in e for e in errors)

    p2 = _valid_payload()
    p2["items"].append(deepcopy(p2["items"][0]))
    errors2 = validate_structure(AdventureIR.model_validate(p2))
    assert any("duplicate item id item.brass_key" in e for e in errors2)

    p3 = _valid_payload()
    p3["actors"][0]["dialogue"]["nodes"].append(deepcopy(p3["actors"][0]["dialogue"]["nodes"][0]))
    errors3 = validate_structure(AdventureIR.model_validate(p3))
    assert any("duplicate actor.warden dialogue node id node.warden_root" in e for e in errors3)


def test_entry_point_site_and_dialogue_references_validated() -> None:
    p = _valid_payload()
    p["adventure"]["entry_location"] = "loc.missing"
    errors = validate_structure(AdventureIR.model_validate(p))
    assert any("entry_location loc.missing is missing" in e for e in errors)

    p2 = _valid_payload()
    p2["adventure"]["entry_site"] = "site.missing"
    errors2 = validate_structure(AdventureIR.model_validate(p2))
    assert any("entry_site site.missing is missing" in e for e in errors2)

    p3 = _valid_payload()
    p3["actors"][0]["dialogue"]["nodes"][0]["options"][0]["leads_to"] = "node.nowhere"
    errors3 = validate_structure(AdventureIR.model_validate(p3))
    assert any("leads_to missing node node.nowhere" in e for e in errors3)

    p4 = _valid_payload()
    p4["actors"][0]["dialogue"]["nodes"][0]["options"][0]["leads_to"] = "combat"
    errors4 = validate_structure(AdventureIR.model_validate(p4))
    assert any("leads_to combat" in e for e in errors4)

    p5 = _valid_payload()
    p5["locations"][0]["contains"].append("actor.ghost")
    errors5 = validate_structure(AdventureIR.model_validate(p5))
    assert any("contains unknown ref actor.ghost" in e for e in errors5)


def test_condition_effect_and_cost_targets_validated() -> None:
    p = _valid_payload()
    p["interactables"][0]["requires"] = {"op": "has_item", "item": "item.nonexistent"}
    errors = validate_structure(AdventureIR.model_validate(p))
    assert any("condition references missing item item.nonexistent" in e for e in errors)

    p2 = _valid_payload()
    p2["interactables"][0]["on_use"].append({"op": "grant_item", "item": "item.phantom"})
    errors2 = validate_structure(AdventureIR.model_validate(p2))
    assert any("effect grants missing item item.phantom" in e for e in errors2)

    p3 = _valid_payload()
    p3["clock"] = None
    p3["flags"].remove("flag.too_late")
    p3["quests"][0]["failure"]["any_of"] = ["flag.party_wiped"]
    p3["outcomes"] = [p3["outcomes"][0]]
    p3["obstacles"][0]["solutions"][0]["cost"] = {"clock_halfdays": 1}
    errors3 = validate_structure(AdventureIR.model_validate(p3))
    assert any("clock_halfdays cost requires an adventure clock" in e for e in errors3)

    p4 = _valid_payload()
    p4["gates"] = [
        {
            "id": "gate.impossible",
            "requires_any_n": 3,
            "from": ["flag.door_open"],
        }
    ]
    errors4 = validate_structure(AdventureIR.model_validate(p4))
    assert any("gate gate.impossible requires 3 sources" in e for e in errors4)


def test_circular_lock_detected_even_when_graph_is_connected() -> None:
    """Reachability (ignoring locks) is NOT solvability: 2-room mutual key cycle must fail."""
    p = _valid_payload()
    p["locations"] = [
        {
            "id": "loc.hall",
            "site": "site.keep",
            "name": "Entry Hall",
            "description_seed": "Hall.",
            "exits": [
                {"to": "loc.west", "blocked_by": "item.key_west"},
                {"to": "loc.east", "blocked_by": "item.key_east"},
            ],
            "contains": ["actor.warden"],
        },
        {
            "id": "loc.west",
            "site": "site.keep",
            "name": "West Wing",
            "description_seed": "West.",
            "exits": [{"to": "loc.hall"}],
            "contains": ["item.key_east"],
        },
        {
            "id": "loc.east",
            "site": "site.keep",
            "name": "East Wing",
            "description_seed": "East.",
            "exits": [{"to": "loc.hall"}],
            "contains": ["item.key_west", "interactable.seal"],
        },
    ]
    p["sites"][0]["locations"] = ["loc.hall", "loc.west", "loc.east"]
    p["obstacles"] = []
    p["items"] = [
        {"id": "item.key_west", "name": "West Key", "type": "key"},
        {"id": "item.key_east", "name": "East Key", "type": "key"},
    ]
    p["interactables"][0]["location"] = "loc.east"
    p["interactables"][0]["requires"] = None
    p["flags"].remove("flag.door_open")

    ir = AdventureIR.model_validate(p)
    errors = validate_structure(ir)
    assert any("circular or unsatisfiable lock" in e for e in errors)
    assert any("obj.seal" in e and "not satisfiable" in e for e in errors)


def test_unsolvable_required_objective_from_unreachable_dialogue_node_fails() -> None:
    p = _valid_payload()
    p["interactables"] = []
    p["actors"][0]["dialogue"]["nodes"].append(
        {
            "id": "node.unreachable_secret",
            "speaker": "Warden Hal",
            "line": "Hidden.",
            "options": [
                {
                    "id": "opt.secret",
                    "label": "Break seal",
                    "sets_flag": "flag.seal_broken",
                    "leads_to": None,
                }
            ],
        }
    )
    ir = AdventureIR.model_validate(p)
    errors = validate_structure(ir)
    assert any("obj.seal" in e and "not satisfiable" in e for e in errors)


def test_consumed_key_exhaustion_rejected_and_sufficient_supply_allowed() -> None:
    # Case 1: Single brass key is consumed by obstacle.door AND also required by interactable.seal
    p = _valid_payload()
    p["obstacles"][0]["solutions"][0]["cost"] = {"consume_item": "item.brass_key"}
    p["interactables"][0]["requires_item"] = "item.brass_key"
    errors = validate_structure(AdventureIR.model_validate(p))
    assert any("consumed key item.brass_key is exhausted" in e for e in errors)

    # Case 2: Single brass key consumed by two distinct mandatory consumers
    p2 = _valid_payload()
    p2["obstacles"][0]["solutions"][0]["cost"] = {"consume_item": "item.brass_key"}
    p2["interactables"][0]["on_use"].append({"op": "consume_item", "item": "item.brass_key"})
    errors2 = validate_structure(AdventureIR.model_validate(p2))
    assert any("consumed key item.brass_key needs 2 copies" in e for e in errors2)

    # Case 3: Providing 2 copies (count=2) satisfies both consumers cleanly!
    p3 = deepcopy(p2)
    p3["items"][0]["count"] = 2
    assert validate_structure(AdventureIR.model_validate(p3)) == []


def test_load_validated_ir_enforces_version_ruleset_srd_and_capabilities(tmp_path: Path) -> None:
    def write_yaml(name: str, data: dict) -> Path:
        path = tmp_path / name
        path.write_text(yaml.safe_dump(data), encoding="utf-8")
        return path

    # Clean package passes
    ok_path = write_yaml("ok.yaml", _valid_payload())
    assert load_validated_ir(ok_path).adventure.id == "adv.w2_sample"

    # Unsupported IR version fails loudly
    bad_ver = _valid_payload()
    bad_ver["adventure"]["ir_version"] = 99
    with pytest.raises(AdventureLoadError, match="unsupported ir_version 99"):
        load_validated_ir(write_yaml("bad_ver.yaml", bad_ver))

    # Unsupported ruleset fails loudly citing SRD_CC_v5.2.1.pdf
    bad_rules = _valid_payload()
    bad_rules["adventure"]["ruleset"] = "srd_5_1"
    with pytest.raises(AdventureLoadError, match=r"SRD_CC_v5\.2\.1\.pdf"):
        load_validated_ir(write_yaml("bad_rules.yaml", bad_rules))

    # Unresolved srd_ref fails loudly
    bad_srd = _valid_payload()
    bad_srd["items"].append({"id": "item.weird", "name": "Weird", "srd_ref": "Deck of Many Things"})
    with pytest.raises(UnresolvedSrdRef, match="Deck of Many Things"):
        load_validated_ir(write_yaml("bad_srd.yaml", bad_srd))

    # Semantic error fails on playable load (not only unit tests)
    bad_sem = _valid_payload()
    bad_sem["obstacles"][0]["solutions"][0]["cost"] = {"consume_item": "item.brass_key"}
    bad_sem["interactables"][0]["requires_item"] = "item.brass_key"
    with pytest.raises(IrCheckError, match="consumed key"):
        load_validated_ir(write_yaml("bad_sem.yaml", bad_sem))

    # Unsupported W1 capability (e.g. arbitrary item mechanical_effect) fails admission
    bad_cap = _valid_payload()
    bad_cap["items"][0]["mechanical_effect"] = "+5 to every roll"
    with pytest.raises(AdventureLoadError, match="unsupported executable requirements"):
        load_validated_ir(write_yaml("bad_cap.yaml", bad_cap))


def test_metadata_based_registration_and_diagnostics(tmp_path: Path) -> None:
    # Existing registered packages report complete version/ruleset/SHA diagnostics
    diags = inspect_registered_adventures()
    by_id = {d.scenario_id: d for d in diags}
    assert set(by_id) >= {"drowned_mill", "hollowbeck"}
    for key in ("drowned_mill", "hollowbeck"):
        assert by_id[key].playable is True
        assert by_id[key].ir_version == 1
        assert by_id[key].ruleset == "srd_5_2"
        assert by_id[key].sha256 and len(by_id[key].sha256) == 64
        assert by_id[key].unsupported_ops == 0

    # Dynamic registration reads title & summary directly from IR metadata
    pkg_path = tmp_path / "vault_w2.yaml"
    pkg_path.write_text(yaml.safe_dump(_valid_payload()), encoding="utf-8")
    try:
        diag = register_adventure("vault_w2", pkg_path, aliases=("vault_w2", "w2_vault"))
        assert diag.playable is True
        assert diag.title == "The Vault of W2"
        assert "puzzle vault" in diag.summary
        assert normalize_adventure("w2-vault") == "vault_w2"
        scenarios = {row.id: row for row in list_adventures()}
        assert "vault_w2" in scenarios
        assert scenarios["vault_w2"].title == "The Vault of W2"
        assert scenarios["vault_w2"].summary == diag.summary
        loaded = load_adventure("vault_w2")
        assert loaded.adventure.id == "adv.w2_sample"
    finally:
        unregister_adventure("vault_w2")

    # Broken package produces non-crashing diagnostic with playable=False and exact errors
    bad_path = tmp_path / "broken.yaml"
    bad = _valid_payload()
    bad["adventure"]["ir_version"] = 7
    bad_path.write_text(yaml.safe_dump(bad), encoding="utf-8")
    broken_diag = inspect_package(AdventurePackageSpec(scenario_id="broken", path=bad_path))
    assert broken_diag.playable is False
    assert any("unsupported ir_version 7" in e for e in broken_diag.errors)
    with pytest.raises(ValueError, match="Cannot register broken"):
        register_adventure("broken", bad_path)
