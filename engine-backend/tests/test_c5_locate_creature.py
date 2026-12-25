"""Tests for Locate Creature (Level 4 Divination) — TKT-75.

Canonical source: Spell Descriptions -> Locate Creature (p. 145),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.locate_creature import (
    LOCATE_ACTIVE_KEY,
    LOCATE_PENDING_KEY,
    tick_effects,
)
from game import GameSession
from grid import Grid
from models import CastAction, CharacterDraft, DecideAction, Unit, Vec3, WorldDoAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.locate_creature import (
    CLASS_LIST_ENTRIES,
    LOCATE_CREATURE_DURATION_ROUNDS,
    evaluate_locate_creature,
)


def _wizard(uid: str = "w1", x: int = 2, y: int = 5, *, s4: int = 2) -> Unit:
    u = Unit(
        id=uid,
        name="Alden",
        kind="mage",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit="wizard",
        subclass="evoker",
        class_level=7,
        proficiency_bonus=3,
        hp=44,
        hp_max=44,
        armor_class=13,
        strength=10,
        dexterity=14,
        constitution=14,
        intelligence=18,
        wisdom=12,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability="intelligence",
        granted_abilities=["locate_creature"],
    )
    set_spell_slots(u, 4, s4)
    return u


def _creature(
    uid: str,
    name: str,
    x: int,
    y: int,
    *,
    kind: str = "goblin_spear",
    concealed: bool = False,
    conditions: list[str] | None = None,
) -> Unit:
    return Unit(
        id=uid,
        name=name,
        kind=kind,
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        class_kit="goblin",
        class_level=4,
        hp=30,
        hp_max=30,
        armor_class=13,
        strength=10,
        dexterity=14,
        constitution=12,
        intelligence=10,
        wisdom=10,
        charisma=8,
        movement_max=6.0,
        movement_remaining=6.0,
        concealed=concealed,
        conditions=list(conditions or ()),
    )


def _session(units: list[Unit]) -> GameSession:
    g = GameSession(rng=ScriptedRng([10] * 30))
    g.grid = Grid(width=20, height=15)
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False
    return g


def test_locate_creature_familiar_nearest_range_changed_form_and_lead_blocking():
    """AC1: Specific familiar & nearest kind yield direction/movement; range, changed form, and lead block it."""
    origin = (0, 0)
    near_gob = _creature("g1", "Skitter", 6, 0, kind="goblin_spear")     # 30 ft east
    far_gob = _creature("g2", "Farscout", 12, 0, kind="goblin_spear")    # 60 ft east
    way_far = _creature("g3", "Outrange", 210, 0, kind="skeleton")       # 1,050 ft > 1,000 ft!
    poly = _creature("g4", "Shifted", 4, 4, kind="cultist", conditions=["polymorphed"])
    petrified = _creature("g5", "Statue", 4, 5, kind="zombie", conditions=["petrified"])

    # Specific familiar creature within 1,000 ft + movement direction cue.
    cue = evaluate_locate_creature(
        origin, [near_gob, far_gob], mode="specific", query="g1",
        previous_positions={"g1": (6, 2)},  # moved from (6, 2) to (6, 0) -> north!
    )
    assert cue.found is True
    assert cue.target_id == "g1"
    assert cue.direction == "east"
    assert cue.distance_feet == 30
    assert cue.movement_direction == "north"

    # Nearest creature of kind selects g1 (30 ft) over g2 (60 ft).
    nearest = evaluate_locate_creature(origin, [far_gob, near_gob], mode="kind", query="goblin_spear")
    assert nearest.found is True and nearest.target_id == "g1"

    # Beyond 1,000 ft fails with out_of_range.
    oor = evaluate_locate_creature(origin, [way_far], mode="specific", query="g3")
    assert oor.found is False and oor.reason == "out_of_range"

    # Changed form (Polymorph, Flesh to Stone/Petrified) cannot be located (SRD p. 145).
    for unit_id, cand in (("g4", poly), ("g5", petrified)):
        res = evaluate_locate_creature(origin, [cand], mode="specific", query=unit_id)
        assert res.found is False and res.reason == "different_form"

    # Any thickness of lead on the direct path blocks Locate Creature (SRD p. 145).
    blocked = evaluate_locate_creature(
        origin, [near_gob], mode="specific", query="g1", lead_cells={(3, 0)},
    )
    assert blocked.found is False and blocked.reason == "blocked_by_lead"

    # Lead off the direct path does NOT block it.
    clear = evaluate_locate_creature(
        origin, [near_gob], mode="specific", query="g1", lead_cells={(3, 2)},
    )
    assert clear.found is True and clear.direction == "east"


def test_locate_creature_refreshes_on_movement_hides_unrelated_and_cleans_up():
    """AC2: Guidance refreshes on movement without disclosing unrelated hidden units; end Concentration clears."""
    wiz = _wizard(x=2, y=5, s4=2)
    tracked = _creature("f1", "Target Scout", 8, 5, kind="goblin_spear")
    unrelated_hidden = _creature("h1", "Hidden Spy", 4, 5, kind="cultist", concealed=True)
    g = _session([wiz, tracked, unrelated_hidden])

    # Decision menu must NOT disclose the unrelated hidden cultist!
    state = g.apply(CastAction(unit_id=wiz.id, ability_id="locate_creature"))
    assert state.pending_decision is not None
    opt_ids = {opt.id for opt in state.pending_decision.options}
    assert "specific:f1" in opt_ids
    assert "specific:h1" not in opt_ids
    assert "kind:cultist" not in opt_ids

    g.apply(DecideAction(decision_id=state.pending_decision.id, option_id="specific:f1"))
    wiz, tracked = g.units["w1"], g.units["f1"]
    assert wiz.concentrating_ability == "locate_creature"
    assert get_spell_slots(wiz, 4) == 1
    cue1 = wiz.spell_modifiers["locate_creature"]["cue"]
    assert cue1["found"] is True and cue1["direction"] == "east" and cue1["movement_direction"] is None

    # Move tracked creature south from (8, 5) to (8, 8) and refresh via on_unit_moved hook.
    tracked.position = Vec3(x=8, y=8, z=0)
    g._c5_l4_l6_on_unit_moved(tracked)
    cue2 = wiz.spell_modifiers["locate_creature"]["cue"]
    assert cue2["found"] is True
    assert cue2["direction"] == "southeast"
    assert cue2["movement_direction"] == "south"
    assert cue2["target_id"] == "f1"  # unrelated hidden spy h1 never disclosed

    # Ending Concentration removes guidance cleanly.
    g._end_concentration(wiz.id)
    assert not wiz.concentrating_ability
    assert "locate_creature" not in wiz.conditions
    assert "locate_creature" not in wiz.spell_modifiers


def test_locate_creature_world_route_reload_expiry_and_end_concentration():
    """AC1+AC2: Exploration route tracking refreshes, survives snapshot reload, and clears on expiry/end."""
    adv = load_adventure("drowned_mill")
    wizard = finalize_character(CharacterDraft(
        name="Alden", class_id="wizard", species_id="human", background_id="sage",
    ))
    wizard.class_level = 7
    wizard.subclass = "evoker"
    wizard.hp = 44
    wizard.hp_max = 44
    if wizard.spell_selection is not None and "locate_creature" not in wizard.spell_selection.prepared:
        wizard.spell_selection.prepared.append("locate_creature")
    world = WorldSession(adv, party=[wizard], rng=ScriptedRng([10] * 20))
    unit = world._resource_units()[wizard.id]
    if "locate_creature" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "locate_creature"]
    set_spell_slots(unit, 4, 2)

    # Inject a known exploration creature anchor on an authored location in drowned_mill.
    locs = list(world.ir.locations)
    dest_loc = locs[-1]
    world.equipment_state["locate_creature_world_overrides"] = {
        "kessel_known": {"location_id": dest_loc.id},
    }

    # Open prompt -> Cancel spends nothing.
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:open"))
    assert LOCATE_PENDING_KEY in world.equipment_state
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:cancel"))
    assert LOCATE_PENDING_KEY not in world.equipment_state
    assert get_spell_slots(unit, 4) == 2

    # Cast tracking kessel_known via real WorldDoAction (exposed by utility_actions!).
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:open"))
    action_ids = {a.id for a in world.to_state().world.actions if a.enabled}
    assert f"spell-w5:locate_creature:{wizard.id}:track:kessel_known" in action_ids
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:track:kessel_known"))
    assert get_spell_slots(unit, 4) == 1
    assert unit.concentrating_ability == "locate_creature"
    active = world.equipment_state[LOCATE_ACTIVE_KEY]
    assert active["cue"]["found"] is True and active["cue"]["toward"] is not None

    # Survives WorldSession snapshot reload!
    snap = world.snapshot()
    reloaded = WorldSession(load_adventure("drowned_mill"), party=[wizard], rng=ScriptedRng([10] * 20), snapshot=snap)
    assert LOCATE_ACTIVE_KEY in reloaded.equipment_state

    # Refresh when target enters lead-lined chamber -> blocked_by_lead.
    reloaded.equipment_state["locate_creature_world_overrides"]["kessel_known"] = {"lead_blocked": True}
    reloaded.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:refresh"))
    assert reloaded.equipment_state[LOCATE_ACTIVE_KEY]["cue"]["found"] is False
    assert reloaded.equipment_state[LOCATE_ACTIVE_KEY]["cue"]["reason"] == "blocked_by_lead"

    # End Concentration removes guidance cleanly and clears caster.concentrating_ability.
    reloaded.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:end"))
    assert LOCATE_ACTIVE_KEY not in reloaded.equipment_state
    assert not reloaded._resource_units()[wizard.id].concentrating_ability

    # 1-hour expiry via tick_effects also clears guidance and Concentration.
    reloaded_unit = reloaded._resource_units()[wizard.id]
    reloaded_unit.concentrating_ability = "locate_creature"
    reloaded.equipment_state[LOCATE_ACTIVE_KEY] = {
        "caster_id": wizard.id, "query": "kessel_known",
        "expires_round": reloaded.elapsed_rounds + LOCATE_CREATURE_DURATION_ROUNDS,
        "last_location_id": reloaded.location_id,
    }
    tick_effects(reloaded, LOCATE_CREATURE_DURATION_ROUNDS)
    assert LOCATE_ACTIVE_KEY not in reloaded.equipment_state
    assert not reloaded_unit.concentrating_ability


def test_locate_creature_class_access_cost_rejection_and_cancel(monkeypatch):
    """AC3: Eligible full-caster access, half-caster L12 cap, and combat Skip cancel before spend."""
    assert "locate_creature" in ABILITIES
    assert validate_structure(load_facts(), load_rows()) == []

    monkeypatch.setitem(spell_access.SPELLS, "locate_creature", CLASS_LIST_ENTRIES["locate_creature"])
    for cls in ("bard", "cleric", "druid", "wizard"):
        assert "locate_creature" in spell_access.eligible(cls, 7)
        assert "locate_creature" not in spell_access.eligible(cls, 6)
    for blocked in ("paladin", "ranger", "sorcerer", "warlock"):
        assert "locate_creature" not in spell_access.eligible(blocked, 12)

    # Combat Skip cancel spends neither Action nor L4 slot.
    wiz = _wizard(x=2, y=5, s4=1)
    foe = _creature("f1", "Scout", 6, 5)
    g = _session([wiz, foe])
    state = g.apply(CastAction(unit_id=wiz.id, ability_id="locate_creature"))
    assert state.pending_decision is not None
    g.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    wiz = g.units["w1"]
    assert wiz.action_available
    assert get_spell_slots(wiz, 4) == 1
    assert not wiz.concentrating_ability


def test_locate_creature_hollowbeck_real_actors_cross_site_travel_refresh_and_concentration():
    """TKT-75 rework: real ir.actors, no unvisited hidden leak, cross-site travel.edges, auto-refresh, Concentration."""
    adv = load_adventure("hollowbeck")
    wizard = finalize_character(CharacterDraft(
        name="Alden", class_id="wizard", species_id="human", background_id="sage",
    ))
    wizard.class_level = 7
    wizard.subclass = "evoker"
    wizard.hp = wizard.hp_max = 44
    world = WorldSession(adv, party=[wizard], rng=ScriptedRng([10] * 20))
    unit = world._resource_units()[wizard.id]
    unit.granted_abilities = list(dict.fromkeys([*unit.granted_abilities, "locate_creature"]))
    set_spell_slots(unit, 4, 2)

    # Mark tavern visited (actor.bettan known), and actor.tam as familiar (in site.mine across travel.edges).
    # Unvisited actor.vale (loc.m7) must NOT appear in trackable options!
    world.visited_locations.add("loc.tavern")
    world.equipment_state["familiar_actors"] = ["actor.tam"]
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:open"))
    track_ids = {a.id for a in world.to_state().world.actions if a.enabled and ":track:" in a.id}
    assert f"spell-w5:locate_creature:{wizard.id}:track:actor.bettan" in track_ids
    assert f"spell-w5:locate_creature:{wizard.id}:track:actor.tam" in track_ids
    assert f"spell-w5:locate_creature:{wizard.id}:track:actor.vale" not in track_ids

    # Track familiar actor.tam (loc.m5 in site.mine) from loc.tavern via real WorldDoAction.
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wizard.id}:track:actor.tam"))
    assert unit.concentrating_ability == "locate_creature"
    cue = world.equipment_state[LOCATE_ACTIVE_KEY]["cue"]
    assert cue["found"] is True and cue["toward"] is not None and cue["hops"] >= 2
    initial_hops = cue["hops"]

    # Traveling via real WorldDoAction("travel:loc.street") auto-refreshes guidance via tick_effects!
    world.apply(WorldDoAction(action_id="travel:loc.street"))
    refreshed_cue = world.equipment_state[LOCATE_ACTIVE_KEY]["cue"]
    assert refreshed_cue["found"] is True and refreshed_cue["hops"] == initial_hops - 1

    # Ending Concentration elsewhere via _w4_end_concentration hides refresh/end actions and clears state on tick.
    world._w4_end_concentration(unit)
    post_end_ids = {a.id for a in world.to_state().world.actions if "locate_creature" in a.id}
    assert f"spell-w5:locate_creature:{wizard.id}:refresh" not in post_end_ids
    assert f"spell-w5:locate_creature:{wizard.id}:end" not in post_end_ids
    tick_effects(world, 1)
    assert LOCATE_ACTIVE_KEY not in world.equipment_state


def test_locate_creature_mode_kind_never_leaks_concealed_target_id():
    """TKT-75 rework: mode='kind' senses direction/movement without leaking unrevealed concealed target_id."""
    wiz = _wizard(x=2, y=5, s4=2)
    wiz.spell_modifiers["seen_creature_kinds"] = ["cultist"]
    hidden_cultist = _creature("h1", "Hidden Spy", 6, 5, kind="cultist", concealed=True)
    g = _session([wiz, hidden_cultist])

    state = g.apply(CastAction(unit_id=wiz.id, ability_id="locate_creature"))
    assert state.pending_decision is not None
    opt_ids = {opt.id for opt in state.pending_decision.options}
    assert "kind:cultist" in opt_ids
    assert "specific:h1" not in opt_ids

    g.apply(DecideAction(decision_id=state.pending_decision.id, option_id="kind:cultist"))
    wiz = g.units["w1"]
    hidden_cultist = g.units["h1"]
    meta = wiz.spell_modifiers["locate_creature"]
    assert meta["cue"]["found"] is True
    assert meta["cue"]["direction"] == "east"
    assert meta["cue"]["target_id"] is None
    assert "h1" not in str(meta)

    # Moving the concealed cultist refreshes movement_direction while still never leaking "h1".
    hidden_cultist.position = Vec3(x=6, y=8, z=0)
    g._c5_l4_l6_on_unit_moved(hidden_cultist)
    meta2 = wiz.spell_modifiers["locate_creature"]
    assert meta2["cue"]["direction"] == "southeast"
    assert meta2["cue"]["movement_direction"] == "south"
    assert meta2["cue"]["target_id"] is None
    assert "h1" not in str(meta2)
