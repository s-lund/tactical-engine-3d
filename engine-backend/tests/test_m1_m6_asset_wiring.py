"""Regression tests for M1-M6 asset integration and runtime wiring.

Canonical rules authority: rules/SRD_CC_v5.2.pdf (attribution in NOTICE).
- Find Steed (pp. 130-131), Summon Dragon (pp. 166-167), Animate Dead (p. 108),
  Shield (p. 161), Paladin (p. 54), Druid (p. 42), Weapons (p. 91).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from campaign_arcs_smoking_bay import (
    SMOKING_BAY_MAP_URL,
    SMOKING_BAY_PORTRAITS,
    SMOKING_BAY_SCENES,
)
from character_art import appearance_options
from game import GameSession
from models import CharacterDraft, CharacterRecord, Unit, Vec3, weapon_projectile_asset
from srd.abilities import get_ability
from srd.c5_classes import make_steed_unit
from srd.c5_l3_remaining import make_animated_undead
from srd.c5_l4_l6_spells import make_draconic_spirit_unit
from srd.character import CLASS_KIND, finalize_character, suggest_kind, unit_from_character
from srd.classes import KIND_TO_KIT
from srd.creatures_smoking_bay import SMOKING_BAY_STANDIN_KINDS

ROOT = Path(__file__).resolve().parents[2]


def test_weapon_projectile_asset_resolves_arrows_and_bolts():
    bow = Unit(
        id="archer",
        name="Archer",
        kind="ranger",
        controller="player",
        position=Vec3(x=1, y=1, z=0),
        attack_name="Longbow",
        equipped_weapon_id="longbow",
        projectile_style="missile",
        projectile_asset="mage_bolt",
    )
    xbow = Unit(
        id="bandit",
        name="Crossbowman",
        kind="river_bandit",
        controller="ai",
        position=Vec3(x=4, y=1, z=0),
        attack_name="Light Crossbow",
        equipped_weapon_id="light_crossbow",
        projectile_style="missile",
        projectile_asset="mage_bolt",
    )
    orb = Unit(
        id="wizard",
        name="Wizard",
        kind="mage",
        controller="player",
        position=Vec3(x=2, y=1, z=0),
        attack_name="Fire Bolt",
        projectile_style="orb",
        projectile_asset="fire_bolt",
    )
    assert weapon_projectile_asset(bow) == "arrow"
    assert weapon_projectile_asset(xbow) == "crossbow_bolt"
    assert weapon_projectile_asset(orb) == "fire_bolt"


def test_summons_and_undead_use_native_unit_kinds():
    paladin = Unit(
        id="pal-1",
        name="Torin",
        kind="dwarf_paladin",
        controller="player",
        position=Vec3(x=2, y=2, z=0),
        class_kit="paladin",
        class_level=5,
    )
    steed = make_steed_unit(paladin, (3, 2), steed_type="celestial")
    assert steed.kind == "otherworldly_steed"

    wizard = Unit(
        id="wiz-1",
        name="Elara",
        kind="elf_mage",
        controller="player",
        position=Vec3(x=2, y=2, z=0),
        class_kit="wizard",
        class_level=9,
    )
    dragon = make_draconic_spirit_unit(wizard, (4, 2), shared_element="fire", slot_level=5)
    assert dragon.kind == "draconic_spirit"

    zombie = make_animated_undead(wizard, (5, 2), kind="zombie")
    skeleton = make_animated_undead(wizard, (6, 2), kind="skeleton")
    assert zombie.kind == "zombie"
    assert skeleton.kind == "skeleton"


@pytest.mark.parametrize(("kit", "previous"), [
    ("bard", "mage"),
    ("sorcerer", "mage"),
    ("monk", "elf_rogue"),
])
def test_class_art_preserves_saved_appearance_and_kit(kit, previous):
    assert suggest_kind("human", "rogue") == "elf_rogue"
    assert suggest_kind("human", "wizard") == "mage"
    assert KIND_TO_KIT[kit] == kit
    assert kit in {option["kind"] for option in appearance_options()}
    draft = CharacterDraft(name="River", species_id="human", class_id=kit, background_id="soldier")
    default = finalize_character(draft, character_id="river")
    chosen = finalize_character(draft.model_copy(update={"appearance_kind": previous}), character_id="river")
    saved = CharacterRecord.model_validate_json(chosen.model_dump_json())
    assert default.kind == kit and saved.kind == previous
    assert default.model_dump(exclude={"kind"}) == saved.model_dump(exclude={"kind"})
    hero, legacy = (unit_from_character(record, (3, 3), "S") for record in (default, saved))
    assert hero.kind == kit and legacy.kind == previous
    assert hero.class_kit == legacy.class_kit == kit
    assert hero.model_dump(exclude={"kind"}) == legacy.model_dump(exclude={"kind"})
    session = GameSession()
    getattr(session, f"place_{kit}_art_demo")()
    assert session.units[f"{kit}-1"].kind == kit
    assert session.units[f"{kit}-1"].equipped_weapon_id == hero.equipped_weapon_id

    # A different class can also select the new art without inheriting its kit.
    other = draft.model_copy(update={"class_id": "warlock", "appearance_kind": kit})
    swapped = unit_from_character(finalize_character(other), (3, 3), "S")
    assert (swapped.kind, swapped.class_kit) == (kit, "warlock")


def test_paladin_and_druid_appearances_wired():
    assert CLASS_KIND["paladin"] == "dwarf_paladin"
    assert CLASS_KIND["druid"] == "woodland_druid"
    assert KIND_TO_KIT["dwarf_paladin"] == "paladin"
    assert KIND_TO_KIT["woodland_druid"] == "druid"
    assert suggest_kind("dwarf", "paladin") == "dwarf_paladin"
    assert suggest_kind("human", "druid") == "woodland_druid"

    options = {row["kind"]: row for row in appearance_options()}
    assert "dwarf_paladin" in options
    assert "woodland_druid" in options
    for kind in ("dwarf_paladin", "woodland_druid"):
        idle_rel = options[kind]["idle_url"].removeprefix("/assets/")
        port_rel = options[kind]["portrait_url"].removeprefix("/assets/")
        assert (ROOT / "assets" / idle_rel).is_file()
        assert (ROOT / "assets" / port_rel).is_file()


def test_smoking_bay_native_kinds_scenes_and_portraits():
    assert SMOKING_BAY_STANDIN_KINDS["giant_sea_serpent"] == "giant_sea_serpent"
    assert SMOKING_BAY_STANDIN_KINDS["azure_king"] == "azure_king"
    assert SMOKING_BAY_STANDIN_KINDS["sapphire_enchantress"] == "sapphire_enchantress"
    assert SMOKING_BAY_STANDIN_KINDS["crystalline_skeleton_partial"] == "crystalline_skeleton"
    assert SMOKING_BAY_STANDIN_KINDS["crystalline_skeleton_colossus"] == "crystalline_skeleton"

    assert SMOKING_BAY_MAP_URL.endswith("/smoking_bay_chart-v1.png")
    for loc_id, url in SMOKING_BAY_SCENES.items():
        assert "/scenes/blackmarsh_smoking_bay/" in url, loc_id
        assert (ROOT / "assets" / url.removeprefix("/assets/")).is_file(), loc_id

    for key in ("thil", "neptar", "travvarn", "devers", "mermaid", "azure_king", "sapphire"):
        assert key in SMOKING_BAY_PORTRAITS
        url = SMOKING_BAY_PORTRAITS[key][2]
        assert (ROOT / "assets" / url.removeprefix("/assets/")).is_file(), key


def test_new_ability_icons_and_check_demos():
    for ability_id, expected_icon in [
        ("shield", "shield"),
        ("alchemists_fire", "alchemists_fire"),
        ("oil_flask", "oil_flask"),
        ("grapple", "grapple"),
        ("stabilize", "stabilize"),
    ]:
        ab = get_ability(ability_id)
        assert ab is not None and ab.icon == expected_icon

    for kind in (
        "giant_sea_serpent",
        "crystalline_skeleton",
        "azure_king",
        "sapphire_enchantress",
        "otherworldly_steed",
        "draconic_spirit",
        "dwarf_paladin",
        "woodland_druid",
    ):
        session = GameSession()
        getattr(session, f"place_{kind}_demo")()
        assert any(u.kind == kind for u in session.units.values()), kind
