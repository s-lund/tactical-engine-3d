"""Tests for Dream (Level 5 Illusion, Bard/Warlock/Wizard) — TKT-86.

Canonical source: Spell Descriptions -> Dream (p. 126),
Spellcasting -> Longer Casting Times (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptations A1 + A2 in docs/c5-l4-l6-spell-adaptations.md; attribution in NOTICE.
"""
from __future__ import annotations

from typing import Any

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.dream import (
    DREAM_ACTIVE_KEY,
    DREAM_PENDING_KEY,
    DREAM_TARGETS_KEY,
    cast_dream_in_world,
    end_dream_trance,
    tick_effects,
    transition_target_sleep,
)
from models import CharacterDraft, WorldDoAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.dream import CLASS_LIST_ENTRIES, DREAM_CAST_ROUNDS, DREAM_DURATION_ROUNDS


def _world_with_party(*, s5: int = 2, rolls: list[int] | None = None) -> tuple[WorldSession, str, str, list[Any]]:
    adv = load_adventure("drowned_mill")
    wizard = finalize_character(CharacterDraft(
        name="Alden", class_id="wizard", species_id="human", background_id="sage",
    ))
    wizard.class_level = 9
    wizard.subclass = "evoker"
    wizard.hp = 54
    wizard.hp_max = 54
    if wizard.spell_selection is not None and "dream" not in wizard.spell_selection.prepared:
        wizard.spell_selection.prepared.append("dream")
    ally = finalize_character(CharacterDraft(
        name="Rowan", class_id="fighter", species_id="human", background_id="soldier",
    ))
    ally.class_level = 9
    ally.subclass = "champion"
    ally.hp = 80
    ally.hp_max = 80
    world = WorldSession(adv, party=[wizard, ally], rng=ScriptedRng(rolls or [10] * 30))
    w_unit = world._resource_units()[wizard.id]
    if "dream" not in w_unit.granted_abilities:
        w_unit.granted_abilities = [*w_unit.granted_abilities, "dream"]
    set_spell_slots(w_unit, 5, s5)
    return world, wizard.id, ally.id, [wizard, ally]


def test_dream_willing_messenger_trance_same_plane_and_sleep_transitions():
    """AC1: Willing ally messenger enters Incapacitated/Speed-0 trance; same-plane check; awake -> sleep -> wake."""
    world, wid, aid, _party = _world_with_party(s5=2)
    wiz = world._resource_units()[wid]
    ally = world._resource_units()[aid]
    world.equipment_state[DREAM_TARGETS_KEY] = {
        "awake_lord": {"id": "awake_lord", "name": "Lord Vane", "plane": "material", "asleep": False, "sleeps": True, "hp": 40},
        "elf_scout": {"id": "elf_scout", "name": "Lirael", "plane": "material", "asleep": True, "sleeps": False, "species_id": "elf"},
        "planar_fiend": {"id": "planar_fiend", "name": "Baal", "plane": "nine_hells", "asleep": True, "sleeps": True},
    }

    # Cross-plane target rejected BEFORE spending slot or entering trance!
    with pytest.raises(ValueError, match="same plane"):
        cast_dream_in_world(world, wiz, messenger=ally, target_id="planar_fiend", preset_id="peaceful_warn")
    assert get_spell_slots(wiz, 5) == 2
    assert "incapacitated" not in ally.conditions

    # Target is awake: willing ally enters trance (Incapacitated + Speed 0) and waits for sleep.
    st = cast_dream_in_world(world, wiz, messenger=ally, target_id="awake_lord", preset_id="peaceful_warn")
    assert get_spell_slots(wiz, 5) == 1
    assert world.elapsed_rounds == DREAM_CAST_ROUNDS
    assert st["status"] == "waiting_for_sleep"
    assert "incapacitated" in ally.conditions and "dream_trance" in ally.conditions
    assert ally.movement_max == 0.0 and ally.movement_remaining == 0.0

    # Target falls asleep -> message delivered; waking restores messenger cleanly.
    delivered = transition_target_sleep(world, "awake_lord", asleep=True)
    assert delivered["delivered"] is True and delivered["status"] == "delivered"
    woke = transition_target_sleep(world, "awake_lord", asleep=False)
    assert woke["wake_applied"] is True and woke["rest_benefit_blocked"] is False
    assert "incapacitated" not in ally.conditions and ally.movement_max > 0.0

    # Non-sleeping Elf target: trance senses target does not sleep; emerging ends spell cleanly.
    st_elf = cast_dream_in_world(world, wiz, messenger=wiz, target_id="elf_scout", preset_id="nightmare_dread")
    assert st_elf["status"] == "cannot_sleep" and st_elf["delivered"] is False
    assert "incapacitated" in wiz.conditions
    assert end_dream_trance(world) is True
    assert "incapacitated" not in wiz.conditions and wiz.movement_max > 0.0


def test_dream_peaceful_and_nightmare_outcomes_and_reload_idempotent_wake():
    """AC2: Nightmare WIS save (with modifiers), no rest benefit + 3d6 Psychic on wake; reload cannot double-apply wake."""
    # Roll 2 = fails WIS save; 4+5+6 = 15 Psychic damage!
    world, wid, _aid, party = _world_with_party(s5=2, rolls=[2, 4, 5, 6, 18])
    wiz = world._resource_units()[wid]
    world.equipment_state[DREAM_TARGETS_KEY] = {
        "rival": {"id": "rival", "name": "Rival Mage", "plane": "material", "asleep": True, "sleeps": True, "wisdom": 10, "hp": 40},
        "stalwart": {"id": "stalwart", "name": "Stalwart", "plane": "material", "asleep": True, "sleeps": True, "wisdom": 14, "hp": 40},
    }

    # Nightmare fail (with -2 modifier) -> no rest benefit + 15 Psychic on wake!
    st_fail = cast_dream_in_world(world, wiz, messenger=wiz, target_id="rival", preset_id="nightmare_dread", save_modifier=-2)
    assert st_fail["save_success"] is False
    assert st_fail["rest_benefit_blocked"] is True
    assert st_fail["pending_wake_damage"] == 15

    # Wake applies 15 Psychic damage ONCE.
    w1 = transition_target_sleep(world, "rival", asleep=False)
    assert w1["wake_applied"] is True
    assert world.equipment_state[DREAM_TARGETS_KEY]["rival"]["hp"] == 25
    assert world.equipment_state[DREAM_TARGETS_KEY]["rival"]["rest_benefit_blocked"] is True

    # Reload via real WorldSession.snapshot() -> repeating wake CANNOT apply wake damage twice!
    snap = world.snapshot()
    reloaded = WorldSession(load_adventure("drowned_mill"), party=party, rng=ScriptedRng([10] * 10), snapshot=snap)
    w2 = transition_target_sleep(reloaded, "rival", asleep=False)
    assert w2["wake_applied"] is True
    assert reloaded.equipment_state[DREAM_TARGETS_KEY]["rival"]["hp"] == 25  # still 25, NOT 10!

    # Nightmare pass (roll 18 + WIS +2 = 20 vs DC) -> normal rest, 0 wake damage.
    reloaded_wiz = reloaded._resource_units()[wid]
    if "dream" not in reloaded_wiz.granted_abilities:
        reloaded_wiz.granted_abilities = [*reloaded_wiz.granted_abilities, "dream"]
    reloaded.rng = ScriptedRng([18])
    st_pass = cast_dream_in_world(reloaded, reloaded_wiz, messenger=reloaded_wiz, target_id="stalwart", preset_id="nightmare_pursuit")
    assert st_pass["save_success"] is True
    assert st_pass["rest_benefit_blocked"] is False
    assert st_pass["pending_wake_damage"] == 0
    tick_effects(reloaded, DREAM_DURATION_ROUNDS)
    assert DREAM_ACTIVE_KEY not in reloaded.equipment_state


def test_dream_class_access_cost_rejection_and_cancel(monkeypatch):
    """AC3: L9+ Bard/Warlock/Wizard access, ineligible exclusion, Cancel & rejection before spend."""
    assert "dream" in ABILITIES
    assert ABILITIES["dream"].disabled_reason  # 1-minute casting time -> combat-restricted (p. 105).
    assert validate_structure(load_facts(), load_rows()) == []

    monkeypatch.setitem(spell_access.SPELLS, "dream", CLASS_LIST_ENTRIES["dream"])
    for cls in ("bard", "warlock", "wizard"):
        assert "dream" in spell_access.eligible(cls, 9)
        assert "dream" not in spell_access.eligible(cls, 8)
    for other in ("cleric", "druid", "paladin", "ranger", "sorcerer"):
        assert "dream" not in spell_access.eligible(other, 12)

    # Cancel before spend leaves slots & clock untouched.
    world, wid, _aid, _party = _world_with_party(s5=1)
    wiz = world._resource_units()[wid]
    world.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:open"))
    assert DREAM_PENDING_KEY in world.equipment_state
    world.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:cancel"))
    assert DREAM_PENDING_KEY not in world.equipment_state
    assert get_spell_slots(wiz, 5) == 1
    assert world.elapsed_rounds == 0

    # Invalid preset rejected BEFORE spending slot or clock.
    with pytest.raises(ValueError, match="Unsupported Dream message preset"):
        cast_dream_in_world(world, wiz, messenger=wiz, target_id="anyone", preset_id="free_form_hack")
    assert get_spell_slots(wiz, 5) == 1 and world.elapsed_rounds == 0


def test_dream_playable_world_do_action_e2e_rest_transition_and_reload():
    """TKT-86 r2: live WorldDoAction open->messenger->target->preset, rest wake transition, and reload."""
    from adventure.catalog import load_adventure
    from adventure.world_spells_l4_l6.dream import DREAM_RECORDS_KEY
    from models import WorldSnapshot

    adv = load_adventure("hollowbeck")
    world, wid, aid, party = _world_with_party(s5=2, rolls=[3, 5, 5, 5, 10, 10])
    # Re-create on hollowbeck with real ir.actors and enough currency for inn rest.
    world = WorldSession(adv, party=party, rng=ScriptedRng([3, 5, 5, 5, 10, 10]))
    world.currency = 50
    units = world._resource_units()
    wiz = units[wid]
    ally = units[aid]
    wiz.granted_abilities = list(dict.fromkeys([*wiz.granted_abilities, "dream"]))
    set_spell_slots(wiz, 5, 2)

    # 1. Open -> real WorldActionView rows expose messengers, real ir.actors targets, and cancel.
    world.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:open"))
    step1_actions = [a for a in world.to_state().world.actions if "spell-w5:dream:" in a.id]
    assert all(a.verb == "utility_spell" for a in step1_actions)
    step1_ids = {a.id for a in step1_actions}
    assert f"spell-w5:dream:{wid}:messenger:{aid}" in step1_ids
    assert f"spell-w5:dream:{wid}:target:actor.bettan" in step1_ids
    assert f"spell-w5:dream:{wid}:cancel" in step1_ids

    # 2. Pick ally as willing messenger, pick real actor.bettan, then send monstrous nightmare!
    world.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:messenger:{aid}"))
    world.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:target:actor.bettan"))
    step2_ids = {a.id for a in world.to_state().world.actions if "spell-w5:dream:" in a.id}
    assert f"spell-w5:dream:{wid}:preset:nightmare_dread" in step2_ids
    assert f"spell-w5:dream:{wid}:preset:peaceful_warn" in step2_ids
    world.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:preset:nightmare_dread"))

    assert get_spell_slots(wiz, 5) == 1
    assert "incapacitated" in ally.conditions and ally.movement_max == 0.0
    active = world.equipment_state[DREAM_ACTIVE_KEY]
    assert active["messenger_id"] == aid and active["target_id"] == "actor.bettan"
    assert active["rest_benefit_blocked"] is True and active["pending_wake_damage"] == 15

    # 3. Reload WorldSnapshot -> take real Long Rest (service:svc.rest) -> automatically wakes & damages ONCE!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(adv, party=party, snapshot=snap, rng=ScriptedRng([10] * 10))
    restored.apply(WorldDoAction(action_id="service:svc.rest"))

    rec = next(iter(restored.equipment_state[DREAM_RECORDS_KEY].values()))
    assert rec["wake_applied"] is True and rec["status"] == "woke"
    assert restored.equipment_state[DREAM_TARGETS_KEY]["actor.bettan"]["hp"] == 15  # 30 - 15
    assert DREAM_ACTIVE_KEY not in restored.equipment_state
    assert "incapacitated" not in restored._resource_units()[aid].conditions

    # 4. Peaceful Dream via WorldDoAction -> real Long Rest wakes cleanly with 0 damage & rest preserved.
    rwiz = restored._resource_units()[wid]
    rwiz.granted_abilities = list(dict.fromkeys([*rwiz.granted_abilities, "dream"]))
    set_spell_slots(rwiz, 5, 1)
    restored.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:open"))
    restored.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:target:actor.kellow"))
    restored.apply(WorldDoAction(action_id=f"spell-w5:dream:{wid}:preset:peaceful_warn"))
    restored.apply(WorldDoAction(action_id="service:svc.rest"))
    kellow_recs = [r for r in restored.equipment_state[DREAM_RECORDS_KEY].values() if r["target_id"] == "actor.kellow"]
    assert len(kellow_recs) == 1
    assert kellow_recs[0]["wake_applied"] is True and kellow_recs[0]["rest_benefit_blocked"] is False
    assert kellow_recs[0]["pending_wake_damage"] == 0
