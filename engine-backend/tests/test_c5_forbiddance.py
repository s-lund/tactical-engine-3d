"""TKT-102: Spell Descriptions → Forbiddance, rules/SRD_CC_v5.2.pdf, p. 133; see NOTICE.

Adaptation: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
Covers:
- AC1: 40,000 sq ft floor & 30-ft height boundary checks, blocked teleportation/portals/planar
  travel, 5d10 Radiant/Necrotic damage on first entry per turn & turn end for chosen creature
  types, and password exemption.
- AC2: Conflicting area overlap rejection, Ritual (0 slots, 20 min) vs paid (L6 slot, 10 min),
  30 consecutive daily castings -> permanent until dispelled with 1,000+ GP ruby dust consumed
  ONLY on the 30th casting, WorldSnapshot reload, and dispelling after reload.
- AC3: Eligible Cleric L11+ WorldSession utility_actions (`verb='utility_spell'`), fail-closed
  combat ResolverEntry, cancel/rejection before spend, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.forbiddance import (
    add_ruby_dust,
    blocks_world_travel,
    carry_forbiddance_to_combat,
    cast_forbiddance_in_world,
    dispel_forbiddance,
    tick_effects,
)
from combat import apply_kind_stats
from game import GameSession, _hero
from game_spells_l4_l6.forbiddance import (
    RESOLVERS,
    blocks_magical_travel_in_combat,
    on_turn_end,
    on_unit_moved,
    resolve_forbiddance_combat,
)
from models import CharacterDraft, Unit, Vec3, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.forbiddance import (
    CLASS_LIST_ENTRIES,
    ONE_DAY_ROUNDS,
    PERMANENCE_DAYS,
    RITUAL_CAST_ROUNDS,
    SPELL_ID,
    SPELL_SPEC,
)


def _cleric_world():
    rec = finalize_character(
        CharacterDraft(name="Elena", species_id="human", background_id="acolyte", class_id="cleric")
    )
    rec.subclass = "life_domain"
    world = WorldSession(party=[rec])
    cleric = world._resource_units()[rec.id]
    cleric.subclass = "life_domain"
    cleric.class_level = 11
    cleric.spell_slots_6 = 2
    cleric.spell_slots_6_max = 2
    cleric.granted_abilities.append(SPELL_ID)
    return rec, world, cleric


def _bare_combat(units: list[Unit], rolls: list[int]) -> GameSession:
    session = GameSession(rng=ScriptedRng(list(rolls) + [5] * 50))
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


def test_auto_discovery_spec_combat_fail_closed_and_matrix() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "forbiddance"
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "abjuration"
    assert SPELL_SPEC.srd_page == 133
    assert SPELL_SPEC.casting_time == "10 minutes or Ritual"
    assert SPELL_SPEC.material_cost_gp == 1000
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["cleric"]
    assert SPELL_ID in ABILITIES and ABILITIES[SPELL_ID].disabled_reason is not None
    assert len(RESOLVERS) == 1 and RESOLVERS[0].name == "c5_l4_l6:forbiddance"
    with pytest.raises(ValueError, match="10-minute"):
        resolve_forbiddance_combat(None, None, ABILITIES[SPELL_ID])  # type: ignore[arg-type]
    assert validate_structure(load_facts(), load_rows()) == []


def test_boundary_height_blocked_travel_creature_damage_timing_and_password() -> None:
    _, world, cleric = _cleric_world()
    add_ruby_dust(world, cleric, 1000)

    # >40,000 sq ft rejected atomically
    with pytest.raises(ValueError, match="40,000"):
        cast_forbiddance_in_world(world, cleric, floor_sq_feet=40001)
    assert cleric.spell_slots_6 == 2

    # Cast ward at current location for Fiends & Undead, Radiant damage, password "sanctus"
    ward = cast_forbiddance_in_world(
        world, cleric,
        floor_sq_feet=10000,
        creature_types=["fiend", "undead"],
        damage_type="radiant",
        password="sanctus",
        tiles=[(5, 5), (6, 5)],
    )
    assert ward["active"] is True and cleric.spell_slots_6 == 1
    assert blocks_world_travel(world, location_id=world.location_id, travel_mode="teleport") is True
    assert blocks_world_travel(world, location_id=world.location_id, travel_mode="portal") is True
    assert blocks_world_travel(world, location_id=world.location_id, travel_mode="ethereal") is True
    assert blocks_world_travel(world, location_id=world.location_id, travel_mode="walk") is False

    # Carry into combat -> test 30-ft height boundary, blocked teleport, 5d10 damage, & password!
    fiend = apply_kind_stats(Unit(id="f1", name="Imp", kind="goblin_spear", controller="ai", position=Vec3(x=4, y=5, z=0), facing="S"))
    fiend.hp = fiend.hp_max = 150
    fiend.spell_modifiers["creature_type"] = {"type": "fiend"}
    pass_fiend = apply_kind_stats(Unit(id="f2", name="Ally Fiend", kind="goblin_spear", controller="ai", position=Vec3(x=5, y=5, z=0), facing="S"))
    pass_fiend.hp = pass_fiend.hp_max = 100
    pass_fiend.spell_modifiers["creature_type"] = {"type": "fiend"}
    pass_fiend.spell_modifiers["forbiddance_password"] = {"spoken": "sanctus"}

    # 5d10 = [6,6,6,6,6] = 30 Radiant on entry; 5d10 = [4,4,4,4,4] = 20 Radiant on turn end
    combat = _bare_combat([cleric, fiend, pass_fiend], rolls=[6, 6, 6, 6, 6, 4, 4, 4, 4, 4])
    carry_forbiddance_to_combat(world, combat, cleric)

    # Height check: 30 ft blocked, 35 ft above ward NOT blocked!
    assert blocks_magical_travel_in_combat(combat, dest_x=5, dest_y=5, dest_altitude_feet=30, travel_mode="teleport") is True
    assert blocks_magical_travel_in_combat(combat, dest_x=5, dest_y=5, dest_altitude_feet=35, travel_mode="teleport") is False

    # Flying at 35 ft over (5, 5) takes 0 damage
    fiend.position = Vec3(x=5, y=5, z=0)
    fiend.flight_altitude_feet = 35.0
    on_unit_moved(combat, fiend)
    assert fiend.hp == 150

    # Entering at ground level deals 30 Radiant; second move in same turn does NOT double-hit entry
    fiend.flight_altitude_feet = 0.0
    on_unit_moved(combat, fiend)
    assert fiend.hp == 120
    on_unit_moved(combat, fiend)
    assert fiend.hp == 120

    # Password-speaking fiend takes 0 damage on entry and turn end!
    on_unit_moved(combat, pass_fiend)
    on_turn_end(combat, pass_fiend)
    assert pass_fiend.hp == 100

    # Ending turn inside deals 20 Radiant
    on_turn_end(combat, fiend)
    assert fiend.hp == 100


def test_conflicting_overlap_ritual_30_day_permanence_ruby_consumption_reload_and_dispel() -> None:
    _, world, cleric = _cleric_world()
    add_ruby_dust(world, cleric, 1000)

    # Ritual cast spends 0 slots, advances 200 rounds (20 min), does NOT consume ruby dust on day 1
    start_rounds = world.elapsed_rounds
    w1 = cast_forbiddance_in_world(world, cleric, location_id="vault", ritual=True, tiles=[(5, 5)])
    assert cleric.spell_slots_6 == 2
    assert world.elapsed_rounds == start_rounds + RITUAL_CAST_ROUNDS
    assert w1["consecutive_days"] == 1 and w1["permanent"] is False
    assert 1000 in world.equipment_state["forbiddance"]["ruby_dust_gp"][cleric.id]

    # Conflicting overlapping Forbiddance by another caster (or overlapping tiles at another location) rejected!
    other_cleric = _hero("cleric-2", "Bram", "cleric", (5, 5), "N")
    other_cleric.granted_abilities.append(SPELL_ID)
    add_ruby_dust(world, other_cleric, 1000)
    with pytest.raises(ValueError, match="cannot overlap"):
        cast_forbiddance_in_world(world, other_cleric, location_id="vault", ritual=True, tiles=[(5, 5)])
    with pytest.raises(ValueError, match="cannot overlap"):
        cast_forbiddance_in_world(world, other_cleric, location_id="annex", ritual=True, tiles=[(5, 5)])

    # Repeat daily through day 29 -> ruby dust STILL NOT consumed; day 30 -> PERMANENT & ruby dust CONSUMED!
    for day in range(2, PERMANENCE_DAYS):
        w = cast_forbiddance_in_world(world, cleric, location_id="vault", ritual=True, tiles=[(5, 5)])
        assert w["consecutive_days"] == day and w["permanent"] is False
    assert 1000 in world.equipment_state["forbiddance"]["ruby_dust_gp"][cleric.id]

    w30 = cast_forbiddance_in_world(world, cleric, location_id="vault", ritual=True, tiles=[(5, 5)])
    assert w30["consecutive_days"] == 30 and w30["permanent"] is True
    assert w30["consumed_ruby_dust_gp"] == 1000
    assert world.equipment_state["forbiddance"]["ruby_dust_gp"][cleric.id] == []

    # Survives WorldSnapshot reload AND 100 days passing, then dispels cleanly!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    restored.elapsed_rounds += 100 * ONE_DAY_ROUNDS
    tick_effects(restored, 100 * ONE_DAY_ROUNDS)
    assert blocks_world_travel(restored, location_id="vault", travel_mode="plane_shift") is True

    assert dispel_forbiddance(restored, "vault") is True
    assert blocks_world_travel(restored, location_id="vault", travel_mode="plane_shift") is False


def test_world_session_utility_actions_cancel_and_slot_rejection() -> None:
    _, world, cleric = _cleric_world()
    # Without ruby dust, open action is disabled
    s0 = world.to_state()
    open_act = next(a for a in s0.world.actions if a.id == f"spell-w5:{SPELL_ID}:{cleric.id}:open")
    assert open_act.verb == "utility_spell" and open_act.enabled is False

    add_ruby_dust(world, cleric, 1000)
    s1 = world.to_state()
    open_act = next(a for a in s1.world.actions if a.id == f"spell-w5:{SPELL_ID}:{cleric.id}:open")
    assert open_act.enabled is True

    # Open -> Cancel leaves slots and clock untouched
    start_rounds = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{cleric.id}:cancel"))
    assert cleric.spell_slots_6 == 2 and world.elapsed_rounds == start_rounds

    # Paid cast without L6 slot rejects atomically
    cleric.spell_slots_6 = 0
    with pytest.raises(ValueError, match="no level 6 spell slot"):
        cast_forbiddance_in_world(world, cleric, ritual=False)


def test_normal_cleric_currency_ruby_dust_day30_consumption_elapse_and_start_combat() -> None:
    """TKT-102 r3: Normal L11 Cleric with 1,500 GP (15,000 sp) and zero add_ruby_dust() helper casts Forbiddance via WorldDoAction, advances clock via session._elapse, projects ward automatically into WorldSession._start_combat, and consumes 1,000 GP ONLY on day 30."""
    rec, world, cleric = _cleric_world()
    world.currency = 15000  # 1,500 GP in silver pieces; zero add_ruby_dust() call!
    enc = world.ir.encounters[0]
    world.location_id = enc.location

    elapsed_calls: list[int] = []
    orig_elapse = world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapsed_calls.append(rounds)
        orig_elapse(rounds)

    world._elapse = _spy_elapse  # type: ignore[method-assign]

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith(f"spell-w5:{SPELL_ID}:")]
    open_act = next(a for a in actions if a.id.endswith(":open"))
    assert open_act.enabled is True
    assert any(a.id.endswith(":acquire_ruby_dust") and a.enabled for a in actions)

    # Cast Day 1 via real WorldDoAction (Ritual: 200 rounds via _elapse; 0 GP consumed on day 1!).
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{cleric.id}:ritual"))
    assert elapsed_calls == [RITUAL_CAST_ROUNDS]
    assert world.currency == 15000  # NOT consumed on day 1!

    # Reload via WorldSnapshot JSON and enter WorldSession._start_combat -> Forbiddance ward projects automatically!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    reloaded = WorldSession(party=[rec], snapshot=snap)
    reloaded._start_combat(enc)
    arena_cleric = reloaded.game.units[cleric.id]
    assert any(a.ability_id == SPELL_ID for a in arena_cleric.area_effects)
    assert blocks_magical_travel_in_combat(reloaded.game, dest_x=5, dest_y=5, dest_altitude_feet=0, travel_mode="teleport") is True

    # Repeat daily through day 29 -> currency STILL 15,000 sp; day 30 -> PERMANENT & 1,000 GP (10,000 sp) consumed!
    for day in range(2, PERMANENCE_DAYS):
        world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{cleric.id}:open"))
        world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{cleric.id}:ritual"))
        assert world.currency == 15000, f"Ruby dust must not be consumed on day {day}"
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{cleric.id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{cleric.id}:ritual"))
    assert world.currency == 5000  # 1,000 GP consumed ONLY on the 30th daily cast!
    assert world.equipment_state["forbiddance"]["wards"][enc.location]["permanent"] is True
