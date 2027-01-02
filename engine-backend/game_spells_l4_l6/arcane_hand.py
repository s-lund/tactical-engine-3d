"""Arcane Hand (Level 5 Evocation, Sorcerer, Wizard) — combat resolver and lifecycle hooks.

Canonical source: Spell Descriptions → Arcane Hand (p. 110),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from combat import chebyshev_distance, effective_ac
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from los import has_los, occluder_cells
from models import AreaEffect, DecisionOption, GameState, Unit, Vec2, Vec3
from srd.abilities import spellcasting_modifier, unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.arcane_hand import (
    ARCANE_HAND_AC,
    ARCANE_HAND_DURATION_ROUNDS,
    ARCANE_HAND_FOOTPRINT,
    ARCANE_HAND_MODE_LABELS,
    ARCANE_HAND_MOVE_SQUARES,
    ARCANE_HAND_RANGE_FEET,
    HUGE_OR_SMALLER_SIZES,
    clenched_fist_dice,
    forceful_hand_push_feet,
    grasping_crush_dice,
    hand_distance_to_unit,
    hand_footprint_cells,
    interposing_half_cover_active,
)
from srd.status import damage_after_traits, remove_status, sync_status


def _hand_source_id(caster_id: str) -> str:
    return f"arcane_hand:{caster_id}"


def _occupied_cells(session: Any) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    for u in session.units.values():
        if not u.dead and u.hp > 0 and getattr(u, "summon_kind", "") != "arcane_hand":
            cells.update(u.occupied_cells())
    return cells


def _is_legal_hand_origin(
    session: Any,
    caster: Unit,
    origin: tuple[int, int],
    *,
    require_unoccupied: bool,
    max_distance_squares: int,
    reference_point: tuple[int, int] | None = None,
) -> bool:
    ox, oy = origin
    cells = hand_footprint_cells((ox, oy))
    voids = getattr(session, "void_tiles", set())
    occupied = _occupied_cells(session) if require_unoccupied else set()
    for cx, cy in cells:
        if not session.grid.in_bounds(cx, cy):
            return False
        if not session.grid.is_walkable(cx, cy, occupied | voids):
            return False
    ref = reference_point if reference_point is not None else (caster.position.x, caster.position.y)
    dist = min(chebyshev_distance(ref, (cx, cy)) for cx, cy in cells)
    if dist > max_distance_squares:
        return False
    if require_unoccupied:
        occluders = occluder_cells(session.units.values(), caster.id, "")
        if not any(has_los((caster.position.x, caster.position.y), (cx, cy), occluders) for cx, cy in cells):
            return False
    return True


def _sync_hand_unit(session: Any, caster: Unit, meta: dict[str, Any]) -> Unit:
    """Create or sync the targetable, destructible Arcane Hand object Unit in `session.units`."""
    hand_id = _hand_source_id(caster.id)
    origin = (int(meta["origin"][0]), int(meta["origin"][1]))
    hand_unit = session.units.get(hand_id)
    if hand_unit is None:
        hand_unit = Unit(
            id=hand_id,
            name=f"{caster.name}'s Arcane Hand",
            kind="spiritual_weapon",
            controller=caster.controller,
            position=Vec3(x=origin[0], y=origin[1], z=0),
            hp=int(meta["hp"]),
            hp_max=int(meta["hp_max"]),
            armor_class=ARCANE_HAND_AC,
            size="large",
            footprint_w=ARCANE_HAND_FOOTPRINT,
            footprint_h=ARCANE_HAND_FOOTPRINT,
            creature_type="object",
            speed_feet=0,
            movement_max=0.0,
            movement_remaining=0.0,
            action_available=False,
            bonus_available=False,
            reaction_available=False,
            cover_degree="none",
        )
        hand_unit.summon_kind = "arcane_hand"
        hand_unit.spell_modifiers["arcane_hand_object"] = {"caster_id": caster.id}
        session.units[hand_id] = hand_unit
    else:
        hand_unit.position = Vec3(x=origin[0], y=origin[1], z=0)
        hand_unit.hp = int(meta["hp"])
        hand_unit.hp_max = int(meta["hp_max"])
        hand_unit.armor_class = ARCANE_HAND_AC
        hand_unit.dead = hand_unit.hp <= 0
    return hand_unit


def _sync_hand_area(caster: Unit, meta: dict[str, Any], session: Any | None = None) -> None:
    origin = tuple(meta["origin"])
    tiles = [Vec2(x=cx, y=cy) for cx, cy in hand_footprint_cells((int(origin[0]), int(origin[1])))]
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "arcane_hand"]
    caster.area_effects.append(
        AreaEffect(
            id=f"arcane_hand:{caster.id}",
            source_id=caster.id,
            ability_id="arcane_hand",
            label="Arcane Hand",
            origin=Vec2(x=int(origin[0]), y=int(origin[1])),
            tiles=tiles,
            rounds_left=int(caster.concentration_rounds_left or ARCANE_HAND_DURATION_ROUNDS),
            concentration=True,
            save_dc=0,
            slot_level=int(meta.get("slot_level", 5)),
        )
    )
    if session is not None:
        _sync_hand_unit(session, caster, meta)


def _release_hand_grapple(session: Any, caster: Unit, meta: dict[str, Any]) -> None:
    held_id = meta.get("grappled_target_id")
    if held_id and held_id in session.units:
        target = session.units[held_id]
        remove_status(target, spell="grapple", source=_hand_source_id(caster.id))
        sync_status(target)
    meta["grappled_target_id"] = None


def _cleanup_arcane_hand(session: Any, caster_id: str) -> None:
    session.units.pop(_hand_source_id(caster_id), None)
    caster = session.units.get(caster_id)
    if caster is None:
        return
    meta = caster.spell_modifiers.pop("arcane_hand", None)
    if isinstance(meta, dict):
        _release_hand_grapple(session, caster, meta)
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "arcane_hand"]
    if caster.concentrating_ability == "arcane_hand":
        caster.concentrating_ability = ""
        caster.concentration_rounds_left = 0
        caster.concentration_target_ids = []


def _choose_default_hand_origin(session: Any, caster: Unit, target: Unit | None) -> tuple[int, int] | None:
    if target is not None:
        tx, ty = target.position.x, target.position.y
        candidates = sorted(
            [
                (tx + dx, ty + dy)
                for dx in range(-2, 3)
                for dy in range(-2, 3)
            ],
            key=lambda p: (hand_distance_to_unit(p, target), chebyshev_distance((caster.position.x, caster.position.y), p)),
        )
        for cand in candidates:
            if _is_legal_hand_origin(session, caster, cand, require_unoccupied=True, max_distance_squares=ARCANE_HAND_RANGE_FEET // 5):
                return cand
    for r in range(1, 5):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                cand = (caster.position.x + dx, caster.position.y + dy)
                if _is_legal_hand_origin(session, caster, cand, require_unoccupied=True, max_distance_squares=ARCANE_HAND_RANGE_FEET // 5):
                    return cand
    return None


def _execute_hand_mode(
    session: Any,
    caster: Unit,
    meta: dict[str, Any],
    mode: str,
    target: Unit | None,
    *,
    is_cast_turn: bool = False,
    ability: Any = None,
) -> dict[str, Any]:
    """Execute one of the four Arcane Hand modes (or Grasping Hand crush)."""
    origin = (int(meta["origin"][0]), int(meta["origin"][1]))
    slot_level = int(meta.get("slot_level", 5))
    dice = Dice(session.rng)
    mod = spellcasting_modifier(caster, "arcane_hand")
    dc = unit_spell_save_dc(caster, "arcane_hand")
    meta["mode"] = mode

    if mode == "interposing_hand":
        _release_hand_grapple(session, caster, meta)
        session._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name}'s Arcane Hand interposes at ({origin[0]}, {origin[1]}): Half Cover and enemy Difficult Terrain.",
        )
        return {"mode": mode, "half_cover": True}

    if mode == "grasping_crush":
        held_id = meta.get("grappled_target_id")
        held = session.units.get(held_id) if held_id else None
        if held is None or held.dead or held.hp <= 0 or "grappled" not in held.conditions:
            raise ValueError("Arcane Hand is not currently grappling a living creature to crush.")
        nd = grasping_crush_dice(slot_level)
        faces = dice.roll_faces(nd, 6)
        raw_dmg = max(0, sum(faces) + mod)
        dealt = damage_after_traits(held, raw_dmg, "bludgeoning")
        held.hp = max(0, held.hp - dealt)
        if held.hp == 0:
            held.dead = True
            _release_hand_grapple(session, caster, meta)
        session._push_log(
            "damage",
            actor=caster.name,
            text=f"{caster.name}'s Grasping Hand crushes {held.name} ({nd}d6+{mod}) for {dealt} Bludgeoning damage.",
        )
        return {"mode": mode, "target_id": held.id, "damage": dealt, "dice": nd}

    if target is None or target.dead or target.hp <= 0:
        raise ValueError(f"{ARCANE_HAND_MODE_LABELS.get(mode, mode)} requires a living target within 5 feet of the hand.")
    if hand_distance_to_unit(origin, target) > 1:
        raise ValueError("Target must be within 5 feet of the Arcane Hand.")

    if mode == "clenched_fist":
        _release_hand_grapple(session, caster, meta)
        d20 = dice.d20()
        atk_bonus = caster.proficiency_bonus + mod
        target_ac = effective_ac(target)
        crit = d20 == 20
        hit = crit or (d20 != 1 and d20 + atk_bonus >= target_ac)
        dealt = 0
        nd = clenched_fist_dice(slot_level)
        if hit:
            oc_faces = (
                session._tier4_apply_overchannel(
                    caster, ability, dice, dice_count=nd * (2 if crit else 1), die_sides=8, slot_level=slot_level,
                )
                if is_cast_turn and ability is not None and hasattr(session, "_tier4_apply_overchannel")
                else None
            )
            faces = oc_faces if oc_faces is not None else dice.roll_faces(nd * (2 if crit else 1), 8)
            dealt = damage_after_traits(target, sum(faces), "force")
            target.hp = max(0, target.hp - dealt)
            if target.hp == 0:
                target.dead = True
        session._push_log(
            "attack",
            actor=caster.name,
            text=(
                f"{caster.name}'s Clenched Fist {'crits' if crit else 'hits' if hit else 'misses'} "
                f"{target.name} (d20={d20}+{atk_bonus} vs AC {target_ac})"
                + (f" for {dealt} Force damage." if hit else ".")
            ),
        )
        return {"mode": mode, "target_id": target.id, "hit": hit, "critical": crit, "damage": dealt, "dice": nd}

    if mode == "forceful_hand":
        _release_hand_grapple(session, caster, meta)
        if target.size not in HUGE_OR_SMALLER_SIZES:
            raise ValueError("Forceful Hand can only push a Huge or smaller creature.")
        save = resolve_save(
            dice,
            target=target,
            dc=dc,
            ability="STR",
            score=target.strength,
            botanical_context=getattr(session, "botanical_context", None),
        )
        pushed_squares = 0
        if not save.success:
            max_push_sq = forceful_hand_push_feet(mod) // 5
            dx = target.position.x - origin[0]
            dy = target.position.y - origin[1]
            step_x = 0 if dx == 0 else (1 if dx > 0 else -1)
            step_y = 0 if dy == 0 else (1 if dy > 0 else -1)
            if step_x == 0 and step_y == 0:
                step_x = 1
            voids = getattr(session, "void_tiles", set())
            occupied = {
                cell
                for u in session.units.values()
                if u.id != target.id and not u.dead and u.hp > 0 and getattr(u, "summon_kind", "") != "arcane_hand"
                for cell in u.occupied_cells()
            }
            for _ in range(max_push_sq):
                nx, ny = target.position.x + step_x, target.position.y + step_y
                tcells = [(nx + ox, ny + oy) for ox in range(target.footprint_w) for oy in range(target.footprint_h)]
                if all(session.grid.in_bounds(cx, cy) and session.grid.is_walkable(cx, cy, occupied | voids) for cx, cy in tcells):
                    target.position.x, target.position.y = nx, ny
                    pushed_squares += 1
                    # Hand moves with the target, remaining within 5 feet.
                    new_hand = (origin[0] + step_x, origin[1] + step_y)
                    if all(session.grid.in_bounds(cx, cy) for cx, cy in hand_footprint_cells(new_hand)):
                        origin = new_hand
                else:
                    break
            meta["origin"] = [origin[0], origin[1]]
            _sync_hand_area(caster, meta, session)
        session._push_log(
            "save",
            actor=target.name,
            text=(
                f"{target.name} {'resists' if save.success else f'is pushed {pushed_squares * 5} ft by'} "
                f"{caster.name}'s Forceful Hand (STR save DC {dc})."
            ),
        )
        return {"mode": mode, "target_id": target.id, "saved": save.success, "pushed_feet": pushed_squares * 5}

    if mode == "grasping_hand":
        _release_hand_grapple(session, caster, meta)
        if target.size not in HUGE_OR_SMALLER_SIZES:
            raise ValueError("Grasping Hand can only grapple a Huge or smaller creature.")
        if "grappled" in target.condition_immunities:
            raise ValueError("This creature is immune to the Grappled condition.")
        save = resolve_save(
            dice,
            target=target,
            dc=dc,
            ability="DEX",
            score=target.dexterity,
            botanical_context=getattr(session, "botanical_context", None),
        )
        if not save.success:
            target.status_sources.append({
                "spell": "grapple",
                "source": _hand_source_id(caster.id),
                "conditions": ["grappled"],
                "dc": dc,
                "reach": 1,
                "side": caster.controller,
                "rounds": 0,
            })
            sync_status(target)
            meta["grappled_target_id"] = target.id
        session._push_log(
            "save",
            actor=target.name,
            text=(
                f"{target.name} {'avoids' if save.success else 'is Grappled by'} "
                f"{caster.name}'s Grasping Hand (DEX save DC {dc})."
            ),
        )
        return {"mode": mode, "target_id": target.id, "grappled": not save.success, "escape_dc": dc}

    raise ValueError(f"Unsupported Arcane Hand mode: {mode}")


def resolve_arcane_hand(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: Any = (),
    *,
    aim: Vec2 | None = None,
    target_id: str | None = None,
    target_tile: Vec2 | None = None,
    mode: str | None = None,
    slot_level: int | None = None,
    **kwargs: Any,
) -> GameState:
    """Cast Arcane Hand (Action, L5+ slot, Concentration 1 min) and execute initial mode."""
    del targets, kwargs
    target_tile = target_tile if target_tile is not None else aim
    if not caster.action_available and not caster.extra_action:
        raise ValueError("Action already spent.")
    min_rank = max(5, int(getattr(ability, "paid_slot_level", None) or slot_level or 5))
    ranks = available_l4_l6_ranks(caster, min_rank)
    if not ranks:
        raise ValueError(f"No level {min_rank}+ spell slots remaining.")
    if slot_level is not None and slot_level not in ranks:
        raise ValueError(f"No level {slot_level} spell slot available.")
    chosen_rank = slot_level if slot_level is not None else ranks[0]

    target = session.units.get(target_id) if target_id else None
    if target_tile is not None:
        origin = (int(target_tile.x), int(target_tile.y))
        if not _is_legal_hand_origin(session, caster, origin, require_unoccupied=True, max_distance_squares=ARCANE_HAND_RANGE_FEET // 5):
            raise ValueError("Choose an unoccupied space you can see within 120 feet for Arcane Hand.")
    else:
        found = _choose_default_hand_origin(session, caster, target)
        if found is None:
            raise ValueError("No legal unoccupied space within 120 feet for Arcane Hand.")
        origin = found

    chosen_mode = mode
    if chosen_mode is None:
        # Placing the hand on a tile names no creature, so offer the enemies beside it.
        beside = [] if target is not None else [
            unit for unit in session.units.values()
            if unit.controller not in {caster.controller, "scenery"} and unit.hp > 0 and not unit.dead
            and hand_distance_to_unit(origin, unit) <= 1]
        if len(beside) > 1:
            picked, _ = choose(
                caster, "arcane_hand_target", "Arcane Hand: choose a creature",
                "Choose the creature beside the hand (Skip cancels before spending).",
                [DecisionOption(id=unit.id, label=unit.name) for unit in beside])
            if picked == "skip":
                session._disarm()
                return session.to_state()
            target = session.units[picked]
        elif beside:
            target = beside[0]
        if target is not None and hand_distance_to_unit(origin, target) <= 1:
            options = [
                DecisionOption(id="clenched_fist", label=ARCANE_HAND_MODE_LABELS["clenched_fist"]),
                DecisionOption(id="forceful_hand", label=ARCANE_HAND_MODE_LABELS["forceful_hand"]),
                DecisionOption(id="grasping_hand", label=ARCANE_HAND_MODE_LABELS["grasping_hand"]),
                DecisionOption(id="interposing_hand", label=ARCANE_HAND_MODE_LABELS["interposing_hand"]),
            ]
            chosen_mode, _ = choose(
                caster,
                "arcane_hand",
                "Arcane Hand: choose mode",
                "Choose an Arcane Hand action (Skip cancels before spending).",
                options,
            )
            if chosen_mode in {None, "skip"}:
                return session.to_state()
        else:
            chosen_mode = "interposing_hand"

    # Spend Action and spell slot atomically after all validations & cancel check.
    from srd.c5_tier4 import update_tier4_meta
    update_tier4_meta(caster, overchannel_cast_spell=None)
    if caster.action_available:
        caster.action_available = False
    else:
        caster.extra_action = False
    cur = getattr(caster, f"spell_slots_{chosen_rank}", 0)
    setattr(caster, f"spell_slots_{chosen_rank}", cur - 1)
    if hasattr(session, "_end_concentration") and caster.concentrating_ability:
        session._end_concentration(caster.id)
    elif caster.concentrating_ability == "arcane_hand":
        _cleanup_arcane_hand(session, caster.id)

    caster.concentrating_ability = "arcane_hand"
    caster.concentration_rounds_left = ARCANE_HAND_DURATION_ROUNDS
    caster.concentration_target_ids = [caster.id]
    meta: dict[str, Any] = {
        "caster_id": caster.id,
        "slot_level": chosen_rank,
        "ac": ARCANE_HAND_AC,
        "hp": int(caster.hp_max),
        "hp_max": int(caster.hp_max),
        "origin": [origin[0], origin[1]],
        "mode": chosen_mode,
        "grappled_target_id": None,
    }
    caster.spell_modifiers["arcane_hand"] = meta
    _sync_hand_area(caster, meta, session)
    session._push_log(
        "spell", actor=caster.name, attack_name="Arcane Hand",
        text=f"{caster.name} casts Arcane Hand (AC {ARCANE_HAND_AC}, {meta['hp']} HP, Concentration 1 min).",
    )
    _execute_hand_mode(session, caster, meta, chosen_mode, target, is_cast_turn=True, ability=ability)
    session._disarm()
    session.show_deployment_zone = False
    return session.to_state()


def resolve_arcane_hand_command(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: Any = (),
    *,
    target_id: str | None = None,
    target_tile: Vec2 | None = None,
    mode: str | None = None,
    **kwargs: Any,
) -> GameState:
    """Bonus Action follow-up: move hand up to 60 ft and execute a mode without spending a spell slot."""
    del ability, kwargs
    if not caster.bonus_available:
        raise ValueError("Bonus Action already spent.")
    meta = caster.spell_modifiers.get("arcane_hand")
    if caster.concentrating_ability != "arcane_hand" or not isinstance(meta, dict):
        raise ValueError("You do not have an active Arcane Hand to command.")

    old_origin = (int(meta["origin"][0]), int(meta["origin"][1]))
    new_origin = old_origin
    if target_tile is not None:
        cand = (int(target_tile.x), int(target_tile.y))
        if not _is_legal_hand_origin(
            session,
            caster,
            cand,
            require_unoccupied=False,
            max_distance_squares=ARCANE_HAND_MOVE_SQUARES,
            reference_point=old_origin,
        ):
            raise ValueError("Arcane Hand can move up to 60 feet to a legal space.")
        new_origin = cand

    target = session.units.get(target_id) if target_id else (targets[0] if targets else None)
    chosen_mode = mode
    if chosen_mode is None:
        options: list[DecisionOption] = []
        held_id = meta.get("grappled_target_id")
        held = session.units.get(held_id) if held_id else None
        if held is not None and not held.dead and held.hp > 0 and "grappled" in held.conditions:
            options.append(DecisionOption(id="grasping_crush", label=ARCANE_HAND_MODE_LABELS["grasping_crush"]))
        if target is not None and not target.dead and target.hp > 0 and hand_distance_to_unit(new_origin, target) <= 1:
            options.append(DecisionOption(id="clenched_fist", label=ARCANE_HAND_MODE_LABELS["clenched_fist"]))
            if target.size in HUGE_OR_SMALLER_SIZES:
                options.append(DecisionOption(id="forceful_hand", label=ARCANE_HAND_MODE_LABELS["forceful_hand"]))
                if "grappled" not in target.condition_immunities:
                    options.append(DecisionOption(id="grasping_hand", label=ARCANE_HAND_MODE_LABELS["grasping_hand"]))
        options.append(DecisionOption(id="interposing_hand", label=ARCANE_HAND_MODE_LABELS["interposing_hand"]))
        chosen_mode, _ = choose(
            caster,
            "arcane_hand_command",
            "Arcane Hand: choose command",
            "Choose an Arcane Hand command (Skip cancels before spending).",
            options,
        )
        if chosen_mode in {None, "skip"}:
            return session.to_state()

    # Validate before spending Bonus Action (atomic rejection).
    if chosen_mode in {"clenched_fist", "forceful_hand", "grasping_hand"}:
        if target is None or target.dead or target.hp <= 0:
            raise ValueError("Choose a living target within 5 feet of the Arcane Hand.")
        if hand_distance_to_unit(new_origin, target) > 1:
            raise ValueError("Target must be within 5 feet of the Arcane Hand.")
        if chosen_mode in {"forceful_hand", "grasping_hand"} and target.size not in HUGE_OR_SMALLER_SIZES:
            raise ValueError(f"{ARCANE_HAND_MODE_LABELS[chosen_mode]} requires a Huge or smaller creature.")
        if chosen_mode == "grasping_hand" and "grappled" in target.condition_immunities:
            raise ValueError("This creature is immune to the Grappled condition.")
    elif chosen_mode == "grasping_crush":
        held_id = meta.get("grappled_target_id")
        held = session.units.get(held_id) if held_id else None
        if held is None or held.dead or held.hp <= 0 or "grappled" not in held.conditions:
            raise ValueError("Arcane Hand is not currently grappling a living creature to crush.")

    caster.bonus_available = False
    meta["origin"] = [new_origin[0], new_origin[1]]
    _sync_hand_area(caster, meta, session)
    _execute_hand_mode(session, caster, meta, chosen_mode, target)
    return session.to_state()


def damage_arcane_hand(session: Any, caster_id: str, amount: int) -> bool:
    """Apply damage to an active Arcane Hand (AC 20, HP = caster HP max). Returns True if destroyed."""
    caster = session.units.get(caster_id)
    if caster is None:
        return False
    meta = caster.spell_modifiers.get("arcane_hand")
    if not isinstance(meta, dict):
        return False
    meta["hp"] = max(0, int(meta["hp"]) - max(0, int(amount)))
    hand_unit = session.units.get(_hand_source_id(caster_id))
    if hand_unit is not None:
        hand_unit.hp = int(meta["hp"])
        hand_unit.dead = hand_unit.hp <= 0
    if meta["hp"] == 0:
        _cleanup_arcane_hand(session, caster_id)
        session._push_log("spell", actor=caster.name, text=f"{caster.name}'s Arcane Hand is destroyed; the spell ends.")
        return True
    return False


def on_damage(
    session: Any, unit: Unit, amount: int, *, source: Any = None, melee: bool = False
) -> None:
    """Route combat damage dealt to the targetable Arcane Hand object Unit through `damage_arcane_hand`."""
    del source, melee
    if amount <= 0:
        return
    obj_meta = getattr(unit, "spell_modifiers", {}).get("arcane_hand_object")
    if not isinstance(obj_meta, dict):
        return
    caster_id = obj_meta.get("caster_id")
    if not caster_id:
        return
    caster = session.units.get(caster_id)
    if caster is None:
        session.units.pop(unit.id, None)
        return
    meta = caster.spell_modifiers.get("arcane_hand")
    if not isinstance(meta, dict):
        session.units.pop(unit.id, None)
        return
    # `_hurt` already decremented `unit.hp`; compute delta vs tracked `meta["hp"]` and delegate cleanly.
    target_hp = max(0, int(unit.hp))
    delta = max(0, int(meta["hp"]) - target_hp)
    if delta > 0:
        damage_arcane_hand(session, caster_id, delta)
    elif target_hp == 0:
        damage_arcane_hand(session, caster_id, int(meta["hp"]))


def difficult_terrain_for_unit(session: Any, unit: Unit) -> set[tuple[int, int]]:
    """Interposing Hand: hand's space is Difficult Terrain for enemies of the caster."""
    cells: set[tuple[int, int]] = set()
    for src in session.units.values():
        if src.controller == unit.controller:
            continue
        meta = src.spell_modifiers.get("arcane_hand")
        if isinstance(meta, dict) and meta.get("mode") == "interposing_hand" and meta.get("origin"):
            ox, oy = int(meta["origin"][0]), int(meta["origin"][1])
            cells.update(hand_footprint_cells((ox, oy)))
    return cells


def on_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    del full_duration_elapsed
    if ability_id != "arcane_hand":
        return
    _cleanup_arcane_hand(session, caster_id)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:arcane_hand",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("arcane_hand",),
        match=lambda ability: ability.id == "arcane_hand",
        resolve=resolve_arcane_hand,
    ),
    ResolverEntry(
        name="c5_l4_l6:arcane_hand_command",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("arcane_hand_command",),
        match=lambda ability: ability.id == "arcane_hand_command",
        resolve=resolve_arcane_hand_command,
    ),
)

__all__ = [
    "RESOLVERS",
    "area_preview",
    "damage_arcane_hand",
    "difficult_terrain_for_unit",
    "interposing_half_cover_active",
    "on_damage",
    "on_end_concentration",
    "resolve_arcane_hand",
    "resolve_arcane_hand_command",
    "valid_area_origins",
]


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return unoccupied 2x2 Large origin cells within 120 ft for Arcane Hand."""
    if ability.id != "arcane_hand":
        return None
    return [
        (x, y)
        for x in range(session.grid.width)
        for y in range(session.grid.height)
        if _is_legal_hand_origin(
            session,
            caster,
            (x, y),
            require_unoccupied=True,
            max_distance_squares=ARCANE_HAND_RANGE_FEET // 5,
        )
    ]


def area_preview(
    session: Any, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    """Preview the 2x2 Large Arcane Hand footprint."""
    del caster
    if ability.id != "arcane_hand":
        return None
    cells = [
        (aim.x + dx, aim.y + dy)
        for dx in range(2)
        for dy in range(2)
        if 0 <= aim.x + dx < session.grid.width and 0 <= aim.y + dy < session.grid.height
    ]
    return cells, []
