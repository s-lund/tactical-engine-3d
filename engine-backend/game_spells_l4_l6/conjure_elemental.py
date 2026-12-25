"""Conjure Elemental (Level 5 Conjuration, Druid, Wizard) — combat resolver and lifecycle hooks.

Canonical source: Spell Descriptions → Conjure Elemental (p. 118),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from combat import chebyshev_distance
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import AreaEffect, DecisionOption, GameState, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks
from srd.dice import Dice
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.spells_l4_l6.conjure_elemental import (
    CONJURE_ELEMENTAL_DURATION_ROUNDS,
    CONJURE_ELEMENTAL_RANGE_SQUARES,
    ELEMENT_DAMAGE_TYPE,
    ELEMENT_LABELS,
    initial_damage_dice,
    repeat_damage_dice,
    spirit_footprint_cells,
    unit_in_spirit_space,
    unit_within_5ft_of_spirit,
)
from srd.status import damage_after_traits, remove_status, sync_status


def _occupied_cells(session: Any) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    for u in session.units.values():
        if not u.dead and u.hp > 0:
            cells.update(u.occupied_cells())
    return cells


def _is_legal_spirit_origin(session: Any, caster: Unit, origin: tuple[int, int]) -> bool:
    cells = spirit_footprint_cells(origin)
    voids = getattr(session, "void_tiles", set())
    occupied = _occupied_cells(session)
    for cx, cy in cells:
        if not session.grid.in_bounds(cx, cy):
            return False
        if not session.grid.is_walkable(cx, cy, occupied | voids):
            return False
    dist = min(chebyshev_distance((caster.position.x, caster.position.y), (cx, cy)) for cx, cy in cells)
    return dist <= CONJURE_ELEMENTAL_RANGE_SQUARES


def _release_restrained(session: Any, caster: Unit, meta: dict[str, Any]) -> None:
    held_id = meta.get("restrained_target_id")
    if held_id and held_id in session.units:
        target = session.units[held_id]
        remove_status(target, spell="conjure_elemental", source=caster.id)
        sync_status(target)
    meta["restrained_target_id"] = None


def _current_restrained_unit(session: Any, meta: dict[str, Any]) -> Unit | None:
    held_id = meta.get("restrained_target_id")
    if not held_id or held_id not in session.units:
        meta["restrained_target_id"] = None
        return None
    held = session.units[held_id]
    if held.dead or held.hp <= 0 or "restrained" not in held.conditions:
        meta["restrained_target_id"] = None
        return None
    return held


def _cleanup_conjure_elemental(session: Any, caster_id: str) -> None:
    caster = session.units.get(caster_id)
    if caster is None:
        return
    meta = caster.spell_modifiers.pop("conjure_elemental", None)
    if isinstance(meta, dict):
        _release_restrained(session, caster, meta)
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "conjure_elemental"]
    if caster.concentrating_ability == "conjure_elemental":
        caster.concentrating_ability = ""
        caster.concentration_rounds_left = 0
        caster.concentration_target_ids = []


def resolve_conjure_elemental(
    session: Any,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    target_tile: Vec2 | None = None,
    element: str | None = None,
    slot_level: int | None = None,
    **kwargs: Any,
) -> GameState:
    """Cast Conjure Elemental (Action, L5+ slot, Concentration 10 min)."""
    del _targets, kwargs
    target_tile = target_tile if target_tile is not None else aim
    if not caster.action_available and not caster.extra_action:
        raise ValueError("Action already spent.")
    min_rank = max(5, int(getattr(ability, "paid_slot_level", None) or slot_level or 5))
    ranks = available_l4_l6_ranks(caster, min_rank)
    if not ranks:
        raise ValueError(f"No level {min_rank}+ spell slots remaining.")
    if slot_level is not None and slot_level not in ranks:
        raise ValueError(f"No level {slot_level} spell slot available.")
    chosen_rank = slot_level if slot_level is not None else ranks[0]

    if target_tile is None:
        raise ValueError("Choose an unoccupied space within 60 feet for Conjure Elemental.")
    origin = (int(target_tile.x), int(target_tile.y))
    if not _is_legal_spirit_origin(session, caster, origin):
        raise ValueError("Choose an unoccupied space within 60 feet for Conjure Elemental.")

    chosen_element = element
    if chosen_element is None:
        # "Choose the spirit's element, which determines its damage type" (p. 118).
        chosen_element, _ = choose(
            caster, "conjure_elemental", "Conjure Elemental", "Choose the spirit's element (Skip cancels).",
            [DecisionOption(id=key, label=label) for key, label in ELEMENT_LABELS.items()],
        )
        if chosen_element == "skip":
            session._disarm()
            return session.to_state()
    if chosen_element not in ELEMENT_DAMAGE_TYPE:
        raise ValueError(f"Unknown elemental type: {chosen_element}")

    # Atomic spend after validation and cancel check.
    if caster.action_available:
        caster.action_available = False
    else:
        caster.extra_action = False
    cur = getattr(caster, f"spell_slots_{chosen_rank}", 0)
    setattr(caster, f"spell_slots_{chosen_rank}", cur - 1)
    if hasattr(session, "_end_concentration") and caster.concentrating_ability:
        session._end_concentration(caster.id)
    elif caster.concentrating_ability == "conjure_elemental":
        _cleanup_conjure_elemental(session, caster.id)

    damage_type = ELEMENT_DAMAGE_TYPE[chosen_element]
    dc = unit_spell_save_dc(caster, "conjure_elemental")
    caster.concentrating_ability = "conjure_elemental"
    caster.concentration_rounds_left = CONJURE_ELEMENTAL_DURATION_ROUNDS
    caster.concentration_target_ids = [caster.id]
    meta: dict[str, Any] = {
        "caster_id": caster.id,
        "slot_level": chosen_rank,
        "element": chosen_element,
        "damage_type": damage_type,
        "origin": [origin[0], origin[1]],
        "dc": dc,
        "restrained_target_id": None,
    }
    caster.spell_modifiers["conjure_elemental"] = meta
    tiles = [Vec2(x=cx, y=cy) for cx, cy in spirit_footprint_cells(origin)]
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "conjure_elemental"]
    caster.area_effects.append(
        AreaEffect(
            id=f"conjure_elemental:{caster.id}",
            source_id=caster.id,
            ability_id="conjure_elemental",
            label=f"Elemental Spirit ({chosen_element.title()})",
            origin=Vec2(x=origin[0], y=origin[1]),
            tiles=tiles,
            rounds_left=CONJURE_ELEMENTAL_DURATION_ROUNDS,
            concentration=True,
            save_dc=dc,
            slot_level=chosen_rank,
        )
    )
    article = "an" if chosen_element[0].lower() in "aeiou" else "a"
    session._push_log(
        "spell",
        actor=caster.name,
        text=f"{caster.name} conjures {article} {chosen_element.title()} Elemental Spirit ({damage_type.title()}) at ({origin[0]}, {origin[1]}).",
    )
    session._disarm()
    session.show_deployment_zone = False
    return session.to_state()


def trigger_elemental_on_creature(
    session: Any,
    caster: Unit,
    target: Unit,
    *,
    force_trigger: bool | None = None,
) -> dict[str, Any] | None:
    """Resolve optional entry/turn-start DEX save (8d8 + 1d8/slot above 5 + Restrained).

    Returns None if the spirit already holds a creature, caster cannot see target, or caster skips.
    """
    meta = caster.spell_modifiers.get("conjure_elemental")
    if caster.concentrating_ability != "conjure_elemental" or not isinstance(meta, dict):
        return None
    if target.dead or target.hp <= 0:
        return None
    # One-restrained-at-a-time rule (SRD p. 118).
    if _current_restrained_unit(session, meta) is not None:
        return None
    if not observer_can_see(caster, target, session.units.values()):
        return None

    should_force = (target.controller != caster.controller) if force_trigger is None else force_trigger
    if not should_force:
        return None

    dice = Dice(session.rng)
    dc = int(meta.get("dc") or unit_spell_save_dc(caster, "conjure_elemental"))
    slot_level = int(meta.get("slot_level", 5))
    dtype = str(meta["damage_type"])
    save = resolve_save(
        dice,
        target=target,
        dc=dc,
        ability="DEX",
        score=target.dexterity,
        botanical_context=getattr(session, "botanical_context", None),
    )
    dealt = 0
    if not save.success:
        nd = initial_damage_dice(slot_level)
        faces = dice.roll_faces(nd, 8)
        raw = sum(faces)
        dealt = session._hurt(
            target,
            raw,
            dice,
            damage_type=dtype,
            source=caster,
            components=[(raw, dtype)],
        )
        if target.hp > 0 and not target.dead:
            target.status_sources.append({
                "spell": "conjure_elemental",
                "source": caster.id,
                "conditions": ["restrained"],
                "dc": dc,
                "side": caster.controller,
                "rounds": 0,
            })
            sync_status(target)
            meta["restrained_target_id"] = target.id
    session._push_log(
        "save",
        actor=target.name,
        text=(
            f"{target.name} {'evades' if save.success else f'fails DEX save vs Elemental Spirit: {dealt} {dtype.title()} damage and Restrained'}."
        ),
    )
    return {
        "target_id": target.id,
        "saved": save.success,
        "damage": dealt,
        "damage_type": dtype,
        "restrained": not save.success and target.hp > 0 and not target.dead,
    }


def repeat_restrained_save(session: Any, caster: Unit, target: Unit) -> dict[str, Any] | None:
    """Turn-start repeat DEX save for a creature Restrained by the spirit (4d8 + 1d8/slot on fail; free on success)."""
    meta = caster.spell_modifiers.get("conjure_elemental")
    if caster.concentrating_ability != "conjure_elemental" or not isinstance(meta, dict):
        return None
    if meta.get("restrained_target_id") != target.id or target.dead or target.hp <= 0:
        return None
    dice = Dice(session.rng)
    dc = int(meta.get("dc") or unit_spell_save_dc(caster, "conjure_elemental"))
    slot_level = int(meta.get("slot_level", 5))
    dtype = str(meta["damage_type"])
    save = resolve_save(
        dice,
        target=target,
        dc=dc,
        ability="DEX",
        score=target.dexterity,
        botanical_context=getattr(session, "botanical_context", None),
    )
    dealt = 0
    if save.success:
        _release_restrained(session, caster, meta)
    else:
        nd = repeat_damage_dice(slot_level)
        faces = dice.roll_faces(nd, 8)
        raw = sum(faces)
        dealt = session._hurt(
            target,
            raw,
            dice,
            damage_type=dtype,
            source=caster,
            components=[(raw, dtype)],
        )
        if target.hp <= 0 or target.dead:
            _release_restrained(session, caster, meta)
    session._push_log(
        "save",
        actor=target.name,
        text=(
            f"{target.name} {'breaks free from' if save.success else f'takes {dealt} {dtype.title()} damage from'} "
            f"{caster.name}'s Elemental Spirit."
        ),
    )
    return {
        "target_id": target.id,
        "saved": save.success,
        "damage": dealt,
        "damage_type": dtype,
        "restrained": not save.success and target.hp > 0 and not target.dead,
    }


def on_unit_moved(session: Any, unit: Unit) -> None:
    """Entry trigger: creature enters the spirit's space."""
    for caster in list(session.units.values()):
        meta = caster.spell_modifiers.get("conjure_elemental")
        if caster.concentrating_ability == "conjure_elemental" and isinstance(meta, dict):
            origin = (int(meta["origin"][0]), int(meta["origin"][1]))
            if unit_in_spirit_space(origin, unit):
                trigger_elemental_on_creature(session, caster, unit)


def on_turn_start(session: Any, unit: Unit) -> None:
    """Turn-start hook: repeat save if already Restrained, else optional trigger if within 5 ft."""
    for caster in list(session.units.values()):
        meta = caster.spell_modifiers.get("conjure_elemental")
        if caster.concentrating_ability != "conjure_elemental" or not isinstance(meta, dict):
            continue
        if meta.get("restrained_target_id") == unit.id:
            repeat_restrained_save(session, caster, unit)
        else:
            origin = (int(meta["origin"][0]), int(meta["origin"][1]))
            if unit_within_5ft_of_spirit(origin, unit):
                trigger_elemental_on_creature(session, caster, unit)


def on_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    del full_duration_elapsed
    if ability_id != "conjure_elemental":
        return
    _cleanup_conjure_elemental(session, caster_id)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:conjure_elemental",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("conjure_elemental",),
        match=lambda ability: ability.id == "conjure_elemental",
        resolve=resolve_conjure_elemental,
    ),
)

__all__ = [
    "RESOLVERS",
    "area_preview",
    "on_end_concentration",
    "on_turn_start",
    "on_unit_moved",
    "repeat_restrained_save",
    "resolve_conjure_elemental",
    "trigger_elemental_on_creature",
    "valid_area_origins",
]


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return unoccupied 2x2 Large origin cells within 60 ft for Conjure Elemental."""
    if ability.id != "conjure_elemental":
        return None
    return [
        (x, y)
        for x in range(session.grid.width)
        for y in range(session.grid.height)
        if _is_legal_spirit_origin(session, caster, (x, y))
    ]


def area_preview(
    session: Any, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    """Preview the 2x2 Large elemental spirit cells and nearby foes."""
    del caster
    if ability.id != "conjure_elemental":
        return None
    cells = [
        (aim.x + dx, aim.y + dy)
        for dx in range(2)
        for dy in range(2)
        if 0 <= aim.x + dx < session.grid.width and 0 <= aim.y + dy < session.grid.height
    ]
    cell_set = set(cells)
    hits = [
        u
        for u in session.units.values()
        if u.hp > 0 and not u.dead and u.controller != "scenery" and (cell_set & set(u.occupied_cells()))
    ]
    return cells, hits
