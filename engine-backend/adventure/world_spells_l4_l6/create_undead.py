"""Exploration consumer and single-clock persistence for Create Undead (TKT-99).

Grounded in:
  - Spell Descriptions -> Create Undead, rules/SRD_CC_v5.2.pdf, p. 121
  - Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105 (1-minute cast)
  - Adaptation contract A4 (150 GP black onyx stone per corpse)
  - Persists controlled Ghouls (`create_undead_minions`) and consumed corpse IDs
    (`create_undead_used_corpses`) in `session.equipment_state` across
    `WorldSnapshot` reload so ownership survives and corpses cannot be reused.
"""
from __future__ import annotations

from typing import Any

from models import Unit, Vec3, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.c5_warlock import (
    consume_warlock_free_cast,
    mystic_arcanum_l6,
    warlock_free_cast_available,
)
from srd.spells_l4_l6.create_undead import (
    CREATE_UNDEAD_CAST_ROUNDS,
    CREATE_UNDEAD_CONTROL_ROUNDS,
    CREATE_UNDEAD_ID,
    CREATE_UNDEAD_ONYX_COST_GP,
    CorpseCandidate,
    build_ghoul_unit,
    create_undead_target_limit,
    validate_create_undead_cast,
)

CREATE_UNDEAD_MINIONS_KEY = "create_undead_minions"
CREATE_UNDEAD_USED_CORPSES_KEY = "create_undead_used_corpses"
CREATE_UNDEAD_ONYX_KEY = "create_undead_onyx_stones"


def _caster_knows_create_undead(caster: Unit) -> bool:
    if CREATE_UNDEAD_ID in (caster.granted_abilities or ()):
        return True
    if getattr(caster, "class_level", 0) >= 11 and mystic_arcanum_l6(caster) == CREATE_UNDEAD_ID:
        return True
    sel = caster.spell_selection
    if sel is None:
        return False
    # Create Undead is NOT a Ritual; Wizards must have it prepared (unprepared spellbook alone is insufficient).
    return CREATE_UNDEAD_ID in (sel.prepared or ())


def _available_cast_rank(caster: Unit) -> int | None:
    """Return lowest available L6+ slot rank, or 6 when Warlock Mystic Arcanum (L6) is ready."""
    if warlock_free_cast_available(caster, CREATE_UNDEAD_ID):
        return 6
    ranks = available_l4_l6_ranks(caster, 6)
    return ranks[0] if ranks else None


def _spend_cast_resource(caster: Unit) -> int:
    """Spend Warlock Mystic Arcanum (L6) if available, otherwise lowest L6+ spell slot."""
    if consume_warlock_free_cast(caster, CREATE_UNDEAD_ID):
        return 6
    ranks = available_l4_l6_ranks(caster, 6)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 6+ spell slot or Mystic Arcanum use available.")
    spend_l4_l6_slot(caster, ranks[0])
    return ranks[0]


def _is_night(session: Any) -> bool:
    if hasattr(session, "is_night"):
        return bool(session.is_night)
    return bool(session.equipment_state.get("is_night", True))


def _onyx_stone_count(session: Any) -> int:
    inv = getattr(session, "inventory", None) or {}
    from_inv = int(inv.get("black_onyx_stone", 0) or 0) if isinstance(inv, dict) else 0
    eq = getattr(session, "equipment_state", None) or {}
    from_eq = int(eq.get(CREATE_UNDEAD_ONYX_KEY, 0) or 0) if isinstance(eq, dict) else 0
    return max(0, from_inv + from_eq)


def _available_gp(session: Any) -> int:
    return int(getattr(session, "currency", 0) or 0) // 10


def _has_onyx_components(session: Any, corpse_count: int) -> bool:
    """SRD 5.2 p. 121: one non-consumed 150+ GP black onyx stone per corpse."""
    missing_stones = max(0, int(corpse_count) - _onyx_stone_count(session))
    if missing_stones == 0:
        return True
    needed_gp = missing_stones * CREATE_UNDEAD_ONYX_COST_GP
    if hasattr(session, "_w5_gp_afford"):
        ok, _reason, _label = session._w5_gp_afford(needed_gp, "black onyx stone")
        return bool(ok)
    return _available_gp(session) >= needed_gp


def _elapse_cast_time(session: Any) -> None:
    if hasattr(session, "_elapse"):
        session._elapse(CREATE_UNDEAD_CAST_ROUNDS)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds += CREATE_UNDEAD_CAST_ROUNDS


def _session_corpses(session: Any) -> list[CorpseCandidate]:
    custom = getattr(session, "create_undead_corpses", None)
    if isinstance(custom, list):
        return custom
    return [
        CorpseCandidate("corpse_1", "humanoid", "medium"),
        CorpseCandidate("corpse_2", "humanoid", "small"),
        CorpseCandidate("corpse_3", "humanoid", "medium"),
    ]


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Expose Create Undead animate & reassert actions (`verb='utility_spell'`) in WorldSession."""
    unit_list = list(units.values()) if isinstance(units, dict) else list(units)
    used = set(session.equipment_state.get(CREATE_UNDEAD_USED_CORPSES_KEY, []) or ())
    fresh_corpses = [c for c in _session_corpses(session) if c.corpse_id not in used]
    minions = session.equipment_state.get(CREATE_UNDEAD_MINIONS_KEY, [])
    night = _is_night(session)
    rows: list[WorldActionView] = []
    for caster in unit_list:
        if caster.hp <= 0 or caster.dead or not _caster_knows_create_undead(caster):
            continue
        has_slot = _available_cast_rank(caster) is not None
        if fresh_corpses:
            count = min(3, len(fresh_corpses))
            has_onyx = _has_onyx_components(session, count)
            enabled = has_slot and night and has_onyx
            reason = None
            if not night:
                reason = "Create Undead can only be cast at night."
            elif not has_slot:
                reason = "No level 6+ spell slots or Mystic Arcanum remaining."
            elif not has_onyx:
                reason = f"Requires {count} black onyx stone(s) worth 150+ GP each ({count * CREATE_UNDEAD_ONYX_COST_GP} GP)."
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{CREATE_UNDEAD_ID}:{caster.id}:animate:{count}",
                    label=f"Cast Create Undead: Animate {count} Ghoul(s) ({caster.name}, {count * CREATE_UNDEAD_ONYX_COST_GP} GP onyx focus)",
                    verb="utility_spell",
                    enabled=enabled,
                    reason=reason,
                )
            )
        owned = [
            m
            for m in (minions if isinstance(minions, list) else [])
            if isinstance(m, dict) and m.get("owner_id") == caster.id and m.get("controlled")
        ]
        if owned:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{CREATE_UNDEAD_ID}:{caster.id}:reassert",
                    label=f"Cast Create Undead: Reassert Control over {min(3, len(owned))} Ghoul(s) ({caster.name})",
                    verb="utility_spell",
                    enabled=has_slot and night,
                    reason=None if (has_slot and night) else ("Nighttime only." if not night else "No level 6+ slot or Mystic Arcanum."),
                )
            )
    return rows


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit | None,
    target: Unit | None = None,
    units: Any = None,
) -> bool:
    """Handle `spell-w5:create_undead:<caster_id>:<animate:<n>|reassert>` in WorldSession."""
    del target, units
    if spell_id != CREATE_UNDEAD_ID or caster is None:
        return False
    if not _caster_knows_create_undead(caster):
        raise ValueError(f"{caster.name} does not have Create Undead prepared.")
    parts = action_id.split(":")
    mode = parts[3] if len(parts) > 3 else ""
    slot_level = _available_cast_rank(caster)
    if slot_level is None:
        raise ValueError(f"{caster.name} has no level 6+ spell slot or Mystic Arcanum use available.")

    if mode == "animate":
        count = int(parts[4]) if len(parts) > 4 else 1
        used_list: list[str] = list(session.equipment_state.get(CREATE_UNDEAD_USED_CORPSES_KEY, []) or ())
        used_set = set(used_list)
        chosen = [c for c in _session_corpses(session) if c.corpse_id not in used_set][:count]
        if len(chosen) < count:
            raise ValueError("Not enough unused eligible Humanoid corpses available.")
        onyx_count = _onyx_stone_count(session)
        avail_gp = _available_gp(session)
        if hasattr(session, "_w5_gp_afford"):
            missing_stones = max(0, len(chosen) - onyx_count)
            needed_gp = missing_stones * CREATE_UNDEAD_ONYX_COST_GP
            if needed_gp > 0:
                ok, reason, _label = session._w5_gp_afford(needed_gp, "black onyx stone")
                if not ok:
                    raise ValueError(reason or "Insufficient black onyx stone focus.")
                avail_gp = max(avail_gp, needed_gp)
        validate_create_undead_cast(
            chosen,
            is_night=_is_night(session),
            slot_level=slot_level,
            available_gp=avail_gp,
            onyx_stones=onyx_count,
            used_corpse_ids=used_set,
        )
        # SRD 5.2 p. 121: M (one 150+ GP black onyx stone for each corpse) — NOT consumed!
        _spend_cast_resource(caster)
        _elapse_cast_time(session)
        minions: list[dict[str, Any]] = list(session.equipment_state.get(CREATE_UNDEAD_MINIONS_KEY, []) or ())
        for c in chosen:
            used_list.append(c.corpse_id)
            minions.append({
                "id": f"ghoul:{c.corpse_id}",
                "owner_id": caster.id,
                "source_corpse_id": c.corpse_id,
                "control_rounds_left": CREATE_UNDEAD_CONTROL_ROUNDS,
                "controlled": True,
            })
        session.equipment_state[CREATE_UNDEAD_USED_CORPSES_KEY] = used_list
        session.equipment_state[CREATE_UNDEAD_MINIONS_KEY] = minions
        msg = (
            f"{caster.name} casts Create Undead (1 min, {len(chosen)} black onyx stone focus), "
            f"raising {len(chosen)} Ghoul(s) for 24 hours."
        )
        if hasattr(session, "_note_learned"):
            session._note_learned(msg)
        elif hasattr(session, "log") and isinstance(session.log, list):
            session.log.append(msg)
        return True

    if mode == "reassert":
        if not _is_night(session):
            raise ValueError("Create Undead can only be cast at night.")
        minions = list(session.equipment_state.get(CREATE_UNDEAD_MINIONS_KEY, []) or ())
        limit = create_undead_target_limit(slot_level, "ghoul")
        eligible_indices = [
            idx
            for idx, m in enumerate(minions)
            if isinstance(m, dict) and m.get("owner_id") == caster.id and m.get("controlled")
        ][:limit]
        if not eligible_indices:
            raise ValueError("No controlled Ghouls to reassert control over.")
        _spend_cast_resource(caster)
        _elapse_cast_time(session)
        for idx in eligible_indices:
            minions[idx]["control_rounds_left"] = CREATE_UNDEAD_CONTROL_ROUNDS
        session.equipment_state[CREATE_UNDEAD_MINIONS_KEY] = minions
        msg = f"{caster.name} casts Create Undead to reassert control over {len(eligible_indices)} Ghoul(s) for 24 hours."
        if hasattr(session, "_note_learned"):
            session._note_learned(msg)
        elif hasattr(session, "log") and isinstance(session.log, list):
            session.log.append(msg)
        return True

    raise ValueError(f"Unknown Create Undead world action: {action_id!r}")


def tick_effects(session: Any, rounds: int) -> None:
    """Advance the single 24-hour control clock; expire control when rounds reach 0."""
    minions = session.equipment_state.get(CREATE_UNDEAD_MINIONS_KEY)
    if not isinstance(minions, list) or not minions:
        return
    for m in minions:
        if not isinstance(m, dict) or not m.get("controlled"):
            continue
        rem = max(0, int(m.get("control_rounds_left", 0)) - max(0, int(rounds)))
        m["control_rounds_left"] = rem
        if rem <= 0:
            m["controlled"] = False


def _pick_ghoul_spawn_pos(combat_session: Any, owner: Unit, fallback_idx: int) -> Vec3:
    occupied = {
        cell
        for u in combat_session.units.values()
        if not u.dead and u.hp > 0
        for cell in u.occupied_cells()
    } | set(getattr(combat_session, "void_tiles", set()) or ())
    ox, oy = owner.position.x, owner.position.y
    for radius in range(1, 5):
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                cx, cy = ox + dx, oy + dy
                if combat_session.grid.in_bounds(cx, cy) and combat_session.grid.is_walkable(cx, cy, occupied):
                    return Vec3(x=cx, y=cy, z=0)
    return Vec3(x=min(combat_session.grid.width - 1, ox + 1 + fallback_idx), y=oy, z=0)


def carry_create_undead_to_combat(
    world_session: Any,
    combat_session: Any,
    owner_id: str | None = None,
) -> list[Unit]:
    """Spawn persisted controlled Ghouls into combat using the pinned SRD `_GHOUL` stat block."""
    minions = world_session.equipment_state.get(CREATE_UNDEAD_MINIONS_KEY, [])
    if not isinstance(minions, list) or not minions:
        return []
    owner_ids: list[str]
    if owner_id is not None:
        owner_ids = [owner_id]
    else:
        seen_owners: list[str] = []
        for m in minions:
            if isinstance(m, dict) and m.get("controlled"):
                oid = str(m.get("owner_id", "") or "")
                if oid and oid not in seen_owners:
                    seen_owners.append(oid)
        owner_ids = seen_owners

    spawned: list[Unit] = []
    for oid in owner_ids:
        owner = combat_session.units.get(oid)
        if owner is None:
            continue
        minion_ids: list[str] = []
        for idx, m in enumerate(minions):
            if not isinstance(m, dict) or m.get("owner_id") != oid or not m.get("controlled"):
                continue
            rem = int(m.get("control_rounds_left", 0))
            if rem <= 0:
                continue
            ghoul_id = str(m["id"])
            if ghoul_id in combat_session.units:
                minion_ids.append(ghoul_id)
                continue
            pos = _pick_ghoul_spawn_pos(combat_session, owner, idx)
            ghoul = build_ghoul_unit(
                ghoul_id,
                owner,
                pos,
                source_corpse_id=str(m["source_corpse_id"]),
                control_rounds_left=rem,
            )
            combat_session.units[ghoul.id] = ghoul
            spawned.append(ghoul)
            minion_ids.append(ghoul.id)
        if minion_ids:
            owner.spell_modifiers["create_undead_minion_ids"] = {"ids": minion_ids}
    return spawned
