"""Combat runtime hooks for Hallucinatory Terrain (TKT-74).

Spell Descriptions -> Hallucinatory Terrain, rules/SRD_CC_v5.2.1.pdf, p. 139:
  - Casting Time is 10 minutes (combat-restricted per Longer Casting Times, p. 105).
  - Pre-cast exploration illusions project into combat as non-colliding
    `AreaEffect` overlays: physical terrain, objects, and legal movement are
    completely unchanged.
  - Physical interaction (entering tactile-obvious area) reveals the illusion
    to that creature; otherwise Study action makes an INT (Investigation) check
    against the caster's spell save DC.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, Unit, Vec2
from srd.abilities import ability_modifier
from srd.dice import Dice
from srd.spells_l4_l6.hallucinatory_terrain import (
    HALLUCINATORY_TERRAIN_ID,
    HALLUCINATORY_TERRAIN_STUDY_ID,
    HallucinatoryTerrainEffect,
    perceived_terrain_for,
)

if TYPE_CHECKING:
    from game import GameSession


def _active_hallucinatory_areas(session: GameSession) -> list[tuple[Unit, AreaEffect]]:
    out: list[tuple[Unit, AreaEffect]] = []
    for unit in session.units.values():
        for area in unit.area_effects:
            if area.ability_id == HALLUCINATORY_TERRAIN_ID:
                out.append((unit, area))
    return out


def _effect_from_area(area: AreaEffect) -> HallucinatoryTerrainEffect:
    return HallucinatoryTerrainEffect(
        caster_id=area.source_id,
        spell_save_dc=int(area.meta.get("spell_save_dc", 15)),
        location_id=str(area.meta.get("location_id", "")),
        real_terrain=str(area.meta.get("real_terrain", "open_field")),
        illusory_preset=str(area.meta.get("illusory_preset", "swamp")),
        cells=[(t.x, t.y) for t in area.tiles],
        rounds_left=int(area.meta.get("rounds_left", 1)),
        disbelieved_by=list(area.meta.get("disbelieved_by", [])),
        tactile_obvious=bool(area.meta.get("tactile_obvious", False)),
    )


def resolve_hallucinatory_terrain_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Combat casting is rejected (10-minute casting time, SRD 5.2 p. 105 & p. 139)."""
    del session, caster, ability, aim
    raise ValueError(
        "Hallucinatory Terrain has a 10-minute casting time and cannot be cast during combat "
        "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
    )


def resolve_hallucinatory_terrain_study(
    session: GameSession,
    examiner: Unit,
    _ability: Any = None,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    dice: Any | None = None,
) -> bool:
    """Study action: INT (Investigation) check vs caster's spell save DC to discern illusion."""
    del aim
    if not examiner.action_available:
        raise ValueError("Examining Hallucinatory Terrain requires the Study action.")
    areas = _active_hallucinatory_areas(session)
    if not areas:
        raise ValueError("There is no active Hallucinatory Terrain to examine.")
    _src, area = areas[0]
    session._consume_action(examiner, magic=False)
    dc = int(area.meta.get("spell_save_dc", 15))
    roller = dice if dice is not None else Dice(session.rng)
    prof = examiner.proficiency_bonus if "investigation" in getattr(examiner, "skills", []) else 0
    total = roller.roll(1, 20) + ability_modifier(examiner.intelligence) + prof
    succeeded = total >= dc
    disbelieved: list[str] = area.meta.setdefault("disbelieved_by", [])
    if succeeded and examiner.id not in disbelieved:
        disbelieved.append(examiner.id)
    session._push_log(
        "check",
        actor=examiner.name,
        attack_name="Study (Hallucinatory Terrain)",
        text=(
            f"{examiner.name} {'discerns' if succeeded else 'does not see through'} "
            f"Hallucinatory Terrain (Investigation {total} vs DC {dc})."
        ),
    )
    return succeeded


def _sync_study_presence(session: GameSession) -> None:
    """Mark living combat units with `hallucinatory_terrain_present` while an illusion is active."""
    active = bool(_active_hallucinatory_areas(session))
    for unit in session.units.values():
        if unit.controller == "scenery":
            continue
        if active and not unit.dead:
            unit.spell_modifiers["hallucinatory_terrain_present"] = {"active": True}
        else:
            unit.spell_modifiers.pop("hallucinatory_terrain_present", None)


def on_turn_start(session: GameSession, _unit: Unit) -> None:
    """Keep Study Illusory Terrain follow-up surfaced while Hallucinatory Terrain is active."""
    _sync_study_presence(session)


def on_unit_moved(session: GameSession, unit: Unit) -> None:
    """Physical interaction: entering tactile-obvious illusory terrain reveals it to `unit`."""
    _sync_study_presence(session)
    if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
        return
    u_cells = set(unit.occupied_cells())
    for _src, area in _active_hallucinatory_areas(session):
        if not area.meta.get("tactile_obvious"):
            continue
        area_cells = {(t.x, t.y) for t in area.tiles}
        if u_cells & area_cells:
            disbelieved: list[str] = area.meta.setdefault("disbelieved_by", [])
            if unit.id not in disbelieved:
                disbelieved.append(unit.id)
                session._push_log(
                    "check",
                    actor=unit.name,
                    attack_name="Hallucinatory Terrain",
                    text=(
                        f"{unit.name} feels the unchanged physical terrain underfoot and "
                        f"immediately notices the Hallucinatory Terrain illusion."
                    ),
                )


def observer_perception_in_combat(session: GameSession, observer: Unit) -> dict[str, Any] | None:
    """Return observer-specific perception for the active Hallucinatory Terrain overlay, if any."""
    areas = _active_hallucinatory_areas(session)
    if not areas:
        return None
    return perceived_terrain_for(_effect_from_area(areas[0][1]), observer)


def dispel_hallucinatory_terrain(session: GameSession, location_id: str | None = None) -> int:
    """Dispel active Hallucinatory Terrain overlays (restores normal perception for all)."""
    removed = 0
    for unit in session.units.values():
        kept: list[AreaEffect] = []
        for area in unit.area_effects:
            if area.ability_id == HALLUCINATORY_TERRAIN_ID and (
                location_id is None or area.meta.get("location_id") == location_id
            ):
                removed += 1
            else:
                kept.append(area)
        unit.area_effects = kept
    if removed:
        _sync_study_presence(session)
        session._refresh_area_projection()
    return removed


def _resolve_study_action(
    session: GameSession,
    examiner: Unit,
    ability: Any = None,
    targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    resolve_hallucinatory_terrain_study(session, examiner, ability, targets, aim=aim)
    return session.to_state()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{HALLUCINATORY_TERRAIN_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == HALLUCINATORY_TERRAIN_ID,
        resolve=resolve_hallucinatory_terrain_combat,
        group="c5_l4_l6",
        catalog_ids=(HALLUCINATORY_TERRAIN_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{HALLUCINATORY_TERRAIN_STUDY_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == HALLUCINATORY_TERRAIN_STUDY_ID,
        resolve=_resolve_study_action,
        group="c5_l4_l6",
        catalog_ids=(HALLUCINATORY_TERRAIN_STUDY_ID,),
    ),
)
