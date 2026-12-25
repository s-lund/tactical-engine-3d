"""Character store, SRD creator validation, spawn overlay, saves."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from adventure.arena import load_encounter
from adventure.world import WorldSession
from models import BackgroundAsi, CharacterDraft, SaveRecord, WorldSnapshot
from persist import JsonStore, new_save_id, now_iso, set_store
from srd.character import finalize_character, unit_from_character
from srd.kits import CLASS_SPECS


@pytest.fixture
def store(tmp_path):
    store = JsonStore(tmp_path)
    set_store(store)
    yield store
    set_store(None)


def _draft(**overrides) -> CharacterDraft:
    data = dict(
        name="Rook",
        species_id="human",
        background_id="soldier",
        class_id="fighter",
        background_asi=BackgroundAsi(
            mode="plus2_plus1", plus2="strength", plus1="constitution"
        ),
    )
    data.update(overrides)
    return CharacterDraft(**data)


def test_catalog_lists_every_class_spec():
    from srd.character import character_options

    options = character_options()
    live = {item.id for item in options.classes if item.selectable}
    assert set(CLASS_SPECS) <= live
    assert {item.id for item in options.species} == {
        "dragonborn",
        "dwarf",
        "elf",
        "gnome",
        "goliath",
        "halfling",
        "human",
        "orc",
        "tiefling",
    }
    assert {item.id for item in options.backgrounds} == {
        "acolyte",
        "criminal",
        "sage",
        "soldier",
    }
    fighter = next(item for item in options.classes if item.id == "fighter")
    assert fighter.suggested_kind == "fighter"
    sage = next(item for item in options.backgrounds if item.id == "sage")
    assert sage.abilities == ["constitution", "intelligence", "wisdom"]
    assert sage.skills == ["arcana", "history"]
    assert sage.feat == "magic_initiate_wizard"
    assert sage.feat_name == "Magic Initiate (Wizard)"
    assert sage.feat_wired is True
    assert sage.tool_name == "Calligrapher's Supplies"
    assert "Quarterstaff" in sage.equipment_a_names
    assert sage.equipment_b_gp == 50


def test_standard_array_rejects_duplicate_scores():
    with pytest.raises(ValueError, match="Standard Array"):
        finalize_character(
            _draft(
                score_method="standard",
                scores={
                    "strength": 15,
                    "dexterity": 15,
                    "constitution": 15,
                    "intelligence": 10,
                    "wisdom": 15,
                    "charisma": 15,
                },
            )
        )


def test_point_buy_rejects_overspend():
    with pytest.raises(ValueError, match="Point Buy"):
        finalize_character(
            _draft(
                score_method="point_buy",
                scores={
                    "strength": 15,
                    "dexterity": 15,
                    "constitution": 15,
                    "intelligence": 15,
                    "wisdom": 15,
                    "charisma": 15,
                },
            )
        )


def test_point_buy_accepts_exact_spend():
    # Fighter Standard Array by Class is a legal 27-point spend.
    record = finalize_character(
        _draft(
            score_method="point_buy",
            scores={
                "strength": 15,
                "dexterity": 14,
                "constitution": 13,
                "intelligence": 8,
                "wisdom": 10,
                "charisma": 12,
            },
        )
    )
    assert record.strength == 17
    assert record.constitution == 14


def test_finalize_overlays_scores_and_hp():
    record = finalize_character(_draft())
    assert record.strength == 17
    assert record.constitution == 14
    assert record.hp_max == 12
    assert record.kind == "fighter"
    assert record.fighting_style == "defense"
    unit = unit_from_character(record, (6, 12), "N")
    assert unit.strength == 17
    assert unit.hp == 12
    assert unit.armor_class == 17
    assert unit.attack_name == "Greatsword"


def test_wood_elf_rogue_speed():
    record = finalize_character(
        _draft(
            name="Ash",
            species_id="elf",
            lineage="wood_elf",
            background_id="criminal",
            class_id="rogue",
            background_asi=BackgroundAsi(
                mode="plus2_plus1", plus2="dexterity", plus1="constitution"
            ),
        )
    )
    assert record.kind == "elf_rogue"
    unit = unit_from_character(record, (7, 13), "N")
    assert unit.speed_feet == 35
    assert unit.movement_max == 7


def test_unwired_ability_rejected():
    with pytest.raises(ValueError, match="not wired"):
        finalize_character(
            _draft(
                class_id="wizard",
                background_id="sage",
                background_asi=BackgroundAsi(
                    mode="plus2_plus1", plus2="intelligence", plus1="constitution"
                ),
                cantrips=["fire_bolt", "light", "mage_hand"],
                prepared=["mage_armor", "magic_missile", "sleep", "ray_of_frost"],
            )
        )


def test_prepare_count_rejected():
    with pytest.raises(ValueError, match="Prepare"):
        finalize_character(
            _draft(
                class_id="wizard",
                background_id="sage",
                background_asi=BackgroundAsi(
                    mode="plus2_plus1", plus2="intelligence", plus1="constitution"
                ),
                cantrips=["fire_bolt", "light", "mage_hand"],
                prepared=[
                    "mage_armor",
                    "magic_missile",
                    "sleep",
                    "thunderwave",
                    "shield",
                ],
            )
        )


def test_barbarian_is_selectable():
    record = finalize_character(_draft(class_id="barbarian"))
    assert record.class_id == "barbarian"
    assert record.class_level == 1


def test_character_store_roundtrip(store):
    import main

    record = main.create_character(_draft())
    listed = main.list_characters()
    assert listed[0].id == record.id
    main.delete_character(record.id)
    assert main.list_characters() == []


def test_two_hero_mill_party(store):
    fighter = finalize_character(_draft(name="Rook"))
    wizard = finalize_character(
        _draft(
            name="Voss",
            background_id="sage",
            class_id="wizard",
            background_asi=BackgroundAsi(
                mode="plus2_plus1", plus2="intelligence", plus1="constitution"
            ),
        )
    )
    world = WorldSession(party=[fighter, wizard])
    state = world.to_state()
    assert [member.id for member in state.party] == [fighter.id, wizard.id]
    assert state.party[0].name == "Rook"
    encounter = world.ir.encounter("encounter.dogs")
    load_encounter(
        world.game,
        encounter,
        party_hp=world.party_hp,
        water_depth="ankle",
        party=world.party_slots,
    )
    players = [unit for unit in world.game.units.values() if unit.controller == "player"]
    assert len(players) == 2
    assert {unit.id for unit in players} == {fighter.id, wizard.id}


def test_save_load_roundtrip(store):
    import main
    from models import GameStartRequest, WorldDoAction
    from models import ActionRequest

    record = main.create_character(_draft())
    state = main.game_start(
        GameStartRequest(scenario_id="drowned_mill", party_ids=[record.id])
    )
    save_id = state.save_id
    assert state.mode == "explore"
    assert state.can_save is True
    assert save_id
    travel = next(
        action
        for action in state.world.actions
        if action.id.endswith("loc.loft") or "loft" in action.id
    )
    after = main.game_action(
        ActionRequest(action=WorldDoAction(action_id=travel.id))
    )
    location = after.world.location_id
    loaded = main.load_save(save_id)
    assert loaded.world.location_id == location
    assert loaded.save_id == save_id
    flags_before = set(loaded.world.flags)
    main.world_session.flags.add("flag.knows_kessel")
    main.world_session.inventory["item.pry_bar"] = 1
    main.world_session.item_names["item.pry_bar"] = "Pry bar"
    hp_max = loaded.party[0].hp_max
    main.world_session.party_hp[record.id] = (7, hp_max)
    main.write_save()
    again = main.load_save(save_id)
    assert again.world.location_id == location
    assert "flag.knows_kessel" in again.world.flags
    assert any(item.id == "item.pry_bar" for item in again.world.inventory)
    assert again.party[0].hp == 7
    assert flags_before <= set(again.world.flags)


def test_save_refused_in_combat_snapshot(store):
    import main

    snap = WorldSnapshot(mode="combat", location_id="loc.mill_floor")
    record = store.put_save(
        SaveRecord(
            id=new_save_id(),
            title="Bad",
            scenario_id="drowned_mill",
            party_ids=[],
            updated_at=now_iso(),
            world=snap,
        )
    )
    with pytest.raises(HTTPException) as exc:
        main.load_save(record.id)
    assert exc.value.status_code == 409


def test_manual_save_409_in_combat(store):
    import main

    fighter = finalize_character(_draft())
    store.put_character(fighter)
    world = WorldSession(party=[fighter])
    world.mode = "combat"
    previous = main.world_session
    previous_save = main.active_save_id
    main.world_session = world
    main.active_save_id = "slot"
    try:
        with pytest.raises(HTTPException) as exc:
            main.write_save()
        assert exc.value.status_code == 409
    finally:
        main.world_session = previous
        main.active_save_id = previous_save
