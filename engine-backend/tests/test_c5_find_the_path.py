"""TKT-100: Find the Path (Level 6 Divination, Bard/Cleric/Druid).

Canonical source: Spell Descriptions -> Find the Path (p. 131),
rules/SRD_CC_v5.2.pdf (SRD 5.2); adaptation contracts A1 + A4 in
docs/c5-l4-l6-spell-adaptations.md; attribution in repo-root NOTICE.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from adventure.ir import TravelEdge, TravelGraph
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.find_the_path import (
    FIND_THE_PATH_ACTIVE_KEY,
    FIND_THE_PATH_PENDING_KEY,
    cast_find_the_path,
    compute_direct_route,
    end_find_the_path_concentration,
    tick_effects,
    utility_actions,
)
from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.find_the_path import RESOLVERS
from models import CastAction, CharacterDraft, ItemStack, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, get_ability
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.find_the_path import (
    CLASS_LIST_ENTRIES,
    EXPLORATION_IDS,
    FIND_THE_PATH_CASTING_ROUNDS,
    FIND_THE_PATH_DURATION_ROUNDS,
    FIND_THE_PATH_FOCUS_MIN_GP,
    FIND_THE_PATH_ID,
    SPELL_SPEC,
)


def _druid_world(*, with_focus: bool = True, l6_slots: int = 1, class_id: str = "druid"):
    record = finalize_character(
        CharacterDraft(
            name="Lyra",
            species_id="human",
            background_id="acolyte",
            class_id=class_id,
        )
    )
    world = WorldSession(party=[record])
    caster = world._resource_units()[record.id]
    caster.class_level = 11
    set_spell_slots(caster, 6, l6_slots)
    if FIND_THE_PATH_ID not in caster.granted_abilities:
        caster.granted_abilities.append(FIND_THE_PATH_ID)
    if with_focus:
        world.inventory["divination_tools_100gp"] = 1
    else:
        world.currency = 0
    return world, record, caster


# ---------------------------------------------------------------------------
# Auto-discovery, metadata, combat fail-closed parity & matrix structure
# ---------------------------------------------------------------------------


def test_auto_discovery_metadata_combat_fail_closed_and_matrix_structure() -> None:
    """SRD 5.2 p. 131 metadata (Bard/Cleric/Druid L6), combat fail-closed guard, and matrix validation."""
    assert SPELL_SPEC.id == FIND_THE_PATH_ID
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "divination"
    assert SPELL_SPEC.srd_page == 131
    assert SPELL_SPEC.concentration is True
    assert SPELL_SPEC.duration_rounds == FIND_THE_PATH_DURATION_ROUNDS
    assert SPELL_SPEC.material_cost_gp == FIND_THE_PATH_FOCUS_MIN_GP
    assert SPELL_SPEC.material_consumed is False
    assert CLASS_LIST_ENTRIES[FIND_THE_PATH_ID]["classes"] == ["bard", "cleric", "druid"]
    assert FIND_THE_PATH_ID in EXPLORATION_IDS
    assert FIND_THE_PATH_ID in ABILITIES
    assert len(RESOLVERS) == 1

    # Combat registry parity: explicit ResolverEntry present.
    ability = get_ability(FIND_THE_PATH_ID)
    entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    assert entry is not None and entry.name == f"c5_l4_l6:{FIND_THE_PATH_ID}"

    # Live GameSession.apply(CastAction) rejects atomically with 0 slot & 0 Action spent.
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    caster = next(u for u in session.units.values() if u.controller == "player")
    caster.class_kit = "druid"
    caster.class_level = 11
    caster.action_available = True
    set_spell_slots(caster, 6, 1)
    caster.granted_abilities = list({*caster.granted_abilities, FIND_THE_PATH_ID})
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id

    with pytest.raises(ValueError, match="1 minute"):
        session.apply(CastAction(unit_id=caster.id, ability_id=FIND_THE_PATH_ID, confirm=True))
    assert get_spell_slots(caster, 6) == 1
    assert caster.action_available is True

    # Spell matrix row validates cleanly.
    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{FIND_THE_PATH_ID}:")]
    assert problems == []
    assert rows[FIND_THE_PATH_ID]["status"] == "implemented"


# ---------------------------------------------------------------------------
# AC1: Valid fixed place vs moving/unspecific/other-plane/unfamiliar + travel graph
# ---------------------------------------------------------------------------


def test_invalid_destinations_and_focus_reject_atomically_while_travel_graph_picks_shortest_route() -> None:
    """AC1: Moving, vague, other-plane, unfamiliar destinations & missing focus fail with 0 slot spend;
    actual location graph and weighted travel.edges yield the shortest physical route."""
    # Missing 100+ GP divination tools rejects atomically.
    world_nofocus, _, caster_nf = _druid_world(with_focus=False, l6_slots=1)
    world_nofocus.visited_locations.add("loc.wheel_pit")
    with pytest.raises(ValueError, match="100\\+ GP"):
        cast_find_the_path(world_nofocus, caster_nf, "loc.wheel_pit")
    assert get_spell_slots(caster_nf, 6) == 1

    # Invalid destinations (moving, vague/unspecific, other plane, unfamiliar) reject atomically.
    world, _, caster = _druid_world(with_focus=True, l6_slots=1)
    world.visited_locations.add("loc.wheel_pit")
    rounds_before = world.elapsed_rounds

    with pytest.raises(ValueError, match="moving"):
        cast_find_the_path(world, caster, "loc.mobile_fortress", moving=True, familiar=True)
    with pytest.raises(ValueError, match="specific fixed place"):
        cast_find_the_path(world, caster, "green_dragon_lair", destination_name="a green dragon's lair", familiar=True)
    with pytest.raises(ValueError, match="specific fixed place"):
        cast_find_the_path(world, caster, "loc.unknown", unspecific=True, familiar=True)
    with pytest.raises(ValueError, match="another plane"):
        cast_find_the_path(world, caster, "loc.fey_glade", plane="feywild", caster_plane="material", familiar=True)
    with pytest.raises(ValueError, match="familiar"):
        cast_find_the_path(world, caster, "loc.loft", familiar=False)

    assert get_spell_slots(caster, 6) == 1
    assert world.elapsed_rounds == rounds_before
    assert FIND_THE_PATH_ACTIVE_KEY not in world.equipment_state

    # Weighted TravelGraph (ir.travel.edges): direct 1-halfday road beats 5-halfday detour.
    travel = TravelGraph(
        edges=[
            TravelEdge(**{"from": "site.town", "to": "site.high_road", "cost_halfdays": 1}),
            TravelEdge(**{"from": "site.high_road", "to": "site.citadel", "cost_halfdays": 1}),
            TravelEdge(**{"from": "site.town", "to": "site.bog", "cost_halfdays": 5}),
            TravelEdge(**{"from": "site.bog", "to": "site.citadel", "cost_halfdays": 5}),
        ]
    )
    sites = [
        SimpleNamespace(id="site.town", name="Hollowbeck"),
        SimpleNamespace(id="site.high_road", name="High Road"),
        SimpleNamespace(id="site.bog", name="Drowned Bog"),
        SimpleNamespace(id="site.citadel", name="Old Citadel"),
    ]
    locs = {
        "loc.start": SimpleNamespace(id="loc.start", name="Town Gate", site="site.town", exits=[]),
        "loc.end": SimpleNamespace(id="loc.end", name="Citadel Keep", site="site.citadel", exits=[]),
    }
    mock_ir = SimpleNamespace(
        travel=travel,
        sites=sites,
        location=lambda lid: locs.get(lid),
    )
    mock_session = SimpleNamespace(location_id="loc.start", ir=mock_ir)
    route = compute_direct_route(mock_session, "loc.end")
    assert route["reachable"] is True
    assert route["cost_halfdays"] == 2
    assert route["next_step_id"] == "site.high_road"
    assert route["next_step_name"] == "High Road"
    assert route["route_ids"] == ["site.town", "site.high_road", "site.citadel"]


# ---------------------------------------------------------------------------
# AC2 + AC3: Playable route, junction guidance, travel refresh, reload,
#            Concentration loss, cancel, and slot/focus accounting
# ---------------------------------------------------------------------------


def test_world_session_cast_travel_refresh_reload_and_concentration_loss() -> None:
    """AC2 & AC3: Real WorldSession WorldDoAction open/cancel/cast, junction guidance at Sluice Gate,
    movement updates cue without granting free travel, WorldSnapshot reload, and Concentration cleanup."""
    world, record, caster = _druid_world(with_focus=True, l6_slots=1, class_id="druid")
    # Make Wheel Pit familiar (e.g. visited earlier) while currently on Mill Floor.
    world.visited_locations.add("loc.wheel_pit")
    assert world.location_id == "loc.mill_floor"

    # Idle utility actions emit verb='utility_spell' and NO idle Cancel button.
    idle_actions = utility_actions(world, {caster.id: caster})
    assert all(a.verb == "utility_spell" for a in idle_actions)
    assert not any(":cancel" in a.id for a in idle_actions)
    open_action = next(a for a in idle_actions if a.id == f"spell-w5:{FIND_THE_PATH_ID}:{caster.id}:open")
    assert open_action.enabled is True

    # Open -> Cancel spends 0 slots and 0 rounds.
    world.apply(WorldDoAction(action_id=open_action.id))
    assert FIND_THE_PATH_PENDING_KEY in world.equipment_state
    pending_actions = utility_actions(world, {caster.id: caster})
    assert all(a.verb == "utility_spell" for a in pending_actions)
    cancel_action = next(a for a in pending_actions if a.id.endswith(":cancel"))
    rounds_before = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=cancel_action.id))
    assert FIND_THE_PATH_PENDING_KEY not in world.equipment_state
    assert get_spell_slots(caster, 6) == 1
    assert world.elapsed_rounds == rounds_before

    # Open -> select familiar fixed destination Wheel Pit via WorldDoAction.
    world.apply(WorldDoAction(action_id=open_action.id))
    dest_action_id = f"spell-w5:{FIND_THE_PATH_ID}:{caster.id}:dest:loc.wheel_pit"
    world.apply(WorldDoAction(action_id=dest_action_id))

    # 1 L6 slot spent, 10 rounds (1 min) elapsed, 100 GP divination tools NOT consumed, NO free travel!
    assert get_spell_slots(caster, 6) == 0
    assert world.elapsed_rounds == rounds_before + FIND_THE_PATH_CASTING_ROUNDS
    assert world.inventory.get("divination_tools_100gp") == 1
    assert world.location_id == "loc.mill_floor"  # no free travel!
    assert caster.concentrating_ability == FIND_THE_PATH_ID

    active = world.equipment_state[FIND_THE_PATH_ACTIVE_KEY]
    assert active["destination_id"] == "loc.wheel_pit"
    assert active["route"]["hops"] == 4
    assert active["route"]["next_step_id"] == "loc.grain_store"
    assert active["route"]["route_ids"] == [
        "loc.mill_floor",
        "loc.grain_store",
        "loc.sluice_gate",
        "loc.undercroft",
        "loc.wheel_pit",
    ]

    # Save & reload WorldSnapshot preserves active guidance and single world clock.
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rcaster = restored._resource_units()[record.id]
    assert restored.equipment_state[FIND_THE_PATH_ACTIVE_KEY]["destination_id"] == "loc.wheel_pit"

    # Travel step-by-step via real WorldDoAction to the 3-way junction (Sluice Gate).
    restored.cleared_encounters.update(e.id for e in restored.ir.encounters)
    restored.open_obstacles.update(o.id for o in restored.ir.obstacles)
    restored.apply(WorldDoAction(action_id="travel:loc.grain_store"))
    assert restored.location_id == "loc.grain_store"
    assert restored.equipment_state[FIND_THE_PATH_ACTIVE_KEY]["route"]["hops"] == 3
    assert restored.equipment_state[FIND_THE_PATH_ACTIVE_KEY]["route"]["next_step_id"] == "loc.sluice_gate"

    restored.apply(WorldDoAction(action_id="travel:loc.sluice_gate"))
    assert restored.location_id == "loc.sluice_gate"
    junction_route = restored.equipment_state[FIND_THE_PATH_ACTIVE_KEY]["route"]
    # At Sluice Gate junction (grain_store / undercroft / millers_room), guidance points directly to undercroft!
    assert set(junction_route["junction_choices"]) == {"loc.grain_store", "loc.undercroft", "loc.millers_room"}
    assert junction_route["next_step_id"] == "loc.undercroft"
    assert junction_route["hops"] == 2

    # Losing Concentration clears the cue immediately without moving the party.
    rcaster.concentrating_ability = None
    tick_effects(restored, 1)
    assert FIND_THE_PATH_ACTIVE_KEY not in restored.equipment_state
    assert restored.location_id == "loc.sluice_gate"

    # Out of L6+ slots -> disabled in utility_actions and atomic ValueError on direct cast.
    idle_after = utility_actions(restored, {rcaster.id: rcaster})
    open_after = next(a for a in idle_after if a.id.endswith(":open"))
    assert open_after.enabled is False and "level 6+" in (open_after.reason or "").lower()
    with pytest.raises(ValueError, match="level 6\\+"):
        cast_find_the_path(restored, rcaster, "loc.wheel_pit")


def test_1_day_expiry_and_plane_change_clear_guidance() -> None:
    """1-day (14,400-round) clock expiry and leaving the destination's plane clear Find the Path."""
    world, _, caster = _druid_world(with_focus=True, l6_slots=2, class_id="cleric")
    world.visited_locations.add("loc.wheel_pit")
    cast_find_the_path(world, caster, "loc.wheel_pit")
    assert FIND_THE_PATH_ACTIVE_KEY in world.equipment_state

    # Advance past 1 day (14,400 rounds) -> expires cleanly.
    world.elapsed_rounds += FIND_THE_PATH_DURATION_ROUNDS
    tick_effects(world, FIND_THE_PATH_DURATION_ROUNDS)
    assert FIND_THE_PATH_ACTIVE_KEY not in world.equipment_state
    assert not caster.concentrating_ability

    # Recast and shift to another plane -> guidance clears.
    cast_find_the_path(world, caster, "loc.wheel_pit")
    world.equipment_state["current_plane"] = "astral"
    tick_effects(world, 1)
    assert FIND_THE_PATH_ACTIVE_KEY not in world.equipment_state
    assert end_find_the_path_concentration(world, caster) is False


def test_normal_world_session_currency_focus_and_elapse_hook() -> None:
    """TKT-100 r3: A normal L11 Druid with 500 GP (5,000 sp) and zero pre-seeded inventory items can cast Find the Path via WorldDoAction (non-consumed 100+ GP focus), advancing the clock via session._elapse(10) and expiring after _elapse(14400)."""
    record = finalize_character(
        CharacterDraft(name="Rowan", species_id="human", background_id="acolyte", class_id="druid")
    )
    world = WorldSession(party=[record])
    world.currency = 5000  # 500 GP in silver pieces; zero divination_tools* inventory keys!
    world.visited_locations.add("loc.wheel_pit")
    caster = world._resource_units()[record.id]
    caster.class_level = 11
    set_spell_slots(caster, 6, 1)
    if FIND_THE_PATH_ID not in caster.granted_abilities:
        caster.granted_abilities.append(FIND_THE_PATH_ID)

    elapsed_calls: list[int] = []
    orig_elapse = world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapsed_calls.append(rounds)
        orig_elapse(rounds)

    world._elapse = _spy_elapse  # type: ignore[method-assign]

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith(f"spell-w5:{FIND_THE_PATH_ID}:")]
    open_act = next(a for a in actions if a.id.endswith(":open"))
    assert open_act.enabled is True
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{FIND_THE_PATH_ID}:{caster.id}:dest:loc.wheel_pit"))

    assert elapsed_calls == [FIND_THE_PATH_CASTING_ROUNDS]
    assert world.currency == 5000  # Non-consumed 100+ GP focus!
    assert get_spell_slots(world._resource_units()[caster.id], 6) == 0
    assert FIND_THE_PATH_ACTIVE_KEY in world.equipment_state

    # Real WorldSession._elapse(14400) expires Find the Path cleanly at 1 day!
    world._elapse(FIND_THE_PATH_DURATION_ROUNDS)
    assert FIND_THE_PATH_ACTIVE_KEY not in world.equipment_state
