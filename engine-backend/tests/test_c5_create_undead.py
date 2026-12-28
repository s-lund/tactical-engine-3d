"""Tests for Create Undead (TKT-99).

Grounded in:
  - Spell Descriptions -> Create Undead, rules/SRD_CC_v5.2.pdf, p. 121
  - Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105
  - Pinned Ghoul stat block in srd/sheets.py (SHEETS['ghoul'])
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
from adventure.world_spells_l4_l6.create_undead import (
    CREATE_UNDEAD_MINIONS_KEY,
    CREATE_UNDEAD_USED_CORPSES_KEY,
    carry_create_undead_to_combat,
    tick_effects,
)
from combat import is_dodging
from game import GameSession
from game_spells_l4_l6.create_undead import (
    RESOLVERS,
    on_turn_end,
    on_turn_start,
    resolve_create_undead_combat,
    resolve_create_undead_command,
)
from models import CastAction, DecideAction, Vec3, WorldDoAction
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.sheets import SHEETS
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.create_undead import (
    CLASS_LIST_ENTRIES,
    CREATE_UNDEAD_COMMAND_ID,
    CREATE_UNDEAD_COMMANDS,
    CREATE_UNDEAD_CONTROL_ROUNDS,
    CREATE_UNDEAD_ID,
    CorpseCandidate,
    SPELL_SPEC,
    build_ghoul_unit,
    create_undead_target_limit,
    granted_followups,
    validate_create_undead_cast,
)


def _setup_combat():
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    caster = next(u for u in session.units.values() if u.controller == "player")
    caster.class_kit = "wizard"
    caster.class_level = 11
    caster.position = Vec3(x=2, y=2, z=0)
    caster.hp = caster.hp_max = 60
    caster.action_available = True
    caster.bonus_available = True
    set_spell_slots(caster, 6, 1)
    caster.granted_abilities = list({*caster.granted_abilities, CREATE_UNDEAD_ID})
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers combat-restricted Create Undead + Bonus Action command and matrix passes."""
    assert SPELL_SPEC.id == CREATE_UNDEAD_ID
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "necromancy"
    assert SPELL_SPEC.srd_page == 121
    assert SPELL_SPEC.casting_time == "1 minute"
    assert CLASS_LIST_ENTRIES[CREATE_UNDEAD_ID]["classes"] == ["cleric", "warlock", "wizard"]
    assert CREATE_UNDEAD_ID in ABILITIES
    assert ABILITIES[CREATE_UNDEAD_ID].disabled_reason is not None
    assert CREATE_UNDEAD_COMMAND_ID in ABILITIES
    assert len(RESOLVERS) == 2

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{CREATE_UNDEAD_ID}:")]
    assert problems == []
    assert rows[CREATE_UNDEAD_ID]["status"] == "implemented"


def test_nighttime_corpse_eligibility_limit_onyx_cost_and_pinned_ghoul_stat_block():
    """AC1: nighttime gate, corpse type/size/alive checks, L6-L9 limit, 150 GP onyx, pinned Ghoul stats."""
    assert create_undead_target_limit(6, "ghoul") == 3
    assert create_undead_target_limit(7, "ghoul") == 4
    assert create_undead_target_limit(8, "ghoul") == 5
    assert create_undead_target_limit(8, "wight") == 2
    assert create_undead_target_limit(9, "ghoul") == 6
    assert create_undead_target_limit(9, "mummy") == 2

    corpses = [
        CorpseCandidate("c1", "humanoid", "medium"),
        CorpseCandidate("c2", "humanoid", "small"),
        CorpseCandidate("c3", "humanoid", "medium"),
    ]
    # Valid nighttime cast with 450 GP for 3 corpses.
    assert validate_create_undead_cast(corpses, is_night=True, slot_level=6, available_gp=450) == 450

    # Daytime rejected!
    with pytest.raises(ValueError, match="only be cast at night"):
        validate_create_undead_cast(corpses, is_night=False, slot_level=6, available_gp=450)
    # Non-Humanoid, Large, or alive target rejected!
    with pytest.raises(ValueError, match="Humanoid corpse"):
        validate_create_undead_cast([CorpseCandidate("wolf", "beast", "medium")], is_night=True, available_gp=150)
    with pytest.raises(ValueError, match="Medium or Small"):
        validate_create_undead_cast([CorpseCandidate("ogre", "humanoid", "large")], is_night=True, available_gp=150)
    with pytest.raises(ValueError, match="is alive"):
        validate_create_undead_cast([CorpseCandidate("bandit", "humanoid", "medium", alive=True)], is_night=True, available_gp=150)
    # Exceeding L6 limit (4 corpses) rejected!
    with pytest.raises(ValueError, match="at most 3 Ghouls"):
        validate_create_undead_cast(corpses + [CorpseCandidate("c4")], is_night=True, slot_level=6, available_gp=600)
    # Insufficient onyx / GP rejected!
    with pytest.raises(ValueError, match="150 GP black onyx"):
        validate_create_undead_cast(corpses, is_night=True, slot_level=6, available_gp=300)

    # Pinned Ghoul stat block matches SHEETS["ghoul"] verbatim!
    _s, owner = _setup_combat()
    ghoul = build_ghoul_unit("ghoul:c1", owner, Vec3(x=3, y=2, z=0), source_corpse_id="c1")
    sheet = SHEETS["ghoul"]
    assert ghoul.kind == "ghoul"
    assert ghoul.hp_max == sheet.hp_max
    assert ghoul.armor_class == sheet.armor_class
    assert ghoul.speed_feet == sheet.speed_feet
    assert sheet.attack is not None
    assert ghoul.attack_name == sheet.attack.name
    assert ghoul.attack_bonus == sheet.attack.attack_bonus
    assert ghoul.creature_type == "undead"
    assert "poison" in ghoul.damage_immunities
    assert "charmed" in ghoul.condition_immunities
    assert ghoul.darkvision_feet == 60


def test_command_default_dodge_reassert_expiry_and_reload_prevents_corpse_reuse():
    """AC2: Bonus Action command, default Dodge, 24h reassert/expiry, WorldSnapshot reload blocks corpse reuse."""
    world = WorldSession(ir=load_adventure("drowned_mill"))
    world.currency = 600 * 10  # 600 GP in silver pieces
    world.equipment_state["is_night"] = True
    w_caster = next(iter(world._resource_units().values()))
    w_caster.class_kit = "cleric"
    w_caster.class_level = 11
    set_spell_slots(w_caster, 6, 2)
    w_caster.granted_abilities = list({*w_caster.granted_abilities, CREATE_UNDEAD_ID})

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:create_undead:")]
    assert len(actions) == 1 and actions[0].verb == "utility_spell"
    world.apply(WorldDoAction(action_id=actions[0].id))
    assert get_spell_slots(world._resource_units()[w_caster.id], 6) == 1
    assert world.currency == 600 * 10  # SRD 5.2 p. 121: 150+ GP black onyx stone per corpse is NOT consumed!
    assert len(world.equipment_state[CREATE_UNDEAD_MINIONS_KEY]) == 3
    assert len(world.equipment_state[CREATE_UNDEAD_USED_CORPSES_KEY]) == 3

    # Advance 12 hours (7200 rounds) and reload via WorldSnapshot -> ownership persists & corpses stay used!
    tick_effects(world, 7200)
    snap = world.snapshot()
    restored = WorldSession(ir=load_adventure("drowned_mill"), snapshot=snap)
    assert len(restored.equipment_state[CREATE_UNDEAD_USED_CORPSES_KEY]) == 3
    assert restored.equipment_state[CREATE_UNDEAD_MINIONS_KEY][0]["control_rounds_left"] == 7200
    # Animate action is NO LONGER offered because all 3 corpses are permanently consumed!
    restored_actions = [a for a in restored._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:create_undead:")]
    assert not any(":animate:" in a.id for a in restored_actions)
    reassert_action = next(a for a in restored_actions if a.id.endswith(":reassert"))

    # Reassert control before 24h elapses -> resets control_rounds_left back to 14400!
    restored.apply(WorldDoAction(action_id=reassert_action.id))
    assert restored.equipment_state[CREATE_UNDEAD_MINIONS_KEY][0]["control_rounds_left"] == CREATE_UNDEAD_CONTROL_ROUNDS

    # Carry controlled Ghouls into combat!
    combat_s, combat_c = _setup_combat()
    for m in restored.equipment_state[CREATE_UNDEAD_MINIONS_KEY]:
        m["owner_id"] = combat_c.id
    spawned = carry_create_undead_to_combat(restored, combat_s, combat_c.id)
    assert len(spawned) == 3
    assert CREATE_UNDEAD_COMMAND_ID in granted_followups(combat_c)

    # Default with no command -> canonical Dodge!
    on_turn_start(combat_s, spawned[0])
    assert is_dodging(spawned[0]) is True

    # Bonus Action command issues "attack" to all Ghouls within 120 ft!
    resolve_create_undead_command(combat_s, combat_c, command="attack")
    assert combat_c.bonus_available is False
    assert all(g.spell_modifiers[CREATE_UNDEAD_ID]["command"] == "attack" for g in spawned)

    # Expiry after 24h in combat -> Ghoul reverts to uncontrolled ("ai")!
    spawned[0].spell_modifiers[CREATE_UNDEAD_ID]["control_rounds_left"] = 1
    on_turn_end(combat_s, spawned[0])
    assert spawned[0].controller == "ai"
    assert spawned[0].spell_modifiers[CREATE_UNDEAD_ID]["controlled"] is False
    # Unit.spell_modifiers is dict[str, dict]: a bare list here made the save unreadable.
    left = [g.id for g in spawned[1:]]
    assert combat_c.spell_modifiers["create_undead_minion_ids"]["ids"] == left
    # An arena from before the fix may still hold the list; the next expiry repairs it.
    combat_c.spell_modifiers["create_undead_minion_ids"] = list(left)
    spawned[1].spell_modifiers[CREATE_UNDEAD_ID]["control_rounds_left"] = 1
    on_turn_end(combat_s, spawned[1])
    assert combat_c.spell_modifiers["create_undead_minion_ids"]["ids"] == left[1:]
    assert type(combat_c).model_validate_json(combat_c.model_dump_json()).id == combat_c.id


def test_combat_restriction_skip_cancel_and_atomic_rejections():
    """AC3: combat cast rejected; interactive command Skip cancels without spending Bonus Action."""
    session, caster = _setup_combat()
    with pytest.raises(ValueError, match="1-minute casting time"):
        resolve_create_undead_combat(session, caster, ABILITIES[CREATE_UNDEAD_ID])
    assert get_spell_slots(caster, 6) == 1

    # Interactive command Skip cancels cleanly without spending Bonus Action!
    ghoul = build_ghoul_unit("ghoul:g1", caster, Vec3(x=3, y=2, z=0), source_corpse_id="g1")
    session.units[ghoul.id] = ghoul
    caster.spell_modifiers["create_undead_minion_ids"] = [ghoul.id]
    state = session.apply(CastAction(unit_id=caster.id, ability_id=CREATE_UNDEAD_COMMAND_ID))
    assert state.pending_decision is not None
    assert set(CREATE_UNDEAD_COMMANDS) <= {o.id for o in state.pending_decision.options}
    session.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    assert session.units[caster.id].bonus_available is True


def test_warlock_mystic_arcanum_unprepared_wizard_reusable_onyx_elapse_and_start_combat():
    """TKT-99 r3: Warlock Mystic Arcanum L6 works in WorldSession, unprepared Wizard rejected, non-consumed onyx reusable, _elapse(10) called, and WorldSession._start_combat spawns Ghouls."""
    from models import SpellSelection, WorldSnapshot
    from srd.c5_warlock import WARLOCK_CLASS_SPELLS

    assert CREATE_UNDEAD_ID in WARLOCK_CLASS_SPELLS

    # 1. Unprepared Wizard with Create Undead ONLY in spellbook (not prepared) gets zero actions & rejects handle_action!
    wiz_world = WorldSession(ir=load_adventure("drowned_mill"))
    wiz_world.currency = 1000 * 10
    wiz_world.equipment_state["is_night"] = True
    wiz = next(iter(wiz_world._resource_units().values()))
    wiz.class_kit = "wizard"
    wiz.class_level = 11
    wiz.granted_abilities = []
    set_spell_slots(wiz, 6, 1)
    wiz.spell_selection = SpellSelection(cantrips=[], prepared=[], spellbook=[CREATE_UNDEAD_ID])
    assert [a for a in wiz_world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:create_undead:")] == []

    # 2. L11 Warlock with Mystic Arcanum (create_undead) and reusable black_onyx_stone (0 coin!) casts via WorldDoAction,
    #    advances clock via _elapse(10), preserves onyx stones, survives WorldSnapshot reload, and spawns Ghouls in _start_combat!
    wlk_world = WorldSession(ir=load_adventure("drowned_mill"))
    wlk_world.currency = 0
    wlk_world.inventory["black_onyx_stone"] = 3
    wlk_world.equipment_state["is_night"] = True
    wlk = next(iter(wlk_world._resource_units().values()))
    wlk.class_kit = "warlock"
    wlk.class_level = 11
    wlk.granted_abilities = []
    wlk.spell_selection = None
    wlk.level_choices["mystic_arcanum_6"] = CREATE_UNDEAD_ID
    wlk.feature_uses["mystic_arcanum_6"] = 1

    elapsed_calls: list[int] = []
    orig_elapse = wlk_world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapsed_calls.append(rounds)
        orig_elapse(rounds)

    wlk_world._elapse = _spy_elapse  # type: ignore[method-assign]

    wlk_actions = [a for a in wlk_world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:create_undead:")]
    assert len(wlk_actions) == 1 and wlk_actions[0].enabled is True
    wlk_world.apply(WorldDoAction(action_id=wlk_actions[0].id))

    assert elapsed_calls == [10]
    assert wlk_world._resource_units()[wlk.id].feature_uses["mystic_arcanum_6"] == 0
    assert wlk_world.inventory["black_onyx_stone"] == 3  # Non-consumed reusable onyx stones!
    assert len(wlk_world.equipment_state[CREATE_UNDEAD_MINIONS_KEY]) == 3

    # Reload via WorldSnapshot JSON round-trip and enter real WorldSession._start_combat -> Ghouls spawn automatically!
    snap = WorldSnapshot.model_validate_json(wlk_world.snapshot().model_dump_json())
    reloaded = WorldSession(ir=load_adventure("drowned_mill"), snapshot=snap)
    reloaded._start_combat(reloaded.ir.encounters[0])
    spawned_ghouls = [u for u in reloaded.game.units.values() if u.id.startswith("ghoul:")]
    assert len(spawned_ghouls) == 3
    arena_wlk = reloaded.game.units[wlk.id]
    assert CREATE_UNDEAD_COMMAND_ID in granted_followups(arena_wlk)
    assert isinstance(arena_wlk.spell_modifiers["create_undead_minion_ids"], dict)
