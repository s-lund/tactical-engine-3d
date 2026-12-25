"""Exploration consumer and single-clock bridge for Hallucinatory Terrain (TKT-74).

Grounded in:
  - Spell Descriptions -> Hallucinatory Terrain, rules/SRD_CC_v5.2.pdf, p. 139
  - Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105 (10-minute cast)
  - Illusion precedent in docs/c2-combat-spells.md (explicit backend presets,
    never alters physical terrain, objects, or collision).
"""
from __future__ import annotations

from typing import Any

from models import AreaEffect, Unit, Vec2, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.hallucinatory_terrain import (
    HALLUCINATORY_TERRAIN_CAST_ROUNDS,
    HALLUCINATORY_TERRAIN_DURATION_ROUNDS,
    HALLUCINATORY_TERRAIN_ID,
    HALLUCINATORY_TERRAIN_PRESETS,
    HallucinatoryTerrainEffect,
    validate_hallucinatory_terrain_inputs,
)

_EQUIP_KEY = "hallucinatory_terrain"
_PENDING_KEY = "hallucinatory_terrain_pending"


def _caster_knows_spell(caster: Unit) -> bool:
    if HALLUCINATORY_TERRAIN_ID in caster.granted_abilities:
        return True
    sel = caster.spell_selection
    return sel is not None and HALLUCINATORY_TERRAIN_ID in (sel.prepared or [])


def cast_hallucinatory_terrain_in_world(
    caster: Unit,
    *,
    location_id: str,
    real_terrain: str,
    illusory_preset: str,
    cells: list[tuple[int, int]] | None = None,
    slot_level: int | None = None,
    clock_advance_cb: Any = None,
) -> HallucinatoryTerrainEffect:
    """Cast Hallucinatory Terrain (10 min, 24h duration) in exploration atomically."""
    if caster.hp <= 0 or caster.dead:
        raise ValueError("A downed or dead character cannot cast Hallucinatory Terrain.")
    if not _caster_knows_spell(caster):
        raise ValueError(f"{caster.name} does not have Hallucinatory Terrain prepared.")
    real, preset, obvious = validate_hallucinatory_terrain_inputs(real_terrain, illusory_preset)
    ranks = available_l4_l6_ranks(caster, 4)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 4+ spell slot available.")
    chosen_rank = int(slot_level) if slot_level is not None else ranks[0]
    if chosen_rank < 4 or chosen_rank not in ranks:
        raise ValueError(f"Spell slot level {chosen_rank} is not available.")

    spend_l4_l6_slot(caster, chosen_rank)
    if callable(clock_advance_cb):
        clock_advance_cb(HALLUCINATORY_TERRAIN_CAST_ROUNDS)
    return HallucinatoryTerrainEffect(
        caster_id=caster.id,
        spell_save_dc=unit_spell_save_dc(caster, HALLUCINATORY_TERRAIN_ID),
        location_id=location_id,
        real_terrain=real,
        illusory_preset=preset,
        cells=list(cells or [(4, 4), (5, 4), (4, 5), (5, 5)]),
        rounds_left=HALLUCINATORY_TERRAIN_DURATION_ROUNDS,
        disbelieved_by=[caster.id],
        tactile_obvious=obvious,
    )


def tick_hallucinatory_terrain_clock(
    effect: HallucinatoryTerrainEffect | None,
    elapsed_rounds: int,
) -> HallucinatoryTerrainEffect | None:
    """Advance the single backend clock; return None once 24 hours (14400 rounds) elapse."""
    if effect is None:
        return None
    effect.rounds_left = max(0, effect.rounds_left - max(0, int(elapsed_rounds)))
    return None if effect.rounds_left <= 0 else effect


def project_hallucinatory_terrain_to_combat(
    caster: Unit,
    effect: HallucinatoryTerrainEffect,
    *,
    units: Any = None,
) -> AreaEffect:
    """Project an active 24h exploration illusion into a combat arena (non-colliding)."""
    if effect.rounds_left <= 0:
        raise ValueError("Hallucinatory Terrain has expired.")
    tiles = [Vec2(x=x, y=y) for x, y in effect.cells]
    origin = tiles[0] if tiles else Vec2(x=caster.position.x, y=caster.position.y)
    area = AreaEffect(
        id=f"{HALLUCINATORY_TERRAIN_ID}:{effect.location_id}:{effect.caster_id}",
        ability_id=HALLUCINATORY_TERRAIN_ID,
        source_id=effect.caster_id,
        slot_level=4,
        origin=origin,
        tiles=tiles,
        meta={
            "non_concentration": True,
            "spell_save_dc": effect.spell_save_dc,
            "location_id": effect.location_id,
            "real_terrain": effect.real_terrain,
            "illusory_preset": effect.illusory_preset,
            "rounds_left": effect.rounds_left,
            "disbelieved_by": list(effect.disbelieved_by),
            "tactile_obvious": effect.tactile_obvious,
            "alters_collision": False,
        },
    )
    caster.area_effects = [
        a for a in caster.area_effects if a.ability_id != HALLUCINATORY_TERRAIN_ID
    ] + [area]
    if units is not None:
        for u in units:
            if u.controller != "scenery" and not u.dead:
                u.spell_modifiers["hallucinatory_terrain_present"] = {"active": True}
    return area


def _persisted_store(session: Any) -> dict[str, dict[str, Any]]:
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        return {}
    store = eq.get(_EQUIP_KEY)
    if not isinstance(store, dict):
        store = {}
        eq[_EQUIP_KEY] = store
    return store


def persisted_effects(session: Any) -> dict[str, HallucinatoryTerrainEffect]:
    """Load all active persisted Hallucinatory Terrain effects from `session.equipment_state`."""
    eq = getattr(session, "equipment_state", None)
    raw = eq.get(_EQUIP_KEY) if isinstance(eq, dict) else None
    if not isinstance(raw, dict):
        return {}
    out: dict[str, HallucinatoryTerrainEffect] = {}
    for loc_id, item in raw.items():
        if isinstance(item, dict):
            eff = HallucinatoryTerrainEffect.from_dict(item)
            if eff.rounds_left > 0:
                out[str(loc_id)] = eff
    return out


def _world_location_id(session: Any) -> str:
    return str(getattr(session, "location_id", "") or getattr(session, "location", "") or "wilds")


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Auto-discovery world utility actions for Hallucinatory Terrain (`verb='utility_spell'`)."""
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    rows: list[WorldActionView] = []
    if isinstance(pending, dict) and pending.get("caster_id") in units:
        cid = str(pending["caster_id"])
        caster = units[cid]
        for preset_id, meta in HALLUCINATORY_TERRAIN_PRESETS.items():
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{HALLUCINATORY_TERRAIN_ID}:{cid}:cast:{preset_id}",
                    label=f"Hallucinatory Terrain ({caster.name}): {meta['label']}",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{HALLUCINATORY_TERRAIN_ID}:{cid}:cancel",
                label="Cancel Hallucinatory Terrain",
                verb="utility_spell",
                enabled=True,
            )
        )
        return rows

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _caster_knows_spell(unit):
            continue
        ranks = available_l4_l6_ranks(unit, 4)
        enabled = bool(ranks)
        reason = None if enabled else "Requires a level 4+ spell slot."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{HALLUCINATORY_TERRAIN_ID}:{unit.id}:open",
                label=f"Cast Hallucinatory Terrain ({unit.name}, 10 min, 24h)",
                verb="utility_spell",
                enabled=enabled,
                reason=reason,
            )
        )
    return rows


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit | None,
    target: Unit | None,
    units: dict[str, Unit],
) -> bool:
    """Handle `spell-w5:hallucinatory_terrain:<caster_id>[:open|cancel|cast:<preset>]`."""
    del target, units
    if spell_id != HALLUCINATORY_TERRAIN_ID or caster is None:
        return False
    parts = action_id.split(":")
    sub = parts[3] if len(parts) >= 4 else "cast"
    eq = getattr(session, "equipment_state", None)

    if sub == "open":
        if not available_l4_l6_ranks(caster, 4):
            raise ValueError(f"{caster.name} has no level 4+ spell slot available.")
        if isinstance(eq, dict):
            eq[_PENDING_KEY] = {"caster_id": caster.id}
        return True

    if sub == "cancel":
        if isinstance(eq, dict):
            eq.pop(_PENDING_KEY, None)
        return True

    preset = parts[4] if sub == "cast" and len(parts) >= 5 else "swamp"
    loc_id = _world_location_id(session)
    real_terrain = str(getattr(session, "natural_terrain", "open_field") or "open_field")

    def _advance(rounds: int) -> None:
        if hasattr(session, "elapsed_rounds"):
            session.elapsed_rounds = int(session.elapsed_rounds) + int(rounds)

    effect = cast_hallucinatory_terrain_in_world(
        caster,
        location_id=loc_id,
        real_terrain=real_terrain,
        illusory_preset=preset,
        clock_advance_cb=_advance,
    )
    if isinstance(eq, dict):
        eq.pop(_PENDING_KEY, None)
        _persisted_store(session)[loc_id] = effect.to_dict()
    if hasattr(session, "_note_learned"):
        label = HALLUCINATORY_TERRAIN_PRESETS[effect.illusory_preset]["label"]
        session._note_learned(
            f"{caster.name} casts Hallucinatory Terrain ({label}, 24 hours) at {session.ir.location(loc_id).name}."
        )
    return True


def tick_effects(session: Any, rounds: int) -> None:
    """Auto-discovery world clock hook reading persisted `session.equipment_state`."""
    eq = getattr(session, "equipment_state", None)
    if isinstance(eq, dict) and isinstance(eq.get(_EQUIP_KEY), dict):
        store = eq[_EQUIP_KEY]
        expired_keys: list[str] = []
        for loc_id, raw_item in list(store.items()):
            if not isinstance(raw_item, dict):
                expired_keys.append(loc_id)
                continue
            eff = HallucinatoryTerrainEffect.from_dict(raw_item)
            nxt = tick_hallucinatory_terrain_clock(eff, rounds)
            if nxt is None:
                expired_keys.append(loc_id)
            else:
                store[loc_id] = nxt.to_dict()
        for loc_id in expired_keys:
            store.pop(loc_id, None)
    # Also support legacy in-memory dict if used by direct helper tests.
    raw = getattr(session, "hallucinatory_terrain_effects", None)
    if isinstance(raw, dict):
        expired = []
        for loc_id, effect in raw.items():
            nxt = tick_hallucinatory_terrain_clock(effect, rounds)
            if nxt is None:
                expired.append(loc_id)
        for loc_id in expired:
            raw.pop(loc_id, None)
