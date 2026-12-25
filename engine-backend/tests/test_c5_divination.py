"""Tests for Divination (Level 4 Divination Ritual, Cleric/Druid/Wizard) — TKT-69.

Canonical source: Spell Descriptions -> Divination (p. 125),
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptations A2 + A4 in docs/c5-l4-l6-spell-adaptations.md;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.divination import (
    DIVINATION_HISTORY_KEY,
    DIVINATION_PENDING_KEY,
    cast_divination_in_world,
    divination_topics,
    get_divination_casts_since_long_rest,
)
from models import CharacterDraft, WorldDoAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.divination import (
    CLASS_LIST_ENTRIES,
    DIVINATION_COST_GP,
    DIVINATION_PAID_ROUNDS,
    DIVINATION_RITUAL_ROUNDS,
    divination_no_answer_chance_pct,
)


def _world_with_cleric(*, gp: int = 200, s4: int = 2, rolls: list[int] | None = None) -> tuple[WorldSession, str, Any]:
    adv = load_adventure("drowned_mill")
    cleric = finalize_character(CharacterDraft(
        name="Sister Mara",
        class_id="cleric",
        species_id="human",
        background_id="acolyte",
        divine_order="thaumaturge",
    ))
    cleric.class_level = 7
    cleric.subclass = "life_domain"
    cleric.hp = 52
    cleric.hp_max = 52
    if cleric.spell_selection is not None and "divination" not in cleric.spell_selection.prepared:
        cleric.spell_selection.prepared.append("divination")
    cleric.granted_abilities = list(dict.fromkeys([*cleric.granted_abilities, "divination"]))
    world = WorldSession(adv, party=[cleric], rng=ScriptedRng(rolls or [50] * 20))
    world.currency = gp * 10  # WorldSession currency is stored in silver pieces (10 sp = 1 gp).
    unit = world._resource_units()[cleric.id]
    if "divination" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "divination"]
    set_spell_slots(unit, 4, s4)
    return world, cleric.id, cleric


def test_divination_paid_and_ritual_routes_material_cost_and_authored_answers():
    """AC1: Paid & Ritual routes enforce 25 GP consumed incense and yield truthful authored 7-day answers."""
    # Roll 80 on 2nd cast (80 > 25% no-answer threshold -> truthful reply on both casts).
    world, cid, _ = _world_with_cleric(gp=100, s4=2, rolls=[80])
    unit = world._resource_units()[cid]

    # 1. Paid Action route via two-step backend WorldActionView flow.
    actions = {a.id: a for a in world._w5_l4_l6_utility_actions()}
    paid_id = f"spell-w5:divination:{cid}:paid"
    ritual_id = f"spell-w5:divination:{cid}:ritual"
    assert paid_id in actions and actions[paid_id].enabled
    assert ritual_id in actions and actions[ritual_id].enabled

    # Opening the topic menu spends NOTHING yet.
    world.apply(WorldDoAction(action_id=paid_id))
    assert world.currency == 1000
    assert get_spell_slots(unit, 4) == 2
    assert world.elapsed_rounds == 0
    assert DIVINATION_PENDING_KEY in world.equipment_state

    # Select authored current_site_omen topic -> spends 25 GP (250 sp), 1 L4 slot, 1 round, returns truthful answer.
    prompt_actions = {a.id: a for a in world._w5_l4_l6_utility_actions()}
    ask_paid = f"spell-w5:divination:{cid}:ask:paid:current_site_omen"
    assert ask_paid in prompt_actions
    world.apply(WorldDoAction(action_id=ask_paid))

    assert world.currency == 1000 - DIVINATION_COST_GP * 10
    assert get_spell_slots(unit, 4) == 1
    assert world.elapsed_rounds == DIVINATION_PAID_ROUNDS
    findings = world.equipment_state[DIVINATION_HISTORY_KEY]
    assert len(findings) == 1
    assert findings[0]["mode"] == "paid"
    assert findings[0]["slot_level"] == 4
    assert findings[0]["answered"] is True
    assert findings[0]["answer"] and world._location().name in findings[0]["answer"]

    # 2. Ritual route -> spends 25 GP (250 sp), 0 slots, +100 rounds (10 min), yields truthful route/horizon answer.
    world.apply(WorldDoAction(action_id=ritual_id))
    world.apply(WorldDoAction(action_id=f"spell-w5:divination:{cid}:ask:ritual:quest_horizon"))

    assert world.currency == 1000 - 2 * DIVINATION_COST_GP * 10
    assert get_spell_slots(unit, 4) == 1  # unchanged by Ritual!
    assert world.elapsed_rounds == DIVINATION_PAID_ROUNDS + DIVINATION_RITUAL_ROUNDS
    assert len(findings) == 2
    assert findings[1]["mode"] == "ritual"
    assert findings[1]["slot_level"] == 0
    assert findings[1]["answered"] is True
    assert findings[1]["no_answer_chance_pct"] == 25
    assert findings[1]["roll_pct"] == 80


def test_divination_seeded_repeated_uses_reload_persistence_and_long_rest_reset():
    """AC2: Seeded repeat casts cover reply & no-answer; cumulative chance survives reload & resets on Long Rest."""
    assert [divination_no_answer_chance_pct(n) for n in range(6)] == [0, 25, 50, 75, 100, 100]

    # 1st cast: 0% chance (no roll).
    # 2nd cast: 25% chance -> roll 20 (<= 25) => NO ANSWER (still consumes 25 GP + time + counter!).
    # 3rd cast (after snapshot reload!): 50% chance -> roll 75 (> 50) => TRUTHFUL REPLY.
    # 4th cast (after Long Rest!): reset to 0% chance (no roll) => TRUTHFUL REPLY.
    world, cid, cleric = _world_with_cleric(gp=300, s4=2, rolls=[20, 75])
    unit = world._resource_units()[cid]

    # Cast 1 (ritual): guaranteed answer.
    f1 = cast_divination_in_world(world, unit, mode="ritual", topic_id="current_site_omen")
    assert f1["answered"] is True and f1["no_answer_chance_pct"] == 0
    assert get_divination_casts_since_long_rest(world, cid) == 1

    # Cast 2 (ritual): seeded roll 20 <= 25% -> no answer, but 25 GP + 100 rounds + counter still applied!
    gp_before = world.currency
    rounds_before = world.elapsed_rounds
    f2 = cast_divination_in_world(world, unit, mode="ritual", topic_id="quest_horizon")
    assert f2["answered"] is False
    assert f2["answer"] is None
    assert f2["no_answer_chance_pct"] == 25 and f2["roll_pct"] == 20
    assert world.currency == gp_before - DIVINATION_COST_GP * 10
    assert world.elapsed_rounds == rounds_before + DIVINATION_RITUAL_ROUNDS
    assert get_divination_casts_since_long_rest(world, cid) == 2

    # Reload via real WorldSession.snapshot() -> WorldSession(..., snapshot=snap)!
    snap = world.snapshot()
    reloaded = WorldSession(load_adventure("drowned_mill"), party=[cleric], rng=ScriptedRng([75]), snapshot=snap)
    assert get_divination_casts_since_long_rest(reloaded, cid) == 2

    # Cast 3 after reload: 50% chance, seeded roll 75 > 50 -> truthful reply!
    reloaded_unit = reloaded._resource_units()[cid]
    if "divination" not in reloaded_unit.granted_abilities:
        reloaded_unit.granted_abilities = [*reloaded_unit.granted_abilities, "divination"]
    f3 = cast_divination_in_world(reloaded, reloaded_unit, mode="ritual", topic_id="current_site_omen")
    assert f3["answered"] is True
    assert f3["no_answer_chance_pct"] == 50 and f3["roll_pct"] == 75
    assert get_divination_casts_since_long_rest(reloaded, cid) == 3

    # Long Rest resets cumulative failure chance back to 0% automatically!
    reloaded._long_rest()
    assert get_divination_casts_since_long_rest(reloaded, cid) == 0
    reloaded_unit = reloaded._resource_units()[cid]
    if "divination" not in reloaded_unit.granted_abilities:
        reloaded_unit.granted_abilities = [*reloaded_unit.granted_abilities, "divination"]
    f4 = cast_divination_in_world(reloaded, reloaded_unit, mode="ritual", topic_id="quest_horizon")
    assert f4["answered"] is True and f4["no_answer_chance_pct"] == 0 and f4["roll_pct"] is None
    assert get_divination_casts_since_long_rest(reloaded, cid) == 1


def test_divination_class_access_rejection_and_cancel_before_spend(monkeypatch):
    """AC3: Normal Cleric/Druid/Wizard L7+ access; rejection & Cancel spend zero GP/slots/time/counter."""
    assert "divination" in ABILITIES
    assert ABILITIES["divination"].disabled_reason  # Combat-restricted exploration consumer.
    assert validate_structure(load_facts(), load_rows()) == []

    # Verify eligibility with divination present in spell_lists (without mutating shared spell_lists.json).
    monkeypatch.setitem(spell_access.SPELLS, "divination", CLASS_LIST_ENTRIES["divination"])
    for cls in ("cleric", "druid", "wizard"):
        assert "divination" in spell_access.eligible(cls, 7)
        assert "divination" not in spell_access.eligible(cls, 6)
    assert "divination" not in spell_access.eligible("bard", 9)
    for other in ("paladin", "ranger", "sorcerer", "warlock"):
        assert "divination" not in spell_access.eligible(other, 12)

    # Cancel flow: open prompt, then Cancel -> zero GP, slot, time, or counter mutation.
    world, cid, _ = _world_with_cleric(gp=100, s4=1)
    unit = world._resource_units()[cid]
    world.apply(WorldDoAction(action_id=f"spell-w5:divination:{cid}:paid"))
    assert DIVINATION_PENDING_KEY in world.equipment_state
    world.apply(WorldDoAction(action_id=f"spell-w5:divination:{cid}:cancel"))
    assert DIVINATION_PENDING_KEY not in world.equipment_state
    assert world.currency == 1000
    assert get_spell_slots(unit, 4) == 1
    assert world.elapsed_rounds == 0
    assert get_divination_casts_since_long_rest(world, cid) == 0

    # Forged / out-of-window topic rejected BEFORE spend.
    with pytest.raises(ValueError, match="Unsupported or out-of-window|not available"):
        world.apply(WorldDoAction(action_id=f"spell-w5:divination:{cid}:ask:paid:next_century_prophecy"))
    with pytest.raises(ValueError, match="Unsupported or out-of-window"):
        cast_divination_in_world(world, unit, mode="paid", topic_id="next_century_prophecy")
    assert world.currency == 1000
    assert get_spell_slots(unit, 4) == 1
    assert world.elapsed_rounds == 0
    assert get_divination_casts_since_long_rest(world, cid) == 0

    # Insufficient GP (< 25 GP = 250 sp) rejected BEFORE spending slot or advancing time.
    world.currency = 100
    with pytest.raises(ValueError, match="25|gp|incense"):
        cast_divination_in_world(world, unit, mode="paid", topic_id="current_site_omen")
    assert world.currency == 100
    assert get_spell_slots(unit, 4) == 1
    assert world.elapsed_rounds == 0
    assert get_divination_casts_since_long_rest(world, cid) == 0

    # Exhausted L4+ slots rejected on paid cast without touching GP (ritual still works!).
    world.currency = 500
    set_spell_slots(unit, 4, 0)
    with pytest.raises(ValueError, match="Level 4"):
        cast_divination_in_world(world, unit, mode="paid", topic_id="current_site_omen")
    assert world.currency == 500
    assert len(divination_topics(world)) >= 2
