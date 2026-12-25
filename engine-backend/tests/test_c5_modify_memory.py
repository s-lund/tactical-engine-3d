"""TKT-89: Spell Descriptions → Modify Memory, rules/SRD_CC_v5.2.pdf, p. 150; see NOTICE.

Adaptation: docs/c5-l4-l6-spell-adaptations.md (A1 + A2).
Covers:
- AC1: Target eligibility (seen living creature within 30 ft), combat save modifier (Advantage when
  fighting via resolve_save + unit_spell_save_dc), permitted event window by rank (24h L5, 7d L6,
  30d L7, 365d L8, any past L9; <=10 min duration), interrupted narration (damage / broken Conc),
  and backend-supported narrative presets with visible outcomes.
- AC2: Only completed narration alters memory; later interaction reflects change; Remove Curse /
  Greater Restoration restores true memory; WorldSnapshot reload preserves overlay without altering
  the immutable historical event.
- AC3: Eligible Bard/Wizard selection & live GameSession.apply(CastAction) + WorldSession
  WorldDoAction (open/cancel/cast), cost & atomic rejection, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.modify_memory import (
    cast_modify_memory_in_world,
    get_historical_event,
    query_remembered_event,
    register_historical_event,
    restore_world_memory,
)
from combat import apply_kind_stats
from game import GameSession, _hero
from game_spells_l4_l6.modify_memory import (
    RESOLVERS,
    interrupt_modify_memory,
    on_damage,
    on_end_concentration,
    restore_unit_memory,
)
from models import CastAction, CharacterDraft, SettleCombatAction, Unit, Vec3, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, granted_ability_ids_for
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.modify_memory import (
    CLASS_LIST_ENTRIES,
    NARRATE_FOLLOWUP_ID,
    SPELL_ID,
    SPELL_SPEC,
    HistoricalEvent,
    permitted_window_days,
    validate_event_window,
)


def _bare_combat(units: list[Unit], rolls: list[int]) -> GameSession:
    session = GameSession(rng=ScriptedRng(list(rolls) + [4] * 50))
    session.reset_arena(15, 15)
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.active_side = "player"
    session.units = {u.id: u for u in units}
    session.clear_combat_log()
    return session


def _bard_l9(uid: str = "bard-1", pos: tuple[int, int] = (5, 5)) -> Unit:
    bard = _hero(uid, "Lyra", "mage", pos, "N")
    bard.class_kit = "bard"
    bard.class_level = 9
    bard.proficiency_bonus = 4
    bard.charisma = 18  # +4 -> DC = 8 + 4 + 4 = 16
    bard.spell_slots_5 = 2
    bard.spell_slots_5_max = 2
    bard.spell_slots_6 = 1
    bard.spell_slots_6_max = 1
    bard.languages = ["common", "elvish"]
    bard.action_available = True
    if SPELL_ID not in bard.granted_abilities:
        bard.granted_abilities.append(SPELL_ID)
    return bard


def _foe(uid: str, name: str, pos: tuple[int, int], *, wis: int = 10, hp: int = 60) -> Unit:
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
    unit.languages = ["common"]
    return unit


def test_auto_discovery_spec_rank_windows_and_matrix_structure() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "modify_memory"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "enchantment"
    assert SPELL_SPEC.srd_page == 150
    assert SPELL_SPEC.concentration is True
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["bard", "wizard"]
    assert SPELL_ID in ABILITIES and NARRATE_FOLLOWUP_ID in ABILITIES
    assert len(RESOLVERS) == 2
    assert permitted_window_days(5) == 1
    assert permitted_window_days(6) == 7
    assert permitted_window_days(7) == 30
    assert permitted_window_days(8) == 365
    assert permitted_window_days(9) is None
    assert validate_structure(load_facts(), load_rows()) == []


def test_live_combat_cast_advantage_when_fighting_interruption_and_completed_narration() -> None:
    # 1. Hostile target in combat gets Advantage on WIS save: rolls [4, 18] -> takes 18 >= DC 16 -> saves!
    bard = _bard_l9(pos=(5, 5))
    foe = _foe("e1", "Guard", (8, 5), wis=10)
    game = _bare_combat([bard, foe], rolls=[4, 18])
    game.active_unit_id = bard.id
    game.selected_unit_id = bard.id
    game.apply(CastAction(unit_id=bard.id, ability_id=SPELL_ID, target_id=foe.id))
    assert bard.spell_slots_5 == 1
    assert SPELL_ID not in foe.conditions and "charmed" not in foe.conditions

    # 2. Failed save with Advantage [3, 5] -> Charmed & Incapacitated; damage interrupts with NO memory altered!
    game2 = _bare_combat([_bard_l9(pos=(5, 5)), _foe("e2", "Scout", (8, 5))], rolls=[3, 5])
    b2, e2 = game2.units["bard-1"], game2.units["e2"]
    game2.active_unit_id = b2.id
    game2.selected_unit_id = b2.id
    game2.apply(CastAction(unit_id=b2.id, ability_id=SPELL_ID, target_id=e2.id))
    assert {"modify_memory", "charmed", "incapacitated"} <= set(e2.conditions)
    assert NARRATE_FOLLOWUP_ID in granted_ability_ids_for(b2)

    on_damage(game2, e2, 5)
    assert "modify_memory" not in e2.conditions and "charmed" not in e2.conditions
    assert "modified_memories" not in e2.spell_modifiers  # Interrupted -> no memory altered!

    # 3. Completed narration via live CastAction("modify_memory_narrate"), then Concentration ends -> takes hold!
    game3 = _bare_combat([_bard_l9(pos=(5, 5)), _foe("e3", "Captain", (8, 5))], rolls=[2, 4])
    b3, e3 = game3.units["bard-1"], game3.units["e3"]
    game3.active_unit_id = b3.id
    game3.selected_unit_id = b3.id
    game3.apply(CastAction(unit_id=b3.id, ability_id=SPELL_ID, target_id=e3.id))
    game3.apply(SettleCombatAction())
    b3.action_available = True
    game3.apply(CastAction(unit_id=b3.id, ability_id=NARRATE_FOLLOWUP_ID))
    on_end_concentration(game3, b3.id, SPELL_ID)
    assert e3.spell_modifiers["modified_memories"]["combat_encounter"]["active"] is True

    # Restore via Remove Curse (other spells rejected)
    with pytest.raises(ValueError, match="Remove Curse or Greater Restoration"):
        restore_unit_memory(e3, "combat_encounter", spell_id="dispel_magic")
    assert restore_unit_memory(e3, "combat_encounter", spell_id="remove_curse") is True
    assert e3.spell_modifiers["modified_memories"]["combat_encounter"]["active"] is False

    # Interrupted by another spell before narration also alters nothing
    game4 = _bare_combat([_bard_l9(pos=(5, 5)), _foe("e4", "Sentry", (8, 5))], rolls=[2, 3])
    b4, e4 = game4.units["bard-1"], game4.units["e4"]
    game4.active_unit_id = b4.id
    game4.selected_unit_id = b4.id
    game4.apply(CastAction(unit_id=b4.id, ability_id=SPELL_ID, target_id=e4.id))
    assert interrupt_modify_memory(game4, e4, reason="targeted by another spell") is True
    assert "modified_memories" not in e4.spell_modifiers


def test_event_window_by_rank_illogical_dismissal_and_language_barrier() -> None:
    # Event > 10 minutes always rejected
    with pytest.raises(ValueError, match="at most 10 minutes"):
        validate_event_window(HistoricalEvent("long", "Long banquet", 0.5, 15), 5)
    # 5-day-old event rejected at L5 (max 1 day), accepted at L6 (max 7 days)
    old_event = HistoricalEvent("theft", "Saw thieves at the dock", 5.0, 8)
    with pytest.raises(ValueError, match="at most 1 day"):
        validate_event_window(old_event, 5)
    validate_event_window(old_event, 6)

    rec = finalize_character(CharacterDraft(name="Lyra", species_id="human", background_id="sage", class_id="wizard"))
    rec.subclass = "evoker"
    world = WorldSession(party=[rec])
    wiz = world._resource_units()[rec.id]
    wiz.subclass = "evoker"
    wiz.class_level = 11
    wiz.spell_slots_5 = 2
    wiz.spell_slots_6 = 2
    wiz.granted_abilities.append(SPELL_ID)
    register_historical_event(world, old_event)

    # Atomic rejection at L5 leaves slots untouched
    with pytest.raises(ValueError, match="at most 1 day"):
        cast_modify_memory_in_world(
            world, wiz, target_id="npc1", target_name="Dockhand",
            event_id="theft", preset_id="erase_intrusion", slot_level=5, rng=ScriptedRng([2]),
        )
    assert wiz.spell_slots_5 == 2

    # Illogical false memory dismissed as bad dream (does not alter recalled truth)
    res_illogical = cast_modify_memory_in_world(
        world, wiz, target_id="npc1", target_name="Dockhand",
        event_id="theft", preset_id="illogical_acid_swim", slot_level=6, rng=ScriptedRng([2]),
    )
    assert res_illogical["applied"] is False and res_illogical["reason"] == "illogical_dismissed"
    assert query_remembered_event(world, "npc1", "theft")["is_modified"] is False

    # Language barrier prevents modified memory from taking root
    res_lang = cast_modify_memory_in_world(
        world, wiz, target_id="npc2", target_name="Foreigner",
        event_id="theft", preset_id="erase_intrusion", slot_level=6,
        target_understands_language=False, rng=ScriptedRng([2]),
    )
    assert res_lang["applied"] is False and res_lang["reason"] == "language_barrier"
    assert query_remembered_event(world, "npc2", "theft")["is_modified"] is False


def test_world_session_menu_reload_later_interaction_and_restoration_without_altering_history() -> None:
    rec = finalize_character(CharacterDraft(name="Lyra", species_id="human", background_id="sage", class_id="wizard"))
    rec.subclass = "evoker"
    world = WorldSession(party=[rec])
    wiz = world._resource_units()[rec.id]
    wiz.subclass = "evoker"
    wiz.class_level = 9
    wiz.spell_slots_5 = 2
    wiz.spell_slots_5_max = 2
    wiz.granted_abilities.append(SPELL_ID)
    register_historical_event(
        world,
        HistoricalEvent("gate_breach", "Party slipped past the watch at dusk.", 0.25, 5),
    )

    # 1. Real WorldSession utility_actions emits verb='utility_spell' and Cancel spends 0 slots
    s0 = world.to_state()
    open_act = next(a for a in s0.world.actions if a.id == f"spell-w5:{SPELL_ID}:{wiz.id}:open")
    assert open_act.verb == "utility_spell" and open_act.enabled is True
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:cancel"))
    assert wiz.spell_slots_5 == 2

    # 2. Completed modification alters witness recall while keeping historical event untouched
    res = cast_modify_memory_in_world(
        world, wiz, target_id="watch_1", target_name="Gate Watch",
        event_id="gate_breach", preset_id="alter_culprit", slot_level=5, rng=ScriptedRng([2]),
    )
    assert res["applied"] is True and wiz.spell_slots_5 == 1

    # 3. Reload WorldSnapshot -> later interaction still reflects modified memory, history unchanged
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    recalled = query_remembered_event(restored, "watch_1", "gate_breach")
    assert recalled["is_modified"] is True
    assert "stray animal" in recalled["recalled_summary"]
    assert get_historical_event(restored, "gate_breach").summary == "Party slipped past the watch at dusk."

    # 4. Greater Restoration restores the witness's true memory
    assert restore_world_memory(restored, "watch_1", "gate_breach", spell_id="greater_restoration") is True
    after = query_remembered_event(restored, "watch_1", "gate_breach")
    assert after["is_modified"] is False
    assert after["recalled_summary"] == "Party slipped past the watch at dusk."


def test_modify_memory_interrupted_by_live_non_damaging_spell_cast() -> None:
    """TKT-89 r2: targeting the Charmed creature with another non-damaging spell ends Modify Memory."""
    bard = _bard_l9("bard", (2, 2))
    ally = _hero("ally", "Toren", "cleric", (2, 3), "N")
    ally.class_kit = "cleric"
    ally.class_level = 9
    ally.proficiency_bonus = 4
    ally.wisdom = 18
    ally.spell_slots_2 = 2
    ally.spell_slots_2_max = 2
    ally.action_available = True
    if "hold_person" not in ally.granted_abilities:
        ally.granted_abilities.append("hold_person")
    guard = _foe("guard", "Guard", (3, 2))

    # Low WIS save rolls so Modify Memory lands cleanly.
    g = _bare_combat([bard, ally, guard], rolls=[2, 2, 18, 18])
    g.selected_unit_id = "bard"
    g.apply(CastAction(unit_id="bard", ability_id=SPELL_ID, target_id="guard"))
    while g._pending is not None or g._playback_queue:
        g.apply(SettleCombatAction())
    assert SPELL_ID in g.units["guard"].conditions
    assert "charmed" in g.units["guard"].conditions
    assert g.units["bard"].concentrating_ability == SPELL_ID

    # Ally casts non-damaging Hold Person on the Charmed target -> immediately interrupts Modify Memory!
    g.selected_unit_id = "ally"
    g.units["ally"].action_available = True
    g.apply(CastAction(unit_id="ally", ability_id="hold_person", target_id="guard"))
    while g._pending is not None or g._playback_queue:
        g.apply(SettleCombatAction())

    assert SPELL_ID not in g.units["guard"].conditions
    assert "charmed" not in g.units["guard"].conditions
    assert "modify_memory_pending" not in g.units["guard"].spell_modifiers
    assert g.units["bard"].concentrating_ability != SPELL_ID
    assert not g.units["guard"].spell_modifiers.get("modified_memories")


def test_modify_memory_restored_by_live_remove_curse_and_greater_restoration() -> None:
    """TKT-89 r2: live CastAction for Remove Curse and Greater Restoration both restore modified memories."""
    cleric = _hero("cleric", "Toren", "cleric", (2, 2), "N")
    cleric.class_kit = "cleric"
    cleric.class_level = 9
    cleric.proficiency_bonus = 4
    cleric.wisdom = 18
    cleric.spell_slots_3 = 2
    cleric.spell_slots_3_max = 2
    cleric.spell_slots_5 = 2
    cleric.spell_slots_5_max = 2
    cleric.action_available = True
    for sid in ("remove_curse", "greater_restoration"):
        if sid not in cleric.granted_abilities:
            cleric.granted_abilities.append(sid)
    guard = _foe("guard", "Guard", (3, 2))
    guard.spell_modifiers["modified_memories"] = {
        "evt_1": {
            "event_id": "evt_1",
            "true_summary": "Saw the rogue",
            "preset_id": "erase_intrusion",
            "mode": "erase",
            "modified_summary": "Nothing happened",
            "illogical": False,
            "active": True,
            "restored": False,
        }
    }
    g = _bare_combat([cleric, guard], rolls=[10] * 10)
    g.selected_unit_id = "cleric"

    # 1. Live Remove Curse cast restores an active modified memory on a touched creature.
    g.apply(CastAction(unit_id="cleric", ability_id="remove_curse", target_id="guard"))
    while g._pending is not None or g._playback_queue:
        g.apply(SettleCombatAction())
    mem_rc = g.units["guard"].spell_modifiers["modified_memories"]["evt_1"]
    assert mem_rc["active"] is False and mem_rc["restored"] is True and mem_rc["restored_by"] == "remove_curse"

    # 2. Live Greater Restoration cast targets the touched creature and restores its active modified memory.
    g.units["guard"].spell_modifiers["modified_memories"]["evt_2"] = {
        "event_id": "evt_2",
        "true_summary": "Heard the password",
        "preset_id": "alter_culprit",
        "mode": "alter",
        "modified_summary": "Heard wind",
        "illogical": False,
        "active": True,
        "restored": False,
    }
    g.units["cleric"].action_available = True
    g.units["cleric"].leveled_spell_this_turn = False
    g._spell_slot_turn.paid_casts.clear()
    g.apply(CastAction(unit_id="cleric", ability_id="greater_restoration", target_id="guard"))
    while g._pending is not None or g._playback_queue:
        g.apply(SettleCombatAction())
    mem_gr = g.units["guard"].spell_modifiers["modified_memories"]["evt_2"]
    assert mem_gr["active"] is False and mem_gr["restored"] is True and mem_gr["restored_by"] == "greater_restoration"
