"""TKT-72: Spell Descriptions → Faithful Hound, rules/SRD_CC_v5.2.pdf, p. 129; see NOTICE.

Covers:
- AC1: Valid placement (unoccupied, seen, <=30 ft), limited visibility (caster only, intangible,
  invulnerable, non-Concentration), password suppression, Small+ size filter, 30-ft Truesight
  barking on Invisible intruders, and start-of-turn 5-ft bite (DEX save or 4d8 Force, 0 on save).
- AC2: Later Magic action repositioning (up to 30 ft, 0 extra slots, atomic validation),
  300-ft separation & 8-hour (4800-round) expiry, and durable WorldSnapshot save/reload with
  single backend clock carryover into combat.
- AC3: Auto-discovered Wizard L7+ selection/casting, cost & atomic rejection, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.faithful_hound import (
    carry_hound_to_combat,
    handle_action,
    set_hound_separation_feet,
    tick_effects,
    utility_actions,
)
from combat import apply_kind_stats
from game import GameSession, _hero
from game_spells_l4_l6.faithful_hound import (
    RESOLVERS,
    check_hound_bark,
    on_turn_end,
    on_turn_start,
    on_unit_moved,
    resolve_faithful_hound,
    resolve_faithful_hound_move,
    trigger_hound_bite,
)
from models import CharacterDraft, Unit, Vec2, Vec3, WorldSnapshot
from srd.abilities import ABILITIES, granted_ability_ids_for
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.faithful_hound import (
    CLASS_LIST_ENTRIES,
    EIGHT_HOURS_ROUNDS,
    MOVE_FOLLOWUP_ID,
    SPELL_ID,
    SPELL_SPEC,
    active_hound_area,
    granted_followups,
    is_hound_visible_to,
)


def _bare_session(units: list[Unit], rolls: list[int] | None = None, *, size: int = 15) -> GameSession:
    session = GameSession(rng=ScriptedRng(list(rolls or []) + [4] * 100))
    session.reset_arena(size, size)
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


def _wizard_l7(uid: str = "wiz-1", pos: tuple[int, int] = (5, 5)) -> Unit:
    wiz = _hero(uid, "Aldric", "mage", pos, "N")
    wiz.class_kit = "wizard"
    wiz.class_level = 7
    wiz.proficiency_bonus = 3
    wiz.intelligence = 18  # +4 -> spell save DC = 15
    wiz.spell_slots_4 = 1
    wiz.spell_slots_4_max = 1
    wiz.action_available = True
    wiz.bonus_available = True
    if SPELL_ID not in wiz.granted_abilities:
        wiz.granted_abilities.append(SPELL_ID)
    return wiz


def _foe(uid: str, name: str, pos: tuple[int, int], *, dex: int = 10, hp: int = 100, size: str = "medium") -> Unit:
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
    unit.dexterity = dex
    unit.hp = hp
    unit.hp_max = hp
    unit.size = size  # type: ignore[assignment]
    return unit


# ---------------------------------------------------------------------------
# Auto-discovery, spec & matrix structure
# ---------------------------------------------------------------------------


def test_auto_discovery_spec_and_matrix_structure() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "faithful_hound"
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 129
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.duration_rounds == 4800
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["wizard"]
    assert SPELL_ID in ABILITIES and MOVE_FOLLOWUP_ID in ABILITIES
    assert len(RESOLVERS) == 2
    assert validate_structure(load_facts(), load_rows()) == []


# ---------------------------------------------------------------------------
# AC1: Placement, visibility, non-Concentration, rejections, password,
#      size filter, Truesight barking, and start-of-turn 5-ft bite
# ---------------------------------------------------------------------------


def test_valid_placement_visibility_non_concentration_and_atomic_rejections() -> None:
    wiz = _wizard_l7(pos=(5, 5))
    wiz.concentrating_ability = "blur"  # Faithful Hound is NOT Concentration!
    foe = _foe("e1", "Orc", (7, 5))
    session = _bare_session([wiz, foe])

    # Occupied tile rejected atomically (keeps Action, L4 slot, and Blur concentration)
    with pytest.raises(ValueError, match="unoccupied"):
        resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=7, y=5))
    assert wiz.spell_slots_4 == 1 and wiz.action_available is True and wiz.concentrating_ability == "blur"

    # Out of 30-ft (6-sq) range rejected atomically
    with pytest.raises(ValueError, match="30 feet"):
        resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=12, y=5))
    assert wiz.spell_slots_4 == 1 and wiz.action_available is True

    # Blinded caster cannot see target space -> rejected atomically
    wiz.conditions.append("blinded")
    with pytest.raises(ValueError, match="see"):
        resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=6, y=5))
    wiz.conditions.remove("blinded")
    assert wiz.spell_slots_4 == 1

    # Valid placement succeeds without dropping Blur concentration
    resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=6, y=5), password="moon")
    assert wiz.spell_slots_4 == 0
    assert wiz.action_available is False
    assert wiz.concentrating_ability == "blur"
    area = active_hound_area(wiz)
    assert area is not None and area.origin == Vec2(x=6, y=5)
    assert area.meta["non_concentration"] is True
    assert area.meta["intangible"] is True and area.meta["invulnerable"] is True

    # Limited visibility: ONLY caster can see the hound
    assert is_hound_visible_to(wiz.id, wiz) is True
    assert is_hound_visible_to(wiz.id, foe) is False
    assert MOVE_FOLLOWUP_ID in granted_followups(wiz)
    assert MOVE_FOLLOWUP_ID in granted_ability_ids_for(wiz)


def test_password_suppression_size_filter_and_truesight_barking() -> None:
    wiz = _wizard_l7(pos=(2, 2))
    ally = _hero("ally-1", "Bram", "fighter", (5, 2), "N")
    tiny_foe = _foe("t1", "Sprite", (5, 3), size="tiny")
    pass_foe = _foe("p1", "Envoy", (6, 2), size="medium")
    pass_foe.spell_modifiers["spoken_password"] = "moon"
    invis_foe = _foe("i1", "Shadow", (12, 12), size="medium")
    invis_foe.conditions.append("invisible")
    session = _bare_session([wiz, ally, tiny_foe, pass_foe, invis_foe])

    resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=4, y=2), password="moon")
    area = active_hound_area(wiz)
    assert area is not None
    # Ally (holder), Tiny creature, and password-speaking Envoy do NOT trigger barking!
    assert area.meta["barking"] is False

    # Invisible Medium intruder moves within 30 ft (6 sq) of (4, 2) -> Truesight detects & barks!
    invis_foe.position = Vec3(x=8, y=2, z=0)
    on_unit_moved(session, invis_foe)
    assert area.meta["barking"] is True
    assert "i1" in area.meta["last_intruders"]
    assert any("barks loudly" in entry.text and "Shadow" in entry.text for entry in session.combat_log)


def test_start_of_turn_bite_dex_save_4d8_force_no_half_and_5ft_range() -> None:
    wiz = _wizard_l7(pos=(2, 5))
    far_foe = _foe("e-far", "Archer", (9, 5), hp=100)  # > 5 ft from hound at (6, 5)
    near_foe = _foe("e-near", "Goblin", (7, 5), dex=10, hp=100)  # 5 ft (1 sq) from (6, 5)
    # Turn 1: fails DEX save (d20=4 < DC 15), 4d8 = [6, 7, 5, 6] = 24 Force
    # Turn 2: passes DEX save (d20=18 >= DC 15) -> 0 damage (SRD p. 129: no half damage)
    session = _bare_session([wiz, far_foe, near_foe], rolls=[4, 6, 7, 5, 6, 18, 8, 8, 8, 8])
    resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=6, y=5))

    # Start of turn 1: bites near_foe for 24 Force, ignores far_foe
    on_turn_start(session, wiz)
    assert near_foe.hp == 100 - 24
    assert far_foe.hp == 100

    # Start of turn 2: near_foe passes DEX save -> 0 damage
    area = active_hound_area(wiz)
    assert area is not None
    res = trigger_hound_bite(session, wiz, area)
    assert res is not None and res["saved"] is True and res["damage"] == 0
    assert near_foe.hp == 76


# ---------------------------------------------------------------------------
# AC2: Later Magic action reposition, 300-ft separation & 8h duration expiry
# ---------------------------------------------------------------------------


def test_magic_action_reposition_300ft_separation_and_duration_expiry() -> None:
    wiz = _wizard_l7(pos=(5, 5))
    blocker = _foe("e1", "Guard", (8, 5))
    session = _bare_session([wiz, blocker], size=75)
    resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=7, y=5))

    # Next turn: Magic action moves hound up to 30 ft (6 sq) at 0 slot cost
    wiz.action_available = True
    # Rejects occupied tile and >30 ft move without spending Action
    with pytest.raises(ValueError, match="unoccupied"):
        resolve_faithful_hound_move(session, wiz, ABILITIES[MOVE_FOLLOWUP_ID], aim=Vec2(x=8, y=5))
    with pytest.raises(ValueError, match="30 feet"):
        resolve_faithful_hound_move(session, wiz, ABILITIES[MOVE_FOLLOWUP_ID], aim=Vec2(x=14, y=5))
    assert wiz.action_available is True

    # Valid 30-ft reposition succeeds (0 spell slots spent)
    resolve_faithful_hound_move(session, wiz, ABILITIES[MOVE_FOLLOWUP_ID], aim=Vec2(x=13, y=5))
    assert wiz.action_available is False
    assert active_hound_area(wiz).origin == Vec2(x=13, y=5)

    # Duration expiry at 0 rounds left dismisses hound
    area = active_hound_area(wiz)
    area.meta["rounds_left"] = 1
    on_turn_end(session, wiz)
    assert active_hound_area(wiz) is None
    assert MOVE_FOLLOWUP_ID not in granted_followups(wiz)

    # 300-ft (>60 sq) separation dismisses hound on move (next turn)
    session._spell_slot_turn.paid_casts.clear()
    wiz.spell_slots_4 = 1
    wiz.action_available = True
    resolve_faithful_hound(session, wiz, ABILITIES[SPELL_ID], aim=Vec2(x=6, y=5))
    assert active_hound_area(wiz) is not None
    wiz.position = Vec3(x=67, y=5, z=0)  # 61 squares = 305 ft > 300 ft
    on_unit_moved(session, wiz)
    assert active_hound_area(wiz) is None


# ---------------------------------------------------------------------------
# AC2 + AC3: Exploration single clock, WorldSnapshot save/reload, carryover
# ---------------------------------------------------------------------------


def test_exploration_single_clock_save_reload_combat_carryover_and_expiry() -> None:
    record = finalize_character(
        CharacterDraft(
            name="Aldric",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    world = WorldSession(party=[record])
    wiz = world._resource_units()[record.id]
    wiz.class_level = 7
    wiz.spell_slots_4 = 1
    wiz.spell_slots_4_max = 1
    wiz.granted_abilities.append(SPELL_ID)

    # Eligible Wizard sees utility action and casts Faithful Hound in exploration
    actions = utility_actions(world, {wiz.id: wiz})
    assert len(actions) == 1 and actions[0].enabled is True and actions[0].verb == "utility_spell"
    assert handle_action(world, actions[0].id, spell_id=SPELL_ID, caster=wiz, target=None, units={wiz.id: wiz}) is True
    assert wiz.spell_slots_4 == 0
    assert wiz.spell_modifiers[SPELL_ID]["active"] is True
    assert wiz.spell_modifiers[SPELL_ID]["expires_round"] == world.elapsed_rounds + EIGHT_HOURS_ROUNDS

    # Advance single backend clock by 1200 rounds (2 hours) and save/reload WorldSnapshot
    world.elapsed_rounds += 1200
    tick_effects(world, 1200)
    assert wiz.spell_modifiers[SPELL_ID]["rounds_left"] == 3600

    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rwiz = restored._resource_units()[record.id]
    assert rwiz.spell_modifiers[SPELL_ID]["active"] is True
    assert rwiz.spell_modifiers[SPELL_ID]["rounds_left"] == 3600

    # Carry remaining single-clock rounds into combat
    combat = _bare_session([rwiz])
    carried = carry_hound_to_combat(restored, combat, rwiz, Vec2(x=6, y=6))
    assert carried is not None and carried.meta["rounds_left"] == 3600

    # Moving >300 ft away in exploration expires the hound cleanly
    assert set_hound_separation_feet(restored, rwiz, 305) is True
    assert SPELL_ID not in rwiz.spell_modifiers
