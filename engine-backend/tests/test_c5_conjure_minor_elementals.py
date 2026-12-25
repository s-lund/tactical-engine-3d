"""Tests for Conjure Minor Elementals (TKT-66).

Grounded in Spell Descriptions -> Conjure Minor Elementals,
rules/SRD_CC_v5.2.pdf, p. 118:
  - Level 4 Conjuration (Druid, Wizard), Action, Self, V/S, Concentration 10 min.
  - 15-ft Emanation (3 squares): hits on creatures inside deal extra 2d8
    (+1d8 per slot above 4) Acid, Cold, Fire, or Lightning damage (caster's
    choice when making the attack; doubled on crit; misses and outside hits
    add nothing).
  - Ground in the Emanation is Difficult Terrain for enemies only; moves with
    the caster and clears when Concentration ends.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import GameSession
from game_spells_l4_l6.conjure_minor_elementals import (
    ATTACK_HIT_HOOKS,
    CONCENTRATION_END_HOOKS,
    DIFFICULT_TERRAIN_HOOKS,
    MOVEMENT_HOOKS,
    RESOLVERS,
    apply_conjure_minor_elementals_on_hit,
    choose_conjure_minor_elementals_damage_type,
    conjure_minor_elementals_hit_bonus,
    difficult_terrain_for_unit,
    on_concentration_ended,
    on_unit_moved,
    resolve_conjure_minor_elementals,
)
from grid import step_cost
from models import Vec3
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.conjure_minor_elementals import (
    ABILITY_DEFS,
    CLASS_LIST_ENTRIES,
    CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES,
    CONJURE_MINOR_ELEMENTALS_ID,
    CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES,
    SPELL_SPEC,
    active_conjure_minor_elementals_area,
    conjure_minor_elementals_dice_count,
    conjure_minor_elementals_extra_dice,
    target_in_conjure_minor_elementals_emanation,
)
from tactical_checks import AwaitCheck, _checks


class _FixedDice:
    """Deterministic dice roller returning a constant face per die."""

    def __init__(self, face: int = 5) -> None:
        self.face = face
        self.calls: list[tuple[int, int]] = []

    def roll(self, count: int, sides: int) -> int:
        self.calls.append((count, sides))
        return count * self.face


def _setup_session(
    *,
    class_kit: str = "wizard",
    class_level: int = 9,
    slots: dict[int, int] | None = None,
) -> tuple[GameSession, object, object, object]:
    """Create a live combat session with an eligible caster, an ally, and an enemy."""
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    # Place caster in open center, ally nearby, enemy inside 15-ft Emanation (dist 2).
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    ally = players[1]
    enemy = enemies[0]
    caster.class_kit = class_kit
    caster.class_level = class_level
    caster.position = Vec3(x=6, y=6, z=0)
    caster.hp = caster.hp_max = 50
    caster.action_available = True
    caster.bonus_available = True
    caster.conditions = []
    caster.area_effects = []
    caster.concentrating_ability = None
    caster.concentration_target_ids = []
    slot_map = dict(slots if slots is not None else {4: 2, 5: 1, 6: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, CONJURE_MINOR_ELEMENTALS_ID})

    ally.position = Vec3(x=7, y=6, z=0)
    ally.hp = ally.hp_max = 40
    ally.conditions = []

    enemy.position = Vec3(x=8, y=6, z=0)  # 2 squares (10 ft) from caster -> inside 15-ft Emanation
    enemy.hp = enemy.hp_max = 120
    enemy.conditions = []
    enemy.damage_resistances = []
    enemy.damage_immunities = []
    enemy.damage_vulnerabilities = []
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster, ally, enemy


def _cme_ability(*, paid_slot_level: int | None = None):
    ability = ABILITY_DEFS[0]
    return replace(ability, paid_slot_level=paid_slot_level) if paid_slot_level is not None else ability


def test_spell_metadata_exports_and_matrix_structure():
    """SRD 5.2 p. 118 metadata, Druid/Wizard class list, and matrix row structure."""
    assert SPELL_SPEC.id == CONJURE_MINOR_ELEMENTALS_ID
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 118
    assert SPELL_SPEC.concentration is True
    assert SPELL_SPEC.duration_rounds == 100
    assert CLASS_LIST_ENTRIES[CONJURE_MINOR_ELEMENTALS_ID]["classes"] == ["druid", "wizard"]
    assert len(ABILITY_DEFS) == 1
    assert ABILITY_DEFS[0].id == CONJURE_MINOR_ELEMENTALS_ID
    assert ABILITY_DEFS[0].slot_level == 4
    assert ABILITY_DEFS[0].concentration is True
    assert ABILITY_DEFS[0].cost == "action"
    assert ABILITY_DEFS[0].icon == CONJURE_MINOR_ELEMENTALS_ID
    assert len(RESOLVERS) == 1
    assert RESOLVERS[0].name == "c5_l4_l6:conjure_minor_elementals"
    assert RESOLVERS[0].match(ABILITY_DEFS[0]) is True
    assert MOVEMENT_HOOKS == (on_unit_moved,)
    assert CONCENTRATION_END_HOOKS == (on_concentration_ended,)
    assert ATTACK_HIT_HOOKS == (apply_conjure_minor_elementals_on_hit,)
    assert DIFFICULT_TERRAIN_HOOKS == (difficult_terrain_for_unit,)

    # Matrix row structural validation passes with 0 problems for conjure_minor_elementals.
    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{CONJURE_MINOR_ELEMENTALS_ID}:")]
    assert problems == []
    assert rows[CONJURE_MINOR_ELEMENTALS_ID]["status"] == "implemented"


def test_cast_spends_action_and_slot_and_creates_15ft_emanation():
    """Eligible Druid or Wizard spends Action + slot 4+ and begins Concentration."""
    for kit in ("druid", "wizard"):
        session, caster, _ally, enemy = _setup_session(class_kit=kit)
        # Verify prior concentration is replaced cleanly.
        caster.concentrating_ability = "bless"
        ability = _cme_ability()
        resolve_conjure_minor_elementals(session, caster, ability)

        assert caster.action_available is False
        assert get_spell_slots(caster, 4) == 1  # spent 1 of 2 level-4 slots
        assert caster.concentrating_ability == CONJURE_MINOR_ELEMENTALS_ID
        assert CONJURE_MINOR_ELEMENTALS_ID in caster.conditions
        area = active_conjure_minor_elementals_area(caster)
        assert area is not None
        assert area.slot_level == 4
        assert area.meta["radius_squares"] == CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES
        assert area.meta["enemy_difficult_terrain"] is True
        assert target_in_conjure_minor_elementals_emanation(caster, enemy) is True


def test_hits_inside_emanation_scale_with_rank_and_element_while_outside_adds_nothing():
    """AC1: chosen damage type, rank scaling (2d8 + 1d8/slot), crit doubling; outside/miss add 0."""
    assert conjure_minor_elementals_dice_count(4) == 2
    assert conjure_minor_elementals_dice_count(5) == 3
    assert conjure_minor_elementals_dice_count(6) == 4
    assert conjure_minor_elementals_extra_dice(4, critical=True) == 4
    assert conjure_minor_elementals_extra_dice(5, critical=True) == 6
    assert conjure_minor_elementals_extra_dice(6, critical=True) == 8

    # Test all 4 SRD damage types and rank scaling (slots 4, 5, 6).
    for rank, expected_dice, dmg_type in (
        (4, 2, "acid"),
        (5, 3, "cold"),
        (6, 4, "fire"),
        (4, 2, "lightning"),
    ):
        session, caster, _ally, enemy = _setup_session(slots={4: 2, 5: 2, 6: 2})
        resolve_conjure_minor_elementals(session, caster, _cme_ability(paid_slot_level=rank))
        dice = _FixedDice(face=5)
        hp_before = enemy.hp
        taken, chosen = apply_conjure_minor_elementals_on_hit(
            session, caster, enemy, dice=dice, critical=False, damage_type=dmg_type
        )
        assert chosen == dmg_type
        assert dice.calls == [(expected_dice, 8)]
        assert taken == expected_dice * 5
        assert enemy.hp == hp_before - expected_dice * 5

    # Critical hit doubles the extra d8s; target resistance halves the chosen elemental damage.
    session, caster, _ally, enemy = _setup_session(slots={4: 1, 5: 1})
    resolve_conjure_minor_elementals(session, caster, _cme_ability(paid_slot_level=5))
    enemy.damage_resistances = ["fire"]
    dice = _FixedDice(face=4)
    hp_before = enemy.hp
    taken, chosen = apply_conjure_minor_elementals_on_hit(
        session, caster, enemy, dice=dice, critical=True, damage_type="fire"
    )
    assert chosen == "fire"
    assert dice.calls == [(6, 8)]  # 3d8 doubled to 6d8 on crit = 24, halved by fire resistance = 12
    assert taken == 12
    assert enemy.hp == hp_before - 12

    # Outside the 15-ft Emanation (4 squares = 20 ft away): adds nothing!
    enemy.position = Vec3(x=10, y=6, z=0)
    assert target_in_conjure_minor_elementals_emanation(caster, enemy) is False
    dice_out = _FixedDice(face=8)
    hp_before_out = enemy.hp
    taken_out, chosen_out = apply_conjure_minor_elementals_on_hit(
        session, caster, enemy, dice=dice_out, critical=False, damage_type="lightning"
    )
    assert (taken_out, chosen_out) == (0, None)
    assert dice_out.calls == []
    assert enemy.hp == hp_before_out

    # Invalid damage type rejected explicitly.
    enemy.position = Vec3(x=8, y=6, z=0)
    with pytest.raises(ValueError, match="Conjure Minor Elementals damage type"):
        choose_conjure_minor_elementals_damage_type(caster, enemy, damage_type="necrotic")


def test_enemy_difficult_terrain_moves_with_caster_and_clears_on_concentration_end():
    """AC2: enemy movement costs double in area, allies unaffected, old tiles clear on move & end."""
    session, caster, ally, enemy = _setup_session()
    resolve_conjure_minor_elementals(session, caster, _cme_ability())

    enemy_diff = difficult_terrain_for_unit(session, enemy)
    ally_diff = difficult_terrain_for_unit(session, ally)
    caster_diff = difficult_terrain_for_unit(session, caster)

    # Caster and allies never treat the Emanation as Difficult Terrain.
    assert ally_diff == set()
    assert caster_diff == set()
    # Enemy sees the 15-ft Emanation around (6, 6) as Difficult Terrain.
    assert (7, 6) in enemy_diff
    assert (9, 6) in enemy_diff  # 3 squares = 15 ft
    assert (10, 6) not in enemy_diff  # 4 squares = 20 ft -> outside

    # Verify actual grid movement step_cost doubles for enemy (2.0 sq) vs normal for ally (1.0 sq)!
    assert step_cost((9, 6), (8, 6), difficult=ally_diff) == 1.0
    assert step_cost((9, 6), (8, 6), difficult=enemy_diff) == 2.0
    assert step_cost((8, 6), (7, 6), difficult=enemy_diff) == 2.0
    # Outside the Emanation costs normal 1.0 sq even for the enemy.
    assert step_cost((11, 6), (10, 6), difficult=enemy_diff) == 1.0

    # Move the caster from (6, 6) to (2, 2): old tiles (8, 6), (9, 6) MUST clear, new tiles appear!
    old_tile = (9, 6)
    assert old_tile in enemy_diff
    caster.position = Vec3(x=2, y=2, z=0)
    on_unit_moved(session, caster)
    moved_diff = difficult_terrain_for_unit(session, enemy)
    assert old_tile not in moved_diff
    assert (3, 2) in moved_diff
    assert (5, 2) in moved_diff
    # Enemy at (8, 6) is now outside the recentered Emanation -> no bonus damage!
    assert target_in_conjure_minor_elementals_emanation(caster, enemy) is False
    assert conjure_minor_elementals_hit_bonus(session, caster, enemy, dice=_FixedDice(5)) == (0, None)

    # End Concentration: ALL tiles clear immediately and condition is removed.
    caster.concentrating_ability = None
    on_concentration_ended(session, caster, CONJURE_MINOR_ELEMENTALS_ID)
    assert CONJURE_MINOR_ELEMENTALS_ID not in caster.conditions
    assert active_conjure_minor_elementals_area(caster) is None
    assert difficult_terrain_for_unit(session, enemy) == set()


def test_cast_cost_rejection_and_interactive_damage_choice():
    """AC3: missing action/slot rejects without spending; interactive choice supports all 4 elements."""
    # Rejects when Action already spent (no slot spent, no concentration started).
    session, caster, _ally, enemy = _setup_session(slots={4: 1})
    caster.action_available = False
    with pytest.raises(ValueError):
        resolve_conjure_minor_elementals(session, caster, _cme_ability())
    assert get_spell_slots(caster, 4) == 1
    assert caster.concentrating_ability is None
    assert active_conjure_minor_elementals_area(caster) is None

    # Rejects when no 4th-level or higher slot is available (action not spent).
    session2, caster2, _ally2, _enemy2 = _setup_session(slots={1: 4, 2: 3, 3: 2, 4: 0})
    with pytest.raises(ValueError):
        resolve_conjure_minor_elementals(session2, caster2, _cme_ability())
    assert caster2.action_available is True
    assert caster2.concentrating_ability is None

    # Interactive damage type decision via tactical_checks prompts all 4 SRD elements and applies chosen one.
    session3, caster3, _ally3, enemy3 = _setup_session(slots={4: 1})
    resolve_conjure_minor_elementals(session3, caster3, _cme_ability())
    token = _checks.set({"answers": [], "index": 0})
    try:
        with pytest.raises(AwaitCheck) as exc_info:
            choose_conjure_minor_elementals_damage_type(caster3, enemy3)
        option_ids = tuple(opt.id for opt in exc_info.value.options)
        assert option_ids == CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES
        # Resume with player choosing "lightning".
        _checks.set({"answers": [(exc_info.value.result, ("lightning", {}))], "index": 0})
        chosen = choose_conjure_minor_elementals_damage_type(caster3, enemy3)
        assert chosen == "lightning"
    finally:
        _checks.reset(token)

    # Smart fallback avoids target immunities when non-interactive (e.g. AI or skipped choice).
    enemy3.damage_immunities = ["acid", "cold", "fire"]
    assert choose_conjure_minor_elementals_damage_type(caster3, enemy3) == "lightning"
