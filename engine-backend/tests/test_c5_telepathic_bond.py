"""TKT-95: Spell Descriptions → Telepathic Bond, rules/SRD_CC_v5.2.pdf, p. 168; see NOTICE.

Covers:
- AC1: Participant cap (<=8 willing creatures within 30 ft), communication eligibility
  (creatures with no languages unaffected), and real telepathic exchange between members
  who do not share a language.
- AC2: Same-plane reach across any distance, cross-plane exclusion, Ritual (0 slots, 10 min)
  vs paid (L5+ slot) cost, correct 1-hour (600-round) end time after WorldSnapshot reload,
  and nonmembers receiving no messages.
- AC3: Eligible Bard/Wizard selection, live GameSession.apply(CastAction) + WorldSession
  WorldDoAction (open/cancel/paid/ritual/signal), cost & rejection, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.telepathic_bond import (
    cast_telepathic_bond_in_world,
    send_world_telepathic_message,
    set_member_plane,
    tick_effects,
)
from combat import apply_kind_stats
from game import GameSession, _hero
from game_spells_l4_l6.telepathic_bond import (
    RESOLVERS,
    on_turn_end,
    send_combat_telepathic_signal,
)
from models import CastAction, CharacterDraft, SettleCombatAction, Unit, Vec3, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, granted_ability_ids_for
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.telepathic_bond import (
    CLASS_LIST_ENTRIES,
    DURATION_ROUNDS,
    RITUAL_CAST_ROUNDS,
    SIGNAL_FOLLOWUP_ID,
    SPELL_ID,
    SPELL_SPEC,
    validate_participants,
)


def _bare_combat(units: list[Unit]) -> GameSession:
    session = GameSession(rng=ScriptedRng([10] * 50))
    session.reset_arena(20, 20)
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.active_side = "player"
    session.units = {u.id: u for u in units}
    session.clear_combat_log()
    return session


def _wiz(uid: str = "wiz-1", pos: tuple[int, int] = (5, 5), *, langs: list[str] | None = None) -> Unit:
    u = _hero(uid, "Aldric", "mage", pos, "N")
    u.class_kit = "wizard"
    u.class_level = 9
    u.spell_slots_5 = 2
    u.spell_slots_5_max = 2
    u.languages = list(langs if langs is not None else ["elvish"])
    u.action_available = True
    u.bonus_available = True
    if SPELL_ID not in u.granted_abilities:
        u.granted_abilities.append(SPELL_ID)
    return u


def _ally(uid: str, name: str, pos: tuple[int, int], *, langs: list[str]) -> Unit:
    u = _hero(uid, name, "fighter", pos, "N")
    u.languages = list(langs)
    return u


def test_auto_discovery_spec_and_matrix_structure() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "telepathic_bond"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "divination"
    assert SPELL_SPEC.srd_page == 168
    assert SPELL_SPEC.casting_time == "Action or Ritual"
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.duration_rounds == 600
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["bard", "wizard"]
    assert SPELL_ID in ABILITIES and SIGNAL_FOLLOWUP_ID in ABILITIES
    assert len(RESOLVERS) == 2
    assert validate_structure(load_facts(), load_rows()) == []


def test_participant_cap_language_eligibility_and_no_shared_language_exchange() -> None:
    caster = _wiz("wiz-1", (5, 5), langs=["elvish"])
    # 9 willing allies exceeds the 8-creature cap -> rejected atomically
    too_many = [caster, *[_ally(f"a{i}", f"Ally {i}", (5 + (i % 3), 5 + (i // 3)), langs=["common"]) for i in range(8)]]
    with pytest.raises(ValueError, match="at most 8"):
        validate_participants(caster, too_many)

    # Unwilling hostile rejected
    foe = apply_kind_stats(Unit(id="e1", name="Orc", kind="goblin_spear", controller="ai", position=Vec3(x=6, y=5, z=0), facing="S"))
    foe.languages = ["orc"]
    with pytest.raises(ValueError, match="willing"):
        validate_participants(caster, [caster, foe])

    # Language-less beast excluded without failing the cast; Elvish-only + Dwarvish-only link cleanly!
    dwarf = _ally("a-dw", "Thrain", (6, 5), langs=["dwarvish"])  # ZERO shared languages with caster!
    hound = _ally("a-beast", "Wolf", (6, 6), langs=[])           # No languages -> unaffected per SRD p. 168
    linked = validate_participants(caster, [caster, dwarf, hound])
    assert [u.id for u in linked] == ["wiz-1", "a-dw"]


def test_live_combat_cast_non_concentration_signal_cross_plane_and_expiry() -> None:
    caster = _wiz("wiz-1", (5, 5), langs=["elvish"])
    caster.concentrating_ability = "blur"  # Telepathic Bond is NOT Concentration!
    dwarf = _ally("a-dw", "Thrain", (6, 5), langs=["dwarvish"])  # No shared language
    other_plane = _ally("a-pl", "Kael", (5, 6), langs=["common"])
    nonmember = _ally("a-out", "Far Scout", (18, 18), langs=["common"])  # >30 ft away -> not bonded!
    game = _bare_combat([caster, dwarf, other_plane, nonmember])
    game.active_unit_id = caster.id
    game.selected_unit_id = caster.id

    # Cast via live GameSession.apply(CastAction)
    game.apply(CastAction(unit_id=caster.id, ability_id=SPELL_ID))
    game.apply(SettleCombatAction())
    assert caster.spell_slots_5 == 1
    assert caster.concentrating_ability == "blur"  # Existing Concentration preserved!
    assert SPELL_ID in dwarf.spell_modifiers and SPELL_ID in other_plane.spell_modifiers
    assert SPELL_ID not in nonmember.spell_modifiers
    assert SIGNAL_FOLLOWUP_ID in granted_ability_ids_for(caster)

    # Move dwarf far away on the SAME plane -> still receives signal despite zero shared language!
    dwarf.position = Vec3(x=19, y=19, z=0)
    # Move other_plane to Feywild -> excluded from receiving signal!
    other_plane.spell_modifiers[SPELL_ID]["plane"] = "feywild"
    delivered = send_combat_telepathic_signal(game, caster, signal_id="danger_ahead")
    assert delivered == ["a-dw"]
    assert len(dwarf.spell_modifiers[SPELL_ID]["inbox"]) == 1
    assert len(other_plane.spell_modifiers[SPELL_ID]["inbox"]) == 0
    assert SPELL_ID not in nonmember.spell_modifiers

    # Expiry at 0 rounds clears bond from all members
    caster.spell_modifiers[SPELL_ID]["rounds_left"] = 1
    on_turn_end(game, caster)
    assert SPELL_ID not in caster.spell_modifiers and SPELL_ID not in dwarf.spell_modifiers


def test_world_session_ritual_vs_paid_cancel_reload_nonmember_and_cross_plane() -> None:
    wiz_rec = finalize_character(CharacterDraft(name="Aldric", species_id="human", background_id="sage", class_id="wizard"))
    wiz_rec.subclass = "evoker"
    ftr_rec = finalize_character(CharacterDraft(name="Thrain", species_id="dwarf", background_id="soldier", class_id="fighter"))
    ftr_rec.subclass = "champion"
    world = WorldSession(party=[wiz_rec, ftr_rec])
    units = world._resource_units()
    wiz, ftr = units[wiz_rec.id], units[ftr_rec.id]
    wiz.subclass, wiz.class_level, wiz.spell_slots_5, wiz.spell_slots_5_max = "evoker", 9, 1, 1
    ftr.subclass, ftr.class_level = "champion", 9
    wiz.languages = ["elvish"]
    ftr.languages = ["dwarvish"]  # Zero shared language!
    wiz.granted_abilities.append(SPELL_ID)

    # 1. Open -> Cancel spends 0 slots and 0 rounds
    s0 = world.to_state()
    open_act = next(a for a in s0.world.actions if a.id == f"spell-w5:{SPELL_ID}:{wiz.id}:open")
    assert open_act.verb == "utility_spell" and open_act.enabled is True
    start_rounds = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:cancel"))
    assert wiz.spell_slots_5 == 1 and world.elapsed_rounds == start_rounds

    # 2. Ritual cast via WorldDoAction: 0 slots spent, advances 101 rounds (10 min + 1 round), 1h duration
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:ritual"))
    assert wiz.spell_slots_5 == 1  # Ritual spends 0 slots!
    assert world.elapsed_rounds == start_rounds + RITUAL_CAST_ROUNDS
    expected_end = world.elapsed_rounds + DURATION_ROUNDS

    # 3. Reload WorldSnapshot -> end time preserved, exchange works with zero shared language
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[s.record for s in world.party_slots], snapshot=snap)
    assert restored.equipment_state["telepathic_bond"]["bond"]["expires_round"] == expected_end
    msg = send_world_telepathic_message(restored, wiz.id, signal_id="regroup")
    assert msg["recipients"] == [ftr.id]

    # Nonmember cannot send or receive
    with pytest.raises(ValueError, match="Nonmembers"):
        send_world_telepathic_message(restored, "outsider-99", signal_id="regroup")

    # Cross-plane exclusion
    set_member_plane(restored, ftr.id, "shadowfell")
    msg2 = send_world_telepathic_message(restored, wiz.id, signal_id="all_clear")
    assert msg2["recipients"] == []

    # Advance to exact end time -> bond expires cleanly
    restored.elapsed_rounds = expected_end
    tick_effects(restored, DURATION_ROUNDS)
    assert restored.equipment_state["telepathic_bond"]["bond"] is None

    # Paid cast without L5+ slot rejects atomically
    wiz.spell_slots_5 = 0
    with pytest.raises(ValueError, match="no level 5\\+ spell slot"):
        cast_telepathic_bond_in_world(world, wiz, [wiz, ftr], ritual=False)


def test_rework_real_elapse_expiry_ally_signals_combat_carryover_and_wizard_ritual_adept() -> None:
    """TKT-95 rework: real _elapse(600) expiry, non-caster ally signals, _start_combat carryover, Wizard Ritual Adept."""
    from models import DecideAction, SpellSelection

    wiz_rec = finalize_character(CharacterDraft(name="Aldric", species_id="human", background_id="sage", class_id="wizard"))
    wiz_rec.subclass = "evoker"
    ftr_rec = finalize_character(CharacterDraft(name="Thrain", species_id="dwarf", background_id="soldier", class_id="fighter"))
    ftr_rec.subclass = "champion"
    world = WorldSession(party=[wiz_rec, ftr_rec])
    units = world._resource_units()
    wiz, ftr = units[wiz_rec.id], units[ftr_rec.id]
    wiz.subclass, wiz.class_level, wiz.spell_slots_5, wiz.spell_slots_5_max = "evoker", 9, 1, 1
    ftr.subclass, ftr.class_level = "champion", 9
    wiz.languages = ["elvish"]
    ftr.languages = ["dwarvish"]  # Zero shared language!

    # 1. Wizard Ritual Adept (SRD 5.2 p. 78): unprepared in spellbook ONLY -> :ritual allowed, :paid disabled!
    wiz.granted_abilities = [a for a in wiz.granted_abilities if a != SPELL_ID]
    wiz.spell_selection = SpellSelection(prepared=[], spellbook=[SPELL_ID])
    open_id = f"spell-w5:{SPELL_ID}:{wiz.id}:open"
    assert any(a.id == open_id and a.enabled for a in world.to_state().world.actions)
    world.apply(WorldDoAction(action_id=open_id))
    open_actions = {a.id: a for a in world.to_state().world.actions}
    assert open_actions[f"spell-w5:{SPELL_ID}:{wiz.id}:ritual"].enabled is True
    assert open_actions[f"spell-w5:{SPELL_ID}:{wiz.id}:paid"].enabled is False
    with pytest.raises(ValueError, match="must be prepared"):
        cast_telepathic_bond_in_world(world, wiz, [wiz, ftr], ritual=False)

    # Ritual cast via WorldDoAction advances via _elapse(101) with 0 slot spend.
    start_rounds = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:ritual"))
    assert wiz.spell_slots_5 == 1
    assert world.elapsed_rounds == start_rounds + RITUAL_CAST_ROUNDS

    # 2. Non-caster bonded Fighter can send non-regroup preset signals via WorldDoAction!
    world_actions = {a.id: a for a in world.to_state().world.actions}
    ftr_danger_id = f"spell-w5:{SPELL_ID}:{ftr.id}:signal:danger_ahead"
    assert ftr_danger_id in world_actions and world_actions[ftr_danger_id].enabled is True
    world.apply(WorldDoAction(action_id=ftr_danger_id))
    msgs = world.equipment_state["telepathic_bond"]["bond"]["messages"]
    assert len(msgs) == 1 and msgs[0]["sender_id"] == ftr.id and msgs[0]["signal_id"] == "danger_ahead"
    assert msgs[0]["recipients"] == [wiz.id]

    # 3. Advance 120 rounds via real _elapse -> enter _start_combat -> carryover preserves 480 rounds left!
    world._elapse(120)
    assert world.equipment_state["telepathic_bond"]["bond"]["active"] is True
    encounter = next(iter(world.ir.encounters))
    world._start_combat(encounter)
    combat_wiz = world.game.units[wiz.id]
    combat_ftr = world.game.units[ftr.id]
    assert combat_wiz.spell_modifiers[SPELL_ID]["rounds_left"] == DURATION_ROUNDS - 120
    assert combat_ftr.spell_modifiers[SPELL_ID]["rounds_left"] == DURATION_ROUNDS - 120

    # Combat follow-up signal prompts choose(...) across presets; Skip cancels with 0 Bonus Action spend!
    world.game.show_deployment_zone = False
    world.game.deployment_pending = False
    world.game.active_side = "player"
    world.game.active_unit_id = combat_ftr.id
    world.game.selected_unit_id = combat_ftr.id
    combat_ftr.bonus_available = True
    state_prompt = world.game.apply(CastAction(unit_id=combat_ftr.id, ability_id=SIGNAL_FOLLOWUP_ID))
    assert state_prompt.pending_decision is not None
    assert {"regroup", "danger_ahead", "all_clear"} <= {o.id for o in state_prompt.pending_decision.options}
    after_skip = world.game.apply(DecideAction(decision_id=state_prompt.pending_decision.id, option_id="skip"))
    assert after_skip.pending_decision is None
    assert world.game.units[combat_ftr.id].bonus_available is True

    state_prompt2 = world.game.apply(CastAction(unit_id=combat_ftr.id, ability_id=SIGNAL_FOLLOWUP_ID))
    world.game.apply(DecideAction(decision_id=state_prompt2.pending_decision.id, option_id="danger_ahead"))
    assert world.game.units[combat_ftr.id].bonus_available is False
    assert world.game.units[combat_wiz.id].spell_modifiers[SPELL_ID]["inbox"][-1]["signal_id"] == "danger_ahead"

    # 4. Real WorldSession._elapse expires bond at exact 600 rounds (still active at 599, expired at 600)!
    world.mode = "explore"
    world._elapse(479)  # total elapsed since cast = 120 + 479 = 599
    assert world.equipment_state["telepathic_bond"]["bond"] is not None
    world._elapse(1)    # total elapsed since cast = 600 -> expires!
    assert world.equipment_state["telepathic_bond"]["bond"] is None
