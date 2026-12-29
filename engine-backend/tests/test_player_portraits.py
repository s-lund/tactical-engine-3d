"""Decoupled player portraits (StoredPortrait): standalone portraits without UnitKind changes."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main
from adventure.resources import arena_copy, durable_copy
from character_art import appearance_options, effective_unit_portrait, portrait_options
from game import GameSession, party_views_from_units
from models import (
    CastAction,
    CharacterDraft,
    CharacterRecord,
    DecideAction,
    PartyMemberView,
    PartySlot,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from persist import JsonStore, set_store
from srd.character import finalize_character, suggest_kind, unit_from_character
from srd.dice import ScriptedRng
from adventure.progression import apply_class_level

ROOT = Path(__file__).resolve().parents[2]

EXPECTED_STANDALONE_IDS = (
    "goliath_male_barbarian",
    "goliath_female_fighter",
    "orc_male_fighter",
    "orc_female_ranger",
    "tiefling_female_warlock",
    "tiefling_male_bard",
    "human_female_paladin",
    "human_male_rogue",
    "elf_female_druid",
    "dwarf_female_fighter",
    "human_male_wizard",
    "human_male_paladin",
    "elf_female_ranger",
    "human_female_rogue",
    "human_male_cleric",
    "orc_female_barbarian",
    "goliath_female_monk",
    "elf_female_sorcerer",
    "human_male_warlock",
    "tiefling_male_fighter",
)

DWARF_LOOK = dict(
    body="dwarf",
    face="dwarf",
    height=-0.1,
    build=0.2,
    sliders={"jaw": 0.2},
    hair="braids",
    beard=None,
    hair_colour="#93482a",
    skin="#d3a585",
    eyes="#4577a3",
)

DWARF_HERO = dict(
    name="Bryn",
    species_id="dwarf",
    class_id="fighter",
    background_id="soldier",
    look=DWARF_LOOK,
)

HUMAN_PALADIN_HERO = dict(
    name="Sera",
    species_id="human",
    class_id="paladin",
    background_id="soldier",
)

HUMAN_ROGUE_HERO = dict(
    name="Corvus",
    species_id="human",
    class_id="rogue",
    background_id="criminal",
)

FALLBACK_SPECIES_HERO = dict(
    name="Rhael",
    species_id="dragonborn",
    lineage="bronze",
    class_id="paladin",
    background_id="soldier",
)


@pytest.fixture
def store(tmp_path):
    return JsonStore(tmp_path)


@pytest.fixture
def client(store, monkeypatch):
    set_store(store)
    monkeypatch.setattr(main, "world_session", None)
    monkeypatch.setattr(main, "session", main.GameSession())
    monkeypatch.setattr(main, "active_save_id", None)
    monkeypatch.setattr(main, "active_scenario_id", None)
    yield TestClient(main.app)
    set_store(None)


def test_appearances_stays_14_and_portraits_returns_all_34(client):
    appearances = client.get("/meta/appearances")
    assert appearances.status_code == 200
    app_rows = appearances.json()
    assert len(app_rows) == 14
    app_kinds = {row["kind"] for row in app_rows}

    portraits = client.get("/meta/portraits")
    assert portraits.status_code == 200
    port_rows = portraits.json()
    assert len(port_rows) == 34

    full_rows = [row for row in port_rows if row["kind"] is not None]
    standalone_rows = [row for row in port_rows if row["kind"] is None]
    assert len(full_rows) == 14
    assert {row["id"] for row in full_rows} == app_kinds
    assert all(row["id"] == row["kind"] for row in full_rows)

    assert len(standalone_rows) == 20
    assert {row["id"] for row in standalone_rows} == set(EXPECTED_STANDALONE_IDS)
    assert app_kinds.isdisjoint(EXPECTED_STANDALONE_IDS)
    assert len({row["label"] for row in port_rows}) == len(port_rows)
    for row in port_rows:
        assert row["label"]
        assert row["portrait_url"].startswith("/assets/")
        rel = row["portrait_url"].removeprefix("/assets/")
        assert (ROOT / "assets" / rel).is_file(), rel


def test_openapi_schema_excludes_portrait_field_and_route():
    schema = json.dumps(main.app.openapi())
    assert '"portrait"' not in schema
    assert "/meta/portraits" not in schema


def test_records_without_portrait_serialize_identically(store):
    plain = finalize_character(CharacterDraft(**HUMAN_PALADIN_HERO), character_id="same")
    with_portrait = finalize_character(
        CharacterDraft(**HUMAN_PALADIN_HERO, portrait="human_female_paladin"),
        character_id="same",
    )
    assert plain.portrait is None
    assert with_portrait.portrait == "human_female_paladin"
    assert "portrait" not in plain.model_dump()
    assert "portrait" not in plain.model_dump_json()
    assert with_portrait.model_dump(exclude={"portrait"}) == plain.model_dump()

    store.put_character(plain)
    path = next(store.characters_dir.glob("*.json"))
    before = path.read_bytes()
    assert b'"portrait"' not in before
    store.put_character(store.get_character(plain.id))
    assert path.read_bytes() == before

    unit = unit_from_character(plain, (3, 3), "S")
    assert "portrait" not in unit.model_dump()
    views = party_views_from_units([unit])
    assert len(views) == 1 and "portrait" not in views[0].model_dump()


def test_standalone_portrait_roundtrip_for_3d_and_fallback_species(client, tmp_path):
    # Preview, create, patch, reload, party, and combat for both a 3D-body hero
    # (dwarf + HeroLook) and fallback-figure heroes (dragonborn, halfling).
    preview_dwarf = client.post(
        "/characters/preview",
        json={**DWARF_HERO, "portrait": "dwarf_female_fighter"},
    )
    assert preview_dwarf.status_code == 200, preview_dwarf.text
    p_rec = preview_dwarf.json()["record"]
    assert p_rec["kind"] == suggest_kind("dwarf", "fighter")
    assert p_rec["portrait"] == "dwarf_female_fighter"
    assert p_rec["look"] == DWARF_LOOK

    created_dwarf = client.post(
        "/characters",
        json={**DWARF_HERO, "portrait": "dwarf_female_fighter"},
    )
    assert created_dwarf.status_code == 200, created_dwarf.text
    dwarf_id = created_dwarf.json()["id"]
    assert created_dwarf.json()["kind"] == suggest_kind("dwarf", "fighter")
    assert created_dwarf.json()["portrait"] == "dwarf_female_fighter"

    created_paladin = client.post(
        "/characters",
        json={**HUMAN_PALADIN_HERO, "portrait": "human_female_paladin"},
    )
    assert created_paladin.status_code == 200, created_paladin.text
    paladin_id = created_paladin.json()["id"]
    assert created_paladin.json()["kind"] == suggest_kind("human", "paladin")
    assert created_paladin.json()["portrait"] == "human_female_paladin"

    created_rogue = client.post(
        "/characters",
        json={**HUMAN_ROGUE_HERO, "portrait": "human_male_rogue"},
    )
    assert created_rogue.status_code == 200, created_rogue.text
    rogue_id = created_rogue.json()["id"]
    assert created_rogue.json()["kind"] == suggest_kind("human", "rogue")
    assert created_rogue.json()["portrait"] == "human_male_rogue"

    created_fallback = client.post(
        "/characters",
        json={**FALLBACK_SPECIES_HERO, "portrait": "elf_female_druid"},
    )
    assert created_fallback.status_code == 200, created_fallback.text
    assert created_fallback.json()["kind"] == suggest_kind("dragonborn", "paladin")
    assert created_fallback.json()["portrait"] == "elf_female_druid"

    # Disk reload preserves standalone portrait alongside look and kind.
    reloaded = JsonStore(tmp_path).get_character(dwarf_id)
    assert reloaded.portrait == "dwarf_female_fighter"
    assert reloaded.look == DWARF_LOOK

    # PATCH /characters/{id} updates and clears portrait cleanly.
    patched = client.patch(
        f"/characters/{rogue_id}",
        json={**HUMAN_ROGUE_HERO, "portrait": "elf_female_druid"},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["portrait"] == "elf_female_druid"

    # PATCH /characters/{id}/appearance keeps existing callers unbroken and supports optional portrait.
    keep_portrait = client.patch(
        f"/characters/{rogue_id}/appearance",
        json={"kind": "elf_rogue"},
    )
    assert keep_portrait.status_code == 200, keep_portrait.text
    assert keep_portrait.json()["kind"] == "elf_rogue"
    assert keep_portrait.json()["portrait"] == "elf_female_druid"

    swap_portrait = client.patch(
        f"/characters/{rogue_id}/appearance",
        json={"kind": "elf_rogue", "portrait": "human_male_rogue"},
    )
    assert swap_portrait.status_code == 200, swap_portrait.text
    assert swap_portrait.json()["portrait"] == "human_male_rogue"

    # Saved party preserves portraits.
    party_ids = [dwarf_id, paladin_id, rogue_id]
    party_res = client.post("/parties", json={"name": "Three", "character_ids": party_ids})
    assert party_res.status_code == 200, party_res.text
    by_member = {m["id"]: m for m in party_res.json()["members"]}
    assert by_member[dwarf_id]["portrait"] == "dwarf_female_fighter"
    assert by_member[paladin_id]["portrait"] == "human_female_paladin"
    assert by_member[rogue_id]["portrait"] == "human_male_rogue"

    # Starting combat propagates portrait to Unit and PartyMemberView while kind stays valid UnitKind.
    valid_kinds = {row["kind"] for row in appearance_options()}
    start_res = client.post(
        "/game/start",
        json={"scenario_id": "sandbox", "party_ids": party_ids},
    )
    assert start_res.status_code == 200, start_res.text
    state = start_res.json()
    units = {u["id"]: u for u in state["units"]}
    party_views = {p["id"]: p for p in state["party"]}
    for cid, expected_portrait in (
        (dwarf_id, "dwarf_female_fighter"),
        (paladin_id, "human_female_paladin"),
        (rogue_id, "human_male_rogue"),
    ):
        assert units[cid]["kind"] in valid_kinds
        assert units[cid]["portrait"] == expected_portrait
        assert party_views[cid]["kind"] == units[cid]["kind"]
        assert party_views[cid]["portrait"] == expected_portrait

    # Explore adventure (Drowned Mill) propagates portrait to PartyMemberView.
    mill = client.post(
        f"/parties/{party_res.json()['id']}/adventures",
        json={"scenario_id": "drowned_mill", "revision": party_res.json()["revision"]},
    )
    assert mill.status_code == 200, mill.text
    mill_party = {p["id"]: p for p in mill.json()["party"]}
    assert mill_party[dwarf_id]["portrait"] == "dwarf_female_fighter"
    assert mill_party[paladin_id]["portrait"] == "human_female_paladin"
    assert mill_party[rogue_id]["portrait"] == "human_male_rogue"


@pytest.mark.parametrize("bad_id", ["unknown_hero", "goblin_spear", "wren", "not_a_portrait", "dragonborn_paladin"])
def test_unknown_portrait_ids_rejected_with_400(client, bad_id):
    assert client.post("/characters/preview", json={**HUMAN_PALADIN_HERO, "portrait": bad_id}).status_code == 400
    assert client.post("/characters", json={**HUMAN_PALADIN_HERO, "portrait": bad_id}).status_code == 400

    valid = client.post("/characters", json=HUMAN_PALADIN_HERO)
    assert valid.status_code == 200
    cid = valid.json()["id"]
    assert client.patch(f"/characters/{cid}", json={**HUMAN_PALADIN_HERO, "portrait": bad_id}).status_code == 400
    assert (
        client.patch(
            f"/characters/{cid}/appearance",
            json={"kind": "dwarf_paladin", "portrait": bad_id},
        ).status_code
        == 400
    )


@pytest.mark.parametrize("malformed", ["../evil", "BAD_CASE", "", "a" * 65, 123, "has space"])
def test_malformed_portrait_ids_refused_by_models(malformed):
    with pytest.raises(ValueError):
        CharacterDraft(**HUMAN_PALADIN_HERO, portrait=malformed)
    base = finalize_character(CharacterDraft(**HUMAN_PALADIN_HERO)).model_dump()
    with pytest.raises(ValueError):
        CharacterRecord(**base, portrait=malformed)
    with pytest.raises(ValueError):
        Unit(id="u1", name="U", kind="fighter", controller="player", position=Vec3(x=0, y=0), portrait=malformed)
    with pytest.raises(ValueError):
        PartyMemberView(id="u1", name="U", kind="fighter", hp=10, hp_max=10, portrait=malformed)


def test_wild_shape_suppresses_humanoid_portrait_and_restores_on_revert():
    """Druid → Wild Shape, rules/SRD_CC_v5.2.pdf: beast form shows beast portrait, not humanoid portrait."""
    druid_record = finalize_character(
        CharacterDraft(
            name="Rowan",
            species_id="orc",
            class_id="druid",
            background_id="acolyte",
            portrait="orc_female_ranger",
        ),
        character_id="druid-1",
    )
    assert druid_record.kind == "woodland_druid"
    assert druid_record.portrait == "orc_female_ranger"

    game = GameSession(rng=ScriptedRng([19, 17, 3] * 20))
    druid = unit_from_character(druid_record, (6, 6), "S")
    apply_class_level(druid, 4)
    druid.wild_shape_forms = ["wolf", "rat", "black_bear"]
    foe = Unit(
        id="foe",
        name="Foe",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=7, y=6),
        attack_name="Spear",
        damage_modifier=1,
        hp=30,
        hp_max=30,
    )
    game.units = {u.id: u for u in (druid, foe)}
    game.apply(SelectAction(unit_id=druid.id))

    # Normal form displays standalone portrait on both Unit and PartyMemberView.
    before = game.to_state()
    assert before.units[0].portrait == "orc_female_ranger"
    assert before.party[0].portrait == "orc_female_ranger"

    # Transform to Wolf: beast kind, humanoid portrait suppressed.
    decision = game.apply(CastAction(unit_id=druid.id, ability_id="wild_shape")).pending_decision
    assert decision is not None
    game.apply(DecideAction(decision_id=decision.id, option_id="wolf"))
    game.apply(SettleCombatAction())

    wolf_state = game.to_state()
    wolf_unit = next(u for u in wolf_state.units if u.id == druid.id)
    wolf_party = next(p for p in wolf_state.party if p.id == druid.id)
    assert wolf_unit.kind == "wild_shape_wolf"
    assert wolf_unit.portrait is None
    assert "portrait" not in wolf_unit.model_dump()
    assert wolf_party.kind == "wild_shape_wolf"
    assert wolf_party.portrait is None
    assert "portrait" not in wolf_party.model_dump()

    # Survives durable_copy / arena_copy while transformed.
    reloaded = arena_copy(Unit.model_validate_json(durable_copy(druid).model_dump_json()), druid)
    assert reloaded.kind == "wild_shape_wolf"
    assert effective_unit_portrait(reloaded) is None

    # Switching directly to Black Bear keeps portrait suppressed and backup intact.
    druid.bonus_available = True
    decision2 = game.apply(CastAction(unit_id=druid.id, ability_id="wild_shape")).pending_decision
    assert decision2 is not None
    game.apply(DecideAction(decision_id=decision2.id, option_id="black_bear"))
    game.apply(SettleCombatAction())
    assert druid.kind == "wild_shape_black_bear"
    assert druid.portrait is None

    # Leaving Wild Shape restores both humanoid kind and standalone portrait.
    druid.bonus_available = True
    game.apply(CastAction(unit_id=druid.id, ability_id="wild_shape_end"))
    after = game.to_state()
    after_unit = next(u for u in after.units if u.id == druid.id)
    after_party = next(p for p in after.party if p.id == druid.id)
    assert after_unit.kind == "woodland_druid"
    assert after_unit.portrait == "orc_female_ranger"
    assert after_party.kind == "woodland_druid"
    assert after_party.portrait == "orc_female_ranger"
