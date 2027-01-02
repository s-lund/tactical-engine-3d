"""Shared combat targeting and legal-target projection predicates (R6 C3a).

Separates legal target projection and weapon/ability/object targeting
predicates from combat mutation so preview (`to_state` / `_targeting_lists`)
and execution (`_attack`, `_resolve_held_weapon`, `_cast_*`) share the exact
same backend legality rules.

Zero top-level runtime imports from `game` or `game_*` mixins to avoid circular
imports.
"""
from __future__ import annotations

from combat import (
    attack_action_id,
    can_afford_attack,
    can_attack_target,
    effective_ac,
    hit_chance,
    is_ranged,
    unseen_attack_flags,
)
from combat_preview import ability_target_preview, weapon_target_preview
from los import cover_between, cover_bonus, has_los, occluder_cells
from models import AttackableUnit, Unit, Vec2, Vec3
from srd.abilities import get_ability, is_weapon_attack, legal_targets
from srd.attack import estimated_hit_chance
from srd.carried_light import torch_profile
from srd.champion import critical_threshold
from srd.creatures_borders import is_regenerating_at_zero
from srd.feature_rules import incapacitated
from srd.status import attack_flags
from srd.status_catalog import AREA_SPELLS
from srd.w4_utility import mage_hand_targets


def legal_ability_targets(session, caster: Unit, ability) -> list[Unit]:
    """Return legal unit targets for `ability` using the single shared backend rule."""
    if ability.id == "revivify":
        return session._revivify_targets(caster)
    if ability.id == "mage_hand":
        return mage_hand_targets(session, caster)
    return legal_targets(
        caster,
        ability,
        session.units.values(),
        botanical_context=getattr(session, "botanical_context", None),
    )


def legal_ability_target_map(session, caster: Unit, ability) -> dict[str, Unit]:
    """Return `{unit_id: Unit}` for legal targets of `ability`."""
    return {unit.id: unit for unit in legal_ability_targets(session, caster, ability)}


def legal_empty_ability_tiles(session, actor: Unit, ability) -> list[Vec2]:
    """Return legal empty-tile destinations for teleport/jump/summon abilities."""
    if ability.id == "jump_leap":
        return session._jump_leap_tiles(actor)
    if ability.id == "blink_steps":
        return session._blink_steps_tiles(actor)
    if ability.id in {
        "wild_companion",
        "familiar_reappear",
        "unseen_servant",
        "command_unseen_servant",
    }:
        return session._wave_d2_empty_tiles(actor, ability)
    return session._misty_tiles(actor)


def area_aim_tiles_for_session(
    session,
    selected: Unit | None,
    armed,
) -> list[Vec2]:
    """Return valid aim tiles for the currently armed area spell or breath weapon."""
    if selected is None:
        return []
    armed_id = session.armed_action_id
    if armed_id in AREA_SPELLS:
        return session._area_aim_tiles(selected, armed)
    if armed_id == "breath_weapon":
        return [
            Vec2(x=x, y=y)
            for x in range(session.grid.width)
            for y in range(session.grid.height)
            if (x, y) != (selected.position.x, selected.position.y)
            and max(abs(x - selected.position.x), abs(y - selected.position.y)) <= 6
        ]
    return []


def torch_attack_preview(actor: Unit):
    """Build an immutable AttackPreviewProfile for a held lit torch strike."""
    from game_botanical_support_actions import AttackPreviewProfile

    numbers = torch_profile(actor)
    numbers["weapon_properties"] = tuple(numbers["weapon_properties"])
    return AttackPreviewProfile.model_validate(numbers)


def can_prepare_weapon_targeting(session, actor: Unit, *, preview=None) -> bool:
    """Return whether `actor` is ready to project weapon/torch strike targets."""
    if preview is None:
        return is_weapon_attack(actor) and session._can_afford_attack(actor)
    from game_botanical_support_actions import attack_preview_value

    return (
        bool(attack_preview_value(actor, preview, "attack_name"))
        and attack_preview_value(actor, preview, "attack_kind") in {"melee", "ranged_weapon"}
        and not incapacitated(actor)
        and can_afford_attack(
            actor,
            attack_remaining=bool(session._remaining_attack_strikes(actor)),
            preview=preview,
        )
    )


def living_weapon_targets(session) -> list[Unit]:
    """Return AI combatants eligible for weapon-strike target evaluation."""
    return [
        unit
        for unit in session.units.values()
        if unit.controller == "ai"
        and (unit.hp > 0 or is_regenerating_at_zero(unit))
        and not unit.surrendered
    ]


def can_weapon_target(
    session,
    attacker: Unit,
    defender: Unit,
    *,
    occupied: set[tuple[int, int]] | None = None,
    preview=None,
) -> bool:
    """Shared weapon-target legality predicate for preview, execution, and AI."""
    occ = session._occupied(except_unit_id=attacker.id) if occupied is None else occupied
    return can_attack_target(
        session.grid,
        attacker,
        defender,
        occ,
        session.units.values(),
        botanical_context=getattr(session, "botanical_context", None),
        preview=preview,
    )


def weapon_strike_tiles(
    session,
    actor: Unit,
    enemies: list[Unit],
    occupied: set[tuple[int, int]],
    *,
    preview=None,
) -> list[Vec2]:
    """Project reachable tiles from which a melee attacker can strike an enemy."""
    if is_ranged(actor, preview=preview):
        return []
    strike_tiles: list[Vec2] = []
    if getattr(session, "_botanical_scene_owner", None) is not None:
        from game_botanical_support_actions import actual_ground_strike_origins

        strike_tiles.extend(
            Vec2(x=x, y=y)
            for x, y in actual_ground_strike_origins(
                session, actor, enemies, preview=preview
            )
        )
    else:
        actor_pos = (actor.position.x, actor.position.y)
        for (x, y), _result in session._reachable.items():
            if (x, y) == actor_pos:
                continue
            probe = actor.model_copy(
                update={"position": Vec3(x=x, y=y, z=actor.position.z)}
            )
            if any(
                can_weapon_target(
                    session, probe, enemy, occupied=occupied, preview=preview
                )
                for enemy in enemies
            ):
                strike_tiles.append(Vec2(x=x, y=y))
    strike_tiles.sort(key=lambda tile: (tile.x, tile.y))
    return strike_tiles


def is_breakable_object(unit: Unit) -> bool:
    """Return whether `unit` is a breakable authored object or native monster web."""
    return unit.controller == "scenery" and unit.kind in ("authored_object", "monster_web")


def object_strike_legal(session, actor: Unit, target: Unit, *, unarmed: bool = False):
    """Shared legality check for attacking an authored object or native monster web.

    Used identically by both preview (`legal_object_attack_targets`) and
    execution (`AuthoredObjectAttackMixin._attack`).
    """
    if (
        actor.controller != "player"
        or actor.id != session.selected_unit_id
        or not session._is_own_turn(actor)
        or actor.hp <= 0
        or actor.dead
        or incapacitated(actor)
        or not (actor.action_available or session._remaining_attack_strikes(actor))
    ):
        raise ValueError("object_strike_requires_actual_ordinary_attack_action")
    session._check_object_projection(target)
    profile = session._held_object_profile(actor, target, unarmed=unarmed)
    if session._object_measured_context() is not None:
        from game_authored_object_measured import measured_object_attack_geometry

        return measured_object_attack_geometry(session, actor, target, profile)
    if (
        any(height for _, _, height in session.grid.heights)
        or actor.position.z
        or target.position.z
        or actor.flight_altitude_feet
        or target.flight_altitude_feet
    ):
        raise ValueError("ordinary_grid_object_preparation_refuses_measured_geometry")
    walls = set(session.void_tiles)
    if session.botanical_context is not None:
        if any(cell.height_feet for cell in session.botanical_context.geometry.surfaces):
            raise ValueError("ordinary_grid_object_preparation_refuses_measured_geometry")
        walls |= {
            (cell.x, cell.y) for cell in session.botanical_context.geometry.blocked_cells
        }
    blocked = walls | occluder_cells(session.units.values(), actor.id, target.id)
    attached = (
        target.kind == "monster_web"
        and session._native_web_row(target.id).target_hero == actor.id
    )
    if cover_between(actor, target, session.units.values()) == "total" or not any(
        5 * max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= profile.range_feet
        and (has_los(a, b, blocked) or attached and a == b and a not in walls)
        for a in actor.occupied_cells()
        for b in target.occupied_cells()
    ):
        raise ValueError("object_attack_range_or_clear_path")
    return profile


def object_target_preview(
    session,
    actor: Unit,
    target: Unit,
    profile,
    *,
    context=None,
    unarmed: bool = False,
) -> AttackableUnit:
    """Build an AttackableUnit preview for a legal breakable-object target."""
    units = list(session.units.values())
    bless = 2 if "blessed" in actor.conditions else 0
    dark = set(target.occupied_cells()).issubset(actor.unlit_cells)
    adv, dis = attack_flags(actor, target, units, botanical_context=context)
    unseen_adv, unseen_dis = unseen_attack_flags(
        actor, target, units, botanical_context=context
    )
    dis |= unseen_dis or dark or "vicious_mockery" in actor.conditions
    target_ac = effective_ac(target) + cover_bonus(
        actor, target, units, botanical_context=context
    )
    if unarmed:
        chance = estimated_hit_chance(
            profile.attack_bonus,
            target_ac,
            advantage=adv or unseen_adv or actor.steady_aim,
            disadvantage=dis or "enfeebled_next" in actor.conditions,
            extra_bonus=bless,
            critical_threshold=critical_threshold(actor, "melee"),
        )
    else:
        chance = hit_chance(
            actor,
            target,
            units,
            extra_bonus=bless,
            extra_disadvantage=dark or "vicious_mockery" in actor.conditions,
            botanical_context=context,
        )
    return AttackableUnit(
        unit_id=target.id,
        hit_chance=chance,
        attack_bonus=profile.attack_bonus,
        target_ac=target_ac,
        attack_name=profile.attack_name,
        disadvantage=dis,
    )


def legal_object_attack_targets(session, selected: Unit) -> list[AttackableUnit]:
    """Project AttackableUnit rows for legal authored objects and native webs."""
    if (
        getattr(session, "_authored_object_owner", None) is None
        and getattr(session, "_monster_web_context", None) is None
    ):
        return []
    armed = session.armed_action_id
    if armed not in (None, attack_action_id(selected.attack_name), "unarmed_strike"):
        return []
    if session._pending is not None or session.pending_decision is not None:
        return []
    context = session._object_measured_context()
    unarmed = armed == "unarmed_strike"
    previews: list[AttackableUnit] = []
    for target in session.units.values():
        if not is_breakable_object(target):
            continue
        try:
            profile = object_strike_legal(session, selected, target, unarmed=unarmed)
        except ValueError:
            continue
        previews.append(
            object_target_preview(
                session,
                selected,
                target,
                profile,
                context=context,
                unarmed=unarmed,
            )
        )
    return previews


def project_targeting_lists(
    session,
    selected: Unit | None,
) -> tuple[list[Vec2], list[AttackableUnit], list[Vec2]]:
    """Project `(strike_tiles, attackable_units, ability_tiles)` for `selected`."""
    strike_tiles: list[Vec2] = []
    attackable: list[AttackableUnit] = []
    ability_tiles: list[Vec2] = []
    if selected is None or selected.controller != "player":
        return strike_tiles, attackable, ability_tiles
    armed = session.armed_action_id
    preview = None
    if armed == "torch_strike" and selected.carried_light.get("item") == "torch":
        preview = torch_attack_preview(selected)
    if armed and armed in session._available_ability_ids(selected):
        ability = session._effective_ability(selected, get_ability(armed))
        if armed == "fly":
            return session._fly_targeting(selected, ability)
        if armed in AREA_SPELLS:
            aim = getattr(session, "status_aim", None)
            if aim is not None:
                ability_tiles = session._area_shape(selected, ability, aim)
                attackable = [
                    ability_target_preview(
                        session,
                        selected,
                        ability,
                        unit,
                        selected=unit.id in session.selected_target_ids,
                        is_area_occupant=True,
                    )
                    for unit in session._area_occupants(selected, ability, aim)
                ]
            return strike_tiles, attackable, ability_tiles
        selected_set = set(session.selected_target_ids)
        for target in legal_ability_targets(session, selected, ability):
            attackable.append(
                ability_target_preview(
                    session,
                    selected,
                    ability,
                    target,
                    selected=target.id in selected_set,
                )
            )
        attackable.sort(key=lambda item: item.unit_id)
        for item in attackable:
            unit = session.units[item.unit_id]
            for x, y in unit.occupied_cells():
                strike_tiles.append(Vec2(x=x, y=y))
        strike_tiles.sort(key=lambda tile: (tile.x, tile.y))
        if ability.target_filter == "empty_tile" or ability.id == "misty_step":
            ability_tiles = legal_empty_ability_tiles(session, selected, ability)
        return strike_tiles, attackable, ability_tiles

    if can_prepare_weapon_targeting(session, selected, preview=preview):
        occupied = session._occupied(except_unit_id=selected.id)
        living_enemies = living_weapon_targets(session)
        weapon_armed = preview is None and session.armed_action_id in {
            attack_action_id(selected.attack_name),
            "reckless_attack",
        }
        for unit in living_enemies:
            if can_weapon_target(
                session, selected, unit, occupied=occupied, preview=preview
            ):
                attackable.append(
                    weapon_target_preview(
                        session,
                        selected,
                        unit,
                        preview=preview,
                        weapon_armed=weapon_armed,
                    )
                )
        strike_tiles = weapon_strike_tiles(
            session, selected, living_enemies, occupied, preview=preview
        )

    attackable.extend(legal_object_attack_targets(session, selected))
    attackable.sort(key=lambda item: item.unit_id)
    return strike_tiles, attackable, ability_tiles
