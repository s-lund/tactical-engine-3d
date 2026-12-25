"""Combat resolver and lifecycle hooks for Mass Suggestion (Level 6 Enchantment) — TKT-106.

Canonical source: Spell Descriptions -> Mass Suggestion (p. 148),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.hide import observer_can_see, would_have_los
from srd.saves import resolve_save
from srd.wave_b import in_silence_sphere
from srd.spells_l4_l6.mass_suggestion import (
    CAST_RANGE_SQUARES,
    MAX_TARGETS,
    SPELL_ID,
    SUGGESTION_PRESETS,
    can_hear,
    duration_rounds_for_slot,
    is_immune_to_charmed,
    shares_language,
    validate_suggestion_preset,
)


def _chebyshev(ax: int, ay: int, bx: int, by: int) -> int:
    return max(abs(ax - bx), abs(ay - by))


def _caster_can_see_target(session: Any, caster: Unit, target: Unit) -> bool:
    if "blinded" in caster.conditions:
        return False
    if target.concealed and caster.id not in (target.revealed_to or ()):
        return False
    roster = list(session.units.values())
    b_ctx = getattr(session, "botanical_context", None)
    if not observer_can_see(caster, target, roster, botanical_context=b_ctx):
        return False
    return would_have_los(caster, target, roster, botanical_context=b_ctx)


def _remove_charmed_if_unbacked(unit: Unit) -> None:
    has_other_charm = any(
        "charmed" in (getattr(st, "conditions", ()) or ())
        for st in (getattr(unit, "statuses", ()) or ())
    )
    if not has_other_charm:
        unit.conditions = [c for c in unit.conditions if c != "charmed"]


def complete_suggestion_for_target(session: Any, target: Unit) -> bool:
    """Mark a recipient's Mass Suggestion activity as completed, ending the spell for that recipient only."""
    meta = target.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or meta.get("status") != "active":
        return False
    meta["status"] = "completed"
    _remove_charmed_if_unbacked(target)
    if hasattr(session, "_push_log"):
        session._push_log(
            "spell",
            actor=target.name,
            attack_name="Mass Suggestion",
            text=f"{target.name} completes the suggested activity; Mass Suggestion ends for them.",
        )
    return True


def on_damage(
    session: Any,
    target: Unit,
    amount: int = 0,
    *,
    attacker: Unit | None = None,
    source: Unit | None = None,
    melee: bool = False,
) -> bool:
    """Break Mass Suggestion on `target` ONLY when damaged by the caster or caster's allies (SRD p. 148)."""
    del melee
    if amount <= 0 and attacker is None and source is None:
        return False
    meta = target.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or meta.get("status") != "active":
        return False
    dealer = attacker or source
    if dealer is None:
        return False
    caster_id = str(meta.get("caster_id", ""))
    caster_ctrl = str(meta.get("caster_controller", ""))
    is_caster_or_ally = (dealer.id == caster_id) or (bool(caster_ctrl) and dealer.controller == caster_ctrl)
    if not is_caster_or_ally:
        return False
    meta["status"] = "broken_by_damage"
    _remove_charmed_if_unbacked(target)
    if hasattr(session, "_push_log"):
        session._push_log(
            "spell",
            actor=dealer.name,
            target=target.name,
            attack_name="Mass Suggestion",
            text=f"Damage from {dealer.name} breaks Mass Suggestion on {target.name}!",
        )
    return True


def on_turn_end(session: Any, unit: Unit) -> None:
    """Tick remaining rounds for any active Mass Suggestion on `unit` and expire at 0."""
    meta = unit.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or meta.get("status") != "active":
        return
    left = int(meta.get("rounds_left", 0)) - 1
    meta["rounds_left"] = left
    if left <= 0:
        meta["status"] = "expired"
        _remove_charmed_if_unbacked(unit)


def resolve_mass_suggestion(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit] | None = None,
    *,
    aim: Vec2 | None = None,
    preset_id: str | None = None,
) -> GameState:
    """Cast Mass Suggestion (L6, Action, 60 ft, <=12 targets, WIS save, non-Conc, SRD p. 148)."""
    del aim
    chosen_targets = list(targets or [])
    if not chosen_targets:
        raise ValueError("Choose 1 to 12 creatures within 60 feet for Mass Suggestion.")
    if len(chosen_targets) > MAX_TARGETS:
        raise ValueError(f"Mass Suggestion can target at most {MAX_TARGETS} creatures.")
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")

    # Validate range and sight for all chosen targets atomically before spending slot/Action.
    for tgt in chosen_targets:
        if tgt.dead or tgt.hp <= 0 or tgt.controller == "scenery":
            raise ValueError(f"{tgt.name} is not a valid living creature.")
        if _chebyshev(caster.position.x, caster.position.y, tgt.position.x, tgt.position.y) > CAST_RANGE_SQUARES:
            raise ValueError(f"{tgt.name} is out of range (60 feet) for Mass Suggestion.")
        if not _caster_can_see_target(session, caster, tgt):
            raise ValueError(f"{caster.name} cannot see {tgt.name} for Mass Suggestion.")

    # Select permissible A2 suggestion preset via PendingDecision (or explicit preset_id).
    if preset_id is not None:
        preset = validate_suggestion_preset(preset_id)
    else:
        options = [
            DecisionOption(id=p.id, label=f"{p.label}: \"{p.text}\"")
            for p in SUGGESTION_PRESETS.values()
        ]
        options.append(DecisionOption(id="cancel", label="Cancel Mass Suggestion (no slot spent)"))
        choice, _ = choose(
            caster,
            SPELL_ID,
            "Mass Suggestion — Choose Activity",
            "Choose a permissible non-harmful suggestion (<= 25 words) or cancel.",
            options,
        )
        if choice in {None, "", "skip", "cancel"}:
            session._disarm()
            return session.to_state()
        preset = validate_suggestion_preset(str(choice))

    # Atomic spend of Action + L6+ slot after all validation and preset selection succeed.
    slot_level = max(6, int(session._spend_l4_l6_cast(caster, ability)))
    duration = duration_rounds_for_slot(slot_level)
    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(session.rng)
    charmed_names: list[str] = []
    unaffected_names: list[str] = []

    roster = list(session.units.values())
    for tgt in chosen_targets:
        if not can_hear(tgt, caster) or in_silence_sphere(tgt, roster) or in_silence_sphere(caster, roster):
            unaffected_names.append(f"{tgt.name} (cannot hear)")
            continue
        if not shares_language(caster, tgt):
            unaffected_names.append(f"{tgt.name} (does not understand)")
            continue
        if is_immune_to_charmed(tgt):
            unaffected_names.append(f"{tgt.name} (immune to Charmed)")
            continue
        save = resolve_save(
            dice,
            target=tgt,
            score=tgt.wisdom,
            dc=dc,
            ability="WIS",
            condition="charmed",
            source=caster,
            units=roster,
        )
        if save.success:
            unaffected_names.append(f"{tgt.name} (saved {save.total} vs DC {dc})")
            continue
        if "charmed" not in tgt.conditions:
            tgt.conditions.append("charmed")
        tgt.spell_modifiers[SPELL_ID] = {
            "status": "active",
            "suggestion_id": preset.id,
            "suggestion_text": preset.text,
            "caster_id": caster.id,
            "caster_controller": caster.controller,
            "slot_level": slot_level,
            "rounds_left": duration,
            "completable_early": preset.completable_early,
        }
        charmed_names.append(tgt.name)

    session._disarm()
    session.show_deployment_zone = False
    summary_bits: list[str] = []
    if charmed_names:
        summary_bits.append(f"Charmed: {', '.join(charmed_names)}")
    if unaffected_names:
        summary_bits.append(f"Unaffected: {', '.join(unaffected_names)}")
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} casts Mass Suggestion (L{slot_level}, DC {dc}, \"{preset.label}\"): "
            + "; ".join(summary_bits)
            + "."
        ),
    )
    return session.to_state()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=lambda s, c, a, t, *, aim=None: resolve_mass_suggestion(s, c, a, t, aim=aim),
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "complete_suggestion_for_target",
    "on_damage",
    "on_turn_end",
    "resolve_mass_suggestion",
]
