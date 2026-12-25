"""TKT-67: Spell Descriptions → Conjure Woodland Beings, rules/SRD_CC_v5.2.pdf, pp. 118–119; see NOTICE.

Covers:
- AC1: Moving emanation onto a seen creature, entering, and ending a turn inside;
  optional WIS save (Use vs Skip / sparing allies); unseen (invisible) exclusion;
  5d8 Force damage (half on save) + upcasting (+1d8 per slot above 4);
  once-per-turn deduplication across overlapping triggers + reset on next turn.
- AC2: Bonus Action Disengage available while maintaining the emanation and
  disappearing when concentration/emanation ends.
- AC3: Eligible character (Druid L7+) selection/casting cost, upcasting slot spend,
  and rejection/cancellation without leaking state.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from combat import apply_kind_stats
from game import GameSession, _hero
from game_spells_l4_l6.conjure_woodland_beings import (
    HOOKS,
    RESOLVERS,
    on_end_concentration,
    on_end_turn,
    on_unit_moved,
    resolve_conjure_woodland_beings,
    resolve_conjure_woodland_beings_disengage,
    trigger_woodland_beings_area,
)
from models import DecideAction, Unit, Vec3
from srd.dice import ScriptedRng
from srd.spells_l4_l6.conjure_woodland_beings import (
    ABILITY_DEFS,
    CLASS_LIST_ENTRIES,
    DISENGAGE_FOLLOWUP_ID,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    active_woodland_beings_area,
    extra_granted_abilities,
    has_woodland_beings_disengage,
    woodland_beings_cells,
    woodland_beings_dice_count,
)
from tactical_checks import AwaitCheck, _checks


def _bare_session(units: list[Unit], rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(list(rolls or []) + [4] * 100))
    session.reset_arena(15, 15)
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.units = {u.id: u for u in units}
    session.clear_combat_log()
    return session


def _druid_l7(uid: str = "druid-1", pos: tuple[int, int] = (7, 7)) -> Unit:
    druid = _hero(uid, "Sylva", "cleric", pos, "N")
    druid.class_kit = "druid"
    druid.class_level = 7
    druid.proficiency_bonus = 3
    druid.wisdom = 18  # +4 -> spell save DC = 8 + 3 + 4 = 15
    druid.spell_slots_4 = 1
    druid.spell_slots_4_max = 1
    druid.spell_slots_5 = 1
    druid.spell_slots_5_max = 1
    druid.spell_slots_6 = 1
    druid.spell_slots_6_max = 1
    druid.action_available = True
    druid.bonus_available = True
    return druid


def _foe(uid: str, name: str, pos: tuple[int, int], *, wis: int = 10, hp: int = 120) -> Unit:
    unit = apply_kind_stats(
        Unit(
            id=uid,
            name=name,
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=pos[0], y=pos[1], z=0),
            facing="S",
        )
    )
    unit.wisdom = wis
    unit.hp = hp
    unit.hp_max = hp
    return unit


def _ally(uid: str = "ally-1", pos: tuple[int, int] = (7, 8)) -> Unit:
    ally = _hero(uid, "Bram", "fighter", pos, "N")
    ally.hp = 80
    ally.hp_max = 80
    ally.wisdom = 10
    return ally


# ---------------------------------------------------------------------------
# Spec, catalog & resolver contract
# ---------------------------------------------------------------------------


def test_spell_spec_catalog_and_resolver_exports() -> None:
    assert SPELL_SPEC.id == "conjure_woodland_beings"
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 118
    assert SPELL_SPEC.concentration is True
    assert SPELL_SPEC.duration_rounds == 100
    assert SPELL_SPEC.save_ability == "WIS"
    assert SPELL_SPEC.damage_dice == "5d8"
    assert SPELL_SPEC.damage_type == "force"
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["druid", "ranger"]
    assert SPELL_LIST_ENTRY["classes"] == ["druid", "ranger"]
    assert woodland_beings_dice_count(4) == 5
    assert woodland_beings_dice_count(5) == 6
    assert woodland_beings_dice_count(6) == 7
    assert {SPELL_ID, DISENGAGE_FOLLOWUP_ID} <= set(ABILITY_DEFS)
    assert len(RESOLVERS) == 2
    assert RESOLVERS[0].match(ABILITY_DEFS[SPELL_ID])
    assert RESOLVERS[1].match(ABILITY_DEFS[DISENGAGE_FOLLOWUP_ID])
    assert {"on_unit_moved", "on_end_turn", "on_end_concentration"} <= set(HOOKS)


# ---------------------------------------------------------------------------
# AC1: Moving emanation, entering, end-turn, visibility, optional save,
#      upcasting, and once-per-turn deduplication
# ---------------------------------------------------------------------------


def test_moving_emanation_onto_seen_enemy_deals_5d8_force_fail_and_half_on_save() -> None:
    druid = _druid_l7(pos=(3, 7))
    foe_fail = _foe("e1", "Orc A", (7, 7), wis=10, hp=120)
    foe_save = _foe("e2", "Orc B", (6, 8), wis=10, hp=120)
    # e1 fails WIS save (d20=5 < DC 15), 5d8 = [6,6,6,6,6] = 30 Force
    # e2 passes WIS save (d20=16 >= DC 15), 5d8 = [5,5,5,5,5] = 25 -> half = 12 Force
    session = _bare_session([druid, foe_fail, foe_save], rolls=[5, 6, 6, 6, 6, 6, 16, 5, 5, 5, 5, 5])
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])
    assert foe_fail.hp == 120 and foe_save.hp == 120  # outside 10-ft emanation on cast

    # Move Druid to (5, 7): 10-ft (2-sq) emanation enters (7, 7) [dist=2] and (6, 8) [dist=sqrt(2)]
    druid.position = Vec3(x=5, y=7, z=0)
    outcomes = on_unit_moved(session, druid, force_save=True)
    assert len(outcomes) == 2
    assert foe_fail.hp == 120 - 30
    assert foe_save.hp == 120 - 12


def test_unseen_invisible_creature_is_not_triggered_by_emanation() -> None:
    druid = _druid_l7(pos=(3, 7))
    invis = _foe("e1", "Stalker", (7, 7), hp=100)
    invis.conditions.append("invisible")
    session = _bare_session([druid, invis], rolls=[2, 8, 8, 8, 8, 8])
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])

    druid.position = Vec3(x=5, y=7, z=0)
    assert on_unit_moved(session, druid, force_save=True) == []
    assert on_end_turn(session, invis, force_save=True) == []
    assert invis.hp == 100


def test_optional_save_prompt_allows_sparing_creature_without_damage() -> None:
    druid = _druid_l7(pos=(5, 7))
    ally = _ally("ally-1", (7, 7))
    session = _bare_session([druid, ally], rolls=[2, 8, 8, 8, 8, 8])
    # Cast while ally is outside, then move onto ally
    ally.position = Vec3(x=9, y=7, z=0)
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])
    ally.position = Vec3(x=7, y=7, z=0)
    area = active_woodland_beings_area(druid)
    assert area is not None

    # Interactive optional check: first raises AwaitCheck with Use/Skip prompt
    token = _checks.set({"index": 0, "answers": []})
    try:
        with pytest.raises(AwaitCheck) as exc_info:
            trigger_woodland_beings_area(session, druid, area, only_unit=ally)
        sig = exc_info.value.result
        assert "Conjure Woodland Beings" in exc_info.value.label
    finally:
        _checks.reset(token)

    # Answering Skip spares the ally (no save, no damage, not marked hit_this_turn)
    token = _checks.set({"index": 0, "answers": [(sig, ("skip", {}))]})
    try:
        outcomes = trigger_woodland_beings_area(session, druid, area, only_unit=ally)
    finally:
        _checks.reset(token)
    assert outcomes == []
    assert ally.hp == 80
    assert ally.id not in area.meta["hit_this_turn"]


def test_entering_emanation_and_ending_turn_inside_deduplicate_once_per_turn() -> None:
    druid = _druid_l7(pos=(5, 7))
    foe = _foe("e1", "Goblin", (10, 7), hp=120)
    # Turn 1: enters -> fails save (d20=4), 5d8 = [4,4,4,4,4] = 20 Force
    # Turn 2 (after turn-end reset): ends turn inside -> fails save (d20=3), 5d8 = [5,5,5,5,5] = 25 Force
    session = _bare_session([druid, foe], rolls=[4, 4, 4, 4, 4, 4, 3, 5, 5, 5, 5, 5])
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])
    assert foe.hp == 120

    # Foe moves into emanation (7, 7) -> triggers once
    prev = set(foe.occupied_cells())
    foe.position = Vec3(x=7, y=7, z=0)
    enter_out = on_unit_moved(session, foe, previous_cells=prev, force_save=True)
    assert len(enter_out) == 1
    assert foe.hp == 100

    # Overlapping trigger on the SAME turn: foe ends its turn inside -> MUST NOT double-hit!
    end_out = on_end_turn(session, foe, force_save=True)
    assert end_out == []
    assert foe.hp == 100

    # Next turn (hit_this_turn was reset at end of previous turn): ending turn inside triggers again!
    next_end_out = on_end_turn(session, foe, force_save=True)
    assert len(next_end_out) == 1
    assert foe.hp == 75


def test_overlapping_caster_moves_cannot_double_hit_same_turn() -> None:
    druid = _druid_l7(pos=(3, 7))
    foe = _foe("e1", "Bandit", (7, 7), hp=120)
    session = _bare_session([druid, foe], rolls=[3, 6, 6, 6, 6, 6, 2, 8, 8, 8, 8, 8])
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])

    # Move onto foe -> triggers once (30 damage)
    druid.position = Vec3(x=5, y=7, z=0)
    assert len(on_unit_moved(session, druid, force_save=True)) == 1
    assert foe.hp == 90

    # Move away and back onto foe in the same turn -> MUST NOT trigger a second time!
    druid.position = Vec3(x=3, y=7, z=0)
    assert on_unit_moved(session, druid, force_save=True) == []
    druid.position = Vec3(x=5, y=7, z=0)
    assert on_unit_moved(session, druid, force_save=True) == []
    assert foe.hp == 90


def test_upcasting_scales_by_1d8_per_slot_level_above_4() -> None:
    druid = _druid_l7(pos=(3, 7))
    foe = _foe("e1", "Ogre", (7, 7), hp=150)
    # Cast at level 6 -> 7d8 Force: d20=2 (fail), 7×[7] = 49 Force
    session = _bare_session([druid, foe], rolls=[2, 7, 7, 7, 7, 7, 7, 7])
    upcast = replace(ABILITY_DEFS[SPELL_ID], paid_slot_level=6)
    resolve_conjure_woodland_beings(session, druid, upcast)
    assert druid.spell_slots_6 == 0
    assert druid.spell_slots_4 == 1  # L4 slot untouched when paid at L6

    druid.position = Vec3(x=5, y=7, z=0)
    outcomes = on_unit_moved(session, druid, force_save=True)
    assert len(outcomes) == 1
    assert outcomes[0]["dice_count"] == 7
    assert foe.hp == 150 - 49


# ---------------------------------------------------------------------------
# AC2: Bonus Action Disengage available during spell, disappears with emanation
# ---------------------------------------------------------------------------


def test_bonus_action_disengage_available_during_spell_and_disappears_on_end() -> None:
    druid = _druid_l7(pos=(7, 7))
    session = _bare_session([druid])

    # Before casting: not available and rejected
    assert not has_woodland_beings_disengage(druid)
    assert extra_granted_abilities(druid) == ()
    with pytest.raises(ValueError, match="active Conjure Woodland Beings"):
        resolve_conjure_woodland_beings_disengage(session, druid, ABILITY_DEFS[DISENGAGE_FOLLOWUP_ID])

    # Cast spell: Bonus Action Disengage becomes available
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])
    assert has_woodland_beings_disengage(druid)
    assert extra_granted_abilities(druid) == (DISENGAGE_FOLLOWUP_ID,)
    assert druid.action_available is False
    assert druid.bonus_available is True

    # Use Bonus Action Disengage: spends Bonus Action and grants `disengage` condition
    resolve_conjure_woodland_beings_disengage(session, druid, ABILITY_DEFS[DISENGAGE_FOLLOWUP_ID])
    assert druid.bonus_available is False
    assert "disengage" in druid.conditions

    # Second use on same turn rejected (no Bonus Action left)
    with pytest.raises(ValueError, match="Bonus Action"):
        resolve_conjure_woodland_beings_disengage(session, druid, ABILITY_DEFS[DISENGAGE_FOLLOWUP_ID])

    # Concentration ends -> emanation & Bonus Action Disengage disappear
    druid.bonus_available = True
    on_end_concentration(session, druid.id, SPELL_ID)
    druid.concentrating_ability = ""
    assert not has_woodland_beings_disengage(druid)
    assert extra_granted_abilities(druid) == ()
    assert SPELL_ID not in druid.conditions
    assert active_woodland_beings_area(druid) is None
    with pytest.raises(ValueError, match="active Conjure Woodland Beings"):
        resolve_conjure_woodland_beings_disengage(session, druid, ABILITY_DEFS[DISENGAGE_FOLLOWUP_ID])


# ---------------------------------------------------------------------------
# AC3: Eligible character casting cost, rejection & concentration replacement
# ---------------------------------------------------------------------------


def test_cast_spends_action_and_l4_slot_and_rejects_without_slot() -> None:
    druid = _druid_l7(pos=(7, 7))
    session = _bare_session([druid])
    resolve_conjure_woodland_beings(session, druid, ABILITY_DEFS[SPELL_ID])
    assert druid.spell_slots_4 == 0
    assert druid.action_available is False
    assert druid.concentrating_ability == SPELL_ID
    assert active_woodland_beings_area(druid) is not None
    assert len(woodland_beings_cells(druid, session.grid)) == len(active_woodland_beings_area(druid).tiles)

    # Without any L4+ slot, attempting to spend cast rejects cleanly without mutating slots or concentration
    empty_druid = _druid_l7(uid="druid-2", pos=(2, 2))
    empty_druid.spell_slots_4 = 0
    empty_druid.spell_slots_5 = 0
    empty_druid.spell_slots_6 = 0
    empty_druid.concentrating_ability = "entangle"
    s2 = _bare_session([empty_druid])
    with pytest.raises(ValueError):
        resolve_conjure_woodland_beings(s2, empty_druid, ABILITY_DEFS[SPELL_ID])
    assert active_woodland_beings_area(empty_druid) is None
    assert empty_druid.concentrating_ability == "entangle"
    assert empty_druid.spell_slots_4 == 0


def test_spell_matrix_row_structure_is_valid() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert validate_structure(load_facts(), load_rows()) == []
