"""Tests for Seeming (TKT-94).

Grounded in:
  - Spell Descriptions -> Seeming, rules/SRD_CC_v5.2.pdf, pp. 160-161
  - Illusion precedent in docs/c2-combat-spells.md
"""
from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.seeming import (
    SEEMING_STATE_KEY,
    carry_seeming_to_combat,
    tick_effects,
)
from game import GameSession
from game_spells_l4_l6.seeming import (
    RESOLVERS,
    on_turn_end,
    physical_inspect_seeming,
    resolve_seeming,
    resolve_seeming_study,
)
from models import CastAction, DecideAction, Vec3, WorldDoAction
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.dice import Dice, ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.seeming import (
    CLASS_LIST_ENTRIES,
    SEEMING_DURATION_ROUNDS,
    SEEMING_ID,
    SEEMING_PRESETS,
    SEEMING_STUDY_ID,
    SPELL_SPEC,
    perceived_appearance_for,
)


def _setup_session(*, class_kit: str = "bard", slots: dict[int, int] | None = None):
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    ally = players[1]
    foe_fail = enemies[0]
    foe_pass = enemies[1]
    caster.class_kit = class_kit
    caster.class_level = 9
    caster.charisma = 18
    caster.intelligence = 18
    caster.proficiency_bonus = 4
    caster.hp = caster.hp_max = 50
    caster.position = Vec3(x=3, y=3, z=0)
    caster.action_available = True
    caster.conditions = []
    slot_map = dict(slots if slots is not None else {5: 2, 6: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, SEEMING_ID})

    ally.position = Vec3(x=4, y=3, z=0)
    ally.hp = ally.hp_max = 40
    ally.armor_class = 16
    ally.strength = 14

    for foe, pos in ((foe_fail, (5, 3)), (foe_pass, (5, 4))):
        foe.position = Vec3(x=pos[0], y=pos[1], z=0)
        foe.hp = foe.hp_max = 40
        foe.charisma = 10
        foe.intelligence = 10
        foe.action_available = True
        foe.skills = ["investigation"]
        foe.senses = []
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster, ally, foe_fail, foe_pass


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers Seeming + Study Disguise (Bard/Sorcerer/Wizard, p. 160) and matrix passes."""
    assert SPELL_SPEC.id == SEEMING_ID
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "illusion"
    assert SPELL_SPEC.srd_page == 160
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.duration_rounds == SEEMING_DURATION_ROUNDS
    assert CLASS_LIST_ENTRIES[SEEMING_ID]["classes"] == ["bard", "sorcerer", "wizard"]
    assert SEEMING_ID in ABILITIES
    assert SEEMING_STUDY_ID in ABILITIES
    assert len(RESOLVERS) == 2

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{SEEMING_ID}:")]
    assert problems == []
    assert rows[SEEMING_ID]["status"] == "implemented"


def test_willing_and_unwilling_per_recipient_disguises_and_save_outcomes():
    """AC1: willing allies & failed unwilling CHA saves get per-recipient disguises; successful unwilling stays unchanged."""
    session, caster, ally, foe_fail, foe_pass = _setup_session(class_kit="wizard", slots={5: 1})
    resolve_seeming(
        session,
        caster,
        ABILITIES[SEEMING_ID],
        [ally, foe_fail, foe_pass],
        disguises={
            ally.id: "town_guard",
            foe_fail.id: "peasant",
            foe_pass.id: "merchant",
        },
        # foe_fail rolls 2 (fail), foe_pass rolls 20 (success).
        dice=Dice(ScriptedRng([2, 20])),
    )
    assert get_spell_slots(caster, 5) == 0
    assert ally.spell_modifiers[SEEMING_ID]["preset"] == "town_guard"
    assert foe_fail.spell_modifiers[SEEMING_ID]["preset"] == "peasant"
    # Successful unwilling target stays completely unchanged!
    assert SEEMING_ID not in foe_pass.spell_modifiers
    assert "seeming_disguised" not in foe_pass.conditions


def test_physical_inspection_study_observer_recognition_unchanged_stats_and_transition_expiry():
    """AC2: physical inspection, Study fail/pass, observer-specific recognition, unchanged stats, and transition expiry."""
    session, caster, ally, obs_a, obs_b = _setup_session(class_kit="sorcerer", slots={5: 1})
    stats_before = (ally.hp, ally.hp_max, ally.armor_class, ally.strength, ally.speed_feet)

    resolve_seeming(session, caster, ABILITIES[SEEMING_ID], [ally], preset="noble_envoy")
    # Underlying statistics MUST remain 100% unchanged!
    assert (ally.hp, ally.hp_max, ally.armor_class, ally.strength, ally.speed_feet) == stats_before

    # Before inspection: obs_a and obs_b perceive noble_envoy; caster knows it's a disguise.
    assert perceived_appearance_for(ally, obs_a)["perceived_preset"] == "noble_envoy"
    assert perceived_appearance_for(ally, obs_a)["aware"] is False
    assert perceived_appearance_for(ally, caster)["aware"] is True

    # obs_a takes Study action and FAILS Investigation (roll 2) -> still fooled.
    assert resolve_seeming_study(session, obs_a, targets=[ally], dice=Dice(ScriptedRng([2]))) is False
    assert perceived_appearance_for(ally, obs_a)["aware"] is False

    # obs_b takes Study action and SUCCEEDS Investigation (roll 20) -> recognizes disguise!
    assert resolve_seeming_study(session, obs_b, targets=[ally], dice=Dice(ScriptedRng([20]))) is True
    assert perceived_appearance_for(ally, obs_b)["aware"] is True
    assert perceived_appearance_for(ally, obs_a)["aware"] is False  # observer-specific!

    # Physical inspection by obs_a immediately reveals the disguise!
    assert physical_inspect_seeming(session, obs_a, ally) is True
    assert perceived_appearance_for(ally, obs_a)["aware"] is True

    # Exploration -> reload -> combat transition -> expiry at 8 hours (4800 rounds).
    world = WorldSession(ir=load_adventure("drowned_mill"))
    w_caster = next(iter(world._resource_units().values()))
    w_caster.class_kit = "bard"
    w_caster.class_level = 9
    set_spell_slots(w_caster, 5, 1)
    w_caster.granted_abilities = list({*w_caster.granted_abilities, SEEMING_ID})

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:seeming:")]
    assert len(actions) >= 1 and all(a.verb == "utility_spell" for a in actions)
    world.apply(WorldDoAction(action_id=actions[0].id))
    assert get_spell_slots(world._resource_units()[w_caster.id], 5) == 0

    tick_effects(world, 1200)  # 2 hours elapsed -> 3600 rounds remain
    snap = world.snapshot()
    restored = WorldSession(ir=load_adventure("drowned_mill"), snapshot=snap)
    assert restored.equipment_state[SEEMING_STATE_KEY][w_caster.id]["rounds_left"] == 3600

    # Carry into combat and expire remaining 1 round via on_turn_end.
    combat_s, combat_c, _, _, _ = _setup_session(class_kit="bard")
    restored.equipment_state[SEEMING_STATE_KEY][combat_c.id] = dict(
        restored.equipment_state[SEEMING_STATE_KEY][w_caster.id], target_id=combat_c.id, rounds_left=1
    )
    assert carry_seeming_to_combat(restored, combat_s) >= 1
    on_turn_end(combat_s, combat_c)
    assert SEEMING_ID not in combat_c.spell_modifiers
    assert "seeming_disguised" not in combat_c.conditions


def test_live_cast_action_decide_skip_cancel_and_atomic_rejection():
    """AC3: live CastAction + DecideAction (Skip cancel & preset selection) + atomic rejections."""
    session, caster, ally, foe_fail, _ = _setup_session(class_kit="bard", slots={5: 1})

    # Live CastAction opens preset decision -> Skip cancels cleanly without spending slot or Action!
    state = session.apply(CastAction(unit_id=caster.id, ability_id=SEEMING_ID))
    assert state.pending_decision is not None
    opt_ids = {o.id for o in state.pending_decision.options}
    assert set(SEEMING_PRESETS) <= opt_ids
    session.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    assert get_spell_slots(session.units[caster.id], 5) == 1
    assert session.units[caster.id].action_available is True

    # Live CastAction -> choose "cloaked_traveler" -> applies to allies within 30 ft and spends 1 L5 slot!
    state2 = session.apply(CastAction(unit_id=caster.id, ability_id=SEEMING_ID))
    session.apply(DecideAction(decision_id=state2.pending_decision.id, option_id="cloaked_traveler"))
    assert get_spell_slots(session.units[caster.id], 5) == 0
    assert session.units[ally.id].spell_modifiers[SEEMING_ID]["preset"] == "cloaked_traveler"

    # Out-of-range (>30 ft) rejects atomically without spending slot.
    session2, caster2, _ally2, foe2, _ = _setup_session(class_kit="wizard", slots={5: 1})
    foe2.position = Vec3(x=12, y=12, z=0)
    with pytest.raises(ValueError, match="30-foot range"):
        resolve_seeming(session2, caster2, ABILITIES[SEEMING_ID], [foe2], preset="merchant")
    assert get_spell_slots(caster2, 5) == 1
    assert caster2.action_available is True
    assert foe_fail is not None


def test_seeming_sight_concealment_live_study_cast_and_truesight_120() -> None:
    """Rework regression: sight/concealment gating, live CastAction(seeming_study), and truesight_120."""
    from models import CastAction, SettleCombatAction, Unit
    from srd.abilities import granted_ability_ids_for
    from srd.dice import ScriptedRng
    from srd.spells_l4_l6.seeming import SEEMING_STUDY_ID, perceived_appearance_for

    # 1) Blinded caster cannot target unseen creatures (zero slot/Action spend)
    session_b, caster_b, ally_b, _, _ = _setup_session(class_kit="wizard", slots={5: 1})
    caster_b.conditions.append("blinded")
    with pytest.raises(ValueError, match="cannot see|No visible"):
        resolve_seeming(session_b, caster_b, ABILITIES[SEEMING_ID], [ally_b], preset="merchant")
    assert get_spell_slots(caster_b, 5) == 1
    assert caster_b.action_available is True

    # 2) Unrevealed concealed target cannot be targeted via live CastAction + DecideAction
    session_c, caster_c, ally_c, foe_c, _ = _setup_session(class_kit="wizard", slots={5: 1})
    foe_c.concealed = True
    foe_c.revealed_to = []
    with pytest.raises(ValueError, match="cannot see"):
        resolve_seeming(session_c, caster_c, ABILITIES[SEEMING_ID], [foe_c], preset="town_guard")
    assert get_spell_slots(caster_c, 5) == 1

    # 3) Live CastAction(seeming_study) works and truesight_120 sees through Seeming
    from models import SettleCombatAction
    session, caster, ally, foe, _ = _setup_session(class_kit="wizard", slots={5: 1})
    session.rng = ScriptedRng([20])
    resolve_seeming(session, caster, ABILITIES[SEEMING_ID], [ally], preset="noble_envoy")
    while session._pending is not None:
        session.apply(SettleCombatAction())
    assert SEEMING_STUDY_ID in granted_ability_ids_for(foe)

    # Give foe a turn to Study ally via live CastAction
    foe.controller = "player"
    foe.action_available = True
    session.active_unit_id = foe.id
    session.selected_unit_id = foe.id
    state = session.apply(CastAction(unit_id=foe.id, ability_id=SEEMING_STUDY_ID, target_id=ally.id))
    assert state is not None
    assert perceived_appearance_for(ally, foe)["aware"] is True

    # Observer with truesight_120 (from True Seeing) sees through Seeming immediately
    seer = Unit(
        id="seer-1",
        name="Seer",
        kind="cleric",
        controller="ai",
        position=Vec3(x=6, y=5, z=0),
        hp=40,
        hp_max=40,
        senses=["truesight_120"],
    )
    assert perceived_appearance_for(ally, seer)["aware"] is True


def test_seeming_world_clock_sync_start_combat_w4_disguise_reload_and_unprepared_wizard() -> None:
    """Rework regression: unprepared Wizard blocked, _elapse(1) + 2h sync -> _start_combat (3600r), _w4_any_disguise_active, WorldSnapshot reload."""
    from adventure.catalog import load_adventure
    from adventure.world import WorldSession
    from adventure.world_spells_l4_l6.seeming import SEEMING_STATE_KEY, utility_actions
    from models import CharacterDraft, SpellSelection, WorldDoAction, WorldSnapshot
    from srd.character import finalize_character

    rec = finalize_character(
        CharacterDraft(name="Vesper", species_id="human", background_id="sage", class_id="wizard")
    )
    world = WorldSession(ir=load_adventure("drowned_mill"), party=[rec])
    wiz = world._resource_units()[rec.id]
    wiz.class_level = 9
    wiz.spell_slots_5 = 2
    wiz.spell_slots_5_max = 2
    wiz.granted_abilities = [a for a in wiz.granted_abilities if a != SEEMING_ID]
    wiz.spell_selection = SpellSelection(prepared=[], spellbook=[SEEMING_ID])

    # Unprepared Wizard cannot cast Seeming (not a Ritual)
    assert [a for a in utility_actions(world, {wiz.id: wiz}) if a.id.startswith(f"spell-w5:{SEEMING_ID}:")] == []

    # Prepare Seeming and cast via live WorldDoAction
    wiz.spell_selection = SpellSelection(prepared=[SEEMING_ID], spellbook=[SEEMING_ID])
    before_rounds = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=f"spell-w5:{SEEMING_ID}:{wiz.id}:town_guard"))
    assert world.elapsed_rounds == before_rounds + 1
    assert world._w4_any_disguise_active() is not None
    assert world._w4_any_disguise_active()[0] == "seeming"

    # Reload WorldSnapshot -> elapse 2 hours (1200 rounds) -> BOTH equipment_state & unit spell_modifiers have 3600r!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(ir=load_adventure("drowned_mill"), party=[world.party_slots[0].record], snapshot=snap)
    restored._elapse(1200)
    rwiz = restored._resource_units()[rec.id]
    assert restored.equipment_state[SEEMING_STATE_KEY][rec.id]["rounds_left"] == 3600
    assert rwiz.spell_modifiers[SEEMING_ID]["rounds_left"] == 3600

    # Enter live combat via _start_combat -> carries remaining 3600 rounds (NOT reset to 4800!)
    restored._start_combat(restored.ir.encounters[0])
    combat_wiz = restored.game.units[rec.id]
    assert combat_wiz.spell_modifiers[SEEMING_ID]["rounds_left"] == 3600
    assert "seeming_disguised" in combat_wiz.conditions
