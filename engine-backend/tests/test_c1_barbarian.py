"""Classes → Barbarian / Path of the Berserker (L1–L4) & Equipment Mastery; SRD 5.2; NOTICE."""
from __future__ import annotations

import pytest

from adventure.resources import recover, recover_short_rest
from adventure.world import WorldSession
from game import GameSession
from models import (
    CastAction,
    CharacterDraft,
    LevelUpAction,
    SelectAction,
    Unit,
    Vec3,
    WorldSnapshot,
)
from parties import begin_adventure, capture, new_party
from srd.barbarian import end_turn, enter_rage, raging, start_turn
from srd.character import finalize_character, unit_from_character, weapon_properties
from srd.dice import ScriptedRng
from srd.equipment import WEAPONS
from srd.mastery import PROPERTIES, eligible as mastery_eligible


def _barbarian_record():
    return finalize_character(
        CharacterDraft(
            name="Bram",
            species_id="human",
            background_id="soldier",
            class_id="barbarian",
            class_skills=["nature", "perception"],
            mastery_weapons=["greataxe", "handaxe"],
        )
    )


def test_barbarian_l1_to_l4_progression_rest_and_persistence():
    record = _barbarian_record()
    world = WorldSession(party=[record])
    u1 = world._resource_units()[record.id]
    assert u1.class_level == 1
    assert u1.feature_uses["rage"] == 2
    assert u1.armor_category == "none"
    assert u1.armor_class == 10 + (u1.dexterity - 10) // 2 + (u1.constitution - 10) // 2
    assert u1.mastery_weapons == ["greataxe", "handaxe"]

    # Ranged weapons are not eligible for Barbarian Weapon Mastery (SRD p.29).
    assert "shortbow" not in mastery_eligible("barbarian")
    assert "longbow" not in mastery_eligible("barbarian")

    # Spend both Rages; Short Rest restores 1, Long Rest restores all.
    u1.feature_uses["rage"] = 0
    recover_short_rest(u1)
    assert u1.feature_uses["rage"] == 1
    recover(u1, unit_from_character(record, (0, 0), "N"))
    assert u1.feature_uses["rage"] == 2

    # Spend 1 Rage before advancing L1→L2→L3→L4; spent use stays spent!
    u1.feature_uses["rage"] = 1
    world.hero_xp = {u1.id: 300}
    v2 = world.to_state().advancement[0]
    assert any("Danger Sense" in g for g in v2.gains)
    world.apply(LevelUpAction(unit_id=u1.id, target_level=2, revision=v2.revision, choices={}))
    u2 = world._resource_units()[record.id]
    assert u2.class_level == 2 and u2.feature_uses["rage"] == 1

    world.hero_xp[u1.id] = 900
    v3 = world.to_state().advancement[0]
    pk_group = next(g for g in v3.choices if g.id == "primal_knowledge")
    chosen_skill = pk_group.options[0]
    world.apply(
        LevelUpAction(
            unit_id=u1.id,
            target_level=3,
            revision=v3.revision,
            choices={"primal_knowledge": [chosen_skill]},
        )
    )
    u3 = world._resource_units()[record.id]
    assert u3.class_level == 3
    assert u3.subclass == "berserker"
    assert chosen_skill in u3.skills
    # Capacity rose 2→3 while keeping the 1 spent use: 3 - 1 = 2 remaining.
    assert u3.feature_uses["rage"] == 2

    world.hero_xp[u1.id] = 2700
    v4 = world.to_state().advancement[0]
    old_ac = u3.armor_class
    old_hp_max = u3.hp_max
    mastery_group = next(g for g in v4.choices if g.id == "mastery_add")
    third_weapon = mastery_group.options[0]
    world.apply(
        LevelUpAction(
            unit_id=u1.id,
            target_level=4,
            revision=v4.revision,
            choices={
                "ability_score_improvement": ["Constitution +2"],
                "mastery_add": [third_weapon],
            },
        )
    )
    u4 = world._resource_units()[record.id]
    assert u4.class_level == 4
    assert u4.level_four_feat == "ability_score_improvement"
    assert len(u4.mastery_weapons) == 3 and third_weapon in u4.mastery_weapons
    # CON +2 (+1 mod) increases Unarmored Defense AC by +1 and grants retroactive +4 HP plus L4 HP.
    assert u4.armor_class == old_ac + 1
    assert u4.hp_max > old_hp_max + 7
    assert u4.feature_uses["rage"] == 2

    # Survives WorldSnapshot + SavedParty round-trip.
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    ru = restored._resource_units()[record.id]
    assert (ru.class_level, ru.subclass, ru.armor_class, ru.feature_uses["rage"]) == (
        4,
        "berserker",
        u4.armor_class,
        2,
    )
    assert ru.mastery_weapons == u4.mastery_weapons

    party = new_party("Barb Party", [world.party_slots[0].record])
    captured = capture(world, party, "save-barb")
    next_world = begin_adventure(captured, "hollowbeck")
    nu = next_world._resource_units()[record.id]
    assert nu.mastery_weapons == u4.mastery_weapons and nu.feature_uses["rage"] == 2


def test_grapple_enemy_save_extends_rage_and_petrified_ends_rage():
    record = _barbarian_record()
    barb = unit_from_character(record, (5, 5), "N")
    barb.free_hands = 1
    enemy = Unit(
        id="gob",
        name="Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=5, y=4, z=0),
        hp=20,
        hp_max=20,
        strength=8,
        dexterity=10,
    )
    game = GameSession(rng=ScriptedRng([5]))
    game.units = {barb.id: barb, enemy.id: enemy}
    game.apply(SelectAction(unit_id=barb.id))

    # Enter Rage on Turn 1, end turn without attacking (countdown 2 → 1).
    enter_rage(barb)
    end_turn(barb)
    start_turn(barb)
    assert raging(barb) and barb.feature_uses["rage_end_countdown"] == 1

    # Turn 2: Grapple forces an enemy saving throw → MUST extend Rage (countdown → 2)!
    barb.action_available = True
    game.apply(CastAction(unit_id=barb.id, ability_id="grapple", target_id=enemy.id))
    assert barb.feature_uses["rage_end_countdown"] == 2
    end_turn(barb)
    assert raging(barb)

    # Petrified (incapacitating) ends Rage immediately.
    barb.conditions.append("petrified")
    assert not raging(barb)


def test_every_live_weapon_has_matching_properties_and_mastery_entry():
    record = _barbarian_record()
    for weapon_id, weapon in WEAPONS.items():
        assert weapon_id in PROPERTIES, f"Weapon {weapon_id} missing from mastery PROPERTIES"
        props = weapon_properties(weapon)
        assert ("light" in props) == weapon.light, f"{weapon_id} light mismatch: {props}"
        assert ("two_handed" in props) == weapon.two_handed, f"{weapon_id} two_handed mismatch: {props}"
        assert ("versatile" in props) == weapon.versatile, f"{weapon_id} versatile mismatch: {props}"
        assert ("finesse" in props) == weapon.finesse, f"{weapon_id} finesse mismatch: {props}"
        if weapon_id in ("club", "shortbow", "light_crossbow"):
            cloned = record.model_copy(deep=True)
            cloned.equipped.weapon = weapon_id
            unit = unit_from_character(cloned, (0, 0), "N")
            assert unit.weapon_properties == props
