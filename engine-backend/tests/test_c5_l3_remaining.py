"""Comprehensive pytest suite for all 22 remaining Level 3 SRD 5.2 spells.

Canonical source: Spell Descriptions & Monsters, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Tests every single one of the 22 remaining L3 spells across:
- Exact SRD 5.2 class-list membership, spell specs, ritual tags, HUD icon keys & registration
- All 7 combat / tactical spells (Conjure Animals, Wind Wall, Blink, Plant Growth,
  Animate Dead, Magic Circle, Gaseous Form) + upcasting, saves, Concentration & cleanup
- All 15 exploration / utility / ritual spells (Remove Curse, Water Breathing, Water Walk,
  Tiny Hut, Speak with Dead, Speak with Plants, Sending, Tongues, Clairvoyance, Major Image,
  Meld into Stone, Nondetection, Phantom Steed, Create Food and Water, Glyph of Warding)
  across both combat paths/refusals and exploration/ritual/Ritual Adept paths + zero-spend Cancel.
"""
from __future__ import annotations

import random
from dataclasses import replace

import pytest

from adventure.catalog import load_adventure
from adventure.w5_l3_world import W5L3SpellsWorld
from adventure.world import WorldSession
from tactical_checks import AwaitCheck, _checks
from game import GameSession
from game_c5_l3_remaining import C5L3RemainingMixin
from models import (
    AreaEffect,
    CharacterDraft,
    SpellSelection,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, AbilityDef
from srd.c5_l3_remaining import (
    GLYPH_OF_WARDING_COST_GP,
    L3_EXPLORATION_ONLY_COMBAT_REASONS,
    L3_REMAINING_FOLLOWUPS,
    L3_REMAINING_ICON_IDS,
    L3_REMAINING_RITUAL_SPELLS,
    L3_REMAINING_SPELL_LISTS,
    L3_REMAINING_SPELL_SPECS,
    L3_REMAINING_SPELLS,
    MAGIC_CIRCLE_COST_GP,
    NONDETECTION_COST_GP,
    ONE_HOUR_ROUNDS,
    TWENTY_FOUR_HOURS_ROUNDS,
    available_l3_plus_ranks,
    install_c5_l3_remaining_abilities,
    l3_remaining_disabled_reason,
    spend_l3_plus_slot,
)
from srd.c5_l3_spells import C5_L3_SPELLS
from srd.character import finalize_character
from srd.dice import ScriptedRng


# ---------------------------------------------------------------------------
# Lightweight test harnesses (zero edits to core GameSession / WorldSession)
# ---------------------------------------------------------------------------

class UpcastUnit(Unit):
    """Test-only Unit subclass exposing L4–L6 slots to verify pre- and post-c5-spine upcasting."""
    spell_slots_4: int = 0
    spell_slots_5: int = 0
    spell_slots_6: int = 0


class L3RemainingGame(GameSession):
    """GameSession alias (C5L3RemainingMixin is integrated directly into GameSession)."""


class L3RemainingWorld(WorldSession):
    """WorldSession alias (W5L3SpellsWorld is integrated directly into WorldSession)."""


@pytest.fixture(scope="module", autouse=True)
def l3_abilities() -> dict[str, AbilityDef]:
    """Install all 22 remaining L3 spells + follow-ups into ABILITIES for this test module."""
    before = set(ABILITIES)
    install_c5_l3_remaining_abilities(ABILITIES, AbilityDef)
    try:
        yield ABILITIES
    finally:
        for k in set(ABILITIES) - before:
            ABILITIES.pop(k, None)


def _run_with_decisions(fn, choices: dict[str, str]):
    """Drive the real feature_choices.choose / AwaitCheck replay loop."""
    answers = []
    for _ in range(10):
        token = _checks.set({"answers": answers, "index": 0})
        try:
            return fn()
        except AwaitCheck as err:
            chosen = choices.get(err.kind, "skip")
            answers.append((err.result, (chosen, {})))
        finally:
            _checks.reset(token)
    raise AssertionError("Exceeded decision replay limit.")


def _hero(
    uid: str,
    name: str,
    kit: str,
    x: int,
    y: int,
    *,
    granted: list[str] | None = None,
    slots3: int = 3,
    slots4: int = 0,
    slots5: int = 0,
    slots6: int = 0,
    controller: str = "player",
    creature_type: str = "humanoid",
    size: str = "medium",
    **extra,
) -> UpcastUnit:
    base = dict(
        id=uid,
        name=name,
        kind="mage" if kit in {"wizard", "sorcerer"} else "cleric" if kit == "cleric" else "fighter",
        controller=controller,
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        class_level=5,
        proficiency_bonus=3,
        hp=45,
        hp_max=45,
        armor_class=15,
        strength=12,
        dexterity=14,
        constitution=14,
        intelligence=18,
        wisdom=18,
        charisma=16,
        speed_feet=30,
        movement_max=6,
        movement_remaining=6,
        spell_slots_1=4,
        spell_slots_1_max=4,
        spell_slots_2=3,
        spell_slots_2_max=3,
        spell_slots_3=slots3,
        spell_slots_3_max=max(2, slots3),
        spell_slots_4=slots4,
        spell_slots_5=slots5,
        spell_slots_6=slots6,
        granted_abilities=list(granted or []),
        creature_type=creature_type,
        size=size,
    )
    base.update(extra)
    return UpcastUnit(**base)


def _foe(
    uid: str,
    name: str,
    x: int,
    y: int,
    *,
    hp: int = 40,
    creature_type: str = "humanoid",
    size: str = "medium",
    **extra,
) -> UpcastUnit:
    return _hero(
        uid, name, "fighter", x, y,
        controller="ai", hp=hp, hp_max=hp,
        strength=10, dexterity=10, constitution=12, intelligence=10, wisdom=10, charisma=8,
        creature_type=creature_type, size=size, slots3=0, **extra,
    )


def _game(units: list[Unit], rolls: list[int] | None = None) -> L3RemainingGame:
    g = L3RemainingGame(rng=ScriptedRng(rolls or [10] * 300))
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - i for i, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = units[0].id
    g.selected_unit_id = units[0].id
    g.show_deployment_zone = False
    g.deployment_pending = False
    g._refresh_visibility()
    return g


def _world_with_caster(
    slug: str,
    *,
    kit: str,
    granted: list[str],
    spellbook: list[str] | None = None,
    slots3: int = 3,
    slots4: int = 0,
    currency: int = 500,
    seed: int = 19,
) -> tuple[L3RemainingWorld, Unit]:
    rec = finalize_character(
        CharacterDraft(
            name="Lyra",
            species_id="human",
            class_id=kit,
            background_id="sage",
            divine_order="thaumaturge" if kit == "cleric" else "",
            primal_order="magician" if kit == "druid" else "",
        )
    )
    rec.spell_selection = SpellSelection(
        cantrips=[],
        prepared=list(granted),
        spellbook=list(spellbook or []),
    )
    world = L3RemainingWorld(load_adventure(slug), rng=random.Random(seed), party=[rec])
    world.currency = currency
    uid = world.party_slots[0].id
    caster = world._resource_units()[uid]
    # Upgrade unit in resource bag so L3/L4 slots & granted abilities are ready.
    caster.class_level = 5
    caster.proficiency_bonus = 3
    caster.spell_slots_3 = slots3
    caster.spell_slots_3_max = max(2, slots3)
    caster.granted_abilities = list(granted)
    if slots4 > 0:
        caster.spell_slots_4 = slots4
        caster.spell_slots_4_max = max(caster.spell_slots_4_max, slots4)
    return world, caster


# ===========================================================================
# 1. Catalog, Class Lists, Rituals, Icons & Slot-3..6 Helpers
# ===========================================================================

def test_all_22_spells_catalog_class_lists_and_42_total(l3_abilities):
    """SRD 5.2 Spell Descriptions: verify all 22 remaining L3 spells complete 42/42 coverage."""
    assert len(L3_REMAINING_SPELLS) == 22
    assert len(L3_REMAINING_SPELL_LISTS) == 22
    assert len(L3_REMAINING_SPELL_SPECS) == 22
    assert len(L3_REMAINING_ICON_IDS) == 22
    assert set(L3_REMAINING_ICON_IDS) == set(L3_REMAINING_SPELLS)

    # Zero overlap with the 20 already-shipped L3 spells (15 in C5_L3_SPELLS + 5 earlier: fireball, fear, fly, mass_healing_word, revivify)
    earlier_l3 = C5_L3_SPELLS | {"fireball", "fear", "fly", "mass_healing_word", "revivify"}
    assert len(earlier_l3) == 20
    assert earlier_l3.isdisjoint(L3_REMAINING_SPELLS)
    assert len(earlier_l3 | L3_REMAINING_SPELLS) == 42

    # Every one of the 22 spells + 5 follow-ups registered cleanly
    for sid in L3_REMAINING_SPELLS | L3_REMAINING_FOLLOWUPS:
        assert sid in l3_abilities, f"Missing ability registration: {sid}"

    # Exact SRD 5.2 class-list spot checks across all 22 spells
    assert L3_REMAINING_SPELL_LISTS["conjure_animals"] == ["druid", "ranger"]
    assert L3_REMAINING_SPELL_LISTS["wind_wall"] == ["druid", "ranger"]
    assert L3_REMAINING_SPELL_LISTS["blink"] == ["sorcerer", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["plant_growth"] == ["bard", "druid", "ranger"]
    assert L3_REMAINING_SPELL_LISTS["animate_dead"] == ["cleric", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["magic_circle"] == ["cleric", "paladin", "warlock", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["gaseous_form"] == ["sorcerer", "warlock", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["remove_curse"] == ["cleric", "paladin", "warlock", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["water_breathing"] == ["druid", "ranger", "sorcerer", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["water_walk"] == ["cleric", "druid", "ranger", "sorcerer"]
    assert L3_REMAINING_SPELL_LISTS["tiny_hut"] == ["bard", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["speak_with_dead"] == ["bard", "cleric", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["speak_with_plants"] == ["bard", "druid", "ranger"]
    assert L3_REMAINING_SPELL_LISTS["sending"] == ["bard", "cleric", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["tongues"] == ["bard", "cleric", "sorcerer", "warlock", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["clairvoyance"] == ["bard", "cleric", "sorcerer", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["major_image"] == ["bard", "sorcerer", "warlock", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["meld_into_stone"] == ["cleric", "druid", "ranger"]
    assert L3_REMAINING_SPELL_LISTS["nondetection"] == ["bard", "ranger", "wizard"]
    assert L3_REMAINING_SPELL_LISTS["phantom_steed"] == ["wizard"]
    assert L3_REMAINING_SPELL_LISTS["create_food_and_water"] == ["cleric", "paladin"]
    assert L3_REMAINING_SPELL_LISTS["glyph_of_warding"] == ["bard", "cleric", "wizard"]

    # Exact 5 Ritual spells among the 22
    assert L3_REMAINING_RITUAL_SPELLS == {
        "water_breathing", "water_walk", "tiny_hut", "meld_into_stone", "phantom_steed"
    }
    for sid, spec in L3_REMAINING_SPELL_SPECS.items():
        assert spec["level"] == 3
        assert spec["ritual"] == (sid in L3_REMAINING_RITUAL_SPELLS)


def test_slot_3_to_6_helpers_work_pre_and_post_c5_spine():
    """Slot helpers work on stock Unit (L3 only) AND UpcastUnit (L3–L6)."""
    stock = Unit(id="u1", name="Stock", kind="mage", controller="player", position=Vec3(x=1, y=1, z=0), spell_slots_3=2, spell_slots_3_max=2)
    assert available_l3_plus_ranks(stock, 3) == [3]
    assert spend_l3_plus_slot(stock, 3) == 3
    assert stock.spell_slots_3 == 1

    up = _hero("u2", "Archmage", "wizard", 1, 1, slots3=0, slots4=1, slots5=2, slots6=1)
    assert available_l3_plus_ranks(up, 3) == [4, 5, 6]
    assert spend_l3_plus_slot(up, 3) == 4
    assert up.spell_slots_4 == 0
    assert spend_l3_plus_slot(up, 3, requested_rank=6) == 6
    assert up.spell_slots_6 == 0


# ===========================================================================
# 2. All 7 Combat / Tactical Level 3 Spells
# ===========================================================================

def test_conjure_animals_combat_upcast_move_str_adv_and_concentration(l3_abilities):
    """Conjure Animals (SRD 5.2 pp. 117–118): 2×2 pack, STR save Adv within 5 ft, DEX 3d10 (+1d10/slot >3), 1/turn, move & cleanup."""
    druid = _hero("druid", "Sylva", "druid", 4, 4, granted=["conjure_animals"], slots3=2, slots5=1)
    gob1 = _foe("g1", "Goblin A", 7, 4, hp=60)
    gob2 = _foe("g2", "Goblin B", 12, 4, hp=60)
    # Roll 1 (gob1 fails DEX save), then 5d10 = 5*6 = 30 Slashing (upcast at L5!)
    g = _game([druid, gob1, gob2], rolls=[1, 6, 6, 6, 6, 6, 20, 1, 5, 5, 5, 5, 5])

    # Cancel before spending leaves slots intact
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(druid, l3_abilities["conjure_animals"], [], aim=Vec2(x=5, y=4)),
        {"conjure_animals": "skip"},
    )
    assert druid.spell_slots_3 == 2
    assert druid.concentrating_ability == ""

    # Cast upcast at L5 (5d10 Slashing) right next to druid (5,4)-(6,5)
    upcast_ab = replace(l3_abilities["conjure_animals"], paid_slot_level=5)
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(druid, upcast_ab, [], aim=Vec2(x=5, y=4)),
        {"conjure_animals": "wolves"},
    )
    assert druid.spell_slots_5 == 0
    assert druid.concentrating_ability == "conjure_animals"
    assert g._c5_l3_rem_save_advantage(druid, "STR") is True
    assert gob1.hp == 30  # Took 5d10 (30) Slashing on failed save
    assert gob2.hp == 60  # Out of 10-ft threat radius

    # 1/turn cap: gob1 ending turn in same turn does NOT trigger a second save
    g._c5_l3_rem_turn_end(gob1)
    assert gob1.hp == 30

    # New turn resets ledger; move pack within 30 ft near gob2 (far from gob1) -> gob2 saves (roll 20) for 0 damage!
    g._c5_l3_rem_turn_start(druid)
    g._resolve_c5_l3_remaining_ability(druid, l3_abilities["move_conjure_animals"], [], aim=Vec2(x=10, y=4))
    assert gob2.hp == 60  # SRD p. 118: 0 damage on successful save!
    assert g._c5_l3_rem_save_advantage(druid, "STR") is False  # Pack moved > 5 ft away

    # Next turn, gob2 ends turn within 10 ft of pack and fails (roll 1) -> takes 5*5 = 25 Slashing!
    g._c5_l3_rem_turn_start(gob2)
    g._c5_l3_rem_turn_end(gob2)
    assert gob2.hp == 35

    # Dropping Concentration cleans up pack and follow-up
    g._end_concentration(druid.id)
    assert not any(a.ability_id == "conjure_animals" for a in druid.area_effects)
    assert "move_conjure_animals" not in druid.granted_abilities


def test_wind_wall_damage_dispersal_arrow_deflection_and_flyer_blocking(l3_abilities):
    """Wind Wall (SRD 5.2 p. 174): 50×5 ft wall, 4d8 Bludgeoning STR half, disperses clouds, deflects arrows, blocks Small flyers & gaseous."""
    druid = _hero("druid", "Rowan", "druid", 2, 8, granted=["wind_wall"], slots3=2)
    archer = _foe("archer", "Goblin Archer", 6, 2, hp=40, size="small")
    orc = _foe("orc", "Orc", 6, 5, hp=40)
    enemy_mage = _foe("emage", "Cultist", 8, 5, hp=30)
    # Pre-place overlapping Stinking Cloud from enemy_mage
    enemy_mage.concentrating_ability = "stinking_cloud"
    enemy_mage.area_effects.append(
        AreaEffect(id="sc1", ability_id="stinking_cloud", source_id=enemy_mage.id, slot_level=3, origin=Vec2(x=6, y=5), tiles=[Vec2(x=6, y=5), Vec2(x=7, y=5)])
    )
    # 4d8 = 4*5 = 20; orc fails STR (roll 2) -> 20 dmg; enemy_mage saves STR (roll 19) -> 10 dmg
    g = _game([druid, archer, orc, enemy_mage], rolls=[5, 5, 5, 5, 2, 19])

    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(druid, l3_abilities["wind_wall"], [], aim=Vec2(x=6, y=5)),
        {"wind_wall": "east_west"},
    )

    assert druid.spell_slots_3 == 1
    assert druid.concentrating_ability == "wind_wall"
    assert orc.hp == 20
    assert enemy_mage.hp == 20
    # Dispersed overlapping Stinking Cloud!
    assert not any(a.ability_id == "stinking_cloud" for a in enemy_mage.area_effects)

    # Arrow from archer (6,2) to druid (2,5) crosses y=5 wall -> auto-deflected!
    assert g._c5_l3_rem_wind_wall_deflects(archer, druid, is_ordinary_projectile=True) is True
    # Giant boulder / siege weapon is unaffected!
    assert g._c5_l3_rem_wind_wall_deflects(archer, druid, is_ordinary_projectile=True, is_boulder_or_siege=True) is False

    # Blocks Small flying creature & Gaseous Form creature, allows Medium walking creature
    archer.conditions.append("flying")
    assert g._c5_l3_rem_wind_wall_blocks_unit(archer, (6, 5)) is True
    assert g._c5_l3_rem_wind_wall_blocks_unit(orc, (6, 5)) is False
    orc.conditions.append("gaseous_form")
    assert g._c5_l3_rem_wind_wall_blocks_unit(orc, (6, 5)) is True

    # Dropping concentration clears wall
    g._end_concentration(druid.id)
    assert g._c5_l3_rem_wind_wall_deflects(archer, druid) is False


def test_blink_ethereal_roll_untargetable_and_reappear(l3_abilities):
    """Blink (SRD 5.2 pp. 113–114): no Conc, end-turn 1d6 (4–6 vanishes, 1–3 stays), reappears within 10 ft."""
    wiz = _hero("wiz", "Alden", "wizard", 5, 5, granted=["blink"], slots3=2)
    blocker = _foe("foe", "Guard", 9, 9)
    # First end-turn roll = 5 (vanishes); second end-turn roll = 2 (stays)
    g = _game([wiz, blocker], rolls=[5, 2])

    g._resolve_c5_l3_remaining_ability(wiz, l3_abilities["blink"], [])
    assert wiz.spell_slots_3 == 1
    assert wiz.concentrating_ability == ""  # No Concentration!
    assert "blink" in wiz.conditions

    # Refuses recast while already active
    assert l3_remaining_disabled_reason(wiz, l3_abilities["blink"], g.units.values()) is not None

    # End turn: rolls 5 -> vanishes to Ethereal Plane (untargetable)
    g._c5_l3_rem_turn_end(wiz)
    assert "ethereal_blink" in wiz.conditions
    assert g._c5_l3_rem_is_untargetable(wiz) is True

    # Enemy occupies wiz's vacated spot (5, 5)
    blocker.position = Vec3(x=5, y=5, z=0)

    # Start of wiz's next turn: returns within 10 ft (2 sq) to an unoccupied space!
    g._c5_l3_rem_turn_start(wiz)
    assert "ethereal_blink" not in wiz.conditions
    assert g._c5_l3_rem_is_untargetable(wiz) is False
    assert (wiz.position.x, wiz.position.y) != (5, 5)
    assert max(abs(wiz.position.x - 5), abs(wiz.position.y - 5)) <= 2

    # End turn 2: rolls 2 -> stays on Material Plane
    g._c5_l3_rem_turn_end(wiz)
    assert "ethereal_blink" not in wiz.conditions


def test_plant_growth_overgrowth_4x_cost_and_exclusion(l3_abilities):
    """Plant Growth (SRD 5.2 p. 153): Overgrowth 4 ft per 1 ft (+3 extra/step), no Conc, excludes allies."""
    druid = _hero("druid", "Thorn", "druid", 3, 3, granted=["plant_growth"], slots3=2)
    ally = _hero("ally", "Bram", "fighter", 4, 3)
    orc = _foe("orc", "Orc", 8, 8)
    g = _game([druid, ally, orc])

    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(druid, l3_abilities["plant_growth"], [], aim=Vec2(x=6, y=6)),
        {"plant_growth": "exclude_allies"},
    )

    assert druid.spell_slots_3 == 1
    assert druid.concentrating_ability == ""  # Instantaneous, no Concentration
    # Excluded ally tile (4,3) costs 0 extra; overgrown tile (7,7) costs +3 extra (4x total!)
    assert g._c5_l3_rem_extra_move_cost(orc, (4, 3)) == 0
    assert g._c5_l3_rem_extra_move_cost(orc, (7, 7)) == 3
    # Flying creature ignores ground plants
    orc.conditions.append("flying")
    assert g._c5_l3_rem_extra_move_cost(orc, (7, 7)) == 0


def test_animate_dead_skeleton_zombie_upcast_and_command_undead(l3_abilities):
    """Animate Dead (SRD 5.2 p. 108; Skeleton p. 322, Zombie p. 340): +2/slot >3, Bonus Action command, uncommanded Dodge."""
    necro = _hero("necro", "Vane", "wizard", 5, 5, granted=["animate_dead"], slots3=2, slots4=1)
    foe = _foe("foe", "Bandit", 10, 10)
    g = _game([necro, foe])

    # L3 raises 1 Skeleton with exact SRD 5.2 stats
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(necro, l3_abilities["animate_dead"], [], aim=Vec2(x=6, y=5)),
        {"animate_dead": "skeleton"},
    )
    skels = [u for u in g.units.values() if u.summon_kind == "animate_dead_skeleton"]
    assert len(skels) == 1
    sk = skels[0]
    assert sk.armor_class == 14 and sk.hp_max == 13 and sk.speed_feet == 30
    assert "bludgeoning" in sk.damage_vulnerabilities
    assert "poison" in sk.damage_immunities

    # Turn start consumes initial command; second turn start with NO command forces Dodge!
    g._c5_l3_rem_turn_start(sk)
    assert "dodge" not in sk.conditions
    g._c5_l3_rem_turn_start(sk)
    assert "dodge" in sk.conditions and sk.action_available is False

    # Bonus Action Command Undead within 60 ft clears Dodge and restores command!
    necro.bonus_available = True
    g._resolve_c5_l3_remaining_ability(necro, l3_abilities["command_undead"], [])
    assert necro.bonus_available is False
    assert "dodge" not in sk.conditions

    # Upcast at L4 raises 3 Zombies (+2 undead per slot >3) with exact SRD 5.2 stats!
    necro.action_available = True
    g._spell_slot_turn.reset()
    up4 = replace(l3_abilities["animate_dead"], paid_slot_level=4)
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(necro, up4, [], aim=Vec2(x=4, y=5)),
        {"animate_dead": "zombie"},
    )
    zoms = [u for u in g.units.values() if u.summon_kind == "animate_dead_zombie"]
    assert len(zoms) == 3
    assert all(z.armor_class == 8 and z.hp_max == 15 and z.speed_feet == 20 for z in zoms)


def test_magic_circle_normal_and_reversed_barriers_disadvantage_and_immunity(l3_abilities):
    """Magic Circle (SRD 5.2 pp. 145–146): type choice, normal/reversed, +1 hr/slot >3, blocks entry, CHA vs teleport, attack Disadv, blocks Charmed/Frightened."""
    cleric = _hero("cleric", "Sera", "cleric", 5, 5, granted=["magic_circle"], slots3=2, slots4=1)
    fiend = _foe("fiend", "Imp", 9, 5, creature_type="fiend")
    # Scripted CHA save rolls: 2 (fails teleport), 20 (passes teleport)
    g = _game([cleric, fiend], rolls=[2, 20])

    # Cast at L4 -> 2 hours (1200 rounds) warding out Fiends
    up4 = replace(l3_abilities["magic_circle"], paid_slot_level=4)
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(cleric, up4, [], aim=Vec2(x=5, y=5)),
        {"magic_circle_type": "fiend", "magic_circle_mode": "normal"},
    )
    area = next(a for a in cleric.area_effects if a.ability_id == "magic_circle")
    assert area.meta["rounds_left"] == 2 * ONE_HOUR_ROUNDS
    assert area.meta["creature_type"] == "fiend" and area.meta["reversed"] is False

    # Fiend cannot walk into circle (7,5 is inside radius-2 circle around 5,5)
    blocked, msg = g._c5_l3_rem_magic_circle_blocks_move(fiend, (8, 5), (7, 5), is_teleport=False)
    assert blocked is True and "Magic Circle" in (msg or "")
    # Teleport requires CHA save: first fails (2), second succeeds (20)
    assert g._c5_l3_rem_magic_circle_blocks_move(fiend, (8, 5), (5, 5), is_teleport=True)[0] is True
    assert g._c5_l3_rem_magic_circle_blocks_move(fiend, (8, 5), (5, 5), is_teleport=True)[0] is False
    # Disadvantage on attacks into circle + blocks Charmed/Frightened
    assert g._c5_l3_rem_magic_circle_attack_disadvantage(fiend, cleric) is True
    assert g._c5_l3_rem_magic_circle_blocks_condition(fiend, cleric, "charmed") is True
    assert g._c5_l3_rem_magic_circle_blocks_condition(fiend, cleric, "frightened") is True

    # Reversed circle traps Fiend inside and protects targets outside
    cleric.action_available = True
    g._spell_slot_turn.reset()
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["magic_circle"], [], aim=Vec2(x=5, y=5)),
        {"magic_circle_type": "fiend", "magic_circle_mode": "reverse"},
    )
    assert g._c5_l3_rem_magic_circle_blocks_move(fiend, (5, 5), (9, 5), is_teleport=False)[0] is True


def test_gaseous_form_traits_upcast_block_casting_and_end(l3_abilities):
    """Gaseous Form (SRD 5.2 pp. 134–135): Fly 10 ft, Res B/P/S, Imm Prone, Adv STR/DEX/CON, no spells, +1 target/slot >3, End action."""
    sorc = _hero("sorc", "Vex", "sorcerer", 4, 4, granted=["gaseous_form", "blink"], slots3=2, slots4=1)
    ally = _hero("ally", "Kael", "fighter", 5, 4)
    g = _game([sorc, ally])

    # Upcast at L4 transforms 2 willing creatures (ally + sorc)!
    up4 = replace(l3_abilities["gaseous_form"], paid_slot_level=4)
    g._resolve_c5_l3_remaining_ability(sorc, up4, [ally])
    for u in (ally, sorc):
        assert "gaseous_form" in u.conditions
        assert u.speed_feet == 10 and u.movement_max == 2 and u.movement_mode == "flight"
        assert g._c5_l3_rem_damage_resistance(u, "bludgeoning") is True
        assert g._c5_l3_rem_damage_resistance(u, "piercing") is True
        assert g._c5_l3_rem_damage_resistance(u, "slashing") is True
        assert g._c5_l3_rem_damage_resistance(u, "fire") is False
        assert g._c5_l3_rem_condition_immunity(u, "prone") is True
        assert g._c5_l3_rem_save_advantage(u, "STR") is True
        assert g._c5_l3_rem_save_advantage(u, "DEX") is True
        assert g._c5_l3_rem_save_advantage(u, "CON") is True
        assert g._c5_l3_rem_save_advantage(u, "WIS") is False

    # Cannot cast other spells while gaseous, CAN use End Gaseous Form
    assert l3_remaining_disabled_reason(sorc, l3_abilities["blink"], g.units.values()) is not None
    assert l3_remaining_disabled_reason(sorc, l3_abilities["end_gaseous_form"], g.units.values()) is None

    # Ally ends Gaseous Form on self via Magic Action; restores normal speed
    g._resolve_c5_l3_remaining_ability(ally, l3_abilities["end_gaseous_form"], [])
    assert "gaseous_form" not in ally.conditions and ally.speed_feet == 30

    # Dropping caster's Concentration ends Gaseous Form on caster too
    g._end_concentration(sorc.id)
    assert "gaseous_form" not in sorc.conditions and sorc.speed_feet == 30


# ===========================================================================
# 3. Combat Consumers & Refusals for Exploration / Utility / Ritual L3 Spells
# ===========================================================================

def test_remove_curse_combat_and_no_effect_refusal(l3_abilities):
    """Remove Curse (SRD 5.2 p. 158): refuses uncursed, ends Bestow Curse & curser Concentration."""
    cleric = _hero("cleric", "Sera", "cleric", 4, 4, granted=["remove_curse"], slots3=2)
    ally = _hero("ally", "Bram", "fighter", 5, 4)
    hag = _foe("hag", "Hag", 8, 4)
    g = _game([cleric, ally, hag])

    # No-effect refusal when nobody is cursed
    assert l3_remaining_disabled_reason(cleric, l3_abilities["remove_curse"], g.units.values()) is not None

    # Inflict Bestow Curse + cursed Attunement on ally
    hag.concentrating_ability = "bestow_curse"
    hag.concentration_target_ids = [ally.id]
    ally.conditions.append("bestow_curse")
    ally.spell_modifiers["bestow_curse"] = {"mode": "attack", "caster": hag.id}
    ally.spell_modifiers["cursed_attunement"] = "cursed_blade"

    assert l3_remaining_disabled_reason(cleric, l3_abilities["remove_curse"], g.units.values()) is None
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["remove_curse"], [ally])
    assert "bestow_curse" not in ally.conditions
    assert "bestow_curse" not in ally.spell_modifiers
    assert "cursed_attunement" not in ally.spell_modifiers
    assert hag.concentrating_ability == ""


def test_major_image_l3_conc_vs_l4_permanent_move_and_disbelief(l3_abilities):
    """Major Image (SRD 5.2 p. 147): 20-ft Cube (4×4), L3 Conc, L4+ NO Conc until dispelled, move & disbelief."""
    wiz = _hero("wiz", "Alden", "wizard", 2, 2, granted=["major_image"], slots3=2, slots4=1)
    orc = _foe("orc", "Orc", 10, 10)
    # Study Investigation roll = 19 (succeeds vs DC 15)
    g = _game([wiz, orc], rolls=[19])

    # L3 cast requires Concentration and creates 4×4 (16-tile) cube
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(wiz, l3_abilities["major_image"], [], aim=Vec2(x=6, y=6)),
        {"major_image": "roaring_drake"},
    )
    area = next(a for a in wiz.area_effects if a.ability_id == "major_image")
    assert len(area.tiles) == 16
    assert wiz.concentrating_ability == "major_image"
    assert area.meta["non_concentration"] is False

    # Move Major Image via Magic Action
    wiz.action_available = True
    g._resolve_c5_l3_remaining_ability(wiz, l3_abilities["move_major_image"], [], aim=Vec2(x=8, y=8))
    assert area.origin == Vec2(x=8, y=8)

    # Study Investigation check reveals illusion
    assert g._c5_l3_rem_study_major_image(orc, area) is True
    assert orc.id in area.meta["disbelieved_by"]

    # Dropping concentration clears L3 Major Image
    g._end_concentration(wiz.id)
    assert not any(a.ability_id == "major_image" for a in wiz.area_effects)

    # SRD 5.2 p. 147: L4+ Major Image lasts until dispelled WITHOUT Concentration!
    wiz.action_available = True
    g._spell_slot_turn.reset()
    up4 = replace(l3_abilities["major_image"], paid_slot_level=4)
    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(wiz, up4, [], aim=Vec2(x=6, y=6)),
        {"major_image": "crumbling_wall"},
    )
    area4 = next(a for a in wiz.area_effects if a.ability_id == "major_image")
    assert wiz.concentrating_ability == ""
    assert area4.meta["non_concentration"] is True and area4.meta["rounds_left"] == 0


def test_speak_with_plants_clears_entangle_and_plant_growth_in_combat(l3_abilities):
    """Speak with Plants (SRD 5.2 p. 164): clears Entangle / Plant Growth in 30-ft Emanation."""
    druid = _hero("druid", "Sylva", "druid", 5, 5, granted=["speak_with_plants"], slots3=2)
    foe = _foe("foe", "Dryad", 8, 5)
    foe.area_effects.append(
        AreaEffect(
            id="pg1", ability_id="plant_growth", source_id=foe.id, slot_level=3, origin=Vec2(x=5, y=5),
            tiles=[Vec2(x=5, y=5), Vec2(x=6, y=5), Vec2(x=14, y=14)],
            meta={"non_concentration": True, "overgrowth_4x": True},
        )
    )
    g = _game([druid, foe])

    _run_with_decisions(
        lambda: g._resolve_c5_l3_remaining_ability(druid, l3_abilities["speak_with_plants"], []),
        {"speak_with_plants": "clear_terrain"},
    )
    rem = {(t.x, t.y) for t in foe.area_effects[0].tiles}
    assert (5, 5) not in rem and (6, 5) not in rem
    assert (14, 14) in rem  # Beyond 30-ft Emanation stays overgrown


def test_combat_water_breathing_water_walk_tongues_nondetection_meld_and_glyph(l3_abilities):
    """Combat paths for Water Breathing, Water Walk, Tongues, Nondetection, Meld into Stone & Glyph detonation."""
    cleric = _hero(
        "cleric", "Sera", "cleric", 5, 5,
        granted=["water_breathing", "water_walk", "tongues", "nondetection", "meld_into_stone"],
        slots3=6,
    )
    ally = _hero("ally", "Bram", "fighter", 6, 5)
    foe = _foe("foe", "Raider", 12, 5, hp=50)
    # Rolls: Meld partial expel 6d6 = 6*3 = 18 Force; then Glyph of Warding L4 6d8 = 6*4 = 24 Fire, foe fails DEX (roll 2)
    g = _game([cleric, ally, foe], rolls=[3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 2])

    # Water Breathing & Water Walk buff allies within 30 ft, then refuse no-op recast
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["water_breathing"], [])
    assert "water_breathing" in cleric.conditions and "water_breathing" in ally.conditions
    assert l3_remaining_disabled_reason(cleric, l3_abilities["water_breathing"], g.units.values()) is not None

    cleric.action_available = True
    g._spell_slot_turn.reset()
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["water_walk"], [])
    assert "water_walk" in cleric.conditions and "water_walk" in ally.conditions
    assert l3_remaining_disabled_reason(cleric, l3_abilities["water_walk"], g.units.values()) is not None

    # Tongues & Nondetection touch buffs + no-op refusal
    cleric.action_available = True
    g._spell_slot_turn.reset()
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["tongues"], [ally])
    assert "tongues" in ally.conditions
    cleric.action_available = True
    g._spell_slot_turn.reset()
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["nondetection"], [ally])
    assert "nondetection" in ally.conditions

    # Meld into Stone: untargetable, blocks non-self spells, exits with 5 ft movement, expulsion deals 6d6 Force + Prone
    cleric.action_available = True
    g._spell_slot_turn.reset()
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["meld_into_stone"], [])
    assert g._c5_l3_rem_is_untargetable(cleric) is True
    assert l3_remaining_disabled_reason(cleric, l3_abilities["tongues"], g.units.values()) is not None
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["exit_meld_into_stone"], [])
    assert "melded_in_stone" not in cleric.conditions and cleric.movement_remaining == 5

    # Re-meld and test partial stone destruction expulsion (6d6 Force + Prone)
    cleric.action_available = True
    g._spell_slot_turn.reset()
    g._resolve_c5_l3_remaining_ability(cleric, l3_abilities["meld_into_stone"], [])
    dmg = g._c5_l3_rem_expel_from_stone(cleric, complete_destruction=False)
    assert dmg == 18 and "prone" in cleric.conditions and "melded_in_stone" not in cleric.conditions

    # Armed Glyph of Warding (L4 Explosive Rune = 6d8 Fire) triggers when foe enters!
    cleric.area_effects.append(
        AreaEffect(
            id="glyph1", ability_id="glyph_of_warding", source_id=cleric.id, slot_level=4,
            origin=Vec2(x=12, y=5), tiles=[Vec2(x=12, y=5)],
            meta={"non_concentration": True, "mode": "explosive_rune", "damage_type": "fire", "dc": 15},
        )
    )
    fired = g._c5_l3_rem_trigger_glyphs(foe)
    assert fired == 1 and foe.hp == 26
    assert not any(a.ability_id == "glyph_of_warding" for a in cleric.area_effects)


def test_long_cast_exploration_only_spells_have_truthful_combat_disabled_reasons(l3_abilities):
    """Long-cast / exploration-only L3 spells expose truthful combat disabled reasons (zero stubs)."""
    wiz = _hero("wiz", "Alden", "wizard", 2, 2, granted=list(L3_EXPLORATION_ONLY_COMBAT_REASONS), slots3=4)
    g = _game([wiz])
    for sid, expected_reason in L3_EXPLORATION_ONLY_COMBAT_REASONS.items():
        ab = l3_abilities[sid]
        assert ab.disabled_reason == expected_reason
        assert l3_remaining_disabled_reason(wiz, ab, g.units.values()) == expected_reason
        with pytest.raises(ValueError, match="combat"):
            g._resolve_c5_l3_remaining_ability(wiz, ab, [])


# ===========================================================================
# 4. Exploration, Rituals, Wizard Ritual Adept & Sticky Prompts (W5L3SpellsWorld)
# ===========================================================================

def test_exploration_all_five_l3_rituals_and_wizard_ritual_adept():
    """Spellcasting → Rituals (p. 104) & Wizard → Ritual Adept (p. 78) for all 5 L3 rituals."""
    # Wizard has all 5 rituals ONLY in spellbook (NOT prepared!) -> Ritual Adept casts with 0 slots!
    world, wiz = _world_with_caster(
        "hollowbeck",
        kit="wizard",
        granted=[],
        spellbook=["water_breathing", "water_walk", "tiny_hut", "meld_into_stone", "phantom_steed"],
        slots3=0,
    )
    drawer_ids = {a.id for a in world._w4_utility_drawer_actions() if a.enabled}
    assert f"spell-l3-water-breathing:ritual:{wiz.id}" in drawer_ids
    assert f"spell-l3-tiny-hut:ritual:{wiz.id}" in drawer_ids
    assert f"spell-l3-phantom-steed:ritual:{wiz.id}" in drawer_ids

    # 1. Water Breathing (Ritual Adept, 0 slots, 24 hr)
    world._w4_spell_action(f"spell-l3-water-breathing:ritual:{wiz.id}")
    assert "water_breathing" in wiz.conditions
    assert wiz.spell_slots_3 == 0

    # 2. Water Walk (Ritual Adept, 0 slots, 1 hr)
    world._w4_spell_action(f"spell-l3-water-walk:ritual:{wiz.id}")
    assert "water_walk" in wiz.conditions

    # 3. Tiny Hut (11-min Ritual Adept, 8 hr shelter, interior light toggle, vanishes on travel)
    world._w4_spell_action(f"spell-l3-tiny-hut:ritual:{wiz.id}")
    hut = world._w5_tiny_hut_active_here()
    assert hut is not None and hut["interior_light"] == "dim"
    world._w4_spell_action(f"spell-l3-tiny-hut:light:{wiz.id}:darkness")
    assert world._w5_tiny_hut_active_here()["interior_light"] == "darkness"
    assert any("Tiny Hut" in a for a in world._w4_detect_magic_scan())
    world._w5_on_location_change("loc.elsewhere")
    assert world._w5_tiny_hut_active_here() is None

    # 4. Meld into Stone (Ritual Adept, 8 hr) & Exit Stone
    world._w4_spell_action(f"spell-l3-meld-stone:ritual:{wiz.id}")
    assert "melded_in_stone" in wiz.conditions
    world._w4_spell_action(f"spell-l3-meld-stone:exit:{wiz.id}")
    assert "melded_in_stone" not in wiz.conditions

    # 5. Phantom Steed (11-min Ritual Adept, Speed 100 ft / 13 mph) & Dismiss
    world._w4_spell_action(f"spell-l3-phantom-steed:ritual:{wiz.id}")
    steed = world._w5_phantom_steed_active_for(wiz.id)
    assert steed is not None and steed["speed_feet"] == 100 and steed["mph"] == 13
    world._w4_spell_action(f"spell-l3-phantom-steed:dismiss:{wiz.id}")
    assert world._w5_phantom_steed_active_for(wiz.id) is None


def test_exploration_speak_with_dead_undead_refusal_cooldown_and_5_questions():
    """Speak with Dead (SRD 5.2 p. 164): refuses Undead corpse, enforces 10-day cooldown, allows 5 questions."""
    world, cleric = _world_with_caster("hollowbeck", kit="cleric", granted=["speak_with_dead"], slots3=3)
    world.equipment_state["corpses_here"] = {
        world.location_id: [
            {"id": "corpse:ghoul_lord", "label": "Fallen Ghoul", "was_undead": True},
            {"id": "corpse:scout", "label": "Fallen Scout", "was_undead": False},
        ]
    }
    # Open prompt -> Cancel spends 0 slots
    world._w4_spell_action(f"spell-l3-speak-dead:open:{cleric.id}")
    prompt = world._w4_prompt_view()
    assert prompt is not None and prompt.cancel_action_id == "spell-l3-prompt:cancel"
    world._w4_spell_action("spell-l3-prompt:cancel")
    assert cleric.spell_slots_3 == 3 and world._w4_prompt_view() is None

    # Undead corpse refused
    world._w4_spell_action(f"spell-l3-speak-dead:open:{cleric.id}")
    with pytest.raises(ValueError, match="Undead"):
        world._w4_spell_action(f"spell-l3-speak-dead:pick:{cleric.id}:corpse:ghoul_lord")
    assert cleric.spell_slots_3 == 3

    # Non-Undead corpse succeeds and offers 5 questions
    world._w4_spell_action(f"spell-l3-speak-dead:pick:{cleric.id}:corpse:scout")
    assert cleric.spell_slots_3 == 2
    for qid in ("killer", "dangers", "secrets", "allies", "weakness"):
        world._w4_spell_action(f"spell-l3-speak-dead:ask:{cleric.id}:{qid}")
    assert world._w4_prompt_view() is None  # Closed after 5th question

    # 10-day cooldown blocks immediate recast on same corpse
    with pytest.raises(ValueError, match="10 days"):
        world._w4_spell_action(f"spell-l3-speak-dead:pick:{cleric.id}:corpse:scout")


def test_exploration_sending_tongues_speak_with_plants_and_remove_curse():
    """Sending (p. 161), Tongues (p. 169), Speak with Plants (p. 164), Remove Curse (p. 158)."""
    world, cleric = _world_with_caster(
        "hollowbeck",
        kit="cleric",
        granted=["sending", "tongues", "speak_with_plants", "remove_curse"],
        slots3=5,
    )
    # 1. Remove Curse: disabled when uncursed, cleanses when cursed
    drawer = {a.id: a for a in world._w4_utility_drawer_actions()}
    assert drawer[f"spell-l3-remove-curse:none:{cleric.id}"].enabled is False
    cleric.conditions.append("bestow_curse")
    world._w4_spell_action(f"spell-l3-remove-curse:open:{cleric.id}")
    world._w4_spell_action(f"spell-l3-remove-curse:pick:{cleric.id}:{cleric.id}")
    assert "bestow_curse" not in cleric.conditions

    # 2. Sending (normal reply + 8-hr recipient block)
    world.equipment_state["sending_contacts"] = [{"id": "npc.elder", "label": "Village Elder", "cross_planar": False}]
    world._w4_spell_action(f"spell-l3-sending:open:{cleric.id}")
    world._w4_spell_action(f"spell-l3-sending:send:{cleric.id}:npc.elder:status")
    assert any("Message received" in str(n) for n in world.log)
    # Recipient blocks Sending for 8 hours
    world.equipment_state["sending_blocked"] = {"npc.elder": {"expires_round": world.elapsed_rounds + 4800}}
    world._w4_spell_action(f"spell-l3-sending:send:{cleric.id}:npc.elder:warning")
    assert any("blocked Sending" in str(n) for n in world.log)

    # 3. Tongues (touch target -> 1 hr universal speech)
    world._w4_spell_action(f"spell-l3-tongues:open:{cleric.id}")
    world._w4_spell_action(f"spell-l3-tongues:pick:{cleric.id}:{cleric.id}")
    assert world._w5_tongues_active_for(cleric) is True

    # 4. Speak with Plants (clears plant terrain + past-day plant intel)
    world._w4_spell_action(f"spell-l3-speak-plants:slot:{cleric.id}")
    assert "speak_with_plants" in cleric.conditions
    assert world.equipment_state["cleared_plant_terrain"][world.location_id] is True


def test_exploration_clairvoyance_nondetection_major_image_food_glyph_animate_circle_plant():
    """Clairvoyance (100 gp focus NOT consumed), Nondetection (25 gp consumed, blocks scrying),
    Major Image (L4+ permanent no-Conc), Create Food and Water (24h spoilage), Glyph of Warding (200 gp),
    Animate Dead (+2/slot >3), Magic Circle (100 gp, +1 hr/slot >3), Plant Growth (8h Enrichment)."""
    world, caster = _world_with_caster(
        "hollowbeck",
        kit="wizard",
        granted=[
            "clairvoyance", "nondetection", "major_image", "create_food_and_water",
            "glyph_of_warding", "animate_dead", "magic_circle", "plant_growth",
        ],
        slots3=6,
        slots4=4,
        currency=600,
    )
    # 1. Clairvoyance: 100 gp focus is NOT consumed; switches Seeing <-> Hearing as Bonus Action
    locs = world._w5_clairvoyance_locations()
    target_loc = locs[0][0]
    gold_before = world.currency
    world._w4_spell_action(f"spell-l3-clairvoyance:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-clairvoyance:pick:{caster.id}:{target_loc}:seeing")
    assert world.currency == gold_before  # Focus NOT consumed!
    assert world._w5_clairvoyance_active_for(caster.id)["sense"] == "seeing"
    world._w4_spell_action(f"spell-l3-clairvoyance:switch:{caster.id}:hearing")
    assert world._w5_clairvoyance_active_for(caster.id)["sense"] == "hearing"

    # 2. Nondetection: consumes 25 gp diamond dust and blocks Clairvoyance on shielded location!
    world._w4_spell_action(f"spell-l3-nondetection:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-nondetection:pick:{caster.id}:location:{world.location_id}")
    assert world.currency == gold_before - NONDETECTION_COST_GP
    assert world._w5_nondetection_active_for(f"location:{world.location_id}") is True

    # 3. Major Image cast at L4: permanent, NO Concentration!
    caster.concentrating_ability = ""
    world._w4_spell_action(f"spell-l3-major-image:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-major-image:pick:{caster.id}:spectral_guardian:4")
    mi = world.equipment_state["major_images"][caster.id]
    assert mi["permanent_no_conc"] is True and caster.concentrating_ability == ""

    # 4. Create Food and Water: 45 lb food + 30 gal water; food spoils after 24h while water remains clean
    world._w4_spell_action(f"spell-l3-food-water:slot:{caster.id}")
    prov = world.equipment_state["conjured_provisions"]
    assert prov["food_lb"] == 45 and prov["water_gal"] == 30
    world._elapse(TWENTY_FOUR_HOURS_ROUNDS)
    assert prov["food_lb"] == 0 and prov["water_gal"] == 30

    # 5. Glyph of Warding: consumes 200 gp powdered diamond, L4 Explosive Rune = 6d8 Lightning, visible to Detect Magic
    gold_now = world.currency
    world._w4_spell_action(f"spell-l3-glyph:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-glyph:explosive:{caster.id}:lightning:4")
    assert world.currency == gold_now - GLYPH_OF_WARDING_COST_GP
    assert any("Glyph of Warding" in a for a in world._w4_detect_magic_scan())

    # 6. Exploration Animate Dead (L4 -> 3 skeletons, 24h)
    world._w4_spell_action(f"spell-l3-animate-dead:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-animate-dead:pick:{caster.id}:skeleton:4")
    assert world.equipment_state["animated_undead"][caster.id]["count"] == 3

    # 7. Exploration Magic Circle (consumes 100 gp, L4 -> 2 hr, Detect Magic aura)
    gold_now = world.currency
    world._w4_spell_action(f"spell-l3-magic-circle:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-magic-circle:pick:{caster.id}:undead:normal:4")
    assert world.currency == gold_now - MAGIC_CIRCLE_COST_GP
    assert world.equipment_state["magic_circles"][world.location_id]["hours"] == 2
    assert any("Magic Circle" in a for a in world._w4_detect_magic_scan())

    # 8. Exploration Plant Growth (8-hr Enrichment, once per year per location)
    world._w4_spell_action(f"spell-l3-plant-growth:open:{caster.id}")
    world._w4_spell_action(f"spell-l3-plant-growth:pick:{caster.id}:enrichment")
    assert world.equipment_state["enriched_locations"][world.location_id]["days"] == 365
    with pytest.raises(ValueError, match="already benefited"):
        world._w4_spell_action(f"spell-l3-plant-growth:pick:{caster.id}:enrichment")
