"""TKT-101: Spell Descriptions -> Flesh to Stone, rules/SRD_CC_v5.2.pdf, p. 133; see NOTICE.

Covers:
- AC1: Initial CON save (success -> Speed 0 until start of caster's next turn; Construct
  auto-succeeds; failure -> Restrained), both repeated-save thresholds (3 non-consecutive
  successes -> spell ends; 3 non-consecutive failures -> Petrified), and interrupted
  Concentration ending Restrained or non-permanent Petrified cleanly.
- AC2: Maintaining Concentration for the full 1-minute (10-round) duration makes Petrified
  permanent; WorldSnapshot save/reload preserves permanent Petrified, and Greater Restoration
  clears it cleanly.
- AC3: Eligible Druid/Sorcerer/Wizard selection & live GameSession.apply(CastAction) casting,
  L6+ slot cost, out-of-range / no-slot atomic rejection, combat registry parity, and
  spell_matrix structure validation.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from game import GameSession, _hero
from game_ability_dispatch import C5_L4_L6_ABILITY_REGISTRY, DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.flesh_to_stone import on_turn_end, on_turn_start
from models import CastAction, CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, get_ability
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng
from srd.spells_l4_l6.flesh_to_stone import (
    CLASS_LIST_ENTRIES,
    DURATION_ROUNDS,
    PERMANENT_STATUS_SPELL_ID,
    SPELL_ID,
    SPELL_SPEC,
)


def _combat_setup(*, rolls: list[int], caster_pos: tuple[int, int] = (5, 5), target_pos: tuple[int, int] = (7, 5), target_type: str = "humanoid"):
    session = GameSession(rng=ScriptedRng(rolls))
    wiz = _hero("wiz-1", "Alaric", "elf_mage", caster_pos, "E")
    wiz.class_level = 11
    wiz.spell_slots_6 = 2
    wiz.spell_slots_6_max = 2
    wiz.granted_abilities.append(SPELL_ID)

    foe = _hero("foe-1", "Cultist", "cultist", target_pos, "W")
    foe.controller = "ai"
    foe.constitution = 10
    foe.creature_type = target_type

    session.units = {wiz.id: wiz, foe.id: foe}
    session.turn_order = [wiz.id, foe.id]
    session.active_index = 0
    session.selected_unit_id = wiz.id
    session.phase = "combat"
    return session, wiz, foe


def test_auto_discovery_spec_and_matrix_structure() -> None:
    from srd.c5_l4_l6_spells import L4_L6_SPELLS
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_ID in L4_L6_SPELLS
    assert SPELL_ID in ABILITIES
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.concentration is True
    assert SPELL_SPEC.duration_rounds == DURATION_ROUNDS
    assert set(CLASS_LIST_ENTRIES[SPELL_ID]["classes"]) == {"druid", "sorcerer", "wizard"}

    facts = load_facts()
    rows = load_rows()
    assert SPELL_ID in rows
    assert rows[SPELL_ID]["status"] == "implemented"
    errs = [e for e in validate_structure(facts, rows) if SPELL_ID in e]
    assert errs == []


def test_initial_save_success_speed_zero_and_construct_auto_success() -> None:
    """SRD p. 133: initial save success sets Speed=0 until start of caster's next turn; Constructs auto-succeed."""
    session, wiz, foe = _combat_setup(rolls=[20])
    session.apply(CastAction(unit_id=wiz.id, ability_id=SPELL_ID, target_id=foe.id))
    assert wiz.spell_slots_6 == 1
    assert not wiz.concentrating_ability
    assert "restrained" not in foe.conditions
    assert foe.movement_remaining == 0.0

    # On foe's turn start, Speed remains 0
    foe.movement_remaining = 6.0
    on_turn_start(session, foe)
    assert foe.movement_remaining == 0.0

    # At start of caster's next turn, the Speed=0 debuff clears
    on_turn_start(session, wiz)
    assert "flesh_to_stone_slow" not in foe.spell_modifiers

    # Construct automatically succeeds even with a rolled 1
    session2, wiz2, golem = _combat_setup(rolls=[1], target_type="construct")
    session2.apply(CastAction(unit_id=wiz2.id, ability_id=SPELL_ID, target_id=golem.id))
    assert "restrained" not in golem.conditions
    assert not wiz2.concentrating_ability
    assert golem.movement_remaining == 0.0


def test_three_non_consecutive_successes_end_spell_and_early_concentration_break() -> None:
    """SRD p. 133: 3 non-consecutive successes end spell; early Concentration break ends Restrained/Petrified."""
    # Roll sequence: initial fail (1), then S(20), F(1), S(20), F(1), S(20) -> 3 successes ends spell
    session, wiz, foe = _combat_setup(rolls=[1, 20, 1, 20, 1, 20])
    session.apply(CastAction(unit_id=wiz.id, ability_id=SPELL_ID, target_id=foe.id))
    assert "restrained" in foe.conditions
    assert wiz.concentrating_ability == SPELL_ID

    for _ in range(4):
        on_turn_end(session, foe)
        assert "restrained" in foe.conditions
        assert "petrified" not in foe.conditions
    assert foe.spell_modifiers[SPELL_ID]["successes"] == 2
    assert foe.spell_modifiers[SPELL_ID]["failures"] == 2

    # 3rd success ends the spell and clears Restrained + Concentration
    on_turn_end(session, foe)
    assert "restrained" not in foe.conditions
    assert not wiz.concentrating_ability
    assert SPELL_ID not in foe.spell_modifiers

    # Early Concentration break after Petrified (before full 1 minute) clears Petrified cleanly
    session2, wiz2, foe2 = _combat_setup(rolls=[1, 1, 1, 1])
    session2.apply(CastAction(unit_id=wiz2.id, ability_id=SPELL_ID, target_id=foe2.id))
    for _ in range(3):
        on_turn_end(session2, foe2)
    assert "petrified" in foe2.conditions
    assert wiz2.concentrating_ability == SPELL_ID
    session2._end_concentration(wiz2.id, full_duration_elapsed=False)
    assert "petrified" not in foe2.conditions
    assert SPELL_ID not in foe2.spell_modifiers


def test_three_failures_petrify_and_full_duration_persists_until_greater_restoration() -> None:
    """SRD p. 133: 3 failures -> Petrified; full 10-round Concentration -> permanent across reload until Greater Restoration."""
    # Initial fail (1), then F(1), S(20), F(1), F(1) -> Petrified on 3rd non-consecutive failure
    session, wiz, foe = _combat_setup(rolls=[1, 1, 20, 1, 1])
    session.apply(CastAction(unit_id=wiz.id, ability_id=SPELL_ID, target_id=foe.id))
    assert "restrained" in foe.conditions

    for _ in range(4):
        on_turn_end(session, foe)
    assert "petrified" in foe.conditions
    assert "restrained" not in foe.conditions
    assert foe.spell_modifiers[SPELL_ID]["phase"] == "petrified"

    # Maintain Concentration for all 10 rounds (full 1-minute duration) -> permanent Petrified!
    for _ in range(DURATION_ROUNDS):
        on_turn_start(session, wiz)
    assert not wiz.concentrating_ability
    assert "petrified" in foe.conditions
    assert foe.spell_modifiers[SPELL_ID]["permanent"] is True
    assert any(
        e.get("spell") == PERMANENT_STATUS_SPELL_ID and "petrified" in e.get("conditions", [])
        for e in foe.status_sources
    )

    # Carry permanent Petrified into a real WorldSession hero, save/reload WorldSnapshot, then clear via Greater Restoration!
    cleric_rec = finalize_character(
        CharacterDraft(name="Clara", species_id="human", background_id="acolyte", class_id="cleric")
    )
    victim_rec = finalize_character(
        CharacterDraft(name="Alden", species_id="human", background_id="soldier", class_id="fighter")
    )
    world = WorldSession(party=[cleric_rec, victim_rec])
    world.currency = 5000  # Covers 100 GP diamond dust for Greater Restoration
    units = world._resource_units()
    cleric = units[cleric_rec.id]
    victim = units[victim_rec.id]
    cleric.class_level = 9
    cleric.spell_slots_5 = 2
    cleric.spell_slots_5_max = 2
    cleric.granted_abilities.append("greater_restoration")

    # Transfer the permanent Petrified status source + spell_modifiers produced by Flesh to Stone onto victim
    perm_source = next(e for e in foe.status_sources if e.get("spell") == PERMANENT_STATUS_SPELL_ID)
    victim.status_sources.append(dict(perm_source))
    victim.spell_modifiers[SPELL_ID] = dict(foe.spell_modifiers[SPELL_ID])
    victim.conditions.append("petrified")

    # Save & reload WorldSnapshot -> permanent Petrified persists!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[cleric_rec, victim_rec], snapshot=snap)
    rvictim = restored._resource_units()[victim_rec.id]
    assert "petrified" in rvictim.conditions
    assert SPELL_ID in rvictim.spell_modifiers

    # Greater Restoration in real WorldSession clears permanent Petrified AND pops spell_modifiers["flesh_to_stone"]!
    restored.apply(WorldDoAction(action_id=f"spell-w5:greater_restoration:{cleric_rec.id}:{victim_rec.id}"))
    assert "petrified" not in rvictim.conditions
    assert SPELL_ID not in rvictim.spell_modifiers
    assert not any("petrified" in e.get("conditions", []) for e in rvictim.status_sources)

    # Greater Restoration in combat ALSO clears permanent Petrified AND pops spell_modifiers["flesh_to_stone"]!
    ally = _hero("ally-1", "Alden", "fighter", (6, 5), "E")
    ally.status_sources.append(dict(perm_source))
    ally.spell_modifiers[SPELL_ID] = dict(foe.spell_modifiers[SPELL_ID])
    ally.conditions.append("petrified")
    combat_cleric = _hero("clr-1", "Clara", "cleric", (5, 5), "E")
    combat_cleric.class_level = 9
    combat_cleric.spell_slots_5 = 1
    combat_cleric.spell_slots_5_max = 1
    combat_cleric.granted_abilities.append("greater_restoration")
    session.units[ally.id] = ally
    session.units[combat_cleric.id] = combat_cleric
    session.turn_order = [combat_cleric.id, ally.id, foe.id]
    session.active_index = 0
    session.selected_unit_id = combat_cleric.id
    session.apply(CastAction(unit_id=combat_cleric.id, ability_id="greater_restoration", target_id=ally.id))
    assert "petrified" not in session.units[ally.id].conditions
    assert SPELL_ID not in session.units[ally.id].spell_modifiers


def test_slot_cost_range_rejection_and_combat_registry_parity() -> None:
    """Flesh to Stone maps to explicit combat ResolverEntry and rejects invalid range/no-slot with zero spend."""
    ability = get_ability(SPELL_ID)
    entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    sub_entry = C5_L4_L6_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.name == f"c5_l4_l6:{SPELL_ID}"
    assert entry.group == "c5_l4_l6"
    assert sub_entry is not None and sub_entry.name == entry.name

    # Out-of-range target (> 60 ft = > 12 squares: 14 squares = 70 ft) rejected with zero spend
    session_far, wiz_far, foe_far = _combat_setup(rolls=[1], caster_pos=(0, 0), target_pos=(14, 14))
    with pytest.raises(ValueError, match="(?i)Cannot target that creature|range|60"):
        session_far.apply(CastAction(unit_id=wiz_far.id, ability_id=SPELL_ID, target_id=foe_far.id))
    assert wiz_far.spell_slots_6 == 2
    assert wiz_far.action_available is True

    # No L6+ spell slot rejected cleanly
    session_noslot, wiz_noslot, foe_noslot = _combat_setup(rolls=[1])
    wiz_noslot.spell_slots_6 = 0
    with pytest.raises(ValueError, match="(?i)slot|level 6"):
        session_noslot.apply(CastAction(unit_id=wiz_noslot.id, ability_id=SPELL_ID, target_id=foe_noslot.id))
    assert wiz_noslot.action_available is True


def test_sight_and_concealment_gating_rejects_blinded_and_unrevealed_concealed_targets() -> None:
    """TKT-101 r3 (SRD 5.2 p. 133): 'one creature that you can see within range' rejects blinded caster and unrevealed concealed/invisible targets via live CastAction."""
    assert ABILITIES[SPELL_ID].requires_seen is True

    # 1. Blinded caster targeting an unrevealed concealed creature rejects with zero spend.
    s1, wiz1, foe1 = _combat_setup(rolls=[1])
    wiz1.conditions.append("blinded")
    foe1.concealed = True
    with pytest.raises(ValueError):
        s1.apply(CastAction(unit_id=wiz1.id, ability_id=SPELL_ID, target_id=foe1.id))
    assert wiz1.spell_slots_6 == 2
    assert wiz1.action_available is True
    assert "restrained" not in foe1.conditions

    # 2. Blinded caster targeting an ordinary creature rejects with zero spend.
    s2, wiz2, foe2 = _combat_setup(rolls=[1])
    wiz2.conditions.append("blinded")
    with pytest.raises(ValueError):
        s2.apply(CastAction(unit_id=wiz2.id, ability_id=SPELL_ID, target_id=foe2.id))
    assert wiz2.spell_slots_6 == 2
    assert wiz2.action_available is True

    # 3. Sighted caster targeting an unrevealed concealed=True creature rejects with zero spend.
    s3, wiz3, foe3 = _combat_setup(rolls=[1])
    foe3.concealed = True
    with pytest.raises(ValueError, match="(?i)see|target"):
        s3.apply(CastAction(unit_id=wiz3.id, ability_id=SPELL_ID, target_id=foe3.id))
    assert wiz3.spell_slots_6 == 2
    assert wiz3.action_available is True

    # 4. Sighted caster targeting an invisible creature (without See Invisibility/Truesight) rejects with zero spend.
    s4, wiz4, foe4 = _combat_setup(rolls=[1])
    foe4.conditions.append("invisible")
    with pytest.raises(ValueError):
        s4.apply(CastAction(unit_id=wiz4.id, ability_id=SPELL_ID, target_id=foe4.id))
    assert wiz4.spell_slots_6 == 2
    assert wiz4.action_available is True
