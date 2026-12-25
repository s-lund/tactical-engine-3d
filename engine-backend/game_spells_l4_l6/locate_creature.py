"""Locate Creature (Level 4 Divination) — combat resolver and guidance refresh hooks (TKT-75).

Canonical source: Spell Descriptions -> Locate Creature (p. 145),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, Unit, Vec2
from srd.spells_l4_l6.locate_creature import (
    LOCATE_CREATURE_DURATION_ROUNDS,
    LocateCreatureCue,
    evaluate_locate_creature,
)
from srd.status import remove_status


def _lead_cells(session: Any) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set(getattr(session, "lead_tiles", set()) or ())
    for u in session.units.values():
        if getattr(u, "controller", "") == "scenery" and (
            "lead" in str(getattr(u, "name", "")).lower()
            or "lead" in str(getattr(u, "kind", "")).lower()
            or (getattr(u, "spell_modifiers", None) or {}).get("lead_lined")
        ):
            cells.update(u.occupied_cells())
    return cells


def _selectable_options(session: Any, caster: Unit) -> list[DecisionOption]:
    """Build backend-validated specific-creature and seen-kind options (never leaking unrelated hidden units)."""
    options: list[DecisionOption] = []
    seen_kinds: set[str] = set()
    familiar_ids = set((caster.spell_modifiers.get("familiar_creatures") or []))
    seen_kind_list = set((caster.spell_modifiers.get("seen_creature_kinds") or []))

    for u in session.units.values():
        if u.id == caster.id or u.dead or u.hp <= 0 or u.controller == "scenery":
            continue
        is_hidden = bool(getattr(u, "concealed", False)) and caster.id not in (getattr(u, "revealed_to", None) or ())
        if u.id in familiar_ids or not is_hidden:
            options.append(DecisionOption(id=f"specific:{u.id}", label=f"Specific: {u.name}"))
        if not is_hidden and u.kind not in seen_kinds:
            seen_kinds.add(u.kind)
            options.append(DecisionOption(id=f"kind:{u.kind}", label=f"Nearest kind: {u.kind}"))

    for kind in sorted(seen_kind_list - seen_kinds):
        options.append(DecisionOption(id=f"kind:{kind}", label=f"Nearest kind: {kind}"))
    return options


def _cue_to_dict(cue: LocateCreatureCue) -> dict[str, Any]:
    return {
        "found": cue.found,
        "reason": cue.reason,
        "target_id": cue.target_id,
        "direction": cue.direction,
        "distance_feet": cue.distance_feet,
        "movement_direction": cue.movement_direction,
    }


def refresh_locate_creature(session: Any, caster: Unit, *, log_update: bool = False) -> dict[str, Any] | None:
    """Re-evaluate Locate Creature guidance from live positions without leaking unrelated hidden units."""
    if caster.dead or caster.hp <= 0 or caster.concentrating_ability != "locate_creature":
        return None
    meta = caster.spell_modifiers.get("locate_creature")
    if not isinstance(meta, dict):
        return None
    mode = str(meta.get("mode", "specific"))
    query = str(meta.get("query", ""))
    prev_raw = meta.get("last_positions") or {}
    prev_positions = {k: (int(v[0]), int(v[1])) for k, v in prev_raw.items()}
    cue = evaluate_locate_creature(
        (caster.position.x, caster.position.y),
        session.units.values(),
        mode=mode,
        query=query,
        lead_cells=_lead_cells(session),
        previous_positions=prev_positions,
        caster_id=caster.id,
    )
    cue_dict = _cue_to_dict(cue)
    updated_positions = dict(prev_raw)
    if cue.found and cue.target_id and cue.target_id in session.units:
        t = session.units[cue.target_id]
        is_hidden = bool(getattr(t, "concealed", False)) and caster.id not in (getattr(t, "revealed_to", None) or ())
        if mode == "kind" and is_hidden:
            # Never leak an unrevealed concealed unit's exact target_id into client-visible GameState!
            cue_dict["target_id"] = None
            anon_key = f"kind:{query}"
            prev_anon = prev_positions.get(anon_key)
            cur_pos = (int(t.position.x), int(t.position.y))
            if prev_anon is not None and prev_anon != cur_pos:
                from srd.spells_l4_l6.locate_creature import compass_direction
                cue_dict["movement_direction"] = compass_direction(cur_pos[0] - prev_anon[0], cur_pos[1] - prev_anon[1])
            updated_positions[anon_key] = [cur_pos[0], cur_pos[1]]
        else:
            updated_positions[cue.target_id] = [t.position.x, t.position.y]
    meta = dict(meta)
    meta["cue"] = cue_dict
    meta["last_positions"] = updated_positions
    caster.spell_modifiers["locate_creature"] = meta

    if log_update:
        if cue.found:
            move_note = f", moving {cue.movement_direction}" if cue.movement_direction else ""
            session._push_log(
                "spell", actor=caster.name, attack_name="Locate Creature",
                text=f"Locate Creature senses the target to the {cue.direction} ({cue.distance_feet} ft{move_note}).",
            )
        else:
            reason_text = {
                "blocked_by_lead": "blocked by lead on the direct path",
                "different_form": "masked by a changed form",
                "out_of_range": "beyond 1,000 feet",
            }.get(cue.reason, "no matching creature sensed within 1,000 feet")
            session._push_log(
                "check", actor=caster.name, attack_name="Locate Creature",
                text=f"Locate Creature yields no direction ({reason_text}).",
            )
    return cue_dict


def resolve_locate_creature(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Locate Creature (p. 145, rules/SRD_CC_v5.2.pdf): Action, Conc 1 hr."""
    del targets, aim
    options = _selectable_options(session, caster)
    if not options:
        raise ValueError("No familiar creature or seen creature kind is available to locate.")
    choice, _ = choose(
        caster,
        "locate_creature",
        "Locate Creature",
        "Choose a familiar creature or nearest seen creature kind to track (Skip cancels before spending).",
        options,
    )
    if choice in {None, "", "skip", "cancel"}:
        session._disarm()
        return session.to_state()
    if ":" not in str(choice):
        raise ValueError(f"Invalid Locate Creature choice: {choice!r}.")
    mode, query = str(choice).split(":", 1)
    if mode not in {"specific", "kind"} or not query:
        raise ValueError(f"Invalid Locate Creature choice: {choice!r}.")

    # Spend Action + L4+ slot only after a valid target/kind is confirmed.
    session._spend_l4_l6_cast(caster, ability)
    session._disarm()
    session.show_deployment_zone = False
    session._add_status(
        caster, caster, "locate_creature", ["locate_creature"],
        rounds=LOCATE_CREATURE_DURATION_ROUNDS, concentration=True,
    )
    session._begin_concentration(caster, ability, [])
    caster.spell_modifiers["locate_creature"] = {
        "mode": mode,
        "query": query,
        "last_positions": {},
        "cue": None,
    }
    refresh_locate_creature(session, caster, log_update=True)
    return session.to_state()


def on_turn_start(session: Any, unit: Unit) -> None:
    if unit.concentrating_ability == "locate_creature":
        refresh_locate_creature(session, unit, log_update=False)


def on_unit_moved(session: Any, unit: Unit) -> None:
    for caster in session.units.values():
        if caster.concentrating_ability == "locate_creature":
            meta = caster.spell_modifiers.get("locate_creature") or {}
            tracked_id = (meta.get("cue") or {}).get("target_id")
            if caster.id == unit.id or tracked_id == unit.id or meta.get("mode") == "kind":
                refresh_locate_creature(session, caster, log_update=False)


def on_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    del full_duration_elapsed
    if ability_id != "locate_creature":
        return
    caster = session.units.get(caster_id)
    if caster is None:
        return
    remove_status(caster, spell="locate_creature", source=caster_id)
    caster.conditions = [c for c in caster.conditions if c != "locate_creature"]
    caster.spell_modifiers.pop("locate_creature", None)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:locate_creature",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("locate_creature",),
        match=lambda ability: ability.id == "locate_creature",
        resolve=resolve_locate_creature,
    ),
)
