"""Combat resolver & aura hooks for Conjure Woodland Beings.

Source: Spell Descriptions → Conjure Woodland Beings, rules/SRD_CC_v5.2.pdf, pp. 118–119;
Rules Glossary → Emanation, p. 181; Rules Glossary → Disengage, p. 180. See NOTICE.

Exports `RESOLVERS` (`tuple[ResolverEntry, ...]`) and `HOOKS` for the L4–L6 auto-discovery
loader without touching shared `__init__.py` or dispatch files.
"""
from __future__ import annotations

from typing import Any

from feature_choices import use as choose_optional
from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, ImpactSpec, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.conjure_woodland_beings import (
    DISENGAGE_FOLLOWUP_ID,
    SPELL_ID,
    active_woodland_beings_area,
    has_woodland_beings_disengage,
    woodland_beings_cells,
    woodland_beings_dice_count,
)
from srd.hide import observer_can_see, would_have_los
from tactical_checks import _checks


def _caster_can_see_target(session: Any, caster: Unit, target: Unit) -> bool:
    """SRD pp. 118–119: 'a creature you can see' (visibility + line of sight)."""
    botanical = getattr(session, "botanical_context", None)
    units = session.units.values()
    if not observer_can_see(caster, target, units, botanical_context=botanical):
        return False
    same_tile = bool(set(caster.occupied_cells()) & set(target.occupied_cells()))
    if same_tile:
        return True
    return would_have_los(caster, target, units, botanical_context=botanical)


def _should_force_save(
    caster: Unit,
    target: Unit,
    *,
    dc: int,
    dice_count: int,
    force_save: bool | None,
) -> bool:
    """Resolve the optional 'you can force that creature to make a Wisdom saving throw' choice."""
    if force_save is not None:
        return bool(force_save)
    if caster.controller == "player" and _checks.get() is not None:
        return choose_optional(
            caster,
            f"{SPELL_ID}:{target.id}",
            "Conjure Woodland Beings",
            (
                f"Force {target.name} to make a DC {dc} Wisdom save "
                f"({dice_count}d8 Force damage, half on success)?"
            ),
        )
    # Non-interactive / AI fallback: force on hostiles, spare allies.
    return target.controller != caster.controller


def trigger_woodland_beings_area(
    session: Any,
    caster: Unit,
    area: AreaEffect,
    *,
    only_unit: Unit | None = None,
    previous_tiles: set[tuple[int, int]] | None = None,
    force_save: bool | None = None,
) -> list[dict[str, Any]]:
    """Apply Conjure Woodland Beings WIS save (5d8 + 1d8/slot above 4 Force) at most once per turn.

    - Requires the caster to see the creature (`observer_can_see` + LOS).
    - Optional save: player casters are offered a `Use` / `Skip` decision via `feature_choices.use`
      (or callers may pass `force_save=True/False` for deterministic probes).
    - Deduplicated per turn via `area.meta['hit_this_turn']` so overlapping triggers (move onto,
      enter, end turn) can never double-hit a creature on the same turn.
    """
    if caster.hp <= 0 or caster.dead or caster.concentrating_ability != SPELL_ID:
        return []
    tile_set = {(t.x, t.y) for t in area.tiles}
    hit_ids: list[str] = list(area.meta.get("hit_this_turn", []))
    rank = max(4, int(area.meta.get("slot_level", area.slot_level or 4)))
    dice_count = woodland_beings_dice_count(rank)
    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(session.rng)
    candidates = (
        [only_unit]
        if only_unit is not None
        else sorted(session.units.values(), key=lambda u: u.id)
    )
    outcomes: list[dict[str, Any]] = []
    for target in candidates:
        if (
            target is None
            or target.id == caster.id
            or target.controller == "scenery"
            or target.hp <= 0
            or target.dead
            or target.id in hit_ids
        ):
            continue
        u_cells = set(target.occupied_cells())
        if not (tile_set & u_cells):
            continue
        if previous_tiles is not None and (previous_tiles & u_cells):
            # Emanation did not newly enter this creature's space on this move.
            continue
        if not _caster_can_see_target(session, caster, target):
            continue
        if not _should_force_save(
            caster, target, dc=dc, dice_count=dice_count, force_save=force_save
        ):
            continue
        hit_ids.append(target.id)
        save = resolve_save(
            dice,
            target=target,
            score=target.wisdom,
            dc=dc,
            ability="WIS",
            source=caster,
            units=session.units.values(),
        )
        raw = dice.roll(dice_count, 8)
        dmg = raw // 2 if save.success else raw
        dealt = session._hurt(
            target, dmg, dice, damage_type="force", source=caster, spell=SPELL_ID
        )
        outcome_text = "saves for half" if save.success else "fails WIS save"
        session._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            damage=dealt,
            attack_name="Conjure Woodland Beings",
            text=(
                f"Conjure Woodland Beings: {target.name} {outcome_text} "
                f"({save.total} vs DC {dc}) and takes {dealt} Force damage."
            ),
        )
        outcomes.append(
            {
                "target_id": target.id,
                "saved": bool(save.success),
                "save_total": save.total,
                "dc": dc,
                "dice_count": dice_count,
                "raw": raw,
                "damage": dealt,
            }
        )
    area.meta["hit_this_turn"] = hit_ids
    return outcomes


def resolve_conjure_woodland_beings(
    session: Any,
    caster: Unit,
    ability: Any,
    *,
    force_save: bool | None = None,
) -> GameState:
    """Cast Conjure Woodland Beings (L4, Action, Self, Conc 10 min, 10-ft Emanation)."""
    rank = max(4, int(getattr(ability, "paid_slot_level", None) or ability.slot_level or 4))
    dice_count = woodland_beings_dice_count(rank)
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")
    session._spend_cast(caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = woodland_beings_cells(caster, session.grid)
    area = AreaEffect(
        id=f"{SPELL_ID}:{caster.id}",
        ability_id=SPELL_ID,
        source_id=caster.id,
        slot_level=rank,
        origin=Vec2(x=caster.position.x, y=caster.position.y),
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        rounds_left=ability.duration_rounds,
        meta={"slot_level": rank, "hit_this_turn": []},
    )
    caster.area_effects = [
        a for a in caster.area_effects if a.ability_id != SPELL_ID
    ] + [area]
    if SPELL_ID not in caster.conditions:
        caster.conditions.append(SPELL_ID)
    session._disarm()
    session.show_deployment_zone = False
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} casts Conjure Woodland Beings "
            f"(10-ft Emanation, {dice_count}d8 Force, Bonus Action Disengage)."
        ),
    )
    # Emanation enters the spaces of seen creatures currently within 10 ft (optional save).
    trigger_woodland_beings_area(session, caster, area, force_save=force_save)
    session._refresh_area_projection()
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=SPELL_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=x, y=y) for x, y in cells],
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


def resolve_conjure_woodland_beings_disengage(
    session: Any,
    caster: Unit,
    ability: Any,
) -> GameState:
    """Take Disengage as a Bonus Action while Conjure Woodland Beings is active (SRD p. 119)."""
    if not has_woodland_beings_disengage(caster):
        raise ValueError(
            "Bonus Action Disengage requires an active Conjure Woodland Beings emanation."
        )
    if not caster.bonus_available:
        raise ValueError("You already used your Bonus Action this turn.")
    caster.bonus_available = False
    session._set_timed(caster, "disengage", 1)
    session._disarm()
    session.show_deployment_zone = False
    session._queue_self_sound(
        caster,
        ability,
        f"{caster.name} Disengages (Conjure Woodland Beings).",
    )
    return session.to_state()


def on_unit_moved(
    session: Any,
    moved_unit: Unit,
    *,
    previous_cells: set[tuple[int, int]] | None = None,
    force_save: bool | None = None,
) -> list[dict[str, Any]]:
    """Recenter caster's emanation on move and check seen-creature entry triggers."""
    outcomes: list[dict[str, Any]] = []
    # 1. If the moved unit is maintaining Conjure Woodland Beings, move the emanation with them.
    own_area = active_woodland_beings_area(moved_unit)
    if own_area is not None:
        old_tiles = {(t.x, t.y) for t in own_area.tiles}
        new_cells = woodland_beings_cells(moved_unit, session.grid)
        own_area.origin = Vec2(x=moved_unit.position.x, y=moved_unit.position.y)
        own_area.tiles = [Vec2(x=x, y=y) for x, y in new_cells]
        outcomes.extend(
            trigger_woodland_beings_area(
                session,
                moved_unit,
                own_area,
                previous_tiles=old_tiles,
                force_save=force_save,
            )
        )
        session._refresh_area_projection()

    # 2. If the moved unit entered another caster's active emanation, trigger optional save.
    for source in sorted(session.units.values(), key=lambda u: u.id):
        if source.id == moved_unit.id:
            continue
        area = active_woodland_beings_area(source)
        if area is None:
            continue
        area_tiles = {(t.x, t.y) for t in area.tiles}
        if previous_cells is not None and (previous_cells & area_tiles):
            # Creature was already inside the emanation before this step; did not newly enter.
            continue
        outcomes.extend(
            trigger_woodland_beings_area(
                session,
                source,
                area,
                only_unit=moved_unit,
                force_save=force_save,
            )
        )
    return outcomes


def on_end_turn(
    session: Any,
    unit: Unit,
    *,
    force_save: bool | None = None,
) -> list[dict[str, Any]]:
    """Trigger end-of-turn save for a seen creature inside an emanation, then clear per-turn ledger."""
    outcomes: list[dict[str, Any]] = []
    if unit.hp > 0 and not unit.dead and unit.controller != "scenery":
        for source in sorted(session.units.values(), key=lambda u: u.id):
            if source.id == unit.id:
                continue
            area = active_woodland_beings_area(source)
            if area is None:
                continue
            outcomes.extend(
                trigger_woodland_beings_area(
                    session,
                    source,
                    area,
                    only_unit=unit,
                    force_save=force_save,
                )
            )
    # Reset once-per-turn ledger on all active emanations as the turn ends.
    for source in session.units.values():
        for area in source.area_effects:
            if area.ability_id == SPELL_ID:
                area.meta["hit_this_turn"] = []
    return outcomes


def on_end_concentration(
    session: Any,
    caster_id: str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Remove Conjure Woodland Beings aura and condition when concentration ends."""
    del full_duration_elapsed
    if ability_id != SPELL_ID:
        return
    caster = session.units.get(caster_id)
    if caster is None:
        return
    caster.conditions = [c for c in caster.conditions if c != SPELL_ID]
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID]
    session._refresh_area_projection()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=lambda s, c, a, _t, *, aim=None: resolve_conjure_woodland_beings(s, c, a),
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{DISENGAGE_FOLLOWUP_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == DISENGAGE_FOLLOWUP_ID,
        resolve=lambda s, c, a, _t, *, aim=None: resolve_conjure_woodland_beings_disengage(s, c, a),
        group="c5_l4_l6",
        catalog_ids=(DISENGAGE_FOLLOWUP_ID,),
    ),
)

on_turn_end = on_end_turn

HOOKS: dict[str, Any] = {
    "on_unit_moved": on_unit_moved,
    "on_end_turn": on_end_turn,
    "on_turn_end": on_end_turn,
    "on_end_concentration": on_end_concentration,
}
