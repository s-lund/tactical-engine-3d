"""Giant Insect (Level 4 Conjuration, Druid) — combat resolver and lifecycle hooks.

Canonical source: Spell Descriptions -> Giant Insect (pp. 135-136),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from combat import chebyshev_distance, effective_ac
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from los import has_los, occluder_cells
from models import DecisionOption, GameState, Unit, Vec2, Vec3
from pathfinding import dijkstra_reachable
from srd.c5_l4_l6_spells import spawn_tiles_for_footprint
from srd.dice import Dice
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.spells_l4_l6.giant_insect import (
    FOLLOWUP_IDS,
    GIANT_INSECT_FORM_LABELS,
    GIANT_INSECT_FORMS,
    make_giant_insect_unit,
)
from srd.status import remove_status, sync_status

_COMMANDS: tuple[tuple[str, str], ...] = (
    ("attack", "Attack / Act as Directed"),
    ("dodge", "Dodge & Avoid Danger"),
)


def _footprint_cells(origin: tuple[int, int], grid: Any) -> list[tuple[int, int]]:
    return [
        (origin[0] + ox, origin[1] + oy)
        for ox in range(2)
        for oy in range(2)
        if 0 <= origin[0] + ox < grid.width and 0 <= origin[1] + oy < grid.height
    ]


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    if ability.id != "giant_insect":
        return None
    occ = {c for u in session.units.values() if u.hp > 0 and not u.dead for c in u.occupied_cells()}
    void = getattr(session, "void_tiles", set())
    candidates = spawn_tiles_for_footprint(caster, session.grid, occ, void, footprint=2, range_squares=12)
    occluders = occluder_cells(session.units.values(), caster.id, "")
    origin = (caster.position.x, caster.position.y)
    return [
        pt for pt in candidates
        if any(has_los(origin, cell, occluders) for cell in _footprint_cells(pt, session.grid))
    ]


def area_preview(session: Any, caster: Unit, ability: Any, aim: Vec2) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    if ability.id != "giant_insect":
        return None
    return _footprint_cells((aim.x, aim.y), session.grid), []


def _clear_insect_debuffs(session: Any, insect_id: str) -> None:
    """Expire Web Bolt Speed=0 and Venomous Spew Poisoned effects sourced from `insect_id`."""
    for unit in session.units.values():
        wb = unit.spell_modifiers.get("giant_insect_web_bolt")
        if isinstance(wb, dict) and wb.get("source_id") == insect_id:
            unit.spell_modifiers.pop("giant_insect_web_bolt", None)
            unit.conditions = [c for c in unit.conditions if c != "web_bolt_pinned"]
        vs = unit.spell_modifiers.get("giant_insect_venomous_spew")
        if isinstance(vs, dict) and vs.get("source_id") == insect_id:
            unit.spell_modifiers.pop("giant_insect_venomous_spew", None)
            remove_status(unit, spell="giant_insect_venomous_spew", source=insect_id)
            if not any("poisoned" in e.get("conditions", []) for e in unit.status_sources):
                unit.conditions = [c for c in unit.conditions if c != "poisoned"]


def _is_giant_insect(unit: Unit) -> bool:
    return isinstance((unit.spell_modifiers or {}).get("giant_insect_meta"), dict)


def _remove_giant_insect(session: Any, insect_id: str) -> None:
    """Remove the summoned Giant Insect and clear any pending actions/decisions for it."""
    _clear_insect_debuffs(session, insect_id)
    insect = session.units.get(insect_id)
    meta = (insect.spell_modifiers or {}).get("giant_insect_meta") if insect is not None else None
    owner_id = (meta.get("owner_id") if isinstance(meta, dict) else None) or (
        getattr(insect, "summon_owner_id", None) if insect is not None else None
    )
    if session.pending_decision is not None and session.pending_decision.unit_id == insect_id:
        session.pending_decision = None
        if hasattr(session, "_decision_resume"):
            session._decision_resume = None
    if session.selected_unit_id == insect_id:
        session.selected_unit_id = None
    if session.armed_action_id in FOLLOWUP_IDS:
        session._disarm()
    session._remove_l4_l6_summon(insect_id)
    if insect_id in session.initiative_rolls:
        session.initiative_rolls.pop(insect_id, None)
    if owner_id and owner_id in session.units:
        owner = session.units[owner_id]
        meta = owner.spell_modifiers.get("giant_insect")
        if isinstance(meta, dict) and meta.get("insect_id") == insect_id:
            owner.spell_modifiers.pop("giant_insect", None)


def _resolve_giant_insect(
    session: Any, caster: Unit, ability: Any, _targets: list[Unit], *, aim: Vec2 | None = None
) -> GameState:
    """Giant Insect (pp. 135-136): summon Centipede, Spider, or Wasp in an unoccupied visible 2x2 space."""
    aim = aim or getattr(session, "status_aim", None) or getattr(session, "_l4_l6_aim", None)
    if aim is None:
        raise ValueError("Choose an unoccupied 2x2 space you can see within 60 feet for Giant Insect.")
    valid = valid_area_origins(session, caster, ability) or []
    origin = (aim.x, aim.y)
    if origin not in valid:
        raise ValueError("That 2x2 space is occupied, unseen, or beyond 60 feet.")
    choice, _ = choose(
        caster,
        "giant_insect_form",
        "Giant Insect",
        "Choose Giant Insect form (Skip cancels before spending).",
        [DecisionOption(id=f, label=GIANT_INSECT_FORM_LABELS[f]) for f in GIANT_INSECT_FORMS],
    )
    if choice == "skip":
        session._disarm()
        return session.to_state()
    if choice not in GIANT_INSECT_FORMS:
        raise ValueError(f"Unsupported Giant Insect form: {choice}")
    rank = session._spend_l4_l6_cast(caster, ability)
    session._begin_concentration(caster, ability, [caster])
    insect = make_giant_insect_unit(caster, origin, form=choice, slot_level=rank)
    session.units[insect.id] = insect
    caster.spell_modifiers["giant_insect"] = {
        "insect_id": insect.id,
        "form": choice,
        "slot_level": rank,
    }
    if session.initiative_order and insect.id not in session.initiative_order and caster.id in session.initiative_order:
        idx = session.initiative_order.index(caster.id) + 1
        session.initiative_order.insert(idx, insect.id)
        session.initiative_counts[insect.id] = session.initiative_counts.get(caster.id, 10)
        session.initiative_rolls[insect.id] = list(session.initiative_rolls.get(caster.id, [10]))
    session._disarm()
    session.show_deployment_zone = False
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} summons {insect.name} "
            f"(AC {insect.armor_class}, {insect.hp_max} HP, slot level {rank})."
        ),
    )
    return session.to_state()


def _resolve_giant_insect_command(session: Any, caster: Unit, ability: Any, _targets: list[Unit]) -> GameState:
    """Verbal command (no action required, p. 135): direct the active Giant Insect."""
    meta = caster.spell_modifiers.get("giant_insect")
    if not isinstance(meta, dict) or meta.get("insect_id") not in session.units:
        raise ValueError("You have no active Giant Insect to command.")
    insect = session.units[str(meta["insect_id"])]
    choice, _ = choose(
        caster,
        "giant_insect_command",
        "Command Giant Insect",
        f"Issue a verbal command to {insect.name} (no action required; Skip cancels).",
        [DecisionOption(id=cid, label=label) for cid, label in _COMMANDS],
    )
    if choice == "skip":
        session._disarm()
        return session.to_state()
    imeta = dict(insect.spell_modifiers.get("giant_insect_meta") or {})
    imeta["command"] = choice
    insect.spell_modifiers["giant_insect_meta"] = imeta
    session._disarm()
    session._push_log(
        "spell",
        actor=caster.name,
        target=insect.name,
        attack_name=ability.label,
        text=f"{caster.name} commands {insect.name}: {choice}.",
    )
    return session.to_state()


def _insect_distance_squares(insect: Unit, target: Unit) -> int:
    return min(
        chebyshev_distance(a, b)
        for a in insect.occupied_cells()
        for b in target.occupied_cells()
    )


def _resolve_poison_jab(session: Any, insect: Unit, ability: Any, targets: list[Unit]) -> GameState:
    """Poison Jab (p. 136): Multiattack floor(level/2) melee attacks, reach 10 ft, 1d6+3+level Piercing + 1d4 Poison."""
    if not _is_giant_insect(insect) or not targets:
        raise ValueError("Choose a target within 10 feet for Poison Jab.")
    target = targets[0]
    if target.id == insect.id or target.dead or target.hp <= 0:
        raise ValueError("Choose a living target for Poison Jab.")
    if _insect_distance_squares(insect, target) > 2:
        raise ValueError("Target is beyond Poison Jab's 10-foot reach.")
    meta = insect.spell_modifiers.get("giant_insect_meta") or {}
    attacks = max(2, int(meta.get("attacks", 2)))
    dmg_bonus = int(meta.get("damage_bonus", 7))
    atk_bonus = int(meta.get("owner_spell_atk", insect.attack_bonus))
    meta["command"] = "attack"
    insect.spell_modifiers["giant_insect_meta"] = meta
    session._consume_action(insect, magic=False)
    dice = Dice(session.rng)
    total_dealt = 0
    hits = 0
    target_ac = effective_ac(target)
    for _ in range(attacks):
        if target.hp <= 0 or target.dead:
            break
        d20 = dice.roll(1, 20)
        if d20 == 20 or (d20 != 1 and d20 + atk_bonus >= target_ac):
            hits += 1
            crit = d20 == 20
            piercing = dice.roll(2 if crit else 1, 6) + dmg_bonus
            poison = dice.roll(2 if crit else 1, 4)
            total_dealt += session._l4_l6_hurt(
                target, piercing, dice, damage_type="piercing", source=insect, spell="giant_insect_poison_jab"
            )
            if target.hp > 0 and not target.dead:
                total_dealt += session._l4_l6_hurt(
                    target, poison, dice, damage_type="poison", source=insect, spell="giant_insect_poison_jab"
                )
    session._disarm()
    session._push_log(
        "damage",
        actor=insect.name,
        target=target.name,
        damage=total_dealt,
        attack_name=ability.label,
        text=f"{insect.name} uses Poison Jab on {target.name} ({hits}/{attacks} hits) for {total_dealt} damage.",
    )
    return session.to_state()


def _resolve_web_bolt(session: Any, insect: Unit, ability: Any, targets: list[Unit]) -> GameState:
    """Web Bolt (Spider Only, p. 136): Multiattack ranged 60 ft, 1d10+3+level Bludgeoning & Speed=0."""
    meta = insect.spell_modifiers.get("giant_insect_meta") or {}
    if not _is_giant_insect(insect) or meta.get("form") != "spider":
        raise ValueError("Only a Giant Insect in Spider form can use Web Bolt.")
    if not targets:
        raise ValueError("Choose a target within 60 feet for Web Bolt.")
    target = targets[0]
    if target.id == insect.id or target.dead or target.hp <= 0:
        raise ValueError("Choose a living target for Web Bolt.")
    if _insect_distance_squares(insect, target) > 12:
        raise ValueError("Target is beyond Web Bolt's 60-foot range.")
    attacks = max(2, int(meta.get("attacks", 2)))
    dmg_bonus = int(meta.get("damage_bonus", 7))
    atk_bonus = int(meta.get("owner_spell_atk", insect.attack_bonus))
    meta["command"] = "attack"
    insect.spell_modifiers["giant_insect_meta"] = meta
    session._consume_action(insect, magic=False)
    dice = Dice(session.rng)
    total_dealt = 0
    hits = 0
    target_ac = effective_ac(target)
    for _ in range(attacks):
        if target.hp <= 0 or target.dead:
            break
        d20 = dice.roll(1, 20)
        if d20 == 20 or (d20 != 1 and d20 + atk_bonus >= target_ac):
            hits += 1
            raw = dice.roll(2 if d20 == 20 else 1, 10) + dmg_bonus
            total_dealt += session._l4_l6_hurt(
                target, raw, dice, damage_type="bludgeoning", source=insect, spell="giant_insect_web_bolt"
            )
            if target.hp > 0 and not target.dead:
                target.movement_remaining = 0.0
                if "web_bolt_pinned" not in target.conditions:
                    target.conditions = [*target.conditions, "web_bolt_pinned"]
                target.spell_modifiers["giant_insect_web_bolt"] = {"source_id": insect.id}
    session._disarm()
    session._push_log(
        "damage",
        actor=insect.name,
        target=target.name,
        damage=total_dealt,
        attack_name=ability.label,
        text=(
            f"{insect.name} fires Web Bolt at {target.name} ({hits}/{attacks} hits) "
            f"for {total_dealt} Bludgeoning damage"
            + (" (Speed reduced to 0)." if hits else ".")
        ),
    )
    return session.to_state()


def _resolve_venomous_spew(session: Any, insect: Unit, ability: Any, targets: list[Unit]) -> GameState:
    """Venomous Spew (Centipede Only, p. 136): Bonus Action, 10 ft seen creature, CON save or Poisoned."""
    meta = insect.spell_modifiers.get("giant_insect_meta") or {}
    if not _is_giant_insect(insect) or meta.get("form") != "centipede":
        raise ValueError("Only a Giant Insect in Centipede form can use Venomous Spew.")
    if not insect.bonus_available:
        raise ValueError("Bonus Action already spent.")
    if not targets:
        raise ValueError("Choose a creature you can see within 10 feet for Venomous Spew.")
    target = targets[0]
    if target.id == insect.id or target.dead or target.hp <= 0:
        raise ValueError("Choose a living target for Venomous Spew.")
    if _insect_distance_squares(insect, target) > 2:
        raise ValueError("Target is beyond Venomous Spew's 10-foot range.")
    if not observer_can_see(insect, target, session.units.values(), botanical_context=session.botanical_context):
        raise ValueError("The Giant Centipede must be able to see the target for Venomous Spew.")
    dc = int(meta.get("owner_spell_dc", 15))
    meta["command"] = "attack"
    insect.spell_modifiers["giant_insect_meta"] = meta
    insect.bonus_available = False
    dice = Dice(session.rng)
    save = resolve_save(
        dice,
        target=target,
        score=target.constitution,
        dc=dc,
        ability="CON",
        source=insect,
        units=session.units.values(),
    )
    if not save.success:
        target.status_sources.append(
            {"spell": "giant_insect_venomous_spew", "source": insect.id, "conditions": ["poisoned"], "rounds": 1}
        )
        sync_status(target)
        if "poisoned" not in target.conditions:
            target.conditions = [*target.conditions, "poisoned"]
        target.spell_modifiers["giant_insect_venomous_spew"] = {"source_id": insect.id}
    session._disarm()
    outcome = "fails CON save and is Poisoned" if not save.success else "succeeds on CON save"
    session._push_log(
        "spell",
        actor=insect.name,
        target=target.name,
        attack_name=ability.label,
        text=f"{insect.name} uses Venomous Spew on {target.name}: {outcome} ({save.total} vs DC {dc}).",
    )
    return session.to_state()


def _run_default_dodge_and_avoid(session: Any, insect: Unit) -> None:
    """Default uncommanded behavior (p. 135): take Dodge and move to avoid danger."""
    if not insect.action_available:
        return
    insect.action_available = False
    session._set_timed(insect, "dodge", 1)
    hostiles = [
        u for u in session.units.values()
        if u.controller != insect.controller and u.controller != "scenery" and u.hp > 0 and not u.dead
    ]
    if hostiles and insect.movement_remaining > 0:
        start = (insect.position.x, insect.position.y)
        blocked, no_stand, difficult = session._move_layers(insect)
        paths = dijkstra_reachable(
            session.grid, start, float(insect.movement_remaining), blocked, no_stand=no_stand, difficult=difficult
        )
        # Pick reachable tile maximizing minimum distance from all hostiles (avoid danger).
        best_pos = start
        best_dist = min(chebyshev_distance(start, (h.position.x, h.position.y)) for h in hostiles)
        for pos in paths:
            d = min(chebyshev_distance(pos, (h.position.x, h.position.y)) for h in hostiles)
            if d > best_dist:
                best_dist = d
                best_pos = pos
        if best_pos != start:
            insect.position = Vec3(x=best_pos[0], y=best_pos[1], z=insect.position.z)
            insect.movement_remaining = max(0.0, float(insect.movement_remaining) - paths[best_pos].cost)
    session._push_log(
        "spell",
        actor=insect.name,
        attack_name="Giant Insect",
        text=f"{insect.name} has no command: takes the Dodge action and avoids danger.",
    )


def on_turn_start(session: Any, unit: Unit) -> None:
    """Expire debuffs at start of insect's turn, enforce Web Bolt Speed=0, and apply default Dodge if uncommanded."""
    if "web_bolt_pinned" in unit.conditions:
        unit.movement_remaining = 0.0
    if not _is_giant_insect(unit):
        return
    _clear_insect_debuffs(session, unit.id)
    if unit.hp <= 0 or unit.dead:
        _remove_giant_insect(session, unit.id)
        return
    meta = dict(unit.spell_modifiers.get("giant_insect_meta") or {})
    cmd = str(meta.get("command", ""))
    if cmd in {"", "dodge"}:
        _run_default_dodge_and_avoid(session, unit)
    # Reset one-turn verbal command so the caster must keep directing or let it default to Dodge.
    meta["command"] = ""
    unit.spell_modifiers["giant_insect_meta"] = meta


def on_damage(session: Any, unit: Unit, amount: int, *, source: Any = None, melee: bool = False) -> None:
    """Disappear immediately when Giant Insect drops to 0 Hit Points (p. 135)."""
    if _is_giant_insect(unit) and (unit.hp <= 0 or unit.dead):
        _remove_giant_insect(session, unit.id)


def on_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    """Disappear when Concentration ends (p. 135)."""
    if ability_id != "giant_insect":
        return
    caster = session.units.get(caster_id)
    insect_id = f"giant_insect_{caster_id}"
    if caster is not None:
        meta = caster.spell_modifiers.pop("giant_insect", None)
        if isinstance(meta, dict) and meta.get("insect_id"):
            insect_id = str(meta["insect_id"])
    _remove_giant_insect(session, insect_id)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:giant_insect",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("giant_insect",),
        match=lambda ability: ability.id == "giant_insect",
        resolve=_resolve_giant_insect,
    ),
    ResolverEntry(
        name="c5_l4_l6:giant_insect_command",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("giant_insect_command",),
        match=lambda ability: ability.id == "giant_insect_command",
        resolve=_resolve_giant_insect_command,
    ),
    ResolverEntry(
        name="c5_l4_l6:giant_insect_poison_jab",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("giant_insect_poison_jab",),
        match=lambda ability: ability.id == "giant_insect_poison_jab",
        resolve=_resolve_poison_jab,
    ),
    ResolverEntry(
        name="c5_l4_l6:giant_insect_web_bolt",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("giant_insect_web_bolt",),
        match=lambda ability: ability.id == "giant_insect_web_bolt",
        resolve=_resolve_web_bolt,
    ),
    ResolverEntry(
        name="c5_l4_l6:giant_insect_venomous_spew",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("giant_insect_venomous_spew",),
        match=lambda ability: ability.id == "giant_insect_venomous_spew",
        resolve=_resolve_venomous_spew,
    ),
)
