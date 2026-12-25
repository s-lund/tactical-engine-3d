"""Tests for Commune (Level 5 Divination Ritual, Cleric) — TKT-82.

Canonical source: Spell Descriptions -> Commune (p. 116),
Spellcasting -> Longer Casting Times & Rituals (p. 105),
Oath of Devotion Spells (p. 56), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation A2 in docs/c5-l4-l6-spell-adaptations.md; attribution in NOTICE.
"""
from __future__ import annotations

from typing import Any

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.commune import (
    COMMUNE_ACTIVE_KEY,
    COMMUNE_PENDING_KEY,
    ask_commune_question,
    cast_commune_in_world,
    commune_questions,
    get_commune_casts_since_long_rest,
    tick_effects,
)
from models import CharacterDraft, WorldDoAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import L4_L6_SUBCLASS_GRANTS, get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.commune import (
    CLASS_LIST_ENTRIES,
    COMMUNE_DURATION_ROUNDS,
    COMMUNE_PAID_CAST_ROUNDS,
    COMMUNE_RITUAL_CAST_ROUNDS,
    commune_no_answer_chance_pct,
)


def _world_with_cleric(*, s5: int = 2, rolls: list[int] | None = None) -> tuple[WorldSession, str, Any]:
    adv = load_adventure("drowned_mill")
    cleric = finalize_character(CharacterDraft(
        name="Brother Corin",
        class_id="cleric",
        species_id="human",
        background_id="acolyte",
        divine_order="thaumaturge",
    ))
    cleric.class_level = 9
    cleric.subclass = "life_domain"
    cleric.hp = 66
    cleric.hp_max = 66
    if cleric.spell_selection is not None and "commune" not in cleric.spell_selection.prepared:
        cleric.spell_selection.prepared.append("commune")
    world = WorldSession(adv, party=[cleric], rng=ScriptedRng(rolls or [80] * 20))
    unit = world._resource_units()[cleric.id]
    if "commune" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "commune"]
    set_spell_slots(unit, 5, s5)
    return world, cleric.id, cleric


def test_commune_three_timely_questions_yes_no_unclear_and_ritual_route():
    """AC1: Up to 3 timely yes/no/unclear answers from authored state, covering paid & ritual routes."""
    world, cid, _ = _world_with_cleric(s5=2, rolls=[80])
    unit = world._resource_units()[cid]

    # 1. Ritual route (11 min / 110 rounds, 0 slots spent) via two-step backend WorldDoAction flow.
    world.apply(WorldDoAction(action_id=f"spell-w5:commune:{cid}:open:ritual"))
    assert COMMUNE_PENDING_KEY in world.equipment_state
    assert world.elapsed_rounds == 0 and get_spell_slots(unit, 5) == 2

    world.apply(WorldDoAction(action_id=f"spell-w5:commune:{cid}:confirm:ritual"))
    assert world.elapsed_rounds == COMMUNE_RITUAL_CAST_ROUNDS
    assert get_spell_slots(unit, 5) == 2  # Ritual spends 0 slots!
    assert world.equipment_state[COMMUNE_ACTIVE_KEY]["questions_remaining"] == 3

    # Ask 3 questions (yes/no + unclear) within the 1-minute duration.
    a1 = ask_commune_question(world, unit, "safe_rest_here")
    assert a1["answer"] in {"yes", "no"}
    a2 = ask_commune_question(world, unit, "trials_remaining")
    assert a2["answer"] == "yes"
    a3 = ask_commune_question(world, unit, "beyond_divine_ken")
    assert a3["answer"] == "unclear"

    # Session closes automatically after 3 questions; a 4th question is rejected.
    assert COMMUNE_ACTIVE_KEY not in world.equipment_state
    with pytest.raises(ValueError, match="no active Commune"):
        ask_commune_question(world, unit, "danger_here")

    # 2. Paid route (1 min / 10 rounds, 1 L5 slot) + 1-minute expiry rejects late questions!
    world.apply(WorldDoAction(action_id=f"spell-w5:commune:{cid}:open:paid"))
    world.apply(WorldDoAction(action_id=f"spell-w5:commune:{cid}:confirm:paid"))
    assert get_spell_slots(unit, 5) == 1
    assert world.elapsed_rounds == COMMUNE_RITUAL_CAST_ROUNDS + COMMUNE_PAID_CAST_ROUNDS
    tick_effects(world, COMMUNE_DURATION_ROUNDS)
    assert COMMUNE_ACTIVE_KEY not in world.equipment_state


def test_commune_repeat_no_answer_reload_long_rest_and_independence_from_divination():
    """AC2: Seeded no-answer & reply outcomes, snapshot reload persistence, Long Rest reset, independent of Divination."""
    assert [commune_no_answer_chance_pct(n) for n in range(6)] == [0, 25, 50, 75, 100, 100]

    # Cast 1: 0% chance (answered).
    # Cast 2: 25% chance -> roll 15 (<= 25) => NO ANSWER (no active question session opened, slot/time/counter applied).
    # Cast 3 (after snapshot reload): 50% chance -> roll 70 (> 50) => ANSWERED.
    # Cast 4 (after Long Rest): reset to 0% => ANSWERED.
    world, cid, cleric = _world_with_cleric(s5=2, rolls=[15, 70])
    unit = world._resource_units()[cid]

    # Seed an unrelated Divination counter in equipment_state to prove strict independence!
    world.equipment_state["divination_state"] = {cid: {"casts": 4, "last_rest_round": 0}}
    assert get_commune_casts_since_long_rest(world, cid) == 0

    r1 = cast_commune_in_world(world, unit, mode="ritual")
    assert r1["answered"] is True and r1["no_answer_chance_pct"] == 0
    assert get_commune_casts_since_long_rest(world, cid) == 1

    r2 = cast_commune_in_world(world, unit, mode="ritual")
    assert r2["answered"] is False and r2["no_answer_chance_pct"] == 25 and r2["roll_pct"] == 15
    assert COMMUNE_ACTIVE_KEY not in world.equipment_state
    assert get_commune_casts_since_long_rest(world, cid) == 2

    # Snapshot reload preserves Commune counter AND Divination counter independently!
    snap = world.snapshot()
    reloaded = WorldSession(load_adventure("drowned_mill"), party=[cleric], rng=ScriptedRng([70]), snapshot=snap)
    assert get_commune_casts_since_long_rest(reloaded, cid) == 2
    assert reloaded.equipment_state["divination_state"][cid]["casts"] == 4

    reloaded_unit = reloaded._resource_units()[cid]
    if "commune" not in reloaded_unit.granted_abilities:
        reloaded_unit.granted_abilities = [*reloaded_unit.granted_abilities, "commune"]
    r3 = cast_commune_in_world(reloaded, reloaded_unit, mode="ritual")
    assert r3["answered"] is True and r3["no_answer_chance_pct"] == 50 and r3["roll_pct"] == 70
    assert get_commune_casts_since_long_rest(reloaded, cid) == 3

    # Real Long Rest resets Commune counter to 0%.
    reloaded._long_rest()
    assert get_commune_casts_since_long_rest(reloaded, cid) == 0
    reloaded_unit = reloaded._resource_units()[cid]
    if "commune" not in reloaded_unit.granted_abilities:
        reloaded_unit.granted_abilities = [*reloaded_unit.granted_abilities, "commune"]
    r4 = cast_commune_in_world(reloaded, reloaded_unit, mode="ritual")
    assert r4["answered"] is True and r4["no_answer_chance_pct"] == 0 and r4["roll_pct"] is None


def test_commune_cleric_access_oath_grant_rejection_and_cancel(monkeypatch):
    """AC3: L9+ Cleric access, Oath of Devotion L17 grant restored, atomic rejection & Cancel before spend."""
    assert "commune" in ABILITIES
    assert ABILITIES["commune"].disabled_reason  # 1-minute casting time -> combat-restricted (p. 105).
    assert "commune" in L4_L6_SUBCLASS_GRANTS["oath_of_devotion"][17]
    assert validate_structure(load_facts(), load_rows()) == []

    monkeypatch.setitem(spell_access.SPELLS, "commune", CLASS_LIST_ENTRIES["commune"])
    assert "commune" in spell_access.eligible("cleric", 9)
    assert "commune" not in spell_access.eligible("cleric", 8)
    assert "commune" not in spell_access.eligible("bard", 9)
    for other in ("druid", "paladin", "ranger", "sorcerer", "warlock", "wizard"):
        assert "commune" not in spell_access.eligible(other, 12)

    # Cancel before confirm spends zero slots, zero rounds, zero counter.
    world, cid, _ = _world_with_cleric(s5=1)
    unit = world._resource_units()[cid]
    world.apply(WorldDoAction(action_id=f"spell-w5:commune:{cid}:open:paid"))
    world.apply(WorldDoAction(action_id=f"spell-w5:commune:{cid}:cancel"))
    assert COMMUNE_PENDING_KEY not in world.equipment_state
    assert get_spell_slots(unit, 5) == 1
    assert world.elapsed_rounds == 0
    assert get_commune_casts_since_long_rest(world, cid) == 0

    # Paid cast with 0 L5+ slots rejected BEFORE advancing clock or incrementing counter.
    set_spell_slots(unit, 5, 0)
    with pytest.raises(ValueError, match="Level 5"):
        cast_commune_in_world(world, unit, mode="paid")
    assert world.elapsed_rounds == 0
    assert get_commune_casts_since_long_rest(world, cid) == 0


def test_commune_live_drowned_mill_authored_state_truthfulness():
    """AC1 rework regression: Commune reads canonical cleared_encounters, open_obstacles, ir.encounters, ir.obstacles."""
    world, cid, _ = _world_with_cleric(s5=2, rolls=[80] * 10)
    unit = world._resource_units()[cid]

    def _answers_at(loc_id: str) -> dict[str, str]:
        world.location_id = loc_id
        return {q.id: q.answer for q in commune_questions(world)}

    # Starting location (loc.mill_floor) has no encounter/obstacle, but trials remain.
    mill_floor = _answers_at("loc.mill_floor")
    assert mill_floor["danger_here"] == "no"
    assert mill_floor["obstacle_here"] == "no"
    assert mill_floor["trials_remaining"] == "yes"

    # Unresolved encounters at grain_store, undercroft, wheel_pit all report danger_here == "yes".
    for loc_id in ("loc.grain_store", "loc.undercroft", "loc.wheel_pit"):
        ans = _answers_at(loc_id)
        assert ans["danger_here"] == "yes", f"Expected danger_here='yes' at {loc_id}"
        assert ans["trials_remaining"] == "yes"

    # Unresolved sluice obstacle at loc.sluice_gate reports obstacle_here == "yes".
    sluice = _answers_at("loc.sluice_gate")
    assert sluice["obstacle_here"] == "yes"
    assert sluice["danger_here"] == "no"

    # Opening obstacle.sluice flips obstacle_here to "no".
    world.open_obstacles.add("obstacle.sluice")
    assert _answers_at("loc.sluice_gate")["obstacle_here"] == "no"

    # Clearing encounter.dogs flips danger_here at grain_store to "no" while trials_remaining stays "yes".
    world.cleared_encounters.add("encounter.dogs")
    assert _answers_at("loc.grain_store")["danger_here"] == "no"
    assert _answers_at("loc.grain_store")["trials_remaining"] == "yes"

    # Clearing all 3 encounters flips trials_remaining to "no" (verified via real ask_commune_question).
    world.cleared_encounters.update({"encounter.bandits", "encounter.kessel"})
    world.location_id = "loc.wheel_pit"
    cast_commune_in_world(world, unit, mode="ritual")
    q_danger = ask_commune_question(world, unit, "danger_here")
    q_trials = ask_commune_question(world, unit, "trials_remaining")
    assert q_danger["answer"] == "no"
    assert q_trials["answer"] == "no"
