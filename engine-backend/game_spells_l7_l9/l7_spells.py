"""Level 7 SRD 5.2 combat spell resolvers and lifecycle hooks (11 spells).

Canonical authority: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE:
- Arcane Sword (p. 110)
- Conjure Celestial (p. 118)
- Delayed Blast Fireball (p. 122)
- Divine Word (p. 125)
- Finger of Death (p. 131)
- Fire Storm (p. 132)
- Forcecage (p. 134)
- Prismatic Spray (p. 154)
- Regenerate (p. 158; 1-minute cast, combat turn-start regeneration + Wish-castable)
- Resurrection (p. 158; 1-hour cast, Wish-castable)
- Reverse Gravity (p. 159)
"""
from __future__ import annotations

import math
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
from srd.abilities import spellcasting_modifier, unit_spell_attack_bonus, unit_spell_save_dc
from srd.attack import resolve_attack
from srd.c5_l4_l6_spells import cone_cells
from srd.dice import Dice
from srd.monsters import ZOMBIE, apply_block
from srd.saves import resolve_save
from srd.spells_l7_l9.catalog import DIVINE_WORD_BANISH_TYPES
from srd.status import remove_status, sync_status


def _creature_type(unit: Unit) -> str:
    return (getattr(unit, "creature_type", "") or "humanoid").strip().lower()


# ---------------------------------------------------------------------------
# 1. Arcane Sword (p. 110)
# ---------------------------------------------------------------------------

def _arcane_sword_strike_target(session: Any, caster: Unit, ability: Any, sword_pos: tuple[int, int]) -> CombatTargetResult | None:
    foes = [
        u for u in living_combatants(session)
        if u.controller != caster.controller and cell_dist_to_unit(sword_pos, u) <= 1
    ]
    if not foes:
        return None
    target = min(foes, key=lambda u: (cell_dist_to_unit(sword_pos, u), u.id))
    dice = Dice(session.rng)
    atk_bonus = unit_spell_attack_bonus(caster, "arcane_sword")
    mod = spellcasting_modifier(caster, "arcane_sword")
    from combat import effective_ac
    ac = effective_ac(target)
    roll = resolve_attack(
        dice, attack_bonus=atk_bonus, target_ac=ac,
        damage_dice=4, damage_die=12, damage_modifier=mod,
    )
    dealt = 0
    if roll.outcome == "hit":
        dealt = hurt_l7_l9(session, target, roll.damage, dice, damage_type="force", source=caster, spell="arcane_sword")
        crit_note = " CRITICAL HIT!" if roll.critical else ""
        session._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Arcane Sword",
            d20=roll.d20, d20_total=roll.d20_total, target_ac=ac, hit=True, critical=roll.critical,
            text=f"{caster.name}'s Arcane Sword strikes {target.name} ({roll.d20_total} vs AC {ac}) for {dealt} Force damage!{crit_note}",
        )
    else:
        session._push_log(
            "attack", actor=caster.name, target=target.name, attack_name="Arcane Sword",
            d20=roll.d20, d20_total=roll.d20_total, target_ac=ac, hit=False,
            text=f"{caster.name}'s Arcane Sword swings at {target.name} ({roll.d20_total} vs AC {ac}) and misses.",
        )
    return CombatTargetResult(
        unit_id=target.id, damage=dealt, damage_type="force",
        outcome=roll.outcome, critical=roll.critical, downed=target.hp <= 0,
    )


def resolve_arcane_sword(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a space within 90 feet for Arcane Sword.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 18:
        raise ValueError("Arcane Sword must appear within 90 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    area = AreaEffect(
        id=f"arcane_sword:{caster.id}",
        source_id=caster.id,
        ability_id="arcane_sword",
        origin=aim,
        tiles=[aim],
        slot_level=rank,
        meta={"rounds_left": 10},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "arcane_sword"]
    caster.area_effects.append(area)
    res = _arcane_sword_strike_target(session, caster, ability, (aim.x, aim.y))
    tgt = session.units.get(res.unit_id) if res else None
    if res is None:
        session._push_log("spell", actor=caster.name, attack_name="Arcane Sword",
                          text=f"{caster.name} conjures a shimmering Arcane Sword at ({aim.x}, {aim.y}).")
    session._queue_ability_playback(
        caster, tgt, ability=ability, outcome=res.outcome if res else "hit",
        damage=res.damage if res else 0, damage_type="force",
        target_ids=[res.unit_id] if res else [],
        target_results=[res] if res else [],
        impact=ImpactSpec(style="column", asset="arcane_sword", origin=aim, target=aim, tiles=[aim]),
    )
    return finish_cast(session, caster)


def resolve_arcane_sword_strike(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    area = next((a for a in caster.area_effects if a.ability_id == "arcane_sword"), None)
    if area is None or caster.concentrating_ability != "arcane_sword":
        raise ValueError("No active Arcane Sword to move.")
    if aim is None:
        aim = area.origin
    if chebyshev_distance((area.origin.x, area.origin.y), (aim.x, aim.y)) > 6:
        raise ValueError("Arcane Sword can move up to 30 feet.")
    spend_l7_l9_cast(session, caster, ability)
    area.origin = aim
    area.tiles = [aim]
    res = _arcane_sword_strike_target(session, caster, ability, (aim.x, aim.y))
    tgt = session.units.get(res.unit_id) if res else None
    if res is None:
        session._push_log("spell", actor=caster.name, attack_name="Arcane Sword",
                          text=f"{caster.name} glides the Arcane Sword to ({aim.x}, {aim.y}).")
    session._queue_ability_playback(
        caster, tgt, ability=ability, outcome=res.outcome if res else "hit",
        damage=res.damage if res else 0, damage_type="force",
        target_ids=[res.unit_id] if res else [],
        target_results=[res] if res else [],
        impact=ImpactSpec(style="column", asset="arcane_sword", origin=aim, target=aim, tiles=[aim]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 2. Conjure Celestial (p. 118)
# ---------------------------------------------------------------------------

def _bathe_celestial_pillar(session: Any, caster: Unit, area: AreaEffect, *, only_unit: Unit | None = None) -> list[CombatTargetResult]:
    tiles = {(t.x, t.y) for t in area.tiles}
    hit_list = list(area.meta.get("hit_this_turn", ()))
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "conjure_celestial")))
    upcast = max(0, int(area.slot_level or 7) - 7)
    mod = spellcasting_modifier(caster, "conjure_celestial")
    dice = Dice(session.rng)
    candidates = [only_unit] if only_unit is not None else living_combatants(session)
    results: list[CombatTargetResult] = []
    for u in candidates:
        if u is None or u.dead or u.controller == "scenery" or u.id in hit_list:
            continue
        if not (set(u.occupied_cells()) & tiles):
            continue
        hit_list.append(u.id)
        if u.controller == caster.controller:
            # Healing Light: (4 + upcast)d12 + spellcasting mod
            if u.hp < u.hp_max and "healing_blocked" not in u.conditions:
                rolled = dice.roll(4 + upcast, 12) + mod
                healed = min(max(0, rolled), u.hp_max - max(0, u.hp))
                u.hp = max(0, u.hp) + healed
                session._push_log(
                    "heal", actor=caster.name, target=u.name, heal=healed, attack_name="Conjure Celestial",
                    text=f"Healing Light bathes {u.name}, restoring {healed} Hit Points ({u.hp}/{u.hp_max} HP).",
                )
                results.append(CombatTargetResult(unit_id=u.id, heal=healed, outcome="hit"))
        else:
            # Searing Light: DEX save, (6 + upcast)d12 Radiant (half on save)
            save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                                source=caster, units=session.units.values())
            raw = dice.roll(6 + upcast, 12)
            dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                               damage_type="radiant", source=caster, spell="conjure_celestial")
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Conjure Celestial",
                text=f"Searing Light scorches {u.name} for {dealt} Radiant damage (DEX {save.total} vs DC {dc}).",
            )
            results.append(CombatTargetResult(
                unit_id=u.id, damage=dealt, damage_type="radiant",
                outcome="hit", save_success=save.success, downed=u.hp <= 0,
            ))
    area.meta["hit_this_turn"] = hit_list
    return results


def resolve_conjure_celestial(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 90 feet for Conjure Celestial.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 18:
        raise ValueError("Conjure Celestial must be centered within 90 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = grid_sphere_cells((aim.x, aim.y), 2, session.grid)
    dc = unit_spell_save_dc(caster, "conjure_celestial")
    area = AreaEffect(
        id=f"conjure_celestial:{caster.id}",
        source_id=caster.id,
        ability_id="conjure_celestial",
        origin=aim,
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        slot_level=rank,
        meta={"dc": dc, "rounds_left": 100, "hit_this_turn": []},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "conjure_celestial"]
    caster.area_effects.append(area)
    caster.spell_modifiers["conjure_celestial"] = {"moved_this_turn": True}
    session._push_log("spell", actor=caster.name, attack_name="Conjure Celestial",
                      text=f"{caster.name} conjures a towering celestial pillar of light at ({aim.x}, {aim.y})!")
    results = _bathe_celestial_pillar(session, caster, area)
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage_type="radiant",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="conjure_celestial", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


def resolve_conjure_celestial_move(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    area = next((a for a in caster.area_effects if a.ability_id == "conjure_celestial"), None)
    if area is None or caster.concentrating_ability != "conjure_celestial":
        raise ValueError("No active Conjure Celestial pillar to move.")
    if (caster.spell_modifiers.get("conjure_celestial") or {}).get("moved_this_turn"):
        raise ValueError("You already moved the Celestial pillar this turn.")
    if aim is None:
        raise ValueError("Choose a new center within 30 feet for the Celestial pillar.")
    if chebyshev_distance((area.origin.x, area.origin.y), (aim.x, aim.y)) > 6:
        raise ValueError("The Celestial pillar can move up to 30 feet.")
    cells = grid_sphere_cells((aim.x, aim.y), 2, session.grid)
    area.origin = aim
    area.tiles = [Vec2(x=x, y=y) for x, y in cells]
    caster.spell_modifiers["conjure_celestial"] = {"moved_this_turn": True}
    session._push_log("spell", actor=caster.name, attack_name="Conjure Celestial",
                      text=f"{caster.name} glides the Celestial pillar to ({aim.x}, {aim.y}).")
    results = _bathe_celestial_pillar(session, caster, area)
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage_type="radiant",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="conjure_celestial", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 3. Delayed Blast Fireball (p. 122)
# ---------------------------------------------------------------------------

def _detonate_delayed_blast_fireball(session: Any, caster: Unit, area: AreaEffect, *, origin_override: Vec2 | None = None) -> list[CombatTargetResult]:
    center = origin_override or area.origin
    blast_cells = grid_sphere_cells((center.x, center.y), 4, session.grid)
    cell_set = set(blast_cells)
    dice_count = int(area.meta.get("dice", 12))
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "delayed_blast_fireball")))
    dice = Dice(session.rng)
    raw = dice.roll(dice_count, 6)
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if not (set(u.occupied_cells()) & cell_set):
            continue
        save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                           damage_type="fire", source=caster, spell="delayed_blast_fireball")
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Delayed Blast Fireball",
            text=f"Delayed Blast Fireball ({dice_count}d6) blasts {u.name} for {dealt} Fire damage (DEX {save.total} vs DC {dc})!",
        )
        results.append(CombatTargetResult(
            unit_id=u.id, damage=dealt, damage_type="fire",
            outcome="hit", save_success=save.success, downed=u.hp <= 0,
        ))
    ignite_flammables(session, cell_set)
    # Remove bead area and nearby flags
    caster.area_effects = [a for a in caster.area_effects if a.id != area.id]
    for u in session.units.values():
        u.spell_modifiers.pop("delayed_blast_bead_nearby", None)
    from srd.abilities import ABILITIES
    ab = ABILITIES["delayed_blast_fireball"]
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ab, outcome="hit", damage=sum(r.damage for r in results), damage_type="fire",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="column", asset="delayed_blast_fireball",
            origin=center, target=center, tiles=[Vec2(x=x, y=y) for x, y in blast_cells],
        ),
    )
    return results


def _sync_delayed_bead_flags(session: Any) -> None:
    beads: list[tuple[Unit, AreaEffect]] = []
    for u in session.units.values():
        for a in u.area_effects:
            if a.ability_id == "delayed_blast_fireball":
                beads.append((u, a))
    for u in session.units.values():
        if u.dead or u.hp <= 0 or u.controller == "scenery":
            u.spell_modifiers.pop("delayed_blast_bead_nearby", None)
            continue
        near = next(
            ((src, a) for src, a in beads if cell_dist_to_unit((a.origin.x, a.origin.y), u) <= 1),
            None,
        )
        if near is not None:
            u.spell_modifiers["delayed_blast_bead_nearby"] = {"caster_id": near[0].id, "area_id": near[1].id}
        else:
            u.spell_modifiers.pop("delayed_blast_bead_nearby", None)


def resolve_delayed_blast_fireball(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a point within 150 feet for Delayed Blast Fireball.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 30:
        raise ValueError("Delayed Blast Fireball must be placed within 150 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    base_dice = 12 + max(0, rank - 7)
    dc = unit_spell_save_dc(caster, "delayed_blast_fireball")
    area = AreaEffect(
        id=f"delayed_blast_fireball:{caster.id}",
        source_id=caster.id,
        ability_id="delayed_blast_fireball",
        origin=aim,
        tiles=[aim],
        slot_level=rank,
        meta={"dice": base_dice, "dc": dc, "turns_charged": 0, "rounds_left": 10},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "delayed_blast_fireball"]
    caster.area_effects.append(area)
    _sync_delayed_bead_flags(session)
    session._push_log(
        "spell", actor=caster.name, attack_name="Delayed Blast Fireball",
        text=f"{caster.name} condenses a glowing Delayed Blast Fireball bead ({base_dice}d6) at ({aim.x}, {aim.y}).",
    )
    origin_v = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(
        caster, None, ability=ability, outcome="hit", damage_type="fire",
        projectile=ProjectileSpec(
            style="orb", asset="fireball", origin=origin_v, target=aim,
            facing=facing_toward((origin_v.x, origin_v.y), (aim.x, aim.y)), miss_end=aim,
        ),
        impact=ImpactSpec(style="buff", asset="delayed_blast_fireball", origin=origin_v, target=aim, tiles=[aim]),
    )
    return finish_cast(session, caster)


def resolve_delayed_blast_fireball_detonate(session: Any, caster: Unit, _ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    area = next((a for a in caster.area_effects if a.ability_id == "delayed_blast_fireball"), None)
    if area is None:
        raise ValueError("No active Delayed Blast Fireball bead to detonate.")
    session._end_concentration(caster.id)
    return finish_cast(session, caster)


def resolve_delayed_blast_fireball_throw(session: Any, actor: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    meta = actor.spell_modifiers.get("delayed_blast_bead_nearby")
    if not isinstance(meta, dict):
        raise ValueError("No Delayed Blast Fireball bead within reach.")
    caster = session.units.get(str(meta.get("caster_id", "")))
    area = next((a for a in (caster.area_effects if caster else ()) if a.id == meta.get("area_id")), None)
    if caster is None or area is None:
        raise ValueError("That Delayed Blast Fireball bead is gone.")
    if aim is None:
        raise ValueError("Choose a tile up to 40 feet away to throw the bead.")
    if chebyshev_distance((actor.position.x, actor.position.y), (aim.x, aim.y)) > 8:
        raise ValueError("You can throw the bead up to 40 feet.")
    spend_l7_l9_cast(session, actor, ability)
    dice = Dice(session.rng)
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "delayed_blast_fireball")))
    save = resolve_save(dice, target=actor, score=actor.dexterity, dc=dc, ability="DEX",
                        source=caster, units=session.units.values())
    if save.success:
        session._push_log(
            "spell", actor=actor.name, attack_name="Delayed Blast Fireball",
            text=f"{actor.name} deftly catches the glowing bead (DEX {save.total} vs DC {dc}) and hurls it to ({aim.x}, {aim.y}), where it detonates!",
        )
        area.origin = aim
        area.tiles = [aim]
    else:
        session._push_log(
            "spell", actor=actor.name, attack_name="Delayed Blast Fireball",
            text=f"{actor.name} fumbles the glowing bead (DEX {save.total} vs DC {dc}) — it explodes in their hands!",
        )
    # Mark already detonated so concentration cleanup doesn't double-explode
    area.meta["detonated"] = True
    _detonate_delayed_blast_fireball(session, caster, area, origin_override=area.origin)
    if caster.concentrating_ability == "delayed_blast_fireball":
        session._end_concentration(caster.id)
    return finish_cast(session, actor)


# ---------------------------------------------------------------------------
# 4. Divine Word (p. 125)
# ---------------------------------------------------------------------------

def resolve_divine_word(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    foes = [
        u for u in living_combatants(session)
        if u.controller != caster.controller and min_cell_dist(caster, u) <= 6
    ]
    if not foes:
        raise ValueError("No hostile creature within 30 feet.")
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "divine_word")
    dice = Dice(session.rng)
    results: list[CombatTargetResult] = []
    for u in foes:
        save = resolve_save(dice, target=u, score=u.charisma, dc=dc, ability="CHA",
                            source=caster, units=session.units.values())
        if save.success:
            session._push_log(
                "save", actor=caster.name, target=u.name, attack_name="Divine Word",
                text=f"{u.name} withstands Divine Word (CHA {save.total} vs DC {dc}).",
            )
            results.append(CombatTargetResult(unit_id=u.id, outcome="miss", save_success=True))
            continue
        # Banish Celestial, Elemental, Fey, or Fiend regardless of HP (p. 125)
        ctype = _creature_type(u)
        if ctype in DIVINE_WORD_BANISH_TYPES:
            u.hp = 0
            u.dead = True
            u.conditions = sorted(set(u.conditions) | {"divine_word_banished"})
            if u.concentrating_ability:
                session._end_concentration(u.id)
            session._push_log(
                "spell", actor=caster.name, target=u.name, attack_name="Divine Word",
                text=f"Divine Word banishes {u.name} ({ctype.title()}) back to its home plane (CHA {save.total} vs DC {dc})!",
            )
            results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=False, downed=True))
            continue
        hp = u.hp
        if hp <= 20:
            killed = apply_instant_death(session, caster, u, "divine_word", "Divine Word")
            results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=False, downed=killed))
        elif hp <= 30:
            u.status_sources.append({
                "spell": "divine_word", "source": caster.id, "side": caster.controller, "slot": 7,
                "rounds": 600,
                "conditions": ["blinded", "deafened", "stunned"],
            })
            u.timed_conditions["blinded"] = max(u.timed_conditions.get("blinded", 0), 600)
            u.timed_conditions["deafened"] = max(u.timed_conditions.get("deafened", 0), 600)
            u.timed_conditions["stunned"] = max(u.timed_conditions.get("stunned", 0), 600)
            sync_status(u)
            session._push_log(
                "spell", actor=caster.name, target=u.name, attack_name="Divine Word",
                text=f"Divine Word leaves {u.name} ({hp} HP) Blinded, Deafened, and Stunned for 1 hour (CHA {save.total} vs DC {dc})!",
            )
            results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=False))
        elif hp <= 40:
            u.status_sources.append({
                "spell": "divine_word", "source": caster.id, "side": caster.controller, "slot": 7,
                "rounds": 100,
                "conditions": ["blinded", "deafened"],
            })
            u.timed_conditions["blinded"] = max(u.timed_conditions.get("blinded", 0), 100)
            u.timed_conditions["deafened"] = max(u.timed_conditions.get("deafened", 0), 100)
            sync_status(u)
            session._push_log(
                "spell", actor=caster.name, target=u.name, attack_name="Divine Word",
                text=f"Divine Word leaves {u.name} ({hp} HP) Blinded and Deafened for 10 minutes (CHA {save.total} vs DC {dc})!",
            )
            results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=False))
        elif hp <= 50:
            u.status_sources.append({
                "spell": "divine_word", "source": caster.id, "side": caster.controller, "slot": 7,
                "rounds": 10,
                "conditions": ["deafened"],
            })
            u.timed_conditions["deafened"] = max(u.timed_conditions.get("deafened", 0), 10)
            sync_status(u)
            session._push_log(
                "spell", actor=caster.name, target=u.name, attack_name="Divine Word",
                text=f"Divine Word leaves {u.name} ({hp} HP) Deafened for 1 minute (CHA {save.total} vs DC {dc}).",
            )
            results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=False))
        else:
            session._push_log(
                "spell", actor=caster.name, target=u.name, attack_name="Divine Word",
                text=f"{u.name} ({hp} HP) fails the save (CHA {save.total} vs DC {dc}) but has too many Hit Points to be affected by Divine Word.",
            )
            results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=False))
    origin_v = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(
        caster, foes[0], ability=ability, outcome="hit",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="sound", asset="divine_word", origin=origin_v, target=origin_v,
            tiles=[Vec2(x=u.position.x, y=u.position.y) for u in foes],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 5. Finger of Death (p. 131)
# ---------------------------------------------------------------------------

def resolve_finger_of_death(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a creature within 60 feet for Finger of Death.")
    target = targets[0]
    if target.dead or target.hp <= 0:
        raise ValueError("Target must be a living creature.")
    if min_cell_dist(caster, target) > 12:
        raise ValueError("Target is beyond 60 feet.")
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "finger_of_death")
    dice = Dice(session.rng)
    save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                        source=caster, units=session.units.values())
    raw = dice.roll(7, 8) + 30
    dealt = hurt_l7_l9(session, target, raw // 2 if save.success else raw, dice,
                       damage_type="necrotic", source=caster, spell="finger_of_death")
    killed = target.hp <= 0 or target.dead
    rose_note = ""
    if killed and _creature_type(target) == "humanoid":
        target.dead = True
        pending = list((caster.spell_modifiers.get("finger_of_death_zombies") or {}).get("queue", ()))
        pending.append({"name": f"{target.name} (Zombie)", "pos": [target.position.x, target.position.y]})
        caster.spell_modifiers["finger_of_death_zombies"] = {"queue": pending}
        rose_note = " It will rise as a Zombie under your command at the start of your next turn!"
    session._push_log(
        "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Finger of Death",
        text=f"{caster.name}'s Finger of Death sears {target.name} for {dealt} Necrotic damage (CON {save.total} vs DC {dc}).{rose_note}",
    )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    res = CombatTargetResult(
        unit_id=target.id, damage=dealt, damage_type="necrotic",
        outcome="hit", save_success=save.success, downed=killed,
    )
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", damage=dealt, damage_type="necrotic",
        target_ids=[target.id], target_results=[res],
        impact=ImpactSpec(style="column", asset="finger_of_death", origin=Vec2(x=caster.position.x, y=caster.position.y), target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 6. Fire Storm (p. 132)
# ---------------------------------------------------------------------------

def _fire_storm_patterns(center: tuple[int, int], grid: Any) -> dict[str, tuple[str, list[tuple[int, int]]]]:
    """Build contiguous arrangements of up to ten 10-ft (2x2 tile) Cubes centered on `center`."""
    cx, cy = center
    bx, by = (cx // 2) * 2, (cy // 2) * 2

    def cubes_to_cells(offsets: list[tuple[int, int]]) -> list[tuple[int, int]]:
        cells: list[tuple[int, int]] = []
        seen: set[tuple[int, int]] = set()
        for ox, oy in offsets[:10]:
            x0, y0 = bx + ox * 2, by + oy * 2
            for dx in (0, 1):
                for dy in (0, 1):
                    px, py = x0 + dx, y0 + dy
                    if grid.in_bounds(px, py) and (px, py) not in seen:
                        seen.add((px, py))
                        cells.append((px, py))
        return cells

    cluster = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1), (0, 2)]
    ew_swath = [(i, 0) for i in range(-4, 6)]
    ns_swath = [(0, i) for i in range(-4, 6)]
    cross = [(0, 0), (1, 0), (2, 0), (-1, 0), (-2, 0), (0, 1), (0, 2), (0, -1), (0, -2), (1, 1)]
    patterns = {
        "cluster": ("Compact Cluster (10 contiguous 10-ft cubes)", cubes_to_cells(cluster)),
        "ew": ("East–West Inferno Swath (10 cubes)", cubes_to_cells(ew_swath)),
        "ns": ("North–South Inferno Swath (10 cubes)", cubes_to_cells(ns_swath)),
        "cross": ("Crossfire Blaze (10 cubes)", cubes_to_cells(cross)),
    }
    return {k: v for k, v in patterns.items() if v[1]}


def resolve_fire_storm(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 150 feet for Fire Storm.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 30:
        raise ValueError("Fire Storm must be placed within 150 feet.")
    patterns = _fire_storm_patterns((aim.x, aim.y), session.grid)
    choice, _ = choose(
        caster, "fire_storm", "Fire Storm",
        "Arrange up to ten contiguous 10-foot Cubes of flame. Skip cancels with no spend.",
        [DecisionOption(id=k, label=v[0]) for k, v in patterns.items()],
    )
    if choice == "skip":
        return finish_cast(session, caster)
    label, cells = patterns.get(choice, next(iter(patterns.values())))
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "fire_storm")
    dice = Dice(session.rng)
    raw = dice.roll(7, 10)
    cell_set = set(cells)
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if not (set(u.occupied_cells()) & cell_set):
            continue
        save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                           damage_type="fire", source=caster, spell="fire_storm")
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Fire Storm",
            text=f"Fire Storm engulfs {u.name} for {dealt} Fire damage (DEX {save.total} vs DC {dc})!",
        )
        results.append(CombatTargetResult(
            unit_id=u.id, damage=dealt, damage_type="fire",
            outcome="hit", save_success=save.success, downed=u.hp <= 0,
        ))
    ignite_flammables(session, cell_set)
    if not results:
        session._push_log("spell", actor=caster.name, attack_name="Fire Storm",
                          text=f"{caster.name} unleashes a roaring Fire Storm ({label})!")
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="fire",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(
            style="column", asset="fire_storm", origin=aim, target=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 7. Forcecage (p. 134)
# ---------------------------------------------------------------------------

def _forcecage_cells(center: tuple[int, int], side_tiles: int, grid: Any) -> list[tuple[int, int]]:
    cx, cy = center
    x0 = max(0, min(grid.width - side_tiles, cx - side_tiles // 2))
    y0 = max(0, min(grid.height - side_tiles, cy - side_tiles // 2))
    return [
        (x0 + dx, y0 + dy)
        for dx in range(side_tiles)
        for dy in range(side_tiles)
        if grid.in_bounds(x0 + dx, y0 + dy)
    ]


def resolve_forcecage(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 100 feet for Forcecage.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 20:
        raise ValueError("Forcecage must be centered within 100 feet.")
    form, _ = choose(
        caster, "forcecage", "Forcecage",
        "Choose a 20-ft barred Cage (spells/weapons pass between bars) or a 10-ft solid Box (blocks all matter and spells). Skip cancels.",
        [
            DecisionOption(id="cage", label="Barred Cage · 20 ft cube (4×4 tiles)"),
            DecisionOption(id="box", label="Solid Box · 10 ft cube (2×2 tiles, blocks spells/attacks)"),
        ],
    )
    if form == "skip":
        return finish_cast(session, caster)
    side = 4 if form == "cage" else 2
    cells = _forcecage_cells((aim.x, aim.y), side, session.grid)
    cell_set = set(cells)
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    trapped_ids: list[str] = []
    pushed_names: list[str] = []
    for u in living_combatants(session):
        u_cells = set(u.occupied_cells())
        if not (u_cells & cell_set):
            continue
        if u_cells <= cell_set:
            trapped_ids.append(u.id)
            u.status_sources.append({
                "spell": "forcecage", "source": caster.id, "side": caster.controller, "slot": rank,
                "rounds": 600, "concentration": True,
                "conditions": ["forcecage"],
            })
            sync_status(u)
        else:
            # Partially inside or too large -> pushed completely outside
            dest = nearest_open_cell(
                session, (u.position.x, u.position.y),
                footprint=(u.footprint_w, u.footprint_h),
                exclude_ids={u.id}, extra_blocked=cell_set,
            )
            if dest is not None:
                u.position = Vec3(x=dest[0], y=dest[1], z=u.position.z)
                pushed_names.append(u.name)
    dc = unit_spell_save_dc(caster, "forcecage")
    area = AreaEffect(
        id=f"forcecage:{caster.id}",
        source_id=caster.id,
        ability_id="forcecage",
        origin=aim,
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        slot_level=rank,
        meta={"form": form, "trapped_ids": trapped_ids, "dc": dc, "rounds_left": 600, "immune_to_dispel": True},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "forcecage"]
    caster.area_effects.append(area)
    trapped_names = ", ".join(session.units[uid].name for uid in trapped_ids if uid in session.units) or "empty space"
    push_note = f" Pushed outside: {', '.join(pushed_names)}." if pushed_names else ""
    session._push_log(
        "spell", actor=caster.name, attack_name="Forcecage",
        text=f"{caster.name} seals a Forcecage ({form}) trapping {trapped_names}.{push_note}",
    )
    session._queue_ability_playback(
        caster, session.units[trapped_ids[0]] if trapped_ids else None,
        ability=ability, outcome="hit",
        target_ids=trapped_ids,
        impact=ImpactSpec(style="buff", asset="forcecage", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 8. Prismatic Spray (p. 154)
# ---------------------------------------------------------------------------

def resolve_prismatic_spray(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a direction tile for Prismatic Spray (60-ft Cone).")
    cells = cone_cells((caster.position.x, caster.position.y), (aim.x, aim.y), 12, session.grid)
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "prismatic_spray")
    dice = Dice(session.rng)
    cell_set = set(cells)
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if u.id == caster.id or not (set(u.occupied_cells()) & cell_set):
            continue
        save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        first_roll = dice.roll(1, 8)
        rays: list[int] = []
        if first_roll == 8:
            # Special: struck by two rays; roll twice rerolling any 8.
            for _ in range(2):
                r = dice.roll(1, 8)
                while r == 8:
                    r = dice.roll(1, 8)
                rays.append(r)
        else:
            rays.append(first_roll)
        for ray_num in rays:
            res = apply_prismatic_ray(
                session, caster, u, ray_num, save.success, dice,
                spell_id="prismatic_spray", spell_label="Prismatic Spray", dc=dc,
            )
            results.append(res)
    if not results:
        session._push_log("spell", actor=caster.name, attack_name="Prismatic Spray",
                          text=f"{caster.name} fans eight blinding rays of Prismatic Spray across the battlefield!")
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results),
        target_ids=list(dict.fromkeys(r.unit_id for r in results)), target_results=results,
        impact=ImpactSpec(
            style="column", asset="prismatic_spray",
            origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
        ),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 9. Regenerate (p. 158 — 1-minute cast; Wish-castable in combat + turn hook)
# ---------------------------------------------------------------------------

def apply_regenerate_effect(session: Any, caster: Unit, target: Unit, dice: Dice) -> int:
    rolled = dice.roll(4, 8) + 15
    healed = 0
    if "healing_blocked" not in target.conditions:
        healed = min(max(0, rolled), target.hp_max - max(0, target.hp))
        was_down = target.hp <= 0
        target.hp = max(0, target.hp) + healed
        if was_down and target.hp > 0:
            session._stand_up(target)
    target.status_sources.append({
        "spell": "regenerate", "source": caster.id, "side": caster.controller, "slot": 7,
        "rounds": 600,
        "conditions": ["regenerate"],
    })
    target.timed_conditions["regenerate"] = 600
    sync_status(target)
    return healed


def resolve_regenerate(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not getattr(session, "_wish_duplicating", False) and ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    target = targets[0] if targets else caster
    spend_l7_l9_cast(session, caster, ability)
    healed = apply_regenerate_effect(session, caster, target, Dice(session.rng))
    session._push_log(
        "heal", actor=caster.name, target=target.name, heal=healed, attack_name="Regenerate",
        text=f"{caster.name} casts Regenerate on {target.name}, restoring {healed} HP ({target.hp}/{target.hp_max}) and granting 1 HP/turn for 1 hour!",
    )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", heal=healed,
        target_ids=[target.id], target_results=[CombatTargetResult(unit_id=target.id, heal=healed)],
        impact=ImpactSpec(style="heal", asset="regenerate", origin=t_pos, target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 10. Resurrection (p. 158 — 1-hour cast; Wish-castable in combat)
# ---------------------------------------------------------------------------

def revive_unit_resurrection(target: Unit, *, true_resurrection: bool = False) -> None:
    """Restore a dead creature to full HP per Resurrection (p. 158) or True Resurrection (p. 170)."""
    target.dead = False
    target.hp = target.hp_max
    target.stable = False
    target.death_failures = 0
    target.death_successes = 0
    remove_status(target, condition="poisoned")
    if true_resurrection:
        for cond in ("poisoned", "cursed", "contagion", "bestow_curse", "befuddlement"):
            remove_status(target, condition=cond)
            target.conditions = [c for c in target.conditions if c != cond]
        target.feature_uses.pop("raise_dead_penalty", None)
        if _creature_type(target) == "undead":
            target.creature_type = "humanoid"
    else:
        target.feature_uses["raise_dead_penalty"] = 4
    target.conditions = [c for c in target.conditions if c not in {"dead", "downed", "unconscious", "poisoned"}]
    sync_status(target)


def resolve_resurrection(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not getattr(session, "_wish_duplicating", False) and ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    if not targets:
        raise ValueError("Choose a dead ally to revive with Resurrection.")
    target = targets[0]
    if not target.dead and target.hp > 0:
        raise ValueError("Resurrection targets a dead creature.")
    if _creature_type(target) == "undead":
        raise ValueError("Resurrection cannot revive a creature that was Undead when it died.")
    spend_l7_l9_cast(session, caster, ability)
    revive_unit_resurrection(target, true_resurrection=False)
    session._push_log(
        "heal", actor=caster.name, target=target.name, heal=target.hp_max, attack_name="Resurrection",
        text=f"{caster.name} revives {target.name} with Resurrection at full {target.hp_max} HP (-4 D20 Test penalty, -1 per Long Rest)!",
    )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", heal=target.hp_max,
        target_ids=[target.id], target_results=[CombatTargetResult(unit_id=target.id, heal=target.hp_max)],
        impact=ImpactSpec(style="heal", asset="resurrection", origin=t_pos, target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 11. Reverse Gravity (p. 159)
# ---------------------------------------------------------------------------

def _has_fixed_anchor_adjacent(session: Any, unit: Unit) -> bool:
    for other in session.units.values():
        if other.controller == "scenery" and min_cell_dist(unit, other) <= 1:
            return True
    return False


def _drop_reverse_gravity_victims(session: Any, caster: Unit, area: AreaEffect) -> None:
    dice = Dice(session.rng)
    for uid in list(area.meta.get("suspended_ids", ())):
        u = session.units.get(uid)
        if u is None or u.dead:
            continue
        alt = int(u.flight_altitude_feet or 0)
        u.flight_altitude_feet = 0
        remove_status(u, spell="reverse_gravity")
        u.conditions = [c for c in u.conditions if c != "reverse_gravity"]
        if alt >= 10 and "feather_fall" not in u.conditions and u.movement_mode != "fly":
            fall_dice = min(20, alt // 10)
            raw = dice.roll(fall_dice, 6)
            dealt = hurt_l7_l9(session, u, raw, dice, damage_type="bludgeoning", source=caster, spell="reverse_gravity")
            if "prone" not in u.conditions and u.hp > 0:
                u.conditions = sorted(set(u.conditions) | {"prone"})
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Reverse Gravity",
                text=f"Gravity snaps back! {u.name} plummets {alt} feet for {dealt} Bludgeoning damage and lands Prone!",
            )
    area.meta["suspended_ids"] = []


def resolve_reverse_gravity(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 100 feet for Reverse Gravity.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 20:
        raise ValueError("Reverse Gravity must be centered within 100 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = grid_sphere_cells((aim.x, aim.y), 10, session.grid)
    cell_set = set(cells)
    dc = unit_spell_save_dc(caster, "reverse_gravity")
    dice = Dice(session.rng)
    ceiling = int(getattr(session, "ceiling_height_feet", 0) or 0)
    target_alt = min(100, ceiling) if ceiling > 0 else 100
    suspended_ids: list[str] = []
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if not (set(u.occupied_cells()) & cell_set):
            continue
        if _has_fixed_anchor_adjacent(session, u):
            save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                                source=caster, units=session.units.values())
            if save.success:
                session._push_log(
                    "save", actor=caster.name, target=u.name, attack_name="Reverse Gravity",
                    text=f"{u.name} grabs a fixed anchor (DEX {save.total} vs DC {dc}) and resists Reverse Gravity!",
                )
                results.append(CombatTargetResult(unit_id=u.id, outcome="miss", save_success=True))
                continue
        u.flight_altitude_feet = target_alt
        suspended_ids.append(u.id)
        u.status_sources.append({
            "spell": "reverse_gravity", "source": caster.id, "side": caster.controller, "slot": rank,
            "rounds": 10, "concentration": True,
            "conditions": ["reverse_gravity"],
        })
        sync_status(u)
        dealt = 0
        if ceiling > 0 and ceiling <= 100 and ceiling >= 10:
            raw = dice.roll(min(20, ceiling // 10), 6)
            dealt = hurt_l7_l9(session, u, raw, dice, damage_type="bludgeoning", source=caster, spell="reverse_gravity")
            session._push_log(
                "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Reverse Gravity",
                text=f"Reverse Gravity hurls {u.name} {ceiling} feet upward into the ceiling for {dealt} Bludgeoning damage!",
            )
        else:
            session._push_log(
                "spell", actor=caster.name, target=u.name, attack_name="Reverse Gravity",
                text=f"Reverse Gravity hurls {u.name} 100 feet skyward, hovering helplessly at the top of the cylinder!",
            )
        results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="bludgeoning" if dealt else "", outcome="hit", save_success=False))
    area = AreaEffect(
        id=f"reverse_gravity:{caster.id}",
        source_id=caster.id,
        ability_id="reverse_gravity",
        origin=aim,
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        slot_level=rank,
        meta={"dc": dc, "suspended_ids": suspended_ids, "rounds_left": 10},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "reverse_gravity"]
    caster.area_effects.append(area)
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results),
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="reverse_gravity", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# Level 7 Lifecycle Hooks
# ---------------------------------------------------------------------------

def on_turn_start(session: Any, unit: Unit) -> None:
    # Reset Conjure Celestial per-turn hit list & move flag
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id == "conjure_celestial":
                area.meta["hit_this_turn"] = []
    if unit.concentrating_ability == "conjure_celestial":
        unit.spell_modifiers["conjure_celestial"] = {"moved_this_turn": False}

    _sync_delayed_bead_flags(session)

    # Regenerate (p. 158): target regains 1 HP at the start of each of its turns (even at 0 HP if alive!)
    already_regened = bool(unit.spell_modifiers.pop("_regenerated_this_turn", False))
    if not already_regened and not unit.dead and "regenerate" in unit.conditions and "healing_blocked" not in unit.conditions:
        if unit.hp < unit.hp_max:
            was_down = unit.hp <= 0
            unit.hp = min(unit.hp_max, max(0, unit.hp) + 1)
            if was_down and unit.hp > 0:
                session._stand_up(unit)
            session._push_log(
                "heal", actor=unit.name, target=unit.name, heal=1, attack_name="Regenerate",
                text=f"Regenerate knits {unit.name}'s wounds, restoring 1 Hit Point ({unit.hp}/{unit.hp_max} HP).",
            )

    if unit.dead or unit.controller == "scenery":
        return

    # Finger of Death (p. 131): slain Humanoids rise as allied Zombies at start of caster's next turn
    fod_meta = unit.spell_modifiers.get("finger_of_death_zombies")
    if isinstance(fod_meta, dict) and fod_meta.get("queue"):
        queue = list(fod_meta["queue"])
        unit.spell_modifiers.pop("finger_of_death_zombies", None)
        for idx, item in enumerate(queue):
            pos = tuple(item.get("pos", (unit.position.x, unit.position.y)))
            spot = nearest_open_cell(session, pos)
            if spot is None:
                continue
            zid = f"fod_zombie_{unit.id}_{len(session.units)}_{idx}"
            zombie = Unit(
                id=zid,
                name=str(item.get("name", "Risen Zombie")),
                kind="zombie",
                controller=unit.controller,
                position=Vec3(x=spot[0], y=spot[1], z=0),
            )
            apply_block(zombie, ZOMBIE)
            zombie.summon_owner_id = unit.id
            zombie.summon_kind = "finger_of_death"
            session.units[zid] = zombie
            session._push_log(
                "spell", actor=unit.name, target=zombie.name, attack_name="Finger of Death",
                text=f"{zombie.name} lurches upright under {unit.name}'s command!",
            )

    # Prismatic Violet ray (pp. 155–156): WIS save at start of caster's next turn or banished!
    dice = Dice(session.rng)
    for other in list(session.units.values()):
        if other.dead or other.hp <= 0 or "prismatic_violet" not in other.conditions:
            continue
        meta = other.spell_modifiers.get("prismatic_violet") or {}
        if meta.get("caster_id") != unit.id:
            continue
        dc = int(meta.get("dc", 18))
        save = resolve_save(dice, target=other, score=other.wisdom, dc=dc, ability="WIS",
                            source=unit, units=session.units.values())
        remove_status(other, spell="prismatic_violet")
        other.conditions = [c for c in other.conditions if c not in {"prismatic_violet", "blinded"}]
        other.spell_modifiers.pop("prismatic_violet", None)
        if save.success:
            session._push_log(
                "save", actor=other.name, attack_name="Prismatic Violet",
                text=f"{other.name} shakes off the Violet ray blindness (WIS {save.total} vs DC {dc}).",
            )
        else:
            other.hp = 0
            other.dead = True
            other.conditions = sorted(set(other.conditions) | {"planar_banished"})
            if other.concentrating_ability:
                session._end_concentration(other.id)
            session._push_log(
                "spell", actor=unit.name, target=other.name, attack_name="Prismatic Violet",
                text=f"{other.name} fails the WIS save ({save.total} vs DC {dc}) and is banished to another plane!",
            )


def on_turn_end(session: Any, unit: Unit) -> None:
    if unit.dead or unit.controller == "scenery":
        return
    # Delayed Blast Fireball (p. 122): +1d6 at the end of each of caster's turns
    for area in unit.area_effects:
        if area.ability_id == "delayed_blast_fireball" and unit.concentrating_ability == "delayed_blast_fireball":
            area.meta["dice"] = int(area.meta.get("dice", 12)) + 1
            area.meta["turns_charged"] = int(area.meta.get("turns_charged", 0)) + 1
            session._push_log(
                "spell", actor=unit.name, attack_name="Delayed Blast Fireball",
                text=f"{unit.name}'s Delayed Blast Fireball bead intensifies ({area.meta['dice']}d6 Fire).",
            )
    # Conjure Celestial end-of-turn trigger
    if unit.hp > 0:
        for src in list(session.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "conjure_celestial":
                    _bathe_celestial_pillar(session, src, area, only_unit=unit)
    # Prismatic Indigo ray (pp. 154–155): end-of-turn CON save (3 successes end, 3 failures -> Petrified)
    if "prismatic_indigo" in unit.conditions and unit.hp > 0:
        meta = dict(unit.spell_modifiers.get("prismatic_indigo") or {})
        dc = int(meta.get("dc", 18))
        caster = session.units.get(str(meta.get("caster_id", "")))
        dice = Dice(session.rng)
        save = resolve_save(dice, target=unit, score=unit.constitution, dc=dc, ability="CON",
                            source=caster, units=session.units.values())
        if save.success:
            meta["successes"] = int(meta.get("successes", 0)) + 1
            if meta["successes"] >= 3:
                remove_status(unit, spell="prismatic_indigo")
                unit.conditions = [c for c in unit.conditions if c not in {"prismatic_indigo", "restrained"}]
                unit.spell_modifiers.pop("prismatic_indigo", None)
                session._push_log("save", actor=unit.name, attack_name="Prismatic Indigo",
                                  text=f"{unit.name} reaches 3 CON successes and breaks free of Indigo petrification!")
            else:
                unit.spell_modifiers["prismatic_indigo"] = meta
        else:
            meta["failures"] = int(meta.get("failures", 0)) + 1
            if meta["failures"] >= 3:
                remove_status(unit, spell="prismatic_indigo")
                unit.status_sources.append({
                    "spell": "prismatic_indigo_petrified", "source": str(meta.get("caster_id", "")),
                    "side": "player", "slot": 7, "rounds": 9999, "permanent": True,
                    "conditions": ["petrified"],
                })
                unit.spell_modifiers.pop("prismatic_indigo", None)
                sync_status(unit)
                session._push_log("spell", actor=unit.name, attack_name="Prismatic Indigo",
                                  text=f"{unit.name} fails 3 CON saves and is turned to solid stone (Petrified)!")
            else:
                unit.spell_modifiers["prismatic_indigo"] = meta


def on_unit_moved(session: Any, unit: Unit) -> None:
    _sync_delayed_bead_flags(session)
    if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
        return
    for src in list(session.units.values()):
        for area in list(src.area_effects):
            if area.ability_id == "conjure_celestial":
                _bathe_celestial_pillar(session, src, area, only_unit=unit)


def on_end_concentration(session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False) -> None:
    caster = session.units.get(caster_id)
    if caster is None:
        return
    if ability_id == "delayed_blast_fireball":
        for area in list(caster.area_effects):
            if area.ability_id == "delayed_blast_fireball" and not area.meta.get("detonated"):
                area.meta["detonated"] = True
                _detonate_delayed_blast_fireball(session, caster, area)
        _sync_delayed_bead_flags(session)
    elif ability_id == "reverse_gravity":
        for area in list(caster.area_effects):
            if area.ability_id == "reverse_gravity":
                _drop_reverse_gravity_victims(session, caster, area)
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "reverse_gravity"]
    elif ability_id == "forcecage":
        for u in session.units.values():
            remove_status(u, spell="forcecage", source=caster_id)
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "forcecage"]
    elif ability_id in {"arcane_sword", "conjure_celestial"}:
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != ability_id]
        caster.spell_modifiers.pop(ability_id, None)


def blocked_movement_for_unit(unit: Unit, units: Any, session: Any) -> set[tuple[int, int]]:
    """Forcecage (p. 134): trapped units cannot leave the cage; outsiders cannot enter."""
    blocked: set[tuple[int, int]] = set()
    for src in units:
        for area in getattr(src, "area_effects", ()):
            if area.ability_id != "forcecage":
                continue
            cage_tiles = {(t.x, t.y) for t in area.tiles}
            if unit.id in area.meta.get("trapped_ids", ()):
                # Block every tile outside the cage!
                for x in range(session.grid.width):
                    for y in range(session.grid.height):
                        if (x, y) not in cage_tiles:
                            blocked.add((x, y))
            else:
                blocked.update(cage_tiles)
    return blocked


def attack_blocked_reason(attacker: Unit, defender: Unit, units: Any, *, is_spell: bool = False, is_ranged: bool = False, has_reach: bool = False) -> str | None:
    """Forcecage solid box (p. 134): blocks all attacks & matter into or out of the box."""
    a_cells = set(attacker.occupied_cells())
    d_cells = set(defender.occupied_cells())
    for src in units:
        for area in getattr(src, "area_effects", ()):
            if area.ability_id != "forcecage" or area.meta.get("form") != "box":
                continue
            box_tiles = {(t.x, t.y) for t in area.tiles}
            a_in = bool(a_cells & box_tiles)
            d_in = bool(d_cells & box_tiles)
            if a_in != d_in:
                return "A solid Forcecage box blocks all matter and attacks across its walls."
    return None


def spell_blocked_reason(session: Any, caster: Unit, ability: Any, target_cells: set[tuple[int, int]], *, targets: list[Unit] = ()) -> str | None:
    """Forcecage solid box (p. 134): blocks spells cast into or out of the solid box."""
    c_cells = set(caster.occupied_cells())
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id != "forcecage" or area.meta.get("form") != "box":
                continue
            box_tiles = {(t.x, t.y) for t in area.tiles}
            c_in = bool(c_cells & box_tiles)
            t_in = bool(target_cells & box_tiles)
            if c_in != t_in:
                return "Forcecage (solid box) blocks spells cast into or out of the area."
    return None


def teleport_blocked_reason(session: Any, unit: Unit, dest: tuple[int, int]) -> str | None:
    """Forcecage (p. 134): teleporting out requires a CHA save vs caster DC (fail wastes spell)."""
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id != "forcecage":
                continue
            cage_tiles = {(t.x, t.y) for t in area.tiles}
            if unit.id in area.meta.get("trapped_ids", ()) and dest not in cage_tiles:
                dc = int(area.meta.get("dc", unit_spell_save_dc(src, "forcecage")))
                dice = Dice(session.rng)
                save = resolve_save(dice, target=unit, score=unit.charisma, dc=dc, ability="CHA",
                                    source=src, units=session.units.values())
                if not save.success:
                    session._push_log(
                        "save", actor=unit.name, attack_name="Forcecage",
                        text=f"{unit.name} fails the CHA save ({save.total} vs DC {dc}) to teleport out of Forcecage — the teleportation is wasted!",
                    )
                    return "Forcecage blocks your teleportation (failed Charisma saving throw)."
                area.meta["trapped_ids"] = [uid for uid in area.meta.get("trapped_ids", ()) if uid != unit.id]
                remove_status(unit, spell="forcecage", source=src.id)
                session._push_log(
                    "save", actor=unit.name, attack_name="Forcecage",
                    text=f"{unit.name} succeeds on CHA save ({save.total} vs DC {dc}) and teleports out of Forcecage!",
                )
    return None


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    aid = ability.id
    if aid == "arcane_sword":
        return valid_range_origins(session, caster, 90, requires_los=True)
    if aid == "arcane_sword_strike":
        area = next((a for a in caster.area_effects if a.ability_id == "arcane_sword"), None)
        if area is None:
            return []
        origin = (area.origin.x, area.origin.y)
        return [
            (x, y) for x in range(session.grid.width) for y in range(session.grid.height)
            if (x, y) not in session.void_tiles and chebyshev_distance(origin, (x, y)) <= 6
        ]
    if aid == "conjure_celestial":
        return valid_range_origins(session, caster, 90, requires_los=True)
    if aid == "conjure_celestial_move":
        area = next((a for a in caster.area_effects if a.ability_id == "conjure_celestial"), None)
        if area is None:
            return []
        origin = (area.origin.x, area.origin.y)
        return [
            (x, y) for x in range(session.grid.width) for y in range(session.grid.height)
            if (x, y) not in session.void_tiles and chebyshev_distance(origin, (x, y)) <= 6
        ]
    if aid in {"delayed_blast_fireball", "fire_storm"}:
        return valid_range_origins(session, caster, 150, requires_los=(aid == "delayed_blast_fireball"))
    if aid == "delayed_blast_fireball_throw":
        return valid_range_origins(session, caster, 40, requires_los=False)
    if aid in {"forcecage", "reverse_gravity"}:
        return valid_range_origins(session, caster, 100, requires_los=False)
    if aid == "prismatic_spray":
        return valid_range_origins(session, caster, 60, requires_los=False)
    return None


def area_preview(session: Any, caster: Unit, ability: Any, aim: Vec2):
    aid = ability.id
    pt = (aim.x, aim.y)
    if aid in {"arcane_sword", "arcane_sword_strike"}:
        foes = [u for u in living_combatants(session) if u.controller != caster.controller and cell_dist_to_unit(pt, u) <= 1]
        return [pt], foes[:1]
    if aid in {"conjure_celestial", "conjure_celestial_move"}:
        cells = grid_sphere_cells(pt, 2, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid in {"delayed_blast_fireball", "delayed_blast_fireball_throw"}:
        cells = grid_sphere_cells(pt, 4, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "fire_storm":
        patterns = _fire_storm_patterns(pt, session.grid)
        cells = next(iter(patterns.values()))[1] if patterns else [pt]
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "forcecage":
        cells = _forcecage_cells(pt, 4, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "prismatic_spray":
        cells = cone_cells((caster.position.x, caster.position.y), pt, 12, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if u.id != caster.id and set(u.occupied_cells()) & cset]
    if aid == "reverse_gravity":
        cells = grid_sphere_cells(pt, 10, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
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
    _entry("arcane_sword", resolve_arcane_sword),
    _entry("arcane_sword_strike", resolve_arcane_sword_strike),
    _entry("conjure_celestial", resolve_conjure_celestial),
    _entry("conjure_celestial_move", resolve_conjure_celestial_move),
    _entry("delayed_blast_fireball", resolve_delayed_blast_fireball),
    _entry("delayed_blast_fireball_detonate", resolve_delayed_blast_fireball_detonate),
    _entry("delayed_blast_fireball_throw", resolve_delayed_blast_fireball_throw),
    _entry("divine_word", resolve_divine_word),
    _entry("finger_of_death", resolve_finger_of_death),
    _entry("fire_storm", resolve_fire_storm),
    _entry("forcecage", resolve_forcecage),
    _entry("prismatic_spray", resolve_prismatic_spray),
    _entry("regenerate", resolve_regenerate),
    _entry("resurrection", resolve_resurrection),
    _entry("reverse_gravity", resolve_reverse_gravity),
)
