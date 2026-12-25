"""Compulsion (Level 4 Enchantment, Bard) — combat resolver and lifecycle hooks.

Canonical source: Spell Descriptions -> Compulsion (p. 117),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from combat import chebyshev_distance
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from los import has_los, occluder_cells
from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2
from pathfinding import PathResult, dijkstra_reachable
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.focused_spells import aquatic
from srd.grapple import drag_surcharge
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.spells_l4_l6.compulsion import (
    COMPULSION_DIRECTIONS,
    DIRECTION_LABELS,
    DIRECTION_VECTORS,
)
from srd.status import remove_status
from srd.wave_d import has_climb_speed

# Damaging / hostile persistent areas that "taking the safest route" avoids
# whenever a safe legal route exists (SRD p. 117).
_HAZARDOUS_AREA_IDS: frozenset[str] = frozenset({
    "black_tentacles",
    "blade_barrier",
    "cloudkill",
    "entangle",
    "flaming_sphere",
    "grease",
    "guardian_of_faith",
    "insect_plague",
    "moonbeam",
    "sleet_storm",
    "spike_growth",
    "spirit_guardians",
    "stinking_cloud",
    "wall_of_fire",
    "wall_of_thorns",
    "web",
})


def _hazard_cells(session: Any, unit: Unit) -> set[tuple[int, int]]:
    hazards: set[tuple[int, int]] = set()
    for src in session.units.values():
        if src.dead or src.hp <= 0:
            continue
        for area in src.area_effects:
            if area.ability_id not in _HAZARDOUS_AREA_IDS:
                continue
            # Spirit Guardians only harms enemies of its caster.
            if area.ability_id == "spirit_guardians" and src.controller == unit.controller:
                continue
            for tile in area.tiles:
                hazards.add((tile.x, tile.y))
    return hazards


def _clean_target_compulsion(session: Any, target: Unit, caster_id: str | None = None) -> None:
    remove_status(target, spell="compulsion", source=caster_id)
    target.conditions = [c for c in target.conditions if c != "compulsion"]
    if not any("charmed" in entry.get("conditions", []) for entry in target.status_sources):
        target.conditions = [c for c in target.conditions if c != "charmed"]
    target.spell_modifiers.pop("compulsion", None)
    if caster_id and caster_id in session.units:
        caster = session.units[caster_id]
        if caster.concentrating_ability == "compulsion":
            caster.concentration_target_ids = [
                tid for tid in caster.concentration_target_ids if tid != target.id
            ]


def _choose_safest_compulsion_path(
    session: Any, unit: Unit, direction: str
) -> PathResult | None:
    """Compute the safest legal route using as much movement as possible in `direction`."""
    ux, uy = DIRECTION_VECTORS[direction]
    start = (unit.position.x, unit.position.y)
    budget = 0.0 if (set(unit.conditions) & {"grappled", "restrained"}) else float(unit.movement_remaining)
    if budget <= 0.0:
        return None
    blocked, no_stand, difficult = session._move_layers(unit)
    movement_grid = replace(
        session.grid,
        swim_speed=aquatic(unit),
        climb_speed=has_climb_speed(unit),
        movement_surcharge=int("prone" in unit.conditions) + drag_surcharge(unit, session.units.values()),
    )
    hazards = _hazard_cells(session, unit) - {start}

    def _progress(pos: tuple[int, int]) -> float:
        return (pos[0] - start[0]) * ux + (pos[1] - start[1]) * uy

    def _lateral(pos: tuple[int, int]) -> float:
        return abs((pos[0] - start[0]) * uy - (pos[1] - start[1]) * ux)

    # First pass: strictly avoid all hazardous cells (safest route).
    safe_paths = dijkstra_reachable(
        movement_grid,
        start,
        budget,
        blocked | hazards,
        no_stand=no_stand,
        difficult=difficult,
    )
    safe_candidates = [
        (pos, path)
        for pos, path in safe_paths.items()
        if pos != start and _progress(pos) > 1e-6
    ]
    if safe_candidates:
        safe_candidates.sort(
            key=lambda item: (
                -round(_progress(item[0]), 6),
                -round(item[1].cost, 6),
                round(_lateral(item[0]), 6),
                item[0],
            )
        )
        return safe_candidates[0][1]

    # Fallback: if no hazard-free tile makes progress, allow paths that minimize hazard exposure.
    all_paths = dijkstra_reachable(
        movement_grid,
        start,
        budget,
        blocked,
        no_stand=no_stand,
        difficult=difficult,
    )
    candidates = [
        (pos, path)
        for pos, path in all_paths.items()
        if pos != start and _progress(pos) > 1e-6
    ]
    if not candidates:
        return None
    candidates.sort(
        key=lambda item: (
            sum(1 for step in item[1].path[1:] if step in hazards),
            -round(_progress(item[0]), 6),
            -round(item[1].cost, 6),
            round(_lateral(item[0]), 6),
            item[0],
        )
    )
    return candidates[0][1]


def _validate_compulsion_targets(session: Any, caster: Unit, targets: list[Unit]) -> list[Unit]:
    """Validate visible creatures within 30 ft (6 squares) BEFORE spending resources."""
    seen_ids: set[str] = set()
    valid: list[Unit] = []
    for target in targets:
        if target.id in seen_ids:
            continue
        seen_ids.add(target.id)
        if target.id == caster.id or target.dead or target.hp <= 0 or target.controller == "scenery":
            raise ValueError(f"{target.name} is not a valid target for Compulsion.")
        dist = min(
            chebyshev_distance((cx, cy), (tx, ty))
            for cx, cy in caster.occupied_cells()
            for tx, ty in target.occupied_cells()
        )
        if dist > 6:
            raise ValueError(f"{target.name} is outside Compulsion's 30-foot range.")
        if not observer_can_see(caster, target, session.units.values()):
            raise ValueError(f"You cannot see {target.name} for Compulsion.")
        occluders = occluder_cells(session.units.values(), caster.id, target.id)
        if not has_los(
            (caster.position.x, caster.position.y),
            (target.position.x, target.position.y),
            occluders,
        ):
            raise ValueError(f"You do not have line of sight to {target.name} for Compulsion.")
        valid.append(target)
    if not valid:
        raise ValueError("Choose at least one visible creature within 30 feet for Compulsion.")
    return valid


def resolve_compulsion(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Compulsion (p. 117, rules/SRD_CC_v5.2.pdf): WIS save or Charmed (Conc 1 min)."""
    del aim
    chosen = _validate_compulsion_targets(session, caster, targets)
    rank = session._spend_l4_l6_cast(caster, ability)
    dice = Dice(session.rng)
    dc = unit_spell_save_dc(caster, "compulsion")
    session._disarm()
    session.show_deployment_zone = False

    affected: list[Unit] = []
    for target in chosen:
        if session._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            continue
        if "charmed" in target.condition_immunities:
            session._push_log(
                "check", actor=target.name, attack_name=ability.label,
                text=f"{target.name} is immune to Charmed and ignores Compulsion.",
            )
            continue
        save = resolve_save(
            dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
            condition="charmed", source=caster, units=session.units.values(),
        )
        if not save.success:
            session._add_status(
                caster, target, "compulsion", ["compulsion", "charmed"],
                rounds=ability.duration_rounds, concentration=True,
            )
            target.spell_modifiers["compulsion"] = {
                "caster_id": caster.id,
                "dc": dc,
                "pending_repeat_save": False,
                "compelled_dest": None,
            }
            affected.append(target)
            session._push_log(
                "save", actor=caster.name, target=target.name, attack_name=ability.label,
                text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Charmed by Compulsion!",
            )
        else:
            session._push_log(
                "check", actor=target.name, attack_name=ability.label,
                text=f"{target.name} resists Compulsion ({save.total} vs DC {dc}).",
            )

    if affected:
        session._begin_concentration(caster, ability, affected)
        caster.spell_modifiers["compulsion"] = {"direction": None, "dc": dc}

    session._queue_ability_playback(
        caster, chosen[0], ability=ability, outcome="hit" if affected else "miss",
        impact=ImpactSpec(
            style="buff", asset="compulsion",
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=chosen[0].position.x, y=chosen[0].position.y),
        ),
    )
    return session.to_state()


def resolve_compulsion_direct(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Bonus Action: designate or change the horizontal direction for Compulsion (p. 117)."""
    del targets, aim
    if caster.concentrating_ability != "compulsion":
        raise ValueError("You must be concentrating on Compulsion to designate a direction.")
    active_targets = [
        u for u in session.units.values()
        if not u.dead and u.hp > 0 and "compulsion" in u.conditions
        and (u.spell_modifiers.get("compulsion") or {}).get("caster_id") == caster.id
    ]
    if not active_targets:
        raise ValueError("No active creatures are Charmed by your Compulsion.")
    if not caster.bonus_available:
        raise ValueError("You already used your Bonus Action this turn.")

    options = [DecisionOption(id=key, label=f"Move {label}") for key, label, _vec in COMPULSION_DIRECTIONS]
    choice, _ = choose(
        caster,
        "compulsion_direction",
        "Compulsion: Choose Horizontal Direction",
        "Designate a horizontal direction for Charmed targets to move toward on their next turn (Skip cancels before spending).",
        options,
    )
    if choice in {None, "", "skip", "cancel"}:
        session._disarm()
        return session.to_state()
    if choice not in DIRECTION_VECTORS:
        raise ValueError(f"Unsupported Compulsion direction: {choice!r}.")

    # Spend Bonus Action only after a valid direction is confirmed (zero slot cost).
    caster.bonus_available = False
    meta = dict(caster.spell_modifiers.get("compulsion") or {})
    meta["direction"] = choice
    caster.spell_modifiers["compulsion"] = meta
    session._disarm()
    session._push_log(
        "spell", actor=caster.name, attack_name=ability.label,
        text=f"{caster.name} uses a Bonus Action to compel Charmed targets to move {DIRECTION_LABELS[choice]}.",
    )
    return session.to_state()


def _repeat_compulsion_save(session: Any, unit: Unit) -> None:
    """SRD p. 117: After moving in this way, the target repeats the WIS save."""
    meta = unit.spell_modifiers.get("compulsion")
    if not isinstance(meta, dict) or not meta.get("pending_repeat_save"):
        return
    meta["pending_repeat_save"] = False
    meta["compelled_dest"] = None
    if unit.dead or unit.hp <= 0 or "compulsion" not in unit.conditions:
        return
    caster_id = str(meta.get("caster_id", ""))
    caster = session.units.get(caster_id)
    if caster is None or caster.dead or caster.concentrating_ability != "compulsion":
        _clean_target_compulsion(session, unit, caster_id or None)
        return
    dc = int(meta.get("dc") or unit_spell_save_dc(caster, "compulsion"))
    save = resolve_save(
        Dice(session.rng), target=unit, score=unit.wisdom, dc=dc, ability="WIS",
        condition="charmed", source=caster, units=session.units.values(),
    )
    if save.success:
        _clean_target_compulsion(session, unit, caster.id)
        session._push_log(
            "check", actor=unit.name, attack_name="Compulsion",
            text=f"{unit.name} repeats the WIS save after moving ({save.total} vs DC {dc}) and shakes off Compulsion!",
        )
        if not caster.concentration_target_ids:
            session._end_concentration(caster.id)
    else:
        session._push_log(
            "save", actor=unit.name, attack_name="Compulsion",
            text=f"{unit.name} fails the repeat WIS save ({save.total} vs DC {dc}) and remains Charmed by Compulsion.",
        )


def on_turn_start(session: Any, unit: Unit) -> None:
    """Force Charmed target to move as far as possible along the safest route in direction."""
    if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
        return
    if "compulsion" not in unit.conditions:
        return
    if set(unit.conditions) & {"incapacitated", "paralyzed", "unconscious"}:
        return
    meta = unit.spell_modifiers.get("compulsion") or {}
    caster_id = str(meta.get("caster_id", ""))
    caster = session.units.get(caster_id)
    if caster is None or caster.dead or caster.concentrating_ability != "compulsion":
        _clean_target_compulsion(session, unit, caster_id or None)
        return
    direction = (caster.spell_modifiers.get("compulsion") or {}).get("direction")
    if not direction or direction not in DIRECTION_VECTORS:
        return

    path = _choose_safest_compulsion_path(session, unit, direction)
    if path is None or len(path.path) <= 1:
        session._push_log(
            "check", actor=unit.name, attack_name="Compulsion",
            text=f"{unit.name} is compelled to move {DIRECTION_LABELS[direction]}, but the route is blocked.",
        )
        return

    meta = dict(meta)
    meta["pending_repeat_save"] = True
    meta["compelled_dest"] = list(path.path[-1])
    unit.spell_modifiers["compulsion"] = meta
    session._push_log(
        "spell", actor=unit.name, attack_name="Compulsion",
        text=f"Compulsion forces {unit.name} to move {DIRECTION_LABELS[direction]} along the safest route.",
    )
    session._queue_walk_with_oa(unit, path.path, path.facings, cancellable=False)


def on_unit_moved(session: Any, unit: Unit) -> None:
    meta = unit.spell_modifiers.get("compulsion")
    if not isinstance(meta, dict) or not meta.get("pending_repeat_save"):
        return
    dest = meta.get("compelled_dest")
    if dest is not None and (unit.position.x, unit.position.y) == (int(dest[0]), int(dest[1])):
        _repeat_compulsion_save(session, unit)


def on_turn_end(session: Any, unit: Unit) -> None:
    """Fallback if compelled movement was interrupted mid-walk before reaching compelled_dest."""
    meta = unit.spell_modifiers.get("compulsion")
    if isinstance(meta, dict) and meta.get("pending_repeat_save"):
        _repeat_compulsion_save(session, unit)


def on_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    del full_duration_elapsed
    if ability_id != "compulsion":
        return
    caster = session.units.get(caster_id)
    if caster is not None:
        caster.spell_modifiers.pop("compulsion", None)
    for u in list(session.units.values()):
        meta = u.spell_modifiers.get("compulsion")
        if "compulsion" in u.conditions or (isinstance(meta, dict) and meta.get("caster_id") == caster_id):
            if not isinstance(meta, dict) or meta.get("caster_id") in {None, "", caster_id}:
                _clean_target_compulsion(session, u, caster_id)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:compulsion",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("compulsion",),
        match=lambda ability: ability.id == "compulsion",
        resolve=resolve_compulsion,
    ),
    ResolverEntry(
        name="c5_l4_l6:compulsion_direct",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("compulsion_direct",),
        match=lambda ability: ability.id == "compulsion_direct",
        resolve=resolve_compulsion_direct,
    ),
)
