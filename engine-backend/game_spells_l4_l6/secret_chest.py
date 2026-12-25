"""Secret Chest (Level 4 Conjuration, Wizard) — 1-Action combat resolver & follow-ups (TKT-147).

Canonical source: Spell Descriptions -> Secret Chest (p. 160),
rules/SRD_CC_v5.2.pdf (SRD 5.2); adaptation contracts A1 + A4 in
docs/c5-l4-l6-spell-adaptations.md; attribution in repo-root NOTICE.

- Casting Secret Chest (Action, L4+ slot): validates linked 5,000+ GP chest and
  intact 50+ GP Tiny replica, hides the chest on the Ethereal Plane, and strands
  any previously ethereal chest on recast without duplicating items.
- Recall Secret Chest (Magic action, 0 slots): touches intact Tiny replica to
  materialize the hidden chest in an unoccupied ground space within 5 feet.
- Dismiss Secret Chest (Magic action, 0 slots): touches the recalled chest
  (within 5 feet) and intact Tiny replica to return it to the Ethereal Plane.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, ImpactSpec, Unit, Vec2
from srd.spells_l4_l6.secret_chest import (
    CHEST_MIN_GP,
    DISMISS_ACTION_ID,
    MAX_CAPACITY_CUBIC_FEET,
    RECALL_ACTION_ID,
    REPLICA_MIN_GP,
    SPELL_ID,
    ChestComponentPair,
    validate_components,
)


def _chebyshev_to_unit(unit: Unit, x: int, y: int) -> int:
    return min(max(abs(cx - x), abs(cy - y)) for cx, cy in unit.occupied_cells())


def _clock_round(session: Any) -> int:
    return int(getattr(session, "campaign_round_origin", 0)) + max(
        0, int(getattr(session, "round_number", 1)) - 1
    )


def _load_components(caster: Unit) -> ChestComponentPair:
    raw = caster.spell_modifiers.get("secret_chest_components")
    if not isinstance(raw, dict):
        raise ValueError(
            f"Secret Chest requires a linked {CHEST_MIN_GP:,}+ GP chest and "
            f"{REPLICA_MIN_GP}+ GP Tiny replica."
        )
    pair = ChestComponentPair(
        chest_id=str(raw.get("chest_id", "")),
        chest_gp=int(raw.get("chest_gp", 0)),
        replica_id=str(raw.get("replica_id", "")),
        replica_gp=int(raw.get("replica_gp", 0)),
        linked=bool(raw.get("linked", False)),
        replica_intact=bool(raw.get("replica_intact", False)),
    )
    validate_components(pair)
    return pair


def _occupied_cells(session: Any) -> set[tuple[int, int]]:
    occupied: set[tuple[int, int]] = set(getattr(session, "void_tiles", set()) or ())
    for unit in session.units.values():
        if unit.dead or unit.hp <= 0:
            continue
        occupied.update(unit.occupied_cells())
    return occupied


def _recall_spaces(session: Any, caster: Unit) -> list[tuple[int, int]]:
    """Unoccupied walkable ground spaces within 5 feet (Chebyshev <= 1) of `caster`."""
    occupied = _occupied_cells(session)
    caster_cells = set(caster.occupied_cells())
    candidates: set[tuple[int, int]] = set()
    for cx, cy in caster_cells:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                tx, ty = cx + dx, cy + dy
                if (tx, ty) in caster_cells:
                    continue
                if not session.grid.in_bounds(tx, ty):
                    continue
                if (tx, ty) in occupied:
                    continue
                if hasattr(session.grid, "is_walkable") and not session.grid.is_walkable(tx, ty, occupied):
                    continue
                candidates.add((tx, ty))
    return sorted(candidates)


def recall_block_reason(session: Any, caster: Unit) -> str | None:
    """Return English reason if Recall Secret Chest cannot be used right now."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active") or chest.get("state") != "ethereal":
        return "No Secret Chest is currently hidden on the Ethereal Plane."
    if not chest.get("replica_intact", False):
        return "The Tiny replica chest is destroyed; the chest cannot be recalled."
    if not _recall_spaces(session, caster):
        return "No unoccupied ground space within 5 feet to recall Secret Chest."
    return None


def dismiss_block_reason(session: Any, caster: Unit) -> str | None:
    """Return English reason if Dismiss Secret Chest cannot be used right now."""
    del session
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active") or chest.get("state") != "recalled":
        return "Secret Chest is not currently recalled beside you."
    if not chest.get("replica_intact", False):
        return "The Tiny replica chest is destroyed."
    spot = chest.get("arena_spot")
    if isinstance(spot, list) and len(spot) == 2:
        if _chebyshev_to_unit(caster, int(spot[0]), int(spot[1])) > 1:
            return "Move within 5 feet of your Secret Chest to touch and return it."
    return None


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    if ability.id != RECALL_ACTION_ID:
        return None
    if recall_block_reason(session, caster) is not None:
        return []
    return _recall_spaces(session, caster)


def area_preview(
    session: Any, caster: Unit, ability: Any, aim: Any
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    del session, caster
    if ability.id != RECALL_ACTION_ID or aim is None:
        return None
    return ([(int(aim.x), int(aim.y))], [])


def resolve_secret_chest(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Secret Chest in tactical combat (Action, L4+ slot, Touch, SRD 5.2 p. 160)."""
    del targets, aim
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")
    pair = _load_components(caster)

    # Atomic spend after component & action checks pass.
    session._spend_l4_l6_cast(caster, ability)

    prev = caster.spell_modifiers.get(SPELL_ID)
    carried_items: list[dict[str, Any]] = []
    carried_vol = 0.0
    if isinstance(prev, dict):
        if prev.get("state") == "ethereal" and prev.get("active"):
            # SRD p. 160: recasting ends the previous spell; ethereal chest remains stranded.
            stranded = caster.spell_modifiers.setdefault("secret_chest_stranded", [])
            stranded.append(
                {
                    "chest_id": prev.get("chest_id"),
                    "items": list(prev.get("items", [])),
                    "reason": "recast",
                }
            )
        elif prev.get("state") in {"recalled", "ended_material"} and prev.get("chest_id") == pair.chest_id:
            carried_items = list(prev.get("items", []))
            carried_vol = float(prev.get("volume_cubic_feet", 0.0))

    now = _clock_round(session)
    caster.spell_modifiers[SPELL_ID] = {
        "active": True,
        "state": "ethereal",
        "caster_id": caster.id,
        "chest_id": pair.chest_id,
        "replica_id": pair.replica_id,
        "replica_intact": True,
        "cast_round": now,
        "last_day_checked": 0,
        "volume_cubic_feet": carried_vol,
        "max_capacity_cubic_feet": MAX_CAPACITY_CUBIC_FEET,
        "items": carried_items,
        "location": str(getattr(session, "recall_location", "") or getattr(session, "arena_encounter_id", "") or "arena"),
    }
    session._disarm()
    session.show_deployment_zone = False
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Secret Chest",
        text=(
            f"{caster.name} casts Secret Chest, hiding the linked chest "
            f"({len(carried_items)} item(s)) on the Ethereal Plane."
        ),
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset=SPELL_ID, origin=origin, target=origin),
    )
    return session.to_state()


def resolve_secret_chest_recall(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Magic action: recall hidden Secret Chest to an unoccupied ground space within 5 ft."""
    del targets
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")
    if reason := recall_block_reason(session, caster):
        raise ValueError(reason)
    legal = _recall_spaces(session, caster)
    if aim is None:
        raise ValueError("Choose an unoccupied ground space within 5 feet for Secret Chest.")
    spot = (int(aim.x), int(aim.y))
    if spot not in legal:
        raise ValueError("Secret Chest must appear in an unoccupied ground space within 5 feet.")

    session._consume_action(caster, magic=True)
    chest = caster.spell_modifiers[SPELL_ID]
    chest["state"] = "recalled"
    chest["arena_spot"] = [spot[0], spot[1]]
    session._disarm()
    session.show_deployment_zone = False
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    target_vec = Vec2(x=spot[0], y=spot[1])
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Secret Chest",
        text=f"{caster.name} touches the Tiny replica and recalls Secret Chest to ({spot[0]}, {spot[1]}).",
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        target_ids=[caster.id],
        impact=ImpactSpec(
            style="buff",
            asset=SPELL_ID,
            origin=origin,
            target=target_vec,
            tiles=[target_vec],
        ),
    )
    return session.to_state()


def resolve_secret_chest_dismiss(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Magic action: touch recalled chest and intact replica to return it to the Ethereal Plane."""
    del targets, aim
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")
    if reason := dismiss_block_reason(session, caster):
        raise ValueError(reason)

    session._consume_action(caster, magic=True)
    chest = caster.spell_modifiers[SPELL_ID]
    chest["state"] = "ethereal"
    chest.pop("arena_spot", None)
    session._disarm()
    session.show_deployment_zone = False
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Secret Chest",
        text=f"{caster.name} touches the chest and Tiny replica, returning Secret Chest to the Ethereal Plane.",
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset=SPELL_ID, origin=origin, target=origin),
    )
    return session.to_state()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_secret_chest,
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{RECALL_ACTION_ID}",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=(RECALL_ACTION_ID,),
        match=lambda ability: ability.id == RECALL_ACTION_ID,
        resolve=resolve_secret_chest_recall,
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{DISMISS_ACTION_ID}",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=(DISMISS_ACTION_ID,),
        match=lambda ability: ability.id == DISMISS_ACTION_ID,
        resolve=resolve_secret_chest_dismiss,
    ),
)
