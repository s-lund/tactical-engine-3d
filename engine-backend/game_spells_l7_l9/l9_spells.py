"""Level 9 SRD 5.2 combat spell resolvers and lifecycle hooks (11 spells incl. Wish).

Canonical authority: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE:
- Foresight (p. 134; 1-minute cast, combat D20/attack hooks + exploration)
- Mass Heal (p. 147)
- Meteor Swarm (p. 149)
- Power Word Heal (p. 154)
- Power Word Kill (p. 154)
- Prismatic Wall (pp. 155–156)
- Storm of Vengeance (pp. 165–166)
- Time Stop (p. 169)
- True Resurrection (pp. 170–171; 1-hour cast, exploration + helper)
- Weird (p. 174)
- Wish (p. 175; primary SRD mode: duplicating any L0–L8 spell)
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from combat import chebyshev_distance, facing_toward
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from game_spells_l7_l9._common import (
    apply_instant_death,
    apply_prismatic_ray,
    cell_dist_to_unit,
    finish_cast,
    grid_sphere_cells,
    hurt_l7_l9,
    ignite_flammables,
    living_combatants,
    min_cell_dist,
    nearest_open_cell,
    spend_l7_l9_cast,
    valid_range_origins,
)
from game_spells_l7_l9.l7_spells import revive_unit_resurrection
from los import has_los, occluder_cells
from models import (
    AreaEffect,
    CombatTargetResult,
    DecisionOption,
    ImpactSpec,
    ProjectileSpec,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, unit_spell_save_dc
from srd.dice import Dice
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.spells_l7_l9.catalog import PRISMATIC_LAYERS
from srd.status import remove_status, sync_status


# ---------------------------------------------------------------------------
# 1. Foresight (p. 134 — 1-minute cast, exploration + combat D20 hooks)
# ---------------------------------------------------------------------------

def apply_foresight_buff(units: Any, caster: Unit, target: Unit) -> None:
    """Apply 8-hour Foresight; casting again ends any prior Foresight from the same caster."""
    for u in units:
        if any(e.get("spell") == "foresight" and e.get("source") == caster.id for e in u.status_sources):
            remove_status(u, spell="foresight", source=caster.id)
            u.conditions = [c for c in u.conditions if c != "foresight"]
            u.timed_conditions.pop("foresight", None)
    target.status_sources.append({
        "spell": "foresight", "source": caster.id, "side": caster.controller, "slot": 9,
        "rounds": 4800, "conditions": ["foresight"],
    })
    target.timed_conditions["foresight"] = 4800
    sync_status(target)


def resolve_foresight(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not getattr(session, "_wish_duplicating", False) and ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    target = targets[0] if targets else caster
    spend_l7_l9_cast(session, caster, ability)
    apply_foresight_buff(session.units.values(), caster, target)
    session._push_log(
        "buff", actor=caster.name, target=target.name, attack_name="Foresight",
        text=f"{caster.name} bestows Foresight on {target.name} (8 hours): Advantage on all D20 Tests, and attackers have Disadvantage against them!",
    )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", target_ids=[target.id],
        impact=ImpactSpec(style="buff", asset="foresight", origin=t_pos, target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 2. Mass Heal (p. 147)
# ---------------------------------------------------------------------------

def resolve_mass_heal(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    unit_list = list(session.units.values())
    allies = [
        u for u in unit_list
        if u.controller == caster.controller
        and not u.dead
        and u.hp < u.hp_max
        and "healing_blocked" not in u.conditions
        and min_cell_dist(caster, u) <= 12
        and observer_can_see(caster, u, unit_list)
    ]
    if not allies:
        raise ValueError("No injured visible creature within 60 feet can regain Hit Points.")
    spend_l7_l9_cast(session, caster, ability)
    # Prioritize most-injured allies cleanly up to 700 HP total pool
    allies.sort(key=lambda u: (u.hp, -(u.hp_max - u.hp), u.id))
    pool = 700
    results: list[CombatTargetResult] = []
    cured_total = 0
    for u in allies:
        if pool <= 0:
            break
        missing = max(0, u.hp_max - max(0, u.hp))
        give = min(pool, missing)
        if give <= 0:
            continue
        pool -= give
        was_down = u.hp <= 0
        u.hp = max(0, u.hp) + give
        if was_down and u.hp > 0:
            session._stand_up(u)
        # SRD p. 147: Creatures healed also have Blinded, Deafened, and Poisoned removed.
        for cond in ("blinded", "deafened", "poisoned"):
            if cond in u.conditions:
                remove_status(u, condition=cond)
                u.conditions = [c for c in u.conditions if c != cond]
                cured_total += 1
        sync_status(u)
        session._push_log(
            "heal", actor=caster.name, target=u.name, heal=give, attack_name="Mass Heal",
            text=f"Mass Heal restores {give} HP to {u.name} ({u.hp}/{u.hp_max} HP) and purges Blinded, Deafened, and Poisoned.",
        )
        results.append(CombatTargetResult(unit_id=u.id, heal=give, outcome="hit"))
    origin_v = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(
        caster, allies[0], ability=ability, outcome="hit", heal=sum(r.heal for r in results),
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="heal", asset="mass_heal", origin=origin_v, target=origin_v,
            tiles=[Vec2(x=u.position.x, y=u.position.y) for u in allies],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 3. Meteor Swarm (p. 149)
# ---------------------------------------------------------------------------

def _meteor_swarm_points(session: Any, caster: Unit, primary: tuple[int, int], mode: str) -> list[tuple[int, int]]:
    grid = session.grid
    px, py = primary
    pts: list[tuple[int, int]] = [(px, py)]
    if mode == "foes":
        foes = [
            u for u in living_combatants(session)
            if u.controller != caster.controller and (u.position.x, u.position.y) != (px, py)
        ]
        foes.sort(key=lambda u: chebyshev_distance(primary, (u.position.x, u.position.y)))
        for f in foes:
            c = (f.position.x, f.position.y)
            if c not in pts:
                pts.append(c)
            if len(pts) == 4:
                break
    offsets = [(4, 0), (-4, 0), (0, 4), (0, -4)] if mode != "line" else [(3, 0), (-3, 0), (6, 0), (-6, 0)]
    for dx, dy in offsets:
        if len(pts) >= 4:
            break
        nx = max(0, min(grid.width - 1, px + dx))
        ny = max(0, min(grid.height - 1, py + dy))
        if (nx, ny) not in pts:
            pts.append((nx, ny))
    # Guarantee 4 distinct points if grid allows
    for x in range(grid.width):
        for y in range(grid.height):
            if len(pts) >= 4:
                break
            if (x, y) not in pts:
                pts.append((x, y))
        if len(pts) >= 4:
            break
    return pts[:4]


def resolve_meteor_swarm(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a primary impact point for Meteor Swarm.")
    mode, _ = choose(
        caster, "meteor_swarm", "Meteor Swarm · Four Impact Points",
        "Direct the four blazing meteors (each a 40-ft-radius Sphere; creatures affected at most once). Skip cancels.",
        [
            DecisionOption(id="foes", label="Target Enemy Positions (primary point + up to 3 foes)"),
            DecisionOption(id="quadrants", label="Four-Quadrant Barrage around chosen point"),
            DecisionOption(id="line", label="Carpet-Bomb Line across the battlefield"),
        ],
    )
    if mode == "skip":
        return finish_cast(session, caster)
    points = _meteor_swarm_points(session, caster, (aim.x, aim.y), mode)
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "meteor_swarm")
    dice = Dice(session.rng)
    raw_fire = dice.roll(20, 6)
    raw_bludg = dice.roll(20, 6)
    all_cells: set[tuple[int, int]] = set()
    for pt in points:
        all_cells.update(grid_sphere_cells(pt, 8, session.grid))
    # SRD p. 149: A creature in more than one fiery Sphere is affected only once.
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if not (set(u.occupied_cells()) & all_cells):
            continue
        save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        f_dmg = raw_fire // 2 if save.success else raw_fire
        b_dmg = raw_bludg // 2 if save.success else raw_bludg
        dealt = hurt_l7_l9(
            session, u, f_dmg + b_dmg, dice,
            damage_type="fire", source=caster, spell="meteor_swarm",
            components=[(f_dmg, "fire"), (b_dmg, "bludgeoning")],
        )
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Meteor Swarm",
            text=f"Meteor Swarm obliterates {u.name} for {dealt} Fire & Bludgeoning damage (DEX {save.total} vs DC {dc})!",
        )
        results.append(CombatTargetResult(
            unit_id=u.id, damage=dealt, damage_type="fire",
            outcome="hit", save_success=save.success, downed=u.hp <= 0,
        ))
    # Damage nonmagical unattended objects & ignite flammables
    ignite_flammables(session, all_cells)
    for prop in list(session.units.values()):
        if prop.controller == "scenery" and not prop.dead and prop.object_damageable and not prop.object_magical:
            if set(prop.occupied_cells()) & all_cells:
                prop.hp = max(0, prop.hp - (raw_fire + raw_bludg))
                if prop.hp <= 0:
                    prop.dead = True
    origin_v = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="fire",
        projectile=ProjectileSpec(
            style="orb", asset="fireball", origin=origin_v, target=aim,
            facing=facing_toward((origin_v.x, origin_v.y), (aim.x, aim.y)), miss_end=aim,
        ),
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="column", asset="meteor_swarm", origin=origin_v, target=aim,
            tiles=[Vec2(x=x, y=y) for x, y in sorted(all_cells)],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 4. Power Word Heal (p. 154)
# ---------------------------------------------------------------------------

def resolve_power_word_heal(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a visible creature within 60 feet for Power Word Heal.")
    if len(targets) >= 2:
        from srd.c5_tier4 import has_words_of_creation
        if not has_words_of_creation(caster):
            raise ValueError("Power Word Heal targets only one creature.")
        if len(targets) > 2 or min_cell_dist(targets[0], targets[1]) > 2:
            raise ValueError("Words of Creation requires the second target to be within 10 feet of the first.")
    curable = ("charmed", "frightened", "paralyzed", "poisoned", "stunned")
    valid_targets = [
        t for t in targets
        if not t.dead and min_cell_dist(caster, t) <= 12
        and (
            (t.hp < t.hp_max and "healing_blocked" not in t.conditions)
            or any(c in t.conditions for c in (*curable, "prone"))
        )
    ]
    if not valid_targets:
        raise ValueError("Target is already at full Hit Points with no curable conditions.")
    spend_l7_l9_cast(session, caster, ability)
    results: list[CombatTargetResult] = []
    for target in valid_targets:
        healed = 0
        if "healing_blocked" not in target.conditions and target.hp < target.hp_max:
            was_down = target.hp <= 0
            healed = target.hp_max - max(0, target.hp)
            target.hp = target.hp_max
            if was_down:
                session._stand_up(target)
        cleared: list[str] = []
        for cond in curable:
            if cond in target.conditions:
                remove_status(target, condition=cond)
                target.conditions = [c for c in target.conditions if c != cond]
                cleared.append(cond.title())
        stood = False
        if "prone" in target.conditions and target.reaction_available:
            target.reaction_available = False
            target.conditions = [c for c in target.conditions if c != "prone"]
            stood = True
        sync_status(target)
        bits = [f"restores {healed} HP (full {target.hp}/{target.hp_max})"]
        if cleared:
            bits.append(f"ends {', '.join(cleared)}")
        if stood:
            bits.append("stands up using Reaction")
        session._push_log(
            "heal", actor=caster.name, target=target.name, heal=healed, attack_name="Power Word Heal",
            text=f"{caster.name} speaks Power Word Heal on {target.name}: {'; '.join(bits)}!",
        )
        results.append(CombatTargetResult(unit_id=target.id, heal=healed, outcome="hit"))
    first = valid_targets[0]
    t_pos = Vec2(x=first.position.x, y=first.position.y)
    session._queue_ability_playback(
        caster, first, ability=ability, outcome="hit", heal=sum(r.heal for r in results),
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="heal", asset="power_word_heal",
            origin=Vec2(x=caster.position.x, y=caster.position.y), target=t_pos,
            tiles=[Vec2(x=u.position.x, y=u.position.y) for u in valid_targets],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 5. Power Word Kill (p. 154)
# ---------------------------------------------------------------------------

def resolve_power_word_kill(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a visible creature within 60 feet for Power Word Kill.")
    if len(targets) >= 2:
        from srd.c5_tier4 import has_words_of_creation
        if not has_words_of_creation(caster):
            raise ValueError("Power Word Kill targets only one creature.")
        if len(targets) > 2 or min_cell_dist(targets[0], targets[1]) > 2:
            raise ValueError("Words of Creation requires the second target to be within 10 feet of the first.")
    valid_targets = [t for t in targets if not t.dead and t.hp > 0 and min_cell_dist(caster, t) <= 12]
    if not valid_targets:
        raise ValueError("No living target within 60 feet.")
    spend_l7_l9_cast(session, caster, ability)
    dice = Dice(session.rng)
    results: list[CombatTargetResult] = []
    for target in valid_targets:
        if target.hp <= 100:
            killed = apply_instant_death(session, caster, target, "power_word_kill", "Power Word Kill")
            results.append(CombatTargetResult(unit_id=target.id, outcome="hit", downed=killed))
        else:
            # SRD 5.2 p. 154: Otherwise, it takes 12d12 Psychic damage.
            raw = dice.roll(12, 12)
            dealt = hurt_l7_l9(session, target, raw, dice, damage_type="psychic", source=caster, spell="power_word_kill")
            session._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Power Word Kill",
                text=f"Power Word Kill lashes {target.name} ({target.hp + dealt} HP > 100) for {dealt} Psychic damage!",
            )
            results.append(CombatTargetResult(unit_id=target.id, damage=dealt, damage_type="psychic", outcome="hit", downed=target.hp <= 0))
    first = valid_targets[0]
    t_pos = Vec2(x=first.position.x, y=first.position.y)
    session._queue_ability_playback(
        caster, first, ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="psychic",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="sound", asset="power_word_kill",
            origin=Vec2(x=caster.position.x, y=caster.position.y), target=t_pos,
            tiles=[Vec2(x=u.position.x, y=u.position.y) for u in valid_targets],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 6. Prismatic Wall (pp. 155–156)
# ---------------------------------------------------------------------------

def _prismatic_wall_shapes(grid: Any, center: tuple[int, int]) -> dict[str, tuple[str, list[tuple[int, int]]]]:
    cx, cy = center
    out: dict[str, tuple[str, list[tuple[int, int]]]] = {}
    # East-West wall (up to 90 ft / 18 tiles)
    ew_w = min(grid.width, 18)
    ew_x0 = max(0, min(grid.width - ew_w, cx - ew_w // 2))
    out["ew"] = (f"East–West Wall · {ew_w * 5} ft long · 7 layers", [(x, cy) for x in range(ew_x0, ew_x0 + ew_w)])
    # North-South wall
    ns_h = min(grid.height, 18)
    ns_y0 = max(0, min(grid.height - ns_h, cy - ns_h // 2))
    out["ns"] = (f"North–South Wall · {ns_h * 5} ft long · 7 layers", [(cx, y) for y in range(ns_y0, ns_y0 + ns_h)])
    # 30-ft diameter globe (radius 3 perimeter ring)
    r = 3
    ring = sorted({
        (x, y)
        for x in range(cx - r, cx + r + 1)
        for y in range(cy - r, cy + r + 1)
        if grid.in_bounds(x, y) and max(abs(x - cx), abs(y - cy)) == r
    })
    if ring:
        out["globe"] = ("30-ft-Diameter Globe · 7 layers", ring)
    return out


def _sync_prismatic_wall_counter_flag(session: Any) -> None:
    has_wall = any(
        a.ability_id == "prismatic_wall" and a.meta.get("layers")
        for u in session.units.values()
        for a in u.area_effects
    )
    for u in session.units.values():
        if u.controller == "player" and not u.dead and has_wall:
            u.spell_modifiers["prismatic_wall_counter_available"] = {"active": True}
        else:
            u.spell_modifiers.pop("prismatic_wall_counter_available", None)


def counter_prismatic_wall_layer(session: Any, area: AreaEffect, method: str) -> tuple[bool, str]:
    """Destroy the outermost intact layer strictly in order 1 (Red) -> 7 (Violet), SRD p. 155."""
    layers = list(area.meta.get("layers", ()))
    if not layers:
        return False, "Prismatic Wall has no layers remaining."
    front = layers[0]
    expected = PRISMATIC_LAYERS[front - 1]["destroy"]
    lname = PRISMATIC_LAYERS[front - 1]["name"]
    if method != expected:
        return False, f"The {lname} layer (layer {front}) is still intact and resists {method}; it requires {expected}."
    layers.pop(0)
    area.meta["layers"] = layers
    if not layers:
        for u in session.units.values():
            u.area_effects = [a for a in u.area_effects if a.id != area.id]
        _sync_prismatic_wall_counter_flag(session)
        return True, f"The {lname} layer shatters — the Prismatic Wall vanishes!"
    next_name = PRISMATIC_LAYERS[layers[0] - 1]["name"]
    return True, f"The {lname} layer shatters! The {next_name} layer is now outermost ({len(layers)} layers remain)."


def _trigger_prismatic_wall_glare(session: Any, caster: Unit, area: AreaEffect, unit: Unit) -> None:
    """Foes seeing the wall within 20 ft (4 sq) make CON save or Blinded 1 min (p. 155)."""
    if unit.dead or unit.hp <= 0 or unit.controller == caster.controller or unit.controller == "scenery":
        return
    if "blinded" in unit.conditions:
        return
    if any(chebyshev_distance((t.x, t.y), c) <= 4 for t in area.tiles for c in unit.occupied_cells()):
        if unit.id in area.meta.get("glared_this_turn", ()):
            return
        area.meta.setdefault("glared_this_turn", []).append(unit.id)
        dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "prismatic_wall")))
        save = resolve_save(Dice(session.rng), target=unit, score=unit.constitution, dc=dc, ability="CON",
                            source=caster, units=session.units.values())
        if not save.success:
            unit.status_sources.append({
                "spell": "prismatic_wall_glare", "source": caster.id, "side": caster.controller, "slot": 9,
                "rounds": 10, "conditions": ["blinded"],
            })
            unit.timed_conditions["blinded"] = max(unit.timed_conditions.get("blinded", 0), 10)
            sync_status(unit)
            session._push_log(
                "spell", actor=caster.name, target=unit.name, attack_name="Prismatic Wall",
                text=f"Prismatic Wall's glare blinds {unit.name} for 1 minute (CON {save.total} vs DC {dc})!",
            )


def _trigger_prismatic_wall_crossing(session: Any, caster: Unit, area: AreaEffect, unit: Unit) -> None:
    """Undesignated creature passing through the wall resolves DEX saves for EVERY intact layer (p. 155)."""
    if unit.dead or unit.hp <= 0 or unit.controller == caster.controller or unit.controller == "scenery":
        return
    wall_cells = {(t.x, t.y) for t in area.tiles}
    if not (set(unit.occupied_cells()) & wall_cells):
        return
    if unit.id in area.meta.get("crossed_this_turn", ()):
        return
    area.meta.setdefault("crossed_this_turn", []).append(unit.id)
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "prismatic_wall")))
    dice = Dice(session.rng)
    for layer_num in list(area.meta.get("layers", ())):
        if unit.dead or unit.hp <= 0:
            break
        save = resolve_save(dice, target=unit, score=unit.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        apply_prismatic_ray(
            session, caster, unit, layer_num, save.success, dice,
            spell_id="prismatic_wall", spell_label="Prismatic Wall", dc=dc,
        )


def resolve_prismatic_wall(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 60 feet for Prismatic Wall.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 12:
        raise ValueError("Prismatic Wall must be centered within 60 feet.")
    shapes = _prismatic_wall_shapes(session.grid, (aim.x, aim.y))
    choice, _ = choose(
        caster, "prismatic_wall", "Prismatic Wall",
        "Choose wall orientation or 30-ft globe. Positioning in an occupied space fails without effect. Skip cancels.",
        [DecisionOption(id=k, label=v[0]) for k, v in shapes.items()],
    )
    if choice == "skip":
        return finish_cast(session, caster)
    label, cells = shapes.get(choice, next(iter(shapes.values())))
    spend_l7_l9_cast(session, caster, ability)
    cell_set = set(cells)
    # SRD p. 155: If you position the wall in a space occupied by a creature, the spell ends instantly without effect.
    if any(set(u.occupied_cells()) & cell_set for u in living_combatants(session)):
        session._push_log(
            "spell", actor=caster.name, attack_name="Prismatic Wall",
            text=f"{caster.name}'s Prismatic Wall intersects an occupied space and dissipates instantly without effect!",
        )
        return finish_cast(session, caster)
    dc = unit_spell_save_dc(caster, "prismatic_wall")
    area = AreaEffect(
        id=f"prismatic_wall:{caster.id}", source_id=caster.id, ability_id="prismatic_wall",
        origin=aim, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=9,
        meta={
            "shape": choice, "layers": [1, 2, 3, 4, 5, 6, 7], "dc": dc,
            "rounds_left": 100, "immune_to_antimagic": True,
            "glared_this_turn": [], "crossed_this_turn": [],
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "prismatic_wall"]
    caster.area_effects.append(area)
    _sync_prismatic_wall_counter_flag(session)
    session._push_log(
        "spell", actor=caster.name, attack_name="Prismatic Wall",
        text=f"{caster.name} raises a shimmering 7-layer Prismatic Wall ({label})!",
    )
    for u in living_combatants(session):
        _trigger_prismatic_wall_glare(session, caster, area, u)
    session._queue_ability_playback(
        caster, None, ability=ability, outcome="hit",
        impact=ImpactSpec(style="column", asset="prismatic_wall", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


def resolve_prismatic_wall_strike(session: Any, actor: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    wall_pair = next(
        ((u, a) for u in session.units.values() for a in u.area_effects
         if a.ability_id == "prismatic_wall" and a.meta.get("layers")
         and (aim is None or any(t.x == aim.x and t.y == aim.y for t in a.tiles))),
        None,
    )
    if wall_pair is None:
        raise ValueError("Choose a tile belonging to an active Prismatic Wall.")
    _owner, area = wall_pair
    front = area.meta["layers"][0]
    info = PRISMATIC_LAYERS[front - 1]
    method, _ = choose(
        actor, "prismatic_wall_strike", "Counter Prismatic Wall Layer",
        f"Outermost layer: {info['name']} (#{front}). Choose the counter effect to apply. Skip cancels.",
        [
            DecisionOption(id="cold_25", label="25+ Cold damage (counters Layer 1: Red)"),
            DecisionOption(id="strong_wind", label="Strong wind / Gust of Wind (counters Layer 2: Orange)"),
            DecisionOption(id="force_60", label="60+ Force damage (counters Layer 3: Yellow)"),
            DecisionOption(id="passwall", label="Passwall / portal spell (counters Layer 4: Green)"),
            DecisionOption(id="fire_25", label="25+ Fire damage (counters Layer 5: Blue)"),
            DecisionOption(id="daylight", label="Daylight / Bright Light spell (counters Layer 6: Indigo)"),
            DecisionOption(id="dispel_magic", label="Dispel Magic (counters Layer 7: Violet)"),
        ],
    )
    if method == "skip":
        return finish_cast(session, actor)
    spend_l7_l9_cast(session, actor, ability)
    ok, msg = counter_prismatic_wall_layer(session, area, method)
    session._push_log("spell", actor=actor.name, attack_name="Prismatic Wall", text=f"{actor.name}: {msg}")
    pt = aim or area.origin
    session._queue_ability_playback(
        actor, None, ability=ability, outcome="hit" if ok else "miss",
        impact=ImpactSpec(style="column", asset="prismatic_wall", origin=pt, target=pt, tiles=[pt]),
    )
    return finish_cast(session, actor)


# ---------------------------------------------------------------------------
# 7. Storm of Vengeance (pp. 165–166)
# ---------------------------------------------------------------------------

def _storm_stage_tick(session: Any, caster: Unit, area: AreaEffect, stage: int) -> list[CombatTargetResult]:
    tiles = {(t.x, t.y) for t in area.tiles}
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "storm_of_vengeance")))
    dice = Dice(session.rng)
    # Bounded tactical grids (<60 sq) cannot place a 360-ft Sight-range storm outside the caster; anchor caster safely.
    exclude_caster = max(session.grid.width, session.grid.height) <= 60
    victims = [
        u for u in living_combatants(session)
        if (not exclude_caster or u.id != caster.id) and (set(u.occupied_cells()) & tiles)
    ]
    results: list[CombatTargetResult] = []
    if stage == 1:
        # Turn 1: CON save or 2d6 Thunder + Deafened for duration
        for u in victims:
            save = resolve_save(dice, target=u, score=u.constitution, dc=dc, ability="CON",
                                source=caster, units=session.units.values())
            if not save.success:
                raw = dice.roll(2, 6)
                dealt = hurt_l7_l9(session, u, raw, dice, damage_type="thunder", source=caster, spell="storm_of_vengeance")
                if u.hp > 0:
                    u.status_sources.append({
                        "spell": "storm_of_vengeance_deaf", "source": caster.id, "side": caster.controller, "slot": 9,
                        "rounds": 10, "concentration": True, "conditions": ["deafened"],
                    })
                    sync_status(u)
                session._push_log(
                    "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Storm of Vengeance",
                    text=f"Storm of Vengeance (Turn 1 thunderclap) strikes {u.name} for {dealt} Thunder damage and Deafens it (CON {save.total} vs DC {dc})!",
                )
                results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="thunder", outcome="hit", save_success=False, downed=u.hp <= 0))
            else:
                results.append(CombatTargetResult(unit_id=u.id, outcome="miss", save_success=True))
    elif stage == 2:
        # Turn 2: Acidic rain — 4d6 Acid (no save)
        raw = dice.roll(4, 6)
        for u in victims:
            dealt = hurt_l7_l9(session, u, raw, dice, damage_type="acid", source=caster, spell="storm_of_vengeance")
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Storm of Vengeance",
                text=f"Storm of Vengeance (Turn 2 acid rain) burns {u.name} for {dealt} Acid damage!",
            )
            results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="acid", outcome="hit", downed=u.hp <= 0))
    elif stage == 3:
        # Turn 3: Six bolts of lightning strike up to 6 different creatures — DEX save, 10d6 Lightning (half on save)
        foes = [u for u in victims if u.controller != caster.controller]
        targets = (foes + [u for u in victims if u.controller == caster.controller])[:6]
        for u in targets:
            save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                                source=caster, units=session.units.values())
            raw = dice.roll(10, 6)
            dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                               damage_type="lightning", source=caster, spell="storm_of_vengeance")
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Storm of Vengeance",
                text=f"Storm of Vengeance (Turn 3 lightning bolt) blasts {u.name} for {dealt} Lightning damage (DEX {save.total} vs DC {dc})!",
            )
            results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="lightning", outcome="hit", save_success=save.success, downed=u.hp <= 0))
    elif stage == 4:
        # Turn 4: Hailstones — 2d6 Bludgeoning (no save)
        raw = dice.roll(2, 6)
        for u in victims:
            dealt = hurt_l7_l9(session, u, raw, dice, damage_type="bludgeoning", source=caster, spell="storm_of_vengeance")
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Storm of Vengeance",
                text=f"Storm of Vengeance (Turn 4 hailstones) pelts {u.name} for {dealt} Bludgeoning damage!",
            )
            results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="bludgeoning", outcome="hit", downed=u.hp <= 0))
    else:
        # Turns 5–10: Gusts & freezing rain — 1d6 Cold, Difficult Terrain, Heavily Obscured, no ranged weapons, strong wind disperses clouds
        raw = dice.roll(1, 6)
        for u in victims:
            dealt = hurt_l7_l9(session, u, raw, dice, damage_type="cold", source=caster, spell="storm_of_vengeance")
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Storm of Vengeance",
                text=f"Storm of Vengeance (Turn {stage} freezing gale) chills {u.name} for {dealt} Cold damage!",
            )
            results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="cold", outcome="hit", downed=u.hp <= 0))
        # Strong wind disperses Fog Cloud, Stinking Cloud, Cloudkill, Incendiary Cloud
        for src in session.units.values():
            src.area_effects = [
                a for a in src.area_effects
                if a.ability_id not in {"fog_cloud", "stinking_cloud", "cloudkill", "incendiary_cloud"}
            ]
    return results


def resolve_storm_of_vengeance(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        aim = Vec2(x=caster.position.x, y=caster.position.y)
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = grid_sphere_cells((aim.x, aim.y), 60, session.grid)
    dc = unit_spell_save_dc(caster, "storm_of_vengeance")
    area = AreaEffect(
        id=f"storm_of_vengeance:{caster.id}", source_id=caster.id, ability_id="storm_of_vengeance",
        origin=aim, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
        meta={"stage": 1, "dc": dc, "rounds_left": 10},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "storm_of_vengeance"]
    caster.area_effects.append(area)
    session._push_log("spell", actor=caster.name, attack_name="Storm of Vengeance",
                      text=f"{caster.name} summons a towering Storm of Vengeance across the sky!")
    results = _storm_stage_tick(session, caster, area, 1)
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="thunder",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="storm_of_vengeance", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 8. Time Stop (p. 169)
# ---------------------------------------------------------------------------

def resolve_time_stop(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    spend_l7_l9_cast(session, caster, ability)
    dice = Dice(session.rng)
    extra_turns = dice.roll(1, 4) + 1
    caster.spell_modifiers["time_stop"] = {
        "turns_left": extra_turns,
        "origin": [caster.position.x, caster.position.y],
    }
    caster.status_sources.append({
        "spell": "time_stop", "source": caster.id, "side": caster.controller, "slot": 9,
        "rounds": extra_turns + 1, "permanent": True, "conditions": ["time_stop"],
    })
    sync_status(caster)
    session._push_log(
        "spell", actor=caster.name, attack_name="Time Stop",
        text=f"{caster.name} halts the flow of time! {caster.name} gains {extra_turns} consecutive extra turns (1d4 + 1) while all others stand frozen.",
    )
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit", target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset="time_stop", origin=origin, target=origin, tiles=[origin]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 9. True Resurrection (pp. 170–171 — 1-hour cast, exploration + helper)
# ---------------------------------------------------------------------------

def resolve_true_resurrection(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    if not targets:
        raise ValueError("Choose a dead ally to revive with True Resurrection.")
    target = targets[0]
    spend_l7_l9_cast(session, caster, ability)
    revive_unit_resurrection(target, true_resurrection=True)
    if not session.grid.in_bounds(target.position.x, target.position.y):
        spot = nearest_open_cell(session, (caster.position.x, caster.position.y), exclude_ids={target.id})
        if spot is not None:
            target.position = Vec3(x=spot[0], y=spot[1], z=0)
    session._push_log(
        "heal", actor=caster.name, target=target.name, heal=target.hp_max, attack_name="True Resurrection",
        text=f"{caster.name} restores {target.name} with True Resurrection at full {target.hp_max} HP with all curses, poisons, and penalties removed!",
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 10. Weird (p. 174)
# ---------------------------------------------------------------------------

def resolve_weird(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 120 feet for Weird.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 24:
        raise ValueError("Weird must be centered within 120 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    cells = grid_sphere_cells((aim.x, aim.y), 6, session.grid)
    cell_set = set(cells)
    foes = [u for u in living_combatants(session) if u.controller != caster.controller and (set(u.occupied_cells()) & cell_set)]
    dc = unit_spell_save_dc(caster, "weird")
    dice = Dice(session.rng)
    raw = dice.roll(10, 10)
    frightened_units: list[Unit] = []
    results: list[CombatTargetResult] = []
    for u in foes:
        save = resolve_save(dice, target=u, score=u.wisdom, dc=dc, ability="WIS",
                            condition="frightened", source=caster, units=session.units.values())
        dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                           damage_type="psychic", source=caster, spell="weird")
        if not save.success and u.hp > 0 and not u.dead:
            u.status_sources.append({
                "spell": "weird", "source": caster.id, "side": caster.controller, "slot": rank,
                "rounds": 10, "concentration": True,
                "conditions": ["frightened", "weird"],
            })
            u.frightened_of = caster.id
            u.spell_modifiers["weird"] = {"caster_id": caster.id, "dc": dc}
            sync_status(u)
            frightened_units.append(u)
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Weird",
            text=f"Weird conjures nightmarish terrors in {u.name}'s mind for {dealt} Psychic damage (WIS {save.total} vs DC {dc})"
                 + (" — Frightened!" if not save.success and u.hp > 0 else "."),
        )
        results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="psychic", outcome="hit", save_success=save.success, downed=u.hp <= 0))
    if frightened_units:
        session._begin_concentration(caster, ability, frightened_units)
        area = AreaEffect(
            id=f"weird:{caster.id}", source_id=caster.id, ability_id="weird",
            origin=aim, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
            meta={"dc": dc, "rounds_left": 10},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "weird"]
        caster.area_effects.append(area)
    session._queue_ability_playback(
        caster, foes[0] if foes else None, ability=ability, outcome="hit",
        damage=sum(r.damage for r in results), damage_type="psychic",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="weird", origin=aim, target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 11. Wish (p. 175 — Primary SRD mode: duplicate any L0–L8 spell!)
# ---------------------------------------------------------------------------

def wish_duplicable_spells(level: int | None = None) -> list[Any]:
    """Return all implemented L0–L8 spells eligible for Wish's primary duplication mode."""
    from srd.spell_access import SPELLS

    out = []
    for sid, info in sorted(SPELLS.items(), key=lambda kv: (-kv[1]["level"], kv[1]["name"])):
        lvl = int(info["level"])
        if lvl > 8 or sid == "wish":
            continue
        if level is not None and lvl != level:
            continue
        ab = ABILITIES.get(sid)
        if ab is None or ab.kind not in {"spell", "cantrip"}:
            continue
        # Allow combat-castable spells AND L7–L8 1-min/1-hr spells with combat resolvers (Regenerate, Resurrection, Antipathy/Sympathy, Tsunami)
        if ab.disabled_reason and sid not in {"regenerate", "resurrection", "antipathy_sympathy", "tsunami"}:
            continue
        out.append(ab)
    return out


def resolve_wish(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    """Primary SRD mode of Wish (p. 175): duplicate any L0–L8 spell without slot/component/time costs."""
    # Step 1: Choose spell level bucket (0..8)
    level_opts = [
        DecisionOption(id=f"lvl_{lvl}", label=("Cantrips (Level 0)" if lvl == 0 else f"Level {lvl} Spells"))
        for lvl in range(8, -1, -1)
        if wish_duplicable_spells(lvl)
    ]
    lvl_choice, _ = choose(
        caster, "wish_level", "Wish · Duplicate Any Level 0–8 Spell",
        "Choose the level of the spell to duplicate (no components, no extra slots, no Wish stress). Skip cancels with no spend.",
        level_opts,
    )
    if lvl_choice == "skip":
        return finish_cast(session, caster)
    try:
        chosen_level = int(lvl_choice.replace("lvl_", ""))
    except ValueError:
        chosen_level = 8

    # Step 2: Choose exact spell from that level
    pool = wish_duplicable_spells(chosen_level)
    if not pool:
        raise ValueError(f"No implemented Level {chosen_level} spells available for Wish.")
    spell_choice, _ = choose(
        caster, "wish_spell", f"Wish · Level {chosen_level} Spells",
        "Choose the exact spell to duplicate immediately. Skip cancels with no spend.",
        [DecisionOption(id=ab.id, label=ab.label) for ab in pool],
    )
    if spell_choice == "skip":
        return finish_cast(session, caster)
    dup_base = ABILITIES.get(spell_choice)
    if dup_base is None or dup_base.slot_level > 8 or dup_base.id == "wish":
        raise ValueError(f"Wish cannot duplicate {spell_choice!r}.")

    # Step 3: Select target unit or aim point BEFORE spending the 9th-level slot so cancel is free!
    dup_targets: list[Unit] = []
    dup_aim: Vec2 | None = aim
    if dup_base.target_filter in {"hostile", "ally_or_self", "ally", "creature"}:
        if dup_base.id == "resurrection":
            cands = [u for u in session.units.values() if u.controller == caster.controller and (u.dead or u.hp <= 0)]
        elif dup_base.target_filter == "hostile":
            cands = [u for u in living_combatants(session) if u.controller != caster.controller]
        elif dup_base.target_filter == "ally":
            cands = [u for u in living_combatants(session) if u.controller == caster.controller and u.id != caster.id]
        elif dup_base.target_filter == "ally_or_self":
            cands = [u for u in living_combatants(session) if u.controller == caster.controller]
        else:
            cands = living_combatants(session)
        if not cands:
            raise ValueError(f"No valid target available to duplicate {dup_base.label}.")
        t_choice, _ = choose(
            caster, "wish_target", f"Wish ({dup_base.label}) · Choose Target",
            f"Choose the target for duplicated {dup_base.label}. Skip cancels with no spend.",
            [DecisionOption(id=u.id, label=f"{u.name} ({u.hp}/{u.hp_max} HP)") for u in cands],
        )
        if t_choice == "skip":
            return finish_cast(session, caster)
        chosen_unit = session.units.get(t_choice)
        if chosen_unit is None:
            raise ValueError("Invalid target for Wish.")
        dup_targets = [chosen_unit]
    elif dup_base.target_filter == "area" and dup_aim is None:
        foes = [u for u in living_combatants(session) if u.controller != caster.controller]
        aim_opts: list[DecisionOption] = []
        for f in foes[:6]:
            aim_opts.append(DecisionOption(
                id=f"xy:{f.position.x},{f.position.y}",
                label=f"Center on {f.name} ({f.position.x}, {f.position.y})",
                target=Vec2(x=f.position.x, y=f.position.y),
            ))
        aim_opts.append(DecisionOption(
            id=f"xy:{caster.position.x},{caster.position.y}",
            label=f"Center on {caster.name} ({caster.position.x}, {caster.position.y})",
            target=Vec2(x=caster.position.x, y=caster.position.y),
        ))
        a_choice, _ = choose(
            caster, "wish_aim", f"Wish ({dup_base.label}) · Choose Area Point",
            f"Choose where to center duplicated {dup_base.label}. Skip cancels with no spend.",
            aim_opts,
        )
        if a_choice == "skip":
            return finish_cast(session, caster)
        if a_choice.startswith("xy:"):
            xs, ys = a_choice[3:].split(",")
            dup_aim = Vec2(x=int(xs), y=int(ys))
        else:
            dup_aim = Vec2(x=caster.position.x, y=caster.position.y)
    elif dup_base.target_filter == "self":
        dup_targets = [caster]

    # Commit: spend 9th-level slot & Action ONCE, then invoke the real backend resolver!
    spend_l7_l9_cast(session, caster, ability)
    session._push_log(
        "spell", actor=caster.name, attack_name="Wish",
        text=f"{caster.name} speaks a Wish, duplicating {dup_base.label} without components or extra slots!",
    )
    dup_ab = replace(
        dup_base,
        disabled_reason=None,
        cost="free",
        paid_slot_level=dup_base.slot_level if dup_base.slot_level > 0 else None,
    )
    # Temporarily bypass slot/action/leveled-spell-per-turn gates while running the duplicated spell
    prev_wish = getattr(session, "_wish_duplicating", False)
    prev_leveled = caster.leveled_spell_this_turn
    prev_action = caster.action_available
    prev_bonus = caster.bonus_available
    prev_slot_attr = f"spell_slots_{dup_base.slot_level}" if dup_base.slot_level > 0 else None
    prev_slot_val = getattr(caster, prev_slot_attr, 0) if prev_slot_attr else 0
    session._wish_duplicating = True
    caster.leveled_spell_this_turn = False
    caster.action_available = True
    caster.bonus_available = True
    if prev_slot_attr and prev_slot_val <= 0:
        setattr(caster, prev_slot_attr, 1)
    try:
        from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY, DEFAULT_AREA_REGISTRY
        from models import CastAction

        res = None
        if dup_base.target_filter == "area":
            act = CastAction(
                type="cast", unit_id=caster.id, ability_id=dup_base.id,
                target=dup_aim or Vec2(x=caster.position.x, y=caster.position.y),
            )
            res = DEFAULT_AREA_REGISTRY.dispatch(
                session, caster, dup_ab, living_combatants(session),
                phase="area", aim=act.target, action=act,
            )
        if res is None:
            for phase in ("early", "mixin", "special", "core"):
                res = DEFAULT_ABILITY_REGISTRY.dispatch(
                    session, caster, dup_ab, dup_targets, phase=phase, aim=dup_aim,
                )
                if res is not None:
                    break
        if res is None:
            # Direct fallback to L4-L6 / L7-L9 resolver if area wasn't registered in area set
            from game_spells_l7_l9 import collect_resolvers
            for entry in collect_resolvers():
                if entry.match(dup_ab):
                    res = entry.resolve(session, caster, dup_ab, dup_targets, aim=dup_aim)
                    break
    finally:
        session._wish_duplicating = prev_wish
        caster.leveled_spell_this_turn = True
        caster.action_available = prev_action
        caster.bonus_available = prev_bonus
        if prev_slot_attr:
            setattr(caster, prev_slot_attr, prev_slot_val)
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# Level 9 Lifecycle Hooks
# ---------------------------------------------------------------------------

def on_turn_start(session: Any, unit: Unit) -> None:
    # Reset Prismatic Wall per-turn ledgers
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id == "prismatic_wall":
                area.meta["glared_this_turn"] = []
                area.meta["crossed_this_turn"] = []
    _sync_prismatic_wall_counter_flag(session)
    if unit.dead or unit.controller == "scenery":
        return

    # Prismatic Wall glare for foes starting turn within 20 ft (p. 155)
    for src in list(session.units.values()):
        for area in list(src.area_effects):
            if area.ability_id == "prismatic_wall":
                _trigger_prismatic_wall_glare(session, src, area, unit)

    # Storm of Vengeance escalating turn stages 2 -> 3 -> 4 -> 5..10 at start of caster's turns (pp. 165–166)
    for area in list(unit.area_effects):
        if area.ability_id == "storm_of_vengeance" and unit.concentrating_ability == "storm_of_vengeance":
            next_stage = int(area.meta.get("stage", 1)) + 1
            if next_stage <= 10:
                area.meta["stage"] = next_stage
                _storm_stage_tick(session, unit, area, next_stage)


def on_turn_end(session: Any, unit: Unit) -> None:
    if unit.dead or unit.controller == "scenery":
        return
    # Weird (p. 174): Frightened target makes WIS save at end of each turn -> fail 5d10 Psychic, success ends
    if "weird" in unit.conditions and unit.hp > 0:
        meta = unit.spell_modifiers.get("weird") or {}
        dc = int(meta.get("dc", 18))
        caster = session.units.get(str(meta.get("caster_id", "")))
        dice = Dice(session.rng)
        save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                            condition="frightened", source=caster, units=session.units.values())
        if save.success:
            remove_status(unit, spell="weird")
            unit.conditions = [c for c in unit.conditions if c not in {"weird", "frightened"}]
            unit.spell_modifiers.pop("weird", None)
            session._push_log("save", actor=unit.name, attack_name="Weird",
                              text=f"{unit.name} shatters the nightmare of Weird (WIS {save.total} vs DC {dc})!")
        else:
            raw = dice.roll(5, 10)
            dealt = hurt_l7_l9(session, unit, raw, dice, damage_type="psychic", source=caster, spell="weird")
            session._push_log(
                "damage", actor=caster.name if caster else "Weird", target=unit.name,
                damage=dealt, attack_name="Weird",
                text=f"Weird's phantoms tear at {unit.name}'s mind for {dealt} Psychic damage (WIS {save.total} vs DC {dc})!",
            )
    # Prismatic Wall 10-minute (non-Concentration) expiry countdown on owner's turn end
    for area in list(unit.area_effects):
        if area.ability_id == "prismatic_wall":
            rem = int(area.meta.get("rounds_left", 100)) - 1
            area.meta["rounds_left"] = rem
            if rem <= 0:
                unit.area_effects = [a for a in unit.area_effects if a.id != area.id]
                _sync_prismatic_wall_counter_flag(session)


def on_unit_moved(session: Any, unit: Unit) -> None:
    if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
        return
    # Time Stop > 1,000 ft (200 squares) distance break (p. 169)
    ts = unit.spell_modifiers.get("time_stop")
    if isinstance(ts, dict) and int(ts.get("turns_left", 0)) > 0:
        orig = tuple(ts.get("origin", (unit.position.x, unit.position.y)))
        if chebyshev_distance(orig, (unit.position.x, unit.position.y)) > 200:
            unit.spell_modifiers.pop("time_stop", None)
            unit.conditions = [c for c in unit.conditions if c != "time_stop"]
            session._push_log("spell", actor=unit.name, attack_name="Time Stop",
                              text=f"Time Stop ends because {unit.name} moved more than 1,000 feet from the cast point!")

    # Prismatic Wall glare (within 20 ft) and crossing (into wall tiles)
    for src in list(session.units.values()):
        for area in list(src.area_effects):
            if area.ability_id == "prismatic_wall":
                _trigger_prismatic_wall_glare(session, src, area, unit)
                _trigger_prismatic_wall_crossing(session, src, area, unit)


def on_end_concentration(session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False) -> None:
    caster = session.units.get(caster_id)
    if ability_id == "storm_of_vengeance":
        for u in session.units.values():
            remove_status(u, spell="storm_of_vengeance_deaf", source=caster_id)
        if caster is not None:
            caster.area_effects = [a for a in caster.area_effects if a.ability_id != "storm_of_vengeance"]
    elif ability_id == "weird":
        for u in session.units.values():
            remove_status(u, spell="weird", source=caster_id)
            u.spell_modifiers.pop("weird", None)
        if caster is not None:
            caster.area_effects = [a for a in caster.area_effects if a.ability_id != "weird"]


def difficult_terrain_for_unit(session: Any, unit: Unit) -> set[tuple[int, int]]:
    """Storm of Vengeance Turns 5–10: Difficult Terrain under the cloud (p. 166)."""
    cells: set[tuple[int, int]] = set()
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id == "storm_of_vengeance" and int(area.meta.get("stage", 1)) >= 5:
                cells.update((t.x, t.y) for t in area.tiles)
    return cells


def _segment_hits_cells(a: tuple[int, int], b: tuple[int, int], wall: set[tuple[int, int]]) -> bool:
    """True if the line from a to b crosses any cell in `wall` (excluding endpoints)."""
    if not wall:
        return False
    x0, y0 = a
    x1, y1 = b
    steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    for i in range(1, steps):
        t = i / steps
        cx = round(x0 + (x1 - x0) * t)
        cy = round(y0 + (y1 - y0) * t)
        if (cx, cy) in wall and (cx, cy) != a and (cx, cy) != b:
            return True
    return False


def attack_blocked_reason(attacker: Unit, defender: Unit, units: Any, *, is_spell: bool = False, is_ranged: bool = False, has_reach: bool = False) -> str | None:
    a_pos = (attacker.position.x, attacker.position.y)
    d_pos = (defender.position.x, defender.position.y)
    for src in units:
        for area in getattr(src, "area_effects", ()):
            # Storm of Vengeance Turns 5–10: ranged weapon attacks are impossible in the area (p. 166)
            if area.ability_id == "storm_of_vengeance" and int(area.meta.get("stage", 1)) >= 5:
                if is_ranged and not is_spell:
                    tiles = {(t.x, t.y) for t in area.tiles}
                    if (set(attacker.occupied_cells()) & tiles) or (set(defender.occupied_cells()) & tiles):
                        return "Storm of Vengeance gale winds make ranged weapon attacks impossible here."
            # Prismatic Wall: Red (1) blocks nonmagical ranged attacks; Orange (2) blocks magical ranged attacks (p. 155)
            if area.ability_id == "prismatic_wall" and is_ranged:
                layers = set(area.meta.get("layers", ()))
                wall_cells = {(t.x, t.y) for t in area.tiles}
                if _segment_hits_cells(a_pos, d_pos, wall_cells):
                    if not is_spell and 1 in layers:
                        return "Prismatic Wall's Red layer blocks nonmagical ranged attacks."
                    if is_spell and 2 in layers:
                        return "Prismatic Wall's Orange layer blocks magical ranged attacks."
    return None


def spell_blocked_reason(session: Any, caster: Unit, ability: Any, target_cells: set[tuple[int, int]], *, targets: list[Unit] = ()) -> str | None:
    """Prismatic Wall Indigo layer (6): spells can't be cast through this layer (p. 155)."""
    if ability.id in {"prismatic_wall", "prismatic_wall_strike", "daylight", "dispel_magic"}:
        return None
    c_pos = (caster.position.x, caster.position.y)
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id != "prismatic_wall":
                continue
            if 6 not in area.meta.get("layers", ()):
                continue
            wall_cells = {(t.x, t.y) for t in area.tiles}
            if target_cells and all(_segment_hits_cells(c_pos, pt, wall_cells) for pt in target_cells):
                return "Prismatic Wall's Indigo layer blocks spells cast through the wall."
    return None


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    aid = ability.id
    if aid in {"meteor_swarm", "storm_of_vengeance"}:
        return valid_range_origins(session, caster, 5280, requires_los=(aid == "meteor_swarm"))
    if aid in {"prismatic_wall", "prismatic_wall_strike"}:
        if aid == "prismatic_wall_strike":
            return [
                (t.x, t.y) for u in session.units.values() for a in u.area_effects
                if a.ability_id == "prismatic_wall" and a.meta.get("layers") for t in a.tiles
            ]
        return valid_range_origins(session, caster, 60, requires_los=False)
    if aid == "weird":
        return valid_range_origins(session, caster, 120, requires_los=False)
    return None


def area_preview(session: Any, caster: Unit, ability: Any, aim: Vec2):
    aid = ability.id
    pt = (aim.x, aim.y)
    if aid == "meteor_swarm":
        cells = grid_sphere_cells(pt, 8, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "prismatic_wall":
        shapes = _prismatic_wall_shapes(session.grid, pt)
        cells = shapes["ew"][1] if "ew" in shapes else [pt]
        return cells, []
    if aid == "prismatic_wall_strike":
        return [pt], []
    if aid == "storm_of_vengeance":
        cells = grid_sphere_cells(pt, 60, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "weird":
        cells = grid_sphere_cells(pt, 6, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if u.controller != caster.controller and set(u.occupied_cells()) & cset]
    return None


def _entry(aid: str, fn) -> ResolverEntry:
    return ResolverEntry(
        name=f"c5_l7_l9:{aid}",
        phase="mixin",
        order=225,
        match=lambda ability, aid=aid: ability.id == aid,
        resolve=fn,
        group="c5_l7_l9",
        catalog_ids=(aid,),
    )


RESOLVERS: tuple[ResolverEntry, ...] = (
    _entry("foresight", resolve_foresight),
    _entry("mass_heal", resolve_mass_heal),
    _entry("meteor_swarm", resolve_meteor_swarm),
    _entry("power_word_heal", resolve_power_word_heal),
    _entry("power_word_kill", resolve_power_word_kill),
    _entry("prismatic_wall", resolve_prismatic_wall),
    _entry("prismatic_wall_strike", resolve_prismatic_wall_strike),
    _entry("storm_of_vengeance", resolve_storm_of_vengeance),
    _entry("time_stop", resolve_time_stop),
    _entry("true_resurrection", resolve_true_resurrection),
    _entry("weird", resolve_weird),
    _entry("wish", resolve_wish),
)
