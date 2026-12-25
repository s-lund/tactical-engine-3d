"""WorldSession exploration consumer for Mass Suggestion (Level 6 Enchantment) — TKT-106.

Canonical source: Spell Descriptions -> Mass Suggestion (p. 148),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1, A2).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from models import Unit, Vec3, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.mass_suggestion import (
    MAX_TARGETS,
    SPELL_ID,
    SUGGESTION_PRESETS,
    can_hear,
    duration_rounds_for_slot,
    is_immune_to_charmed,
    shares_language,
    validate_suggestion_preset,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

MASS_SUGGESTION_STORE_KEY = "mass_suggestion"
MASS_SUGGESTION_PENDING_KEY = "mass_suggestion_pending"


def _unit_has_mass_suggestion(unit: Unit) -> bool:
    if SPELL_ID in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return bool(sel is not None and SPELL_ID in (sel.prepared or ()))


def _store(session: Any) -> dict[str, dict[str, Any]]:
    raw = session.equipment_state.get(MASS_SUGGESTION_STORE_KEY)
    if not isinstance(raw, dict):
        raw = {}
        session.equipment_state[MASS_SUGGESTION_STORE_KEY] = raw
    return raw


def _local_actors(session: Any) -> list[dict[str, Any]]:
    """Return live non-dead AdventureIR actors in the current location (up to MAX_TARGETS)."""
    ir = getattr(session, "ir", None)
    loc_id = getattr(session, "location_id", "")
    if ir is None or not loc_id:
        return []
    loc_actor_ids: set[str] = set()
    loc = ir.location(loc_id) if hasattr(ir, "location") else None
    if loc is not None:
        for ref in getattr(loc, "contains", ()) or ():
            if isinstance(ref, str) and ref.startswith("actor."):
                loc_actor_ids.add(ref)
    out: list[dict[str, Any]] = []
    for actor in getattr(ir, "actors", ()) or ():
        aid = getattr(actor, "id", "")
        if not aid or "dead" in aid.lower():
            continue
        if getattr(actor, "location", None) == loc_id or aid in loc_actor_ids:
            raw_langs = getattr(actor, "languages", None)
            out.append({
                "id": aid,
                "name": str(getattr(actor, "name", aid)),
                "creature_type": str(getattr(actor, "creature_type", "humanoid") or "humanoid"),
                "species_id": str(getattr(actor, "species_id", "") or ""),
                "wisdom": int(getattr(actor, "wisdom", 10) or 10),
                "languages": list(raw_langs) if raw_langs is not None else [],
                "conditions": list(getattr(actor, "conditions", ()) or ()),
                "condition_immunities": list(getattr(actor, "condition_immunities", ()) or ()),
                "save_advantages": list(getattr(actor, "save_advantages", ()) or ()),
            })
    return out[:MAX_TARGETS]


def cast_world_mass_suggestion(
    session: Any,
    caster: Unit,
    *,
    preset_id: str,
    recipients: list[dict[str, Any]] | None = None,
    slot_level: int | None = None,
) -> dict[str, dict[str, Any]]:
    """Cast Mass Suggestion in exploration against up to 12 local actors on the single world clock."""
    if not _unit_has_mass_suggestion(caster):
        raise ValueError(f"{caster.name} does not have Mass Suggestion prepared.")
    preset = validate_suggestion_preset(preset_id)
    targets = list(recipients) if recipients is not None else _local_actors(session)
    if not targets:
        raise ValueError("No eligible creatures are present here for Mass Suggestion.")
    if len(targets) > MAX_TARGETS:
        raise ValueError(f"Mass Suggestion can target at most {MAX_TARGETS} creatures.")

    ranks = available_l4_l6_ranks(caster, 6)
    if not ranks:
        raise ValueError("No level 6+ spell slots remaining.")
    if slot_level is None:
        chosen_rank = spend_l4_l6_slot(caster, 6)
    else:
        if slot_level not in ranks:
            raise ValueError(f"No level {slot_level} spell slot available.")
        cur = getattr(caster, f"spell_slots_{slot_level}", 0)
        setattr(caster, f"spell_slots_{slot_level}", cur - 1)
        chosen_rank = slot_level

    duration = duration_rounds_for_slot(chosen_rank)
    expires_round = int(getattr(session, "elapsed_rounds", 0)) + duration
    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(getattr(session, "rng", None))
    store = _store(session)
    results: dict[str, dict[str, Any]] = {}

    for rec in targets:
        rid = str(rec["id"])
        rname = str(rec.get("name", rid))
        if not can_hear(rec, caster):
            results[rid] = {"status": "unaffected", "reason": "deafened"}
            continue
        if not shares_language(caster, rec):
            results[rid] = {"status": "unaffected", "reason": "no_shared_language"}
            continue
        if is_immune_to_charmed(rec):
            results[rid] = {"status": "unaffected", "reason": "immune_charmed"}
            continue
        probe = Unit(
            id=rid,
            name=rname,
            kind="cultist",
            controller="ai",
            position=Vec3(x=0, y=0, z=0),
            creature_type=str(rec.get("creature_type", "humanoid") or "humanoid"),
            species_id=str(rec.get("species_id", "") or ""),
            wisdom=int(rec.get("wisdom", 10)),
            conditions=list(rec.get("conditions", ())),
            save_advantages=list(rec.get("save_advantages", ()) or ()),
        )
        save = resolve_save(
            dice,
            target=probe,
            score=probe.wisdom,
            dc=dc,
            ability="WIS",
            condition="charmed",
            source=caster,
            units=[caster, probe],
        )
        if save.success:
            results[rid] = {"status": "saved", "save_total": save.total, "dc": dc}
            continue
        entry = {
            "recipient_id": rid,
            "recipient_name": rname,
            "location_id": getattr(session, "location_id", ""),
            "caster_id": caster.id,
            "caster_controller": caster.controller,
            "suggestion_id": preset.id,
            "suggestion_text": preset.text,
            "slot_level": chosen_rank,
            "status": "active",
            "expires_round": expires_round,
            "completable_early": preset.completable_early,
        }
        store[rid] = entry
        results[rid] = dict(entry)

    charmed_count = sum(1 for r in results.values() if r.get("status") == "active")
    session._note_learned(
        f"{caster.name} casts Mass Suggestion (L{chosen_rank}, DC {dc}, \"{preset.label}\"): "
        f"{charmed_count}/{len(targets)} creature(s) Charmed."
    )
    return results


def complete_world_suggestion(session: Any, recipient_id: str) -> bool:
    """Mark an active world suggestion completed for `recipient_id` without affecting others."""
    raw = session.equipment_state.get(MASS_SUGGESTION_STORE_KEY)
    if not isinstance(raw, dict):
        return False
    entry = raw.get(recipient_id)
    if not isinstance(entry, dict) or entry.get("status") != "active":
        return False
    entry["status"] = "completed"
    return True


def break_world_suggestion_on_damage(session: Any, recipient_id: str, *, by_caster_or_ally: bool = True) -> bool:
    """Break a world suggestion for `recipient_id` when damaged by caster or caster's allies."""
    if not by_caster_or_ally:
        return False
    raw = session.equipment_state.get(MASS_SUGGESTION_STORE_KEY)
    if not isinstance(raw, dict):
        return False
    entry = raw.get(recipient_id)
    if not isinstance(entry, dict) or entry.get("status") != "active":
        return False
    entry["status"] = "broken_by_damage"
    return True


def carry_mass_suggestion_to_combat(world_session: Any, game_session: Any) -> int:
    """Project ONLY unfinished (`status == 'active'`) world suggestions into matching combat units."""
    raw = world_session.equipment_state.get(MASS_SUGGESTION_STORE_KEY)
    if not isinstance(raw, dict):
        return 0
    now = int(getattr(world_session, "elapsed_rounds", 0))
    carried = 0
    matched_unit_ids: set[str] = set()
    for rid, entry in raw.items():
        if not isinstance(entry, dict) or entry.get("status") != "active":
            continue
        remaining = int(entry.get("expires_round", 0)) - now
        if remaining <= 0:
            continue
        unit = game_session.units.get(rid)
        if unit is None:
            bare_id = str(rid).removeprefix("actor.").strip().lower()
            rname = str(entry.get("recipient_name", "")).strip().lower()
            unit = next(
                (
                    u
                    for u in game_session.units.values()
                    if u.id not in matched_unit_ids
                    and u.controller == "ai"
                    and (
                        u.id.strip().lower() == bare_id
                        or (rname and u.name.strip().lower() == rname)
                    )
                ),
                None,
            )
        if unit is None or unit.dead or unit.hp <= 0 or is_immune_to_charmed(unit):
            continue
        matched_unit_ids.add(unit.id)
        if "charmed" not in unit.conditions:
            unit.conditions.append("charmed")
        unit.spell_modifiers[SPELL_ID] = {
            "status": "active",
            "suggestion_id": entry["suggestion_id"],
            "suggestion_text": entry["suggestion_text"],
            "caster_id": entry["caster_id"],
            "caster_controller": entry.get("caster_controller", "player"),
            "slot_level": int(entry.get("slot_level", 6)),
            "rounds_left": remaining,
            "completable_early": bool(entry.get("completable_early", True)),
        }
        carried += 1
    return carried


def utility_actions(session: WorldSession, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Mass Suggestion open/preset/cancel actions (`verb='utility_spell'`)."""
    rows: list[WorldActionView] = []
    pending = session.equipment_state.get(MASS_SUGGESTION_PENDING_KEY)
    if isinstance(pending, dict):
        caster_id = str(pending.get("caster_id", ""))
        caster = units.get(caster_id)
        if caster is not None and not caster.dead and caster.hp > 0:
            ranks = available_l4_l6_ranks(caster, 6)
            for preset in SUGGESTION_PRESETS.values():
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:mass_suggestion:{caster_id}:cast:{preset.id}",
                        label=f"Mass Suggestion ({caster.name}): {preset.label}",
                        verb="utility_spell",
                        enabled=bool(ranks),
                        reason=None if ranks else "No level 6+ spell slots remaining.",
                    )
                )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:mass_suggestion:{caster_id}:cancel",
                    label=f"Cancel Mass Suggestion ({caster.name}, no spend)",
                    verb="utility_spell",
                    enabled=True,
                    reason=None,
                )
            )
            return rows

    for caster in units.values():
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            continue
        if not _unit_has_mass_suggestion(caster):
            continue
        ranks = available_l4_l6_ranks(caster, 6)
        reason = None if ranks else "No level 6+ spell slots remaining."
        rows.append(
            WorldActionView(
                id=f"spell-w5:mass_suggestion:{caster.id}:open",
                label=f"Cast Mass Suggestion ({caster.name}, L6+ slot, 24 hr)",
                verb="utility_spell",
                enabled=reason is None,
                reason=reason,
            )
        )
    return rows


def handle_action(
    session: WorldSession,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit,
    target: Any,
    units: dict[str, Unit],
) -> bool:
    """Resolve `spell-w5:mass_suggestion:<caster>:<open|cancel|cast:<preset>>`."""
    del target, units
    if spell_id != SPELL_ID:
        return False
    parts = action_id.split(":", 4)
    verb = parts[3] if len(parts) > 3 else "open"
    if verb == "open":
        if not available_l4_l6_ranks(caster, 6):
            raise ValueError("No level 6+ spell slots remaining.")
        session.equipment_state[MASS_SUGGESTION_PENDING_KEY] = {"caster_id": caster.id}
        return True
    if verb == "cancel":
        session.equipment_state.pop(MASS_SUGGESTION_PENDING_KEY, None)
        session._note_learned(f"{caster.name} cancels Mass Suggestion; no spell slot spent.")
        return True
    if verb == "cast":
        preset_id = parts[4] if len(parts) > 4 else ""
        cast_world_mass_suggestion(session, caster, preset_id=preset_id)
        session.equipment_state.pop(MASS_SUGGESTION_PENDING_KEY, None)
        return True
    raise ValueError(f"Malformed Mass Suggestion action: {action_id!r}.")


def tick_effects(session: WorldSession, rounds: int) -> None:
    """Expire active Mass Suggestion entries whose world-clock deadline passed."""
    if rounds <= 0:
        return
    raw = session.equipment_state.get(MASS_SUGGESTION_STORE_KEY)
    if not isinstance(raw, dict):
        return
    new_round = int(getattr(session, "elapsed_rounds", 0)) + rounds
    for entry in raw.values():
        if (
            isinstance(entry, dict)
            and entry.get("status") == "active"
            and int(entry.get("expires_round", 0)) <= new_round
        ):
            entry["status"] = "expired"


__all__ = [
    "MASS_SUGGESTION_PENDING_KEY",
    "MASS_SUGGESTION_STORE_KEY",
    "break_world_suggestion_on_damage",
    "carry_mass_suggestion_to_combat",
    "cast_world_mass_suggestion",
    "complete_world_suggestion",
    "handle_action",
    "tick_effects",
    "utility_actions",
]
