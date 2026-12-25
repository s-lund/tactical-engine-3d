"""Combat resolver and lifecycle hooks for Conjure Fey (Level 6 Conjuration, Druid) — TKT-97.

Canonical source: Spell Descriptions -> Conjure Fey (p. 118),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import AreaEffect, DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.abilities import spellcasting_modifier, unit_spell_attack_bonus
from srd.dice import Dice
from srd.hide import would_have_los
from srd.spells_l4_l6.conjure_fey import (
    ATTACK_REACH_SQUARES,
    CAST_RANGE_SQUARES,
    DURATION_ROUNDS,
    FOLLOWUP_ID,
    SPELL_ID,
    TELEPORT_RANGE_SQUARES,
    active_fey_spirit,
    conjure_fey_damage_dice_count,
)


def _chebyshev(ax: int, ay: int, bx: int, by: int) -> int:
    return max(abs(ax - bx), abs(ay - by))


def _occupied_cells(session: Any) -> set[tuple[int, int]]:
    occupied: set[tuple[int, int]] = set()
    for unit in session.units.values():
        if unit.dead or unit.hp <= 0:
            continue
        occupied.update(unit.occupied_cells())
    return occupied


def _tile_is_unoccupied(session: Any, x: int, y: int) -> bool:
    if not session.grid.in_bounds(x, y):
        return False
    if hasattr(session.grid, "is_walkable") and not session.grid.is_walkable(x, y):
        return False
    return (x, y) not in _occupied_cells(session)


def _caster_can_see_tile(session: Any, caster: Unit, x: int, y: int) -> bool:
    """Check caster LOS to the target tile (SRD p. 118: 'an unoccupied space you can see')."""
    if caster.position.x == x and caster.position.y == y:
        return True
    if "blinded" in caster.conditions:
        return False
    probe = Unit(
        id="_cf_probe",
        name="Target space",
        kind=caster.kind,
        controller="scenery",
        position=caster.position.model_copy(update={"x": x, "y": y}),
        facing="N",
    )
    return would_have_los(
        caster,
        probe,
        session.units.values(),
        botanical_context=getattr(session, "botanical_context", None),
    )


def _adjacent_creatures(session: Any, caster: Unit, x: int, y: int) -> list[Unit]:
    """Return living non-scenery creatures within 5 ft of (x, y), prioritizing enemies."""
    found: list[Unit] = []
    for unit in session.units.values():
        if unit.dead or unit.hp <= 0 or unit.controller == "scenery" or unit.id == caster.id:
            continue
        if any(_chebyshev(cx, cy, x, y) <= ATTACK_REACH_SQUARES for cx, cy in unit.occupied_cells()):
            found.append(unit)
    found.sort(key=lambda u: (0 if u.controller != caster.controller else 1, u.id))
    return found


def _sync_modifier(caster: Unit, area: AreaEffect | None) -> None:
    if area is None:
        caster.spell_modifiers.pop(SPELL_ID, None)
        return
    caster.spell_modifiers[SPELL_ID] = {
        "active": True,
        "caster_id": caster.id,
        "spirit_id": f"conjure_fey_spirit:{caster.id}",
        "x": area.origin.x,
        "y": area.origin.y,
        "slot_level": area.slot_level,
        "rounds_left": int(area.meta.get("rounds_left", DURATION_ROUNDS)),
    }


def _resolve_fey_attack(
    session: Any,
    caster: Unit,
    target: Unit,
    *,
    spirit_x: int,
    spirit_y: int,
    slot_level: int,
) -> dict[str, Any]:
    """Resolve the Conjure Fey melee spell attack from (spirit_x, spirit_y) (SRD p. 118)."""
    if target.dead or target.hp <= 0:
        raise ValueError(f"{target.name} cannot be targeted.")
    if not any(_chebyshev(cx, cy, spirit_x, spirit_y) <= ATTACK_REACH_SQUARES for cx, cy in target.occupied_cells()):
        raise ValueError(f"{target.name} is not within 5 feet of the Conjure Fey spirit.")

    dice = Dice(session.rng)
    atk_bonus = unit_spell_attack_bonus(caster, SPELL_ID)
    nat = dice.d20()
    total = nat + atk_bonus
    crit = nat == 20
    hit = crit or (nat != 1 and total >= target.armor_class)

    if not hit:
        session._push_log(
            "attack",
            actor=caster.name,
            target=target.name,
            attack_name="Conjure Fey",
            text=f"{caster.name}'s Fey spirit strikes at {target.name}: misses ({total} vs AC {target.armor_class}).",
        )
        return {"hit": False, "crit": False, "roll": nat, "total": total, "damage": 0, "frightened": False}

    dice_count = conjure_fey_damage_dice_count(slot_level) * (2 if crit else 1)
    mod = spellcasting_modifier(caster, SPELL_ID)
    raw = max(1, dice.roll(dice_count, 12) + mod)
    dealt = session._hurt(target, raw, dice, damage_type="psychic", source=caster, spell=SPELL_ID)

    # Apply Frightened until the start of caster's next turn, tracking BOTH caster and spirit as sources.
    frightened_applied = False
    immunities = {str(c).lower() for c in (getattr(target, "condition_immunities", ()) or ())}
    if not target.dead and "frightened" not in immunities:
        if "frightened" not in target.conditions:
            target.conditions.append("frightened")
        target.spell_modifiers["conjure_fey_frightened"] = {
            "caster_id": caster.id,
            "spirit_id": f"conjure_fey_spirit:{caster.id}",
            "spirit_position": {"x": spirit_x, "y": spirit_y},
            "sources": [caster.id, f"conjure_fey_spirit:{caster.id}"],
            "expires_on_caster_turn_start": caster.id,
            "applied_round": int(getattr(session, "round_number", 1)),
        }
        frightened_applied = True

    crit_tag = " CRITICAL HIT!" if crit else ""
    fright_tag = " Target is Frightened (by caster and spirit) until start of caster's next turn." if frightened_applied else ""
    session._push_log(
        "damage",
        actor=caster.name,
        target=target.name,
        damage=dealt,
        attack_name="Conjure Fey",
        text=(
            f"{caster.name}'s Fey spirit hits {target.name} ({total} vs AC {target.armor_class}){crit_tag} "
            f"for {dealt} Psychic damage.{fright_tag}"
        ),
    )
    return {
        "hit": True,
        "crit": crit,
        "roll": nat,
        "total": total,
        "damage": dealt,
        "frightened": frightened_applied,
    }


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return legal unoccupied visible placement/teleport (x, y) tiles for Conjure Fey."""
    out: list[tuple[int, int]] = []
    if ability.id == SPELL_ID:
        ox, oy = caster.position.x, caster.position.y
        max_sq = CAST_RANGE_SQUARES
    elif ability.id == FOLLOWUP_ID:
        area = active_fey_spirit(caster)
        if area is None or caster.concentrating_ability != SPELL_ID:
            return []
        ox, oy = area.origin.x, area.origin.y
        max_sq = TELEPORT_RANGE_SQUARES
    else:
        return None
    for x in range(max(0, ox - max_sq), min(session.grid.width, ox + max_sq + 1)):
        for y in range(max(0, oy - max_sq), min(session.grid.height, oy + max_sq + 1)):
            if _chebyshev(ox, oy, x, y) <= max_sq and _tile_is_unoccupied(session, x, y):
                if _caster_can_see_tile(session, caster, x, y):
                    out.append((x, y))
    return out


def area_preview(
    session: Any, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    origins = valid_area_origins(session, caster, ability)
    if origins is None:
        return None
    if (aim.x, aim.y) in set(origins):
        return ([(aim.x, aim.y)], [])
    return ([], [])


def resolve_conjure_fey(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit] | None = None,
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Conjure Fey (L6, Action, 60 ft, Conc 10 min, SRD p. 118)."""
    if aim is None:
        raise ValueError("Choose an unoccupied space within 60 feet for Conjure Fey.")
    tx, ty = int(aim.x), int(aim.y)
    if _chebyshev(caster.position.x, caster.position.y, tx, ty) > CAST_RANGE_SQUARES:
        raise ValueError("Conjure Fey must be placed within 60 feet.")
    if not _tile_is_unoccupied(session, tx, ty):
        raise ValueError("Conjure Fey requires an unoccupied space.")
    if not _caster_can_see_tile(session, caster, tx, ty):
        raise ValueError("You must be able to see the space for Conjure Fey.")
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")

    explicit_targets = list(targets or [])
    chosen_target: Unit | None = None
    if explicit_targets:
        candidate = explicit_targets[0]
        if not any(_chebyshev(cx, cy, tx, ty) <= ATTACK_REACH_SQUARES for cx, cy in candidate.occupied_cells()):
            raise ValueError(f"{candidate.name} is not within 5 feet of the conjured Fey spirit.")
        chosen_target = candidate
    else:
        nearby = _adjacent_creatures(session, caster, tx, ty)
        if nearby:
            options = [
                DecisionOption(id=f"attack:{u.id}", label=f"Attack {u.name} (melee spell attack)")
                for u in nearby
            ]
            options.append(DecisionOption(id="skip_attack", label="Place spirit without attacking"))
            options.append(DecisionOption(id="cancel", label="Cancel Conjure Fey (no slot spent)"))
            choice, _ = choose(
                caster,
                SPELL_ID,
                "Conjure Fey — Initial Attack",
                "Choose a creature within 5 ft of the Fey spirit to attack, skip the attack, or cancel.",
                options,
            )
            if choice in {None, "", "skip", "cancel"}:
                session._disarm()
                return session.to_state()
            if choice != "skip_attack":
                if not str(choice).startswith("attack:"):
                    raise ValueError(f"Invalid Conjure Fey choice: {choice!r}.")
                tid = str(choice).split(":", 1)[1]
                chosen_target = session.units.get(tid)
                if chosen_target is None:
                    raise ValueError(f"Unknown target for Conjure Fey: {tid!r}.")

    # Atomic spend after all placement and choice checks succeed.
    slot_level = max(6, int(session._spend_l4_l6_cast(caster, ability)))
    session._begin_concentration(caster, ability, [])
    area = AreaEffect(
        id=f"{SPELL_ID}:{caster.id}",
        ability_id=SPELL_ID,
        source_id=caster.id,
        slot_level=slot_level,
        origin=Vec2(x=tx, y=ty),
        tiles=[Vec2(x=tx, y=ty)],
        meta={
            "rounds_left": DURATION_ROUNDS,
            "cast_round": int(getattr(session, "round_number", 1)),
            "cast_turn_caster": caster.id,
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID] + [area]
    _sync_modifier(caster, area)
    session._disarm()
    session.show_deployment_zone = False
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=f"{caster.name} conjures a Fey spirit at ({tx}, {ty}) (L{slot_level}, Conc 10 min).",
    )
    hit_outcome = "hit"
    if chosen_target is not None:
        res = _resolve_fey_attack(
            session,
            caster,
            chosen_target,
            spirit_x=tx,
            spirit_y=ty,
            slot_level=slot_level,
        )
        hit_outcome = "hit" if res["hit"] else "miss"
    session._refresh_area_projection()
    if hasattr(session, "_queue_ability_playback"):
        session._queue_ability_playback(
            caster,
            chosen_target or caster,
            ability=ability,
            outcome=hit_outcome,
            impact=ImpactSpec(
                style="buff",
                asset=SPELL_ID,
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=tx, y=ty),
                tiles=[Vec2(x=tx, y=ty)],
            ),
            target_ids=[chosen_target.id] if chosen_target is not None else [caster.id],
        )
    return session.to_state()


def resolve_conjure_fey_command(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit] | None = None,
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Later-turn Bonus Action: teleport Fey spirit <= 30 ft from previous space and attack <= 5 ft."""
    if caster.concentrating_ability != SPELL_ID:
        raise ValueError(f"{caster.name} is not concentrating on Conjure Fey.")
    area = active_fey_spirit(caster)
    if area is None:
        raise ValueError(f"{caster.name} has no active Conjure Fey spirit.")
    cur_round = int(getattr(session, "round_number", 1))
    if int(area.meta.get("cast_round", -1)) == cur_round and area.meta.get("cast_turn_caster") == caster.id:
        raise ValueError("You can command the Conjure Fey spirit as a Bonus Action starting on your later turns.")
    if not caster.bonus_available:
        raise ValueError("You have already used your Bonus Action this turn.")
    if aim is None:
        raise ValueError("Choose an unoccupied space within 30 feet of the Fey spirit.")

    tx, ty = int(aim.x), int(aim.y)
    if _chebyshev(area.origin.x, area.origin.y, tx, ty) > TELEPORT_RANGE_SQUARES:
        raise ValueError("The Fey spirit can teleport at most 30 feet from the space it left.")
    if not _tile_is_unoccupied(session, tx, ty):
        raise ValueError("The Fey spirit must teleport to an unoccupied space.")
    if not _caster_can_see_tile(session, caster, tx, ty):
        raise ValueError("You must be able to see the destination space for the Fey spirit.")

    explicit_targets = list(targets or [])
    chosen_target: Unit | None = None
    if explicit_targets:
        candidate = explicit_targets[0]
        if not any(_chebyshev(cx, cy, tx, ty) <= ATTACK_REACH_SQUARES for cx, cy in candidate.occupied_cells()):
            raise ValueError(f"{candidate.name} is not within 5 feet of the Fey spirit's new space.")
        chosen_target = candidate
    else:
        nearby = _adjacent_creatures(session, caster, tx, ty)
        if nearby:
            options = [
                DecisionOption(id=f"attack:{u.id}", label=f"Attack {u.name} (melee spell attack)")
                for u in nearby
            ]
            options.append(DecisionOption(id="skip_attack", label="Teleport spirit without attacking"))
            options.append(DecisionOption(id="cancel", label="Cancel Command Fey Spirit (no spend)"))
            choice, _ = choose(
                caster,
                FOLLOWUP_ID,
                "Command Fey Spirit — Attack",
                "Choose a creature within 5 ft of the spirit's new space to attack, skip, or cancel.",
                options,
            )
            if choice in {None, "", "skip", "cancel"}:
                session._disarm()
                return session.to_state()
            if choice != "skip_attack":
                if not str(choice).startswith("attack:"):
                    raise ValueError(f"Invalid Command Fey Spirit choice: {choice!r}.")
                tid = str(choice).split(":", 1)[1]
                chosen_target = session.units.get(tid)
                if chosen_target is None:
                    raise ValueError(f"Unknown target for Command Fey Spirit: {tid!r}.")

    # Atomic Bonus Action spend and relocation.
    caster.bonus_available = False
    area.origin = Vec2(x=tx, y=ty)
    area.tiles = [Vec2(x=tx, y=ty)]
    _sync_modifier(caster, area)
    session._disarm()
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=f"{caster.name} teleports their Fey spirit to ({tx}, {ty}) (Bonus Action).",
    )
    hit_outcome = "hit"
    if chosen_target is not None:
        res = _resolve_fey_attack(
            session,
            caster,
            chosen_target,
            spirit_x=tx,
            spirit_y=ty,
            slot_level=area.slot_level,
        )
        hit_outcome = "hit" if res["hit"] else "miss"
    session._refresh_area_projection()
    if hasattr(session, "_queue_ability_playback"):
        session._queue_ability_playback(
            caster,
            chosen_target or caster,
            ability=ability,
            outcome=hit_outcome,
            impact=ImpactSpec(
                style="buff",
                asset=SPELL_ID,
                origin=Vec2(x=tx, y=ty),
                target=Vec2(x=chosen_target.position.x, y=chosen_target.position.y) if chosen_target else Vec2(x=tx, y=ty),
                tiles=[Vec2(x=tx, y=ty)],
            ),
            target_ids=[chosen_target.id] if chosen_target is not None else [caster.id],
        )
    return session.to_state()


def _clear_fey_frightened_for_caster(session: Any, caster_id: str) -> None:
    """Clear Conjure Fey Frightened at the exact start of the caster's next turn (SRD p. 118)."""
    for unit in session.units.values():
        meta = unit.spell_modifiers.get("conjure_fey_frightened")
        if isinstance(meta, dict) and meta.get("expires_on_caster_turn_start") == caster_id:
            unit.spell_modifiers.pop("conjure_fey_frightened", None)
            has_other_fear = any(
                "frightened" in (getattr(st, "conditions", ()) or ())
                for st in (getattr(unit, "statuses", ()) or ())
            )
            if not has_other_fear:
                unit.conditions = [c for c in unit.conditions if c != "frightened"]


def on_turn_start(session: Any, unit: Unit) -> None:
    """Expire Conjure Fey Frightened on caster's turn start and tick spirit duration."""
    _clear_fey_frightened_for_caster(session, unit.id)
    area = active_fey_spirit(unit)
    if area is None:
        return
    left = int(area.meta.get("rounds_left", DURATION_ROUNDS)) - 1
    area.meta["rounds_left"] = left
    if left <= 0:
        on_end_concentration(session, unit.id, SPELL_ID, full_duration_elapsed=True)
        if unit.concentrating_ability == SPELL_ID:
            unit.concentrating_ability = None
            unit.concentration_rounds_left = 0
            unit.concentration_target_ids = []
    else:
        _sync_modifier(unit, area)


def on_end_concentration(
    session: Any,
    caster_id: str,
    ability_id: str | None = None,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Remove the Conjure Fey spirit when Concentration ends; further commands are disabled."""
    del full_duration_elapsed
    if ability_id is not None and ability_id != SPELL_ID:
        return
    caster = session.units.get(caster_id)
    if caster is None:
        return
    had_spirit = active_fey_spirit(caster) is not None or SPELL_ID in caster.spell_modifiers
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID]
    _sync_modifier(caster, None)
    if had_spirit:
        session._refresh_area_projection()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=lambda s, c, a, t, *, aim=None: resolve_conjure_fey(s, c, a, t, aim=aim),
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{FOLLOWUP_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == FOLLOWUP_ID,
        resolve=lambda s, c, a, t, *, aim=None: resolve_conjure_fey_command(s, c, a, t, aim=aim),
        group="c5_l4_l6",
        catalog_ids=(FOLLOWUP_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "area_preview",
    "on_end_concentration",
    "on_turn_start",
    "resolve_conjure_fey",
    "resolve_conjure_fey_command",
    "valid_area_origins",
]
