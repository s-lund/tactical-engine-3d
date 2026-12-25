"""Tests for Conjure Fey (Level 6 Conjuration, Druid) — TKT-97.

Canonical source: Spell Descriptions -> Conjure Fey (p. 118),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.conjure_fey import (
    area_preview,
    on_turn_start,
    valid_area_origins,
)
from grid import Grid
from models import CastAction, DecideAction, EndTurnAction, SettleCombatAction, Unit, Vec2, Vec3
from srd.abilities import ABILITIES, get_ability
from srd.c5_l4_l6_spells import L4_L6_SPELLS, get_spell_slots, set_spell_slots
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.conjure_fey import (
    CLASS_LIST_ENTRIES,
    FOLLOWUP_ID,
    SPELL_ID,
    SPELL_SPEC,
    active_fey_spirit,
    conjure_fey_damage_dice,
    conjure_fey_damage_dice_count,
    frightened_sources_for,
    granted_followups,
)


def _druid(uid: str = "d1", x: int = 2, y: int = 5, s6: int = 2, wis: int = 18) -> Unit:
    u = Unit(
        id=uid,
        name="Sylva",
        kind="woodland_druid",
        team="party",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_id="druid",
        class_level=11,
        hp=78,
        hp_max=78,
        armor_class=15,
        strength=10,
        dexterity=14,
        constitution=14,
        intelligence=12,
        wisdom=wis,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability="wisdom",
        granted_abilities=[SPELL_ID],
    )
    set_spell_slots(u, 6, s6)
    return u


def _foe(uid: str, name: str, x: int, y: int, *, hp: int = 120, ac: int = 13) -> Unit:
    return Unit(
        id=uid,
        name=name,
        kind="cultist",
        team="enemy",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        strength=12,
        dexterity=12,
        constitution=12,
        intelligence=10,
        wisdom=10,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
    )


def _session(units: list[Unit], rolls: list[int] | None = None) -> GameSession:
    g = GameSession(rng=ScriptedRng(rolls or [15, 8, 8, 8, 15, 8, 8, 8, 15, 8, 8, 8]))
    g.grid = Grid(width=24, height=16)
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - i for i, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.round_number = 1
    return g


def _drain(g: GameSession) -> None:
    while g._pending is not None or g._playback_queue:
        g.apply(SettleCombatAction())


def test_conjure_fey_registration_access_and_matrix_structure():
    """TKT-97 AC3: auto-discovery, Druid class access, registry parity, and spell matrix validation."""
    assert SPELL_SPEC.id == SPELL_ID
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 118
    assert SPELL_SPEC.concentration is True
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["druid"]
    assert SPELL_ID in L4_L6_SPELLS
    assert SPELL_ID in ABILITIES and FOLLOWUP_ID in ABILITIES
    assert conjure_fey_damage_dice(6) == "3d12"
    assert conjure_fey_damage_dice(7) == "4d12"
    assert conjure_fey_damage_dice(8) == "5d12"
    assert conjure_fey_damage_dice_count(9) == 6

    for aid in (SPELL_ID, FOLLOWUP_ID):
        entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability(aid), phase="mixin")
        assert entry is not None and not entry.is_batch
        assert entry.name == f"c5_l4_l6:{aid}"
        assert entry.group == "c5_l4_l6"

    rows = load_rows()
    assert rows[SPELL_ID]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []


def test_conjure_fey_legal_placement_optional_attack_dual_fear_and_exact_end_turn():
    """TKT-97 AC1: placement bounds/LOS/occupancy, cancel/skip, Psychic hit, dual-source fear & end turn."""
    druid = _druid(x=2, y=5, s6=2, wis=18)
    foe = _foe("g1", "Cultist", 6, 5, hp=120, ac=13)
    # Rolls: attack d20=15 (+8=23 vs AC 13 hit), damage 3d12 = 10+10+10 (+4 WIS mod = 34 Psychic)
    g = _session([druid, foe], rolls=[15, 10, 10, 10])

    # Illegal placements reject atomically before spending Action or L6 slot:
    # 1. > 60 ft (12 squares) away
    with pytest.raises(ValueError, match="range|60 feet"):
        g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=18, y=5), confirm=True))
    # 2. Occupied tile
    with pytest.raises(ValueError, match="clear path|unoccupied"):
        g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=6, y=5), confirm=True))
    # 3. Blinded caster cannot see destination tile
    g.units["d1"].conditions.append("blinded")
    with pytest.raises(ValueError, match="clear path|see the space"):
        g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=5, y=5), confirm=True))
    g.units["d1"].conditions.remove("blinded")
    assert get_spell_slots(g.units["d1"], 6) == 2
    assert g.units["d1"].action_available is True

    # Cancel during optional initial attack prompt spends NOTHING.
    st_cancel = g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=5, y=5), confirm=True))
    assert st_cancel.pending_decision is not None
    opt_ids = {opt.id for opt in st_cancel.pending_decision.options}
    assert {"attack:g1", "skip_attack", "cancel"}.issubset(opt_ids)
    g.apply(DecideAction(decision_id=st_cancel.pending_decision.id, option_id="cancel"))
    assert get_spell_slots(g.units["d1"], 6) == 2
    assert g.units["d1"].action_available is True
    assert active_fey_spirit(g.units["d1"]) is None

    # Optional initial attack skipped: places spirit, spends L6 slot, leaves foe unharmed.
    st_skip = g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=5, y=5), confirm=True))
    assert st_skip.pending_decision is not None
    g.apply(DecideAction(decision_id=st_skip.pending_decision.id, option_id="skip_attack"))
    _drain(g)
    assert get_spell_slots(g.units["d1"], 6) == 1
    assert active_fey_spirit(g.units["d1"]) is not None
    assert g.units["g1"].hp == 120
    assert "frightened" not in g.units["g1"].conditions

    # Reset turn flags to test initial melee spell attack hit + dual-source fear + exact turn-start expiry.
    g.units["d1"].action_available = True
    g.units["d1"].leveled_spell_this_turn = False
    st_atk = g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=5, y=5), confirm=True))
    assert st_atk.pending_decision is not None
    g.apply(DecideAction(decision_id=st_atk.pending_decision.id, option_id="attack:g1"))
    _drain(g)

    assert get_spell_slots(g.units["d1"], 6) == 0
    assert g.units["g1"].hp == 120 - 34  # 3d12 (30) + 4 WIS mod = 34 Psychic
    assert "frightened" in g.units["g1"].conditions
    sources = frightened_sources_for(g.units["g1"])
    assert "d1" in sources and "conjure_fey_spirit:d1" in sources
    assert g.units["g1"].spell_modifiers["conjure_fey_frightened"]["expires_on_caster_turn_start"] == "d1"

    # Frightened persists on the foe's turn, then expires at the exact start of the caster's next turn.
    on_turn_start(g, g.units["g1"])
    assert "frightened" in g.units["g1"].conditions
    on_turn_start(g, g.units["d1"])
    assert "frightened" not in g.units["g1"].conditions
    assert frightened_sources_for(g.units["g1"]) == []


def test_conjure_fey_later_bonus_action_teleport_follow_up_and_lost_concentration():
    """TKT-97 AC2: later Bonus Action teleports <=30 ft from old space, attacks from new space, Conc cleanup."""
    druid = _druid(x=2, y=5, s6=1, wis=18)
    foe1 = _foe("g1", "Cultist A", 12, 5, hp=120, ac=13)
    foe2 = _foe("g2", "Cultist B", 17, 5, hp=120, ac=13)
    # Attack rolls: d20=16 (+8=24 hit), 3d12 = 7+7+7 (+4 = 25 Psychic)
    g = _session([druid, foe1, foe2], rolls=[16, 7, 7, 7, 16, 7, 7, 7])

    # Place spirit at (11, 5) adjacent to g1 and skip initial attack.
    st = g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=11, y=5), confirm=True))
    assert st.pending_decision is not None
    g.apply(DecideAction(decision_id=st.pending_decision.id, option_id="skip_attack"))
    _drain(g)
    assert active_fey_spirit(g.units["d1"]).origin == Vec2(x=11, y=5)

    # Same-turn Bonus Action command must be rejected ("later turns").
    with pytest.raises(ValueError, match="later turns"):
        g.apply(CastAction(unit_id="d1", ability_id=FOLLOWUP_ID, target=Vec2(x=14, y=5), confirm=True))

    # Advance to caster's next turn (round 2).
    g.round_number = 2
    g.units["d1"].action_available = True
    g.units["d1"].bonus_available = True
    assert FOLLOWUP_ID in granted_followups(g.units["d1"])

    # Valid origins are within 30 ft (6 squares) of previous spirit space (11, 5), NOT caster (2, 5).
    origins = set(valid_area_origins(g, g.units["d1"], get_ability(FOLLOWUP_ID)))
    assert (16, 5) in origins  # 5 squares from (11, 5) -> legal!
    assert (4, 5) not in origins  # 7 squares from (11, 5) -> illegal even though 2 squares from caster!
    assert area_preview(g, g.units["d1"], get_ability(FOLLOWUP_ID), Vec2(x=16, y=5)) == ([(16, 5)], [])

    # Reject > 30 ft from previous space without spending Bonus Action.
    with pytest.raises(ValueError, match="range|30 feet"):
        g.apply(CastAction(unit_id="d1", ability_id=FOLLOWUP_ID, target=Vec2(x=4, y=5), confirm=True))
    assert g.units["d1"].bonus_available is True

    # Teleport spirit to (16, 5) (adjacent to g2, NOT g1) and attack g2 from the new space!
    st_cmd = g.apply(CastAction(unit_id="d1", ability_id=FOLLOWUP_ID, target=Vec2(x=16, y=5), confirm=True))
    assert st_cmd.pending_decision is not None
    cmd_opts = {opt.id for opt in st_cmd.pending_decision.options}
    assert "attack:g2" in cmd_opts
    assert "attack:g1" not in cmd_opts  # g1 was left behind at the old space!
    g.apply(DecideAction(decision_id=st_cmd.pending_decision.id, option_id="attack:g2"))
    _drain(g)

    assert g.units["d1"].bonus_available is False
    assert active_fey_spirit(g.units["d1"]).origin == Vec2(x=16, y=5)
    assert g.units["g2"].hp == 120 - 25
    assert "frightened" in g.units["g2"].conditions
    assert g.units["g1"].hp == 120

    # Losing Concentration removes the spirit and removes further commands.
    g._end_concentration("d1")
    assert active_fey_spirit(g.units["d1"]) is None
    assert FOLLOWUP_ID not in granted_followups(g.units["d1"])
    g.round_number = 3
    g.units["d1"].bonus_available = True
    with pytest.raises(ValueError):
        g.apply(CastAction(unit_id="d1", ability_id=FOLLOWUP_ID, target=Vec2(x=15, y=5), confirm=True))


def test_conjure_fey_missing_slot_rejection():
    """TKT-97 AC3: exhausted L6+ slots reject atomically without placing a spirit or spending Action."""
    druid = _druid(x=2, y=5, s6=0)
    foe = _foe("g1", "Cultist", 8, 5)
    g = _session([druid, foe])

    with pytest.raises(ValueError):
        g.apply(CastAction(unit_id="d1", ability_id=SPELL_ID, target=Vec2(x=5, y=5), confirm=True))
    assert active_fey_spirit(g.units["d1"]) is None
    assert g.units["d1"].action_available is True
