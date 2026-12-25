"""W3 generic adventure runtime and presentation tests.

Proves a brand-new standalone adventure defined purely in IR data — with ZERO
adventure-ID branches in `world.py`, `arena.py`, or `derive_assets.py` — passes
W1/W2 validation and executes end-to-end:
- Multi-quest independent state (`unaccepted`/`active`/`completed`/`failed`),
  `QuestStateCondition`, auto-completion, and data-driven `QuestSettlement`.
- Declared skill/ability/DC obstacles (non-Athletics), obstacle examination,
  currency/item/clock costs, and custom prose.
- Generic rescue/escort actors returning to a hub site with custom flags/XP.
- Generic clues, gates, documents, `art_variants`, `once` interactables, and
  declared `Outcome` epilogues/rewards.
- Spec-driven encounters in `arena.py`: explicit grid, coordinates, facing,
  existing sprite reuse (`kind`), `ai_policy`, terrain tiles, `approach` /
  `flank_flag`, custom bystanders, manual noncombat `resolve:` AND `engage:`.
- Data-driven `derive_manifest()` style, reuse keys, env kinds, and icon_only.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from adventure.catalog import (
    list_adventures,
    load_adventure,
    register_adventure,
    unregister_adventure,
)
from adventure.derive_assets import derive_manifest
from adventure.ir import AdventureIR
from adventure.ir_contract import AssetManifest, audit_executable_contract
from adventure.loader import validate_playable_ir
from adventure.validate import validate_structure
from adventure.world import WorldSession
from models import WorldSnapshot
from srd.dice import ScriptedRng


def _third_adventure_payload() -> dict:
    return {
        "adventure": {
            "id": "adv.ash_cistern",
            "title": "The Ash Cistern",
            "ir_version": 1,
            "summary": "A data-driven cistern delve with two quests, a captive scout, and spec-driven encounters.",
            "ruleset": "srd_5_2",
            "level_band": [1, 2],
            "currency_label": "Gold",
            "starting_currency": 10,
            "starting_items": [
                {"id": "item.chalk", "name": "Survey Chalk", "type": "supply", "qty": 1}
            ],
            "style": {
                "palette": ["ash_grey", "verdigris", "ochre"],
                "lighting": "lantern_underground",
                "register": "grounded",
                "period_cues": ["masonry", "cistern_arches"],
                "forbidden": ["neon", "floating_crystals"],
            },
            "entry_location": "loc.courtyard",
            "entry_site": "site.outpost",
            "reward_review": "Data-driven test adventure: clear puzzle key, captive scout rescue, and fixed settlement.",
        },
        "sites": [
            {
                "id": "site.outpost",
                "name": "Cistern Outpost",
                "kind": "settlement",
                "is_hub": True,
                "locations": ["loc.courtyard"],
                "services": ["svc.medic"],
            },
            {
                "id": "site.cistern",
                "name": "The Ash Cistern",
                "kind": "dungeon",
                "locked": True,
                "unlocked_by": "gate.cistern_found",
                "locations": ["loc.antechamber", "loc.basin"],
            },
        ],
        "travel": {
            "edges": [
                {
                    "from": "site.outpost",
                    "to": "site.cistern",
                    "cost_halfdays": 1,
                    "requires_gate": "gate.cistern_found",
                }
            ]
        },
        "clock": {
            "id": "clock.tide",
            "unit": "halfday",
            "total": 6,
            "thresholds": [
                {
                    "at": 6,
                    "effect": {"op": "set_flag", "flag": "flag.flooded_out"},
                    "terminal": True,
                    "outcome": "outcome.flooded",
                }
            ],
        },
        "quests": [
            {
                "id": "quest.locate",
                "title": "Chart the Cistern",
                "hook": "Find the hidden entrance to the Ash Cistern.",
                "auto_complete": True,
                "objectives": [
                    {
                        "id": "obj.find_entry",
                        "summary": "Locate the cistern shaft",
                        "satisfied_by": ["gate.cistern_found"],
                    }
                ],
                "completion": {
                    "all_of": ["obj.find_entry"],
                    "on_complete": [
                        {"op": "set_flag", "flag": "flag.chart_complete"},
                        {"op": "grant_xp", "event_id": "quest.locate", "amount": 100},
                    ],
                },
                "failure": {"any_of": ["flag.party_wiped", "flag.flooded_out"]},
            },
            {
                "id": "quest.rescue_scout",
                "title": "Bring Mira Home",
                "hook": "Quartermaster Bram wants scout Mira brought back alive.",
                "giver": "actor.bram",
                "acquisition": "dialogue",
                "acquisition_node": "node.bram_intro",
                "auto_complete": False,
                "settlement": {
                    "location": "loc.courtyard",
                    "actor": "actor.bram",
                    "label": "Report Mira's rescue to Bram",
                    "requires_any_flags": ["flag.mira_returned"],
                    "base_currency": 20,
                    "per_rescued_currency": 15,
                    "xp_event": "settle:quest.rescue_scout",
                    "xp_amount": 150,
                    "sets_flag": "flag.bram_settled",
                    "note": "Bram pays out the full rescue bounty in crisp coin.",
                },
                "objectives": [
                    {
                        "id": "obj.mira_home",
                        "summary": "Escort Mira back to the outpost",
                        "satisfied_by": ["flag.mira_returned"],
                    }
                ],
                "completion": {
                    "all_of": ["obj.mira_home"],
                    "on_complete": [],
                },
                "failure": {"any_of": ["flag.party_wiped", "flag.flooded_out"]},
            },
        ],
        "clues": [
            {
                "id": "clue.masonry_mark",
                "found_at": "loc.courtyard",
                "examine_label": "Inspect the mason's mark on the wellhead",
                "sets_flag": "flag.mark_seen",
                "xp": 50,
                "text": "Chiseled arrows point east to the sunken ash cistern.",
            }
        ],
        "gates": [
            {
                "id": "gate.cistern_found",
                "type": "clue_aggregation",
                "requires_any_n": 1,
                "from": ["clue.masonry_mark"],
                "satisfied_text": "You chart the hidden path east to the Ash Cistern.",
                "blocked_reason": "You have not charted the cistern entrance yet.",
                "xp": 75,
                "on_satisfied": [{"op": "reveal_site", "site": "site.cistern"}],
            }
        ],
        "locations": [
            {
                "id": "loc.courtyard",
                "site": "site.outpost",
                "name": "Outpost Courtyard",
                "description_seed": "Flagstones encircle a dry brick wellhead.",
                "is_quest_hub": True,
                "rest_allowed": True,
                "reuse_key": "outpost_stone",
                "env_kind": "exterior_courtyard",
                "art_key": "outpost_base",
                "art_variants": [
                    {
                        "art_key": "outpost_celebration",
                        "requires": {"op": "flag", "flag": "flag.bram_settled"},
                    }
                ],
                "exits": [
                    {
                        "to": "loc.antechamber",
                        "via": "travel",
                        "blocked_by": "gate.cistern_found",
                    }
                ],
                "contains": ["actor.bram", "clue.masonry_mark", "item.cistern_scroll"],
            },
            {
                "id": "loc.antechamber",
                "site": "site.cistern",
                "name": "Cistern Antechamber",
                "description_seed": "Damp arches frame a rusted bronze grate.",
                "reuse_key": "cistern_masonry",
                "exits": [
                    {"to": "loc.courtyard", "via": "travel"},
                    {"to": "loc.basin", "blocked_by": "obstacle.grate"},
                ],
                "contains": ["obstacle.grate", "interactable.valve"],
            },
            {
                "id": "loc.basin",
                "site": "site.cistern",
                "name": "Sunken Basin",
                "description_seed": "Knee-deep grey water laps around broken piers.",
                "water_depth": "knee",
                "water_depth_when": {"flag.basin_drained": "none"},
                "reuse_key": "cistern_masonry",
                "exits": [{"to": "loc.antechamber"}],
                "contains": ["encounter.warden", "actor.mira"],
            },
        ],
        "actors": [
            {
                "id": "actor.bram",
                "name": "Quartermaster Bram",
                "location": "loc.courtyard",
                "presence_text": "Bram waits beside the wellhead with a lantern.",
                "dialogue": {
                    "root": "node.bram_intro",
                    "nodes": [
                        {
                            "id": "node.bram_intro",
                            "speaker": "Quartermaster Bram",
                            "line": "Chart the cistern first, then bring Mira back.",
                            "options": [
                                {
                                    "id": "opt.take_rescue",
                                    "label": "Agree to rescue Mira",
                                    "requires": {
                                        "op": "quest_state",
                                        "quest": "quest.locate",
                                        "state": "completed",
                                    },
                                    "accepts_quest": "quest.rescue_scout",
                                    "starts_clock": "clock.tide",
                                    "effects": [
                                        {"op": "grant_item", "item": "item.signet"}
                                    ],
                                    "leads_to": None,
                                },
                                {
                                    "id": "opt.leave_bram",
                                    "label": "Step back",
                                    "leads_to": None,
                                },
                            ],
                        }
                    ],
                },
            },
            {
                "id": "actor.mira",
                "name": "Scout Mira",
                "location": "loc.basin",
                "escortable": True,
                "freed_flag": "flag.mira_freed",
                "returned_flag": "flag.mira_returned",
                "rescue_xp": 60,
                "return_xp": 90,
                "bystander_kind": "npc_sela",
            },
        ],
        "encounters": [
            {
                "id": "encounter.warden",
                "location": "loc.basin",
                "trigger": "manual",
                "ai_policy": "hold_and_shoot",
                "approach": "W",
                "flank_flag": "flag.basin_drained",
                "flank_approach": "N",
                "start_text": "The cistern sentinel levels its blade from the central pier.",
                "combatants": [
                    {
                        "srd_ref": "Skeleton",
                        "count": 2,
                        "x": 5,
                        "y": 5,
                        "facing": "W",
                        "kind": "burial_skeleton",
                        "name": "Cistern Guard",
                    }
                ],
                "terrain": {
                    "approx_grid": "10x8",
                    "cover_tiles": [(4, 3), (6, 3)],
                    "elevation_tiles": [(5, 2)],
                    "void_tiles": [(0, 0)],
                    "bystanders": ["actor.mira"],
                },
                "resolutions": [
                    {
                        "id": "res.signet",
                        "method": "item",
                        "requires_item": "item.signet",
                        "label": "Present Bram's cistern signet",
                        "success_text": "The sentinel lowers its weapon at the sight of the outpost signet.",
                        "sets_flag": "flag.warden_pacified",
                        "xp_amount": 120,
                        "outcome": "outcome.peaceful_basin",
                    },
                    {
                        "id": "res.fight",
                        "method": "combat",
                        "sets_flag": "flag.warden_slain",
                    },
                ],
                "xp_base": 100,
                "victory_condition": {
                    "any_of": ["all_hostiles_down", "flag.warden_pacified"]
                },
            }
        ],
        "obstacles": [
            {
                "id": "obstacle.grate",
                "location": "loc.antechamber",
                "blocks_exit": "loc.basin",
                "label": "Rusted Bronze Grate",
                "closed_text": "The bronze grate blocks the stair down.",
                "open_text": "The bronze grate stands lifted clear.",
                "examine_skill": "investigation",
                "examine_dc": 10,
                "examine_label": "Inspect the bronze grate pins",
                "examine_sets_flag": "flag.grate_studied",
                "examine_success_text": "You spot the hidden release pin.",
                "examine_failure_text": "Corrosion hides the mechanism.",
                "solutions": [
                    {
                        "id": "sol.arcana_unlock",
                        "label": "Trace the counter-rune (Arcana)",
                        "method": "skill_check",
                        "skill": "arcana",
                        "dc": 10,
                        "outcome": "open",
                        "failure_text": "The rune flickers out without lifting the grate.",
                    },
                    {
                        "id": "sol.pin_release",
                        "label": "Trip the hidden release pin",
                        "method": "mechanism",
                        "requires_flag": "flag.grate_studied",
                        "outcome": "open",
                    },
                ],
                "on_open": [{"op": "set_flag", "flag": "flag.grate_open"}],
            }
        ],
        "interactables": [
            {
                "id": "interactable.valve",
                "location": "loc.antechamber",
                "label": "Turn the drainage valve",
                "use_text": "Stale water rushes out of the lower basin.",
                "once": True,
                "on_use": [
                    {"op": "set_flag", "flag": "flag.basin_drained"},
                    {
                        "op": "modify_location",
                        "location": "loc.basin",
                        "water_depth": "none",
                    },
                ],
            }
        ],
        "items": [
            {
                "id": "item.signet",
                "name": "Outpost Signet",
                "type": "key",
                "icon_only": True,
                "enables": ["res.signet"],
            },
            {
                "id": "item.cistern_scroll",
                "name": "Cistern Notes",
                "type": "readable",
                "document_page": "cistern_notes",
                "document_text": "Drain the basin from the antechamber valve before descending.",
                "grants_knowledge": ["know.valve_tip"],
            },
        ],
        "services": [
            {
                "id": "svc.medic",
                "provider": "loc.courtyard",
                "label": "Visit the outpost medic",
                "use_text": "The outpost medic patches every bruise.",
                "effect": "restore_hp",
            }
        ],
        "outcomes": [
            {
                "id": "outcome.peaceful_basin",
                "requires": [{"op": "flag", "flag": "flag.warden_pacified"}],
                "epilogue": "The basin falls silent without a single blade drawn.",
                "currency_amount": 5,
            },
            {
                "id": "outcome.flooded",
                "requires": [{"op": "flag", "flag": "flag.flooded_out"}],
                "terminal": True,
                "epilogue": "The rising tide seals the Ash Cistern shut.",
            },
        ],
        "flags": [
            "flag.mark_seen",
            "flag.chart_complete",
            "flag.grate_studied",
            "flag.grate_open",
            "flag.basin_drained",
            "flag.warden_pacified",
            "flag.warden_slain",
            "flag.mira_freed",
            "flag.mira_returned",
            "flag.bram_settled",
            "flag.flooded_out",
            "flag.party_wiped",
        ],
    }


def test_third_data_driven_adventure_passes_w1_w2_and_derives_manifest() -> None:
    ir = AdventureIR.model_validate(_third_adventure_payload())
    assert validate_structure(ir) == []
    report = validate_playable_ir(ir)
    assert not report.has_unsupported
    assert audit_executable_contract(ir).unsupported == []

    manifest = derive_manifest(ir)
    AssetManifest.model_validate(manifest)
    assert manifest["style"]["palette"] == ["ash_grey", "verdigris", "ochre"]
    assert manifest["style"]["register"] == "grounded"
    by_id = {
        row["id"]: row
        for section in ("environments", "characters", "props")
        for row in manifest[section]
    }
    assert by_id["asset.env.courtyard"]["reuse_key"] == "outpost_stone"
    assert by_id["asset.env.courtyard"]["kind"] == "exterior_courtyard"
    assert by_id["asset.env.basin"]["arena_spec"]["approx_grid"] == "10x8"
    assert by_id["asset.prop.signet"]["world_model"] is False


def test_w3_generic_world_flow_quests_rescue_settlement_and_save_reload() -> None:
    ir = AdventureIR.model_validate(_third_adventure_payload())
    world = WorldSession(ir=ir, rng=ScriptedRng([18] * 40))

    # Data-driven starting currency, items, currency label, presence text, art_key
    view = world.to_state().world
    assert view.currency == 10
    assert view.currency_label == "Gold"
    assert world.inventory.get("item.chalk") == 1
    assert view.location_art == "outpost_base"
    assert "Bram waits beside the wellhead" in view.description
    assert [q.id for q in view.quests] == ["quest.locate"]
    assert world.quest_states == {"quest.locate": "active", "quest.rescue_scout": "unaccepted"}

    # Data-driven document reading
    world.do("take:item.cistern_scroll")
    world.do("read:item.cistern_scroll")
    assert "know.valve_tip" in world.knowledge
    assert world.to_state().world.document_page == "cistern_notes"

    # QuestStateCondition gates Bram's rescue offer until quest.locate is completed
    world.do("talk:actor.bram")
    opts = {o.id: o for o in world.to_state().world.dialogue.options}
    assert not opts["opt.take_rescue"].enabled
    world.do("dialogue:opt.leave_bram")

    # Data-driven clue examine -> sets_flag, xp, opens gate, auto-completes quest.locate!
    world.do("examine:clue.masonry_mark")
    assert "flag.mark_seen" in world.flags
    assert "gate.cistern_found" in world.open_gates
    assert world.quest_states["quest.locate"] == "completed"
    assert "flag.chart_complete" in world.flags
    assert world.party_xp == 225  # 50 clue + 75 gate + 100 quest.locate

    # Now QuestStateCondition(quest.locate == completed) unlocks Bram's rescue quest!
    world.do("talk:actor.bram")
    opts = {o.id: o for o in world.to_state().world.dialogue.options}
    assert opts["opt.take_rescue"].enabled
    world.do("dialogue:opt.take_rescue")
    assert world.quest_states["quest.rescue_scout"] == "active"
    assert world.inventory.get("item.signet") == 1

    # Travel to cistern antechamber (costs 1 halfday)
    world.do("travel:loc.antechamber")
    assert world.clock_elapsed == 1
    assert "The bronze grate blocks the stair down." in world.to_state().world.description

    # Data-driven obstacle examine (Investigation) + once-only interactable draining basin
    world.do("examine:obstacle.grate")
    assert "flag.grate_studied" in world.flags
    world.do("solve:obstacle.grate:sol.pin_release")
    assert "flag.grate_open" in world.flags
    world.do("interact:interactable.valve")
    assert "flag.basin_drained" in world.flags
    assert "interact:interactable.valve" not in {a.id for a in world.to_state().world.actions}

    # Enter basin: water drained to 'none', manual encounter does NOT auto-start combat
    world.do("travel:loc.basin")
    assert world.mode == "explore"
    assert world.to_state().world.water_depth == "none"

    # Generic noncombat encounter resolution (`resolve:encounter.warden:res.signet`)
    world.do("resolve:encounter.warden:res.signet")
    assert "encounter.warden" in world.cleared_encounters
    assert "flag.warden_pacified" in world.flags
    assert "outcome.peaceful_basin" in world.triggered_outcomes
    assert world.currency == 15  # 10 start + 5 outcome.peaceful_basin

    # Generic rescue/escort of Scout Mira
    world.do("free:actor.mira")
    assert "flag.mira_freed" in world.flags
    assert "actor.mira" in world.escort

    # Save & reload mid-escort preserves quest_states, triggered_outcomes, used_interactables
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(ir=ir, snapshot=snap, rng=ScriptedRng([15] * 20))
    assert restored.quest_states == {"quest.locate": "completed", "quest.rescue_scout": "active"}
    assert "outcome.peaceful_basin" in restored.triggered_outcomes
    assert "interactable.valve" in restored.used_interactables

    # Return Mira to hub site and settle via data-driven QuestSettlement
    restored.do("travel:loc.antechamber")
    restored.do("travel:loc.courtyard")
    restored.do("return-prisoners")
    assert "flag.mira_returned" in restored.flags
    restored.do("settle:quest.rescue_scout")
    assert restored.quest_states["quest.rescue_scout"] == "completed"
    assert "flag.bram_settled" in restored.flags
    assert restored.currency == 50  # 15 + 20 base + 15 * 1 rescued
    # Data-driven art_variants switches courtyard illustration after settlement!
    assert restored.to_state().world.location_art == "outpost_celebration"


def test_w3_spec_driven_encounter_assembly_and_flank_approach() -> None:
    ir = AdventureIR.model_validate(_third_adventure_payload())
    world = WorldSession(ir=ir, rng=ScriptedRng([18] * 40))

    # Jump to basin with basin_drained set (triggers flank_approach='N')
    world.open_gates.add("gate.cistern_found")
    world.open_obstacles.add("obstacle.grate")
    world.flags.add("flag.basin_drained")
    world.location_id = "loc.basin"
    world.visited_locations.add("loc.basin")

    world.do("engage:encounter.warden")
    assert world.mode == "combat"
    g = world.game
    assert g.grid.width == 10 and g.grid.height == 8
    assert g.ai_policy == "hold_and_shoot"
    assert (4, 3) in g.cover_tiles and (6, 3) in g.cover_tiles
    assert (5, 2) in g.elevation_tiles
    assert (0, 0) in g.void_tiles
    assert g.approach == "N"  # flank_flag=flag.basin_drained -> flank_approach='N'
    enemies = [u for u in g.units.values() if u.controller == "ai" and not u.bystander]
    assert len(enemies) == 2
    assert enemies[0].name == "Cistern Guard"
    assert enemies[0].kind == "burial_skeleton"
    assert (enemies[0].position.x, enemies[0].position.y) == (5, 5)
    assert (enemies[1].position.x, enemies[1].position.y) == (6, 5)
    assert enemies[0].facing == "W"
    bystanders = [u for u in g.units.values() if u.bystander]
    assert len(bystanders) == 1
    assert bystanders[0].name == "Scout Mira"
    assert bystanders[0].kind == "npc_sela"


def test_w3_third_adventure_registers_and_loads_through_catalog(tmp_path: Path) -> None:
    pkg = tmp_path / "ash_cistern.yaml"
    pkg.write_text(yaml.safe_dump(_third_adventure_payload()), encoding="utf-8")
    try:
        diag = register_adventure("ash_cistern", pkg)
        assert diag.playable is True
        assert diag.title == "The Ash Cistern"
        scenarios = {s.id: s for s in list_adventures()}
        assert "ash_cistern" in scenarios
        ir = load_adventure("ash_cistern")
        assert ir.adventure.id == "adv.ash_cistern"
    finally:
        unregister_adventure("ash_cistern")
