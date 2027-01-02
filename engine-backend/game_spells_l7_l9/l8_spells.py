"""Level 8 SRD 5.2 combat spell resolvers and lifecycle hooks (13 spells).

Canonical authority: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE:
- Antimagic Field (p. 109)
- Antipathy/Sympathy (p. 109; 1-hour cast, combat aura + Wish-castable)
- Befuddlement (p. 112)
- Dominate Monster (p. 125)
- Earthquake (p. 127)
- Glibness (p. 136)
- Holy Aura (p. 141)
- Incendiary Cloud (p. 142)
- Maze (p. 148)
- Mind Blank (p. 149)
- Power Word Stun (p. 154)
- Sunburst (p. 167)
- Tsunami (p. 171; 1-minute cast, moving wall hooks + Wish-castable)
"""
from __future__ import annotations

from typing import Any

from combat import chebyshev_distance
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from game_spells_l7_l9._common import (
    finish_cast,
    grid_sphere_cells,
    hurt_l7_l9,
    living_combatants,
    min_cell_dist,
    nearest_open_cell,
    spend_l7_l9_cast,
    valid_range_origins,
)
from models import AreaEffect, CombatTargetResult, DecisionOption, ImpactSpec, Unit, Vec2, Vec3
from srd.abilities import unit_spell_save_dc
from srd.c5_l3_spells import emanation_cells
from srd.checks import resolve_skill_check
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l7_l9 import in_antimagic_field, is_protected_by_holy_aura
from srd.spells_l7_l9.catalog import ANTIPATHY_CREATURE_TYPES
from srd.status import remove_status, sync_status

MIND_BLANK_BLOCKED_SPELLS: frozenset[str] = frozenset({
    "charm_person", "charm_monster", "dominate_person", "dominate_monster",
    "suggestion", "mass_suggestion", "geas", "modify_memory",
    "scrying", "locate_creature", "detect_thoughts", "detect_magic",
    "clairvoyance", "arcane_eye",
})


def _creature_type(unit: Unit) -> str:
    return (getattr(unit, "creature_type", "") or "humanoid").strip().lower()


# ---------------------------------------------------------------------------
# 1. Antimagic Field (p. 109)
# ---------------------------------------------------------------------------

def resolve_antimagic_field(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = emanation_cells(caster, 2, session.grid)
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    area = AreaEffect(
        id=f"antimagic_field:{caster.id}",
        source_id=caster.id,
        ability_id="antimagic_field",
        origin=origin,
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        slot_level=rank,
        meta={"rounds_left": 600, "immune_to_dispel": True},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "antimagic_field"]
    caster.area_effects.append(area)
    session._push_log(
        "spell", actor=caster.name, attack_name="Antimagic Field",
        text=f"{caster.name} projects a 10-foot Antimagic Field — spells, magical effects, and teleportation are suppressed inside!",
    )
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit", target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset="antimagic_field", origin=origin, target=origin, tiles=area.tiles),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 2. Antipathy/Sympathy (p. 109)
# ---------------------------------------------------------------------------

def _trigger_antipathy_sympathy(session: Any, host: Unit, victim: Unit) -> None:
    meta = host.spell_modifiers.get("antipathy_sympathy")
    if not isinstance(meta, dict):
        return
    if victim.dead or victim.hp <= 0 or victim.controller == "scenery" or victim.id == host.id:
        return
    if victim.controller == host.controller:
        return
    want_type = str(meta.get("creature_type", "")).lower()
    if want_type and _creature_type(victim) != want_type:
        return
    # 1-minute immunity after saving
    imm = (victim.spell_modifiers.get("antipathy_sympathy_immune") or {})
    if imm.get("host_id") == host.id and int(imm.get("rounds", 0)) > 0:
        return
    if min_cell_dist(host, victim) > 24:  # 120 ft = 24 squares
        return
    mode = str(meta.get("mode", "antipathy"))
    if mode == "sympathy" and "mind_blank" in victim.conditions:
        return
    if f"antipathy_sympathy_{mode}" in victim.conditions:
        return
    dc = int(meta.get("dc", 18))
    caster = session.units.get(str(meta.get("caster_id", ""))) or host
    dice = Dice(session.rng)
    cond_kind = "frightened" if mode == "antipathy" else "charmed"
    save = resolve_save(dice, target=victim, score=victim.wisdom, dc=dc, ability="WIS",
                        condition=cond_kind, source=caster, units=session.units.values())
    if save.success:
        victim.spell_modifiers["antipathy_sympathy_immune"] = {"host_id": host.id, "rounds": 10}
        session._push_log(
            "save", actor=victim.name, attack_name="Antipathy/Sympathy",
            text=f"{victim.name} resists {mode.title()} from {host.name} (WIS {save.total} vs DC {dc}) and is immune for 1 minute.",
        )
        return
    victim.status_sources.append({
        "spell": "antipathy_sympathy", "source": host.id, "side": host.controller, "slot": 8,
        "rounds": 144000, "permanent": True,
        "conditions": [cond_kind, f"antipathy_sympathy_{mode}"],
    })
    if mode == "antipathy":
        victim.frightened_of = host.id
    victim.spell_modifiers["antipathy_sympathy_victim"] = {"host_id": host.id, "mode": mode, "dc": dc}
    sync_status(victim)
    verb = "Frightened and driven to flee" if mode == "antipathy" else "Charmed and drawn toward"
    session._push_log(
        "spell", actor=host.name, target=victim.name, attack_name="Antipathy/Sympathy",
        text=f"{victim.name} fails WIS save ({save.total} vs DC {dc}) against {mode.title()} — {verb} {host.name}!",
    )


def resolve_antipathy_sympathy(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not getattr(session, "_wish_duplicating", False) and ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    target = targets[0] if targets else caster
    mode, _ = choose(
        caster, "antipathy_sympathy", "Antipathy/Sympathy",
        "Choose Antipathy (repel & Frighten) or Sympathy (attract & Charm). Skip cancels.",
        [
            DecisionOption(id="antipathy", label="Antipathy · Frighten & drive away chosen creature type"),
            DecisionOption(id="sympathy", label="Sympathy · Charm & draw closer chosen creature type"),
        ],
    )
    if mode == "skip":
        return finish_cast(session, caster)
    # Offer creature types currently present first, then core SRD types
    present = sorted({_creature_type(u) for u in living_combatants(session) if u.controller != caster.controller})
    ordered = list(dict.fromkeys([*present, *ANTIPATHY_CREATURE_TYPES]))[:10]
    ctype, _ = choose(
        caster, "antipathy_sympathy_type", "Antipathy/Sympathy · Creature Kind",
        "Choose the kind of creature affected within 120 feet.",
        [DecisionOption(id=t, label=t.title()) for t in ordered],
    )
    if ctype == "skip":
        return finish_cast(session, caster)
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "antipathy_sympathy")
    target.spell_modifiers["antipathy_sympathy"] = {
        "caster_id": caster.id, "mode": mode, "creature_type": ctype, "dc": dc, "rounds_left": 144000,
    }
    target.timed_conditions["antipathy_sympathy"] = 144000
    target.status_sources.append({
        "spell": "antipathy_sympathy_host", "source": caster.id, "side": caster.controller, "slot": 8,
        "rounds": 144000, "permanent": True,
        "conditions": ["antipathy_sympathy"],
    })
    sync_status(target)
    origin = Vec2(x=target.position.x, y=target.position.y)
    cells = emanation_cells(target, 4, session.grid)
    target.area_effects = [a for a in target.area_effects if a.ability_id != "antipathy_sympathy"]
    target.area_effects.append(AreaEffect(
        id=f"antipathy_sympathy:{target.id}", source_id=caster.id, ability_id="antipathy_sympathy",
        origin=origin, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=8,
        meta={"mode": mode, "creature_type": ctype, "dc": dc},
    ))
    session._push_log(
        "spell", actor=caster.name, target=target.name, attack_name="Antipathy/Sympathy",
        text=f"{caster.name} imbues {target.name} with {mode.title()} targeting {ctype.title()}s for 10 days!",
    )
    for u in living_combatants(session):
        _trigger_antipathy_sympathy(session, target, u)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", target_ids=[target.id],
        impact=ImpactSpec(style="buff", asset="antipathy_sympathy", origin=origin, target=origin, tiles=[origin]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 3. Befuddlement (p. 112)
# ---------------------------------------------------------------------------

def resolve_befuddlement(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a creature within 150 feet for Befuddlement.")
    target = targets[0]
    if target.dead or target.hp <= 0:
        raise ValueError("Target must be a living creature.")
    if min_cell_dist(caster, target) > 30:
        raise ValueError("Target is beyond 150 feet.")
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "befuddlement")
    dice = Dice(session.rng)
    save = resolve_save(dice, target=target, score=target.intelligence, dc=dc, ability="INT",
                        source=caster, units=session.units.values())
    raw = dice.roll(10, 12)
    dealt = hurt_l7_l9(session, target, raw // 2 if save.success else raw, dice,
                       damage_type="psychic", source=caster, spell="befuddlement")
    if not save.success and target.hp > 0 and not target.dead:
        target.status_sources.append({
            "spell": "befuddlement", "source": caster.id, "side": caster.controller, "slot": 8,
            "rounds": 432000, "permanent": True,
            "conditions": ["befuddlement"],
        })
        target.spell_modifiers["befuddlement"] = {"caster_id": caster.id, "dc": dc, "days_until_retry": 30}
        sync_status(target)
        session._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Befuddlement",
            text=f"Befuddlement shatters {target.name}'s mind for {dealt} Psychic damage (INT {save.total} vs DC {dc}) — it cannot cast spells or take the Magic action!",
        )
    else:
        session._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Befuddlement",
            text=f"{target.name} resists Befuddlement (INT {save.total} vs DC {dc}), taking {dealt} Psychic damage.",
        )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    res = CombatTargetResult(unit_id=target.id, damage=dealt, damage_type="psychic", outcome="hit", save_success=save.success, downed=target.hp <= 0)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", damage=dealt, damage_type="psychic",
        target_ids=[target.id], target_results=[res],
        impact=ImpactSpec(style="column", asset="befuddlement", origin=Vec2(x=caster.position.x, y=caster.position.y), target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 4. Dominate Monster (p. 125)
# ---------------------------------------------------------------------------

def resolve_dominate_monster(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a creature within 60 feet for Dominate Monster.")
    target = targets[0]
    if target.dead or target.hp <= 0:
        raise ValueError("Target must be a living creature.")
    if min_cell_dist(caster, target) > 12:
        raise ValueError("Target is beyond 60 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    if "mind_blank" in target.conditions or "charmed" in target.condition_immunities:
        session._push_log(
            "spell", actor=caster.name, target=target.name, attack_name="Dominate Monster",
            text=f"{target.name} is immune to Dominate Monster!",
        )
        return finish_cast(session, caster)
    dc = unit_spell_save_dc(caster, "dominate_monster")
    dice = Dice(session.rng)
    # SRD p. 125: Advantage on the save if you or your allies are fighting it.
    in_combat = target.controller != caster.controller
    save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                        advantage=in_combat, condition="charmed", source=caster, units=session.units.values())
    if save.success:
        session._push_log(
            "save", actor=caster.name, target=target.name, attack_name="Dominate Monster",
            text=f"{target.name} resists Dominate Monster (WIS {save.total} vs DC {dc}).",
        )
        return finish_cast(session, caster)
    duration = 4800 if rank >= 9 else 600
    from dataclasses import replace
    session._begin_concentration(caster, replace(ability, duration_rounds=duration), [target])
    target.status_sources.append({
        "spell": "dominate_monster", "source": caster.id, "side": caster.controller, "slot": rank,
        "rounds": 4800 if rank >= 9 else 600, "concentration": True,
        "conditions": ["charmed", "dominate_monster"],
    })
    target.spell_modifiers["dominate_monster"] = {
        "caster_id": caster.id, "dc": dc, "command": "attack", "slot_level": rank, "duration_rounds": duration,
    }
    sync_status(target)
    hrs = "8 hours" if rank >= 9 else "1 hour"
    session._push_log(
        "spell", actor=caster.name, target=target.name, attack_name="Dominate Monster",
        text=f"{caster.name} seizes control of {target.name} with Dominate Monster ({hrs}, WIS {save.total} vs DC {dc})!",
    )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", target_ids=[target.id],
        target_results=[CombatTargetResult(unit_id=target.id, outcome="hit", save_success=False)],
        impact=ImpactSpec(style="buff", asset="dominate_monster", origin=Vec2(x=caster.position.x, y=caster.position.y), target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


def resolve_dominate_monster_command(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if caster.concentrating_ability != "dominate_monster" or not caster.concentration_target_ids:
        raise ValueError("You are not currently dominating a creature.")
    target = session.units.get(caster.concentration_target_ids[0])
    if target is None or target.dead:
        raise ValueError("Dominated creature is no longer active.")
    cmd, _ = choose(
        caster, "dominate_monster_command", "Command Dominated Monster",
        f"Issue a telepathic order to {target.name} (no action required).",
        [
            DecisionOption(id="attack", label="Attack nearest foe"),
            DecisionOption(id="dodge", label="Dodge & defend itself"),
            DecisionOption(id="hold", label="Hold position"),
            DecisionOption(id="retreat", label="Move away from the party"),
        ],
    )
    if cmd == "skip":
        return finish_cast(session, caster)
    meta = dict(target.spell_modifiers.get("dominate_monster") or {})
    meta["command"] = cmd
    target.spell_modifiers["dominate_monster"] = meta
    session._push_log(
        "spell", actor=caster.name, target=target.name, attack_name="Dominate Monster",
        text=f"{caster.name} telepathically commands {target.name}: '{cmd.title()}'.",
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 5. Earthquake (p. 127)
# ---------------------------------------------------------------------------

def _earthquake_pulse(session: Any, caster: Unit, area: AreaEffect, *, open_fissures: bool = False) -> list[CombatTargetResult]:
    tiles = {(t.x, t.y) for t in area.tiles}
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "earthquake")))
    dice = Dice(session.rng)
    results: list[CombatTargetResult] = []
    # 1. Grounded creatures: DEX save or Prone + Concentration broken
    for u in living_combatants(session):
        if u.flight_altitude_feet > 0 or not (set(u.occupied_cells()) & tiles):
            continue
        # Bounded tactical grids (<25 sq) cannot place a 100-ft radius outside a 500-ft-range caster; anchor caster safely.
        if u.id == caster.id and max(session.grid.width, session.grid.height) <= 25:
            continue
        save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        if not save.success:
            if "prone" not in u.conditions:
                u.conditions = sorted(set(u.conditions) | {"prone"})
            if u.concentrating_ability:
                session._end_concentration(u.id)
            session._push_log(
                "save", actor=caster.name, target=u.name, attack_name="Earthquake",
                text=f"Earthquake knocks {u.name} Prone and shatters its Concentration (DEX {save.total} vs DC {dc})!",
            )
        results.append(CombatTargetResult(unit_id=u.id, outcome="hit", save_success=save.success))

    # 2. Structures / damageable scenery take 50 Bludgeoning; collapse deals 12d6 DEX half + Prone + buried
    for prop in list(session.units.values()):
        if prop.controller != "scenery" or prop.dead or not prop.object_damageable:
            continue
        if not (set(prop.occupied_cells()) & tiles):
            continue
        prop.hp = max(0, prop.hp - 50)
        if prop.hp <= 0:
            prop.dead = True
            session._push_log("spell", actor=caster.name, attack_name="Earthquake",
                              text=f"{prop.name} collapses under the Earthquake!")
            for u in living_combatants(session):
                if min_cell_dist(prop, u) <= 2:
                    s2 = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                                      source=caster, units=session.units.values())
                    raw = dice.roll(12, 6)
                    dealt = hurt_l7_l9(session, u, raw // 2 if s2.success else raw, dice,
                                       damage_type="bludgeoning", source=caster, spell="earthquake")
                    if not s2.success and u.hp > 0:
                        u.status_sources.append({
                            "spell": "earthquake_rubble", "source": caster.id, "side": caster.controller, "slot": 8,
                            "rounds": 9999, "permanent": True,
                            "conditions": ["prone", "restrained", "earthquake_buried"],
                        })
                        sync_status(u)
                    session._push_log(
                        "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Earthquake",
                        text=f"Collapsing rubble crushes {u.name} for {dealt} Bludgeoning damage (DEX {s2.total} vs DC {dc})!",
                    )
                    results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="bludgeoning", outcome="hit", save_success=s2.success))

    # 3. Fissures (end of cast turn): open 1d6 fissures (10 ft wide, 1d10x10 ft deep)
    if open_fissures and not area.meta.get("fissures_opened"):
        area.meta["fissures_opened"] = True
        count = dice.roll(1, 6)
        scenery_cells = {c for u in session.units.values() if u.controller == "scenery" and not u.dead for c in u.occupied_cells()}
        fissure_tiles: list[list[int]] = []
        ox, oy = area.origin.x, area.origin.y
        for idx in range(count):
            depth_10 = dice.roll(1, 10)
            row_y = min(max(0, oy + (idx - count // 2) * 2), session.grid.height - 1)
            for fx in range(max(0, ox - 3), min(session.grid.width, ox + 4)):
                if (fx, row_y) in tiles and (fx, row_y) not in scenery_cells:
                    fissure_tiles.append([fx, row_y, depth_10 * 10])
        area.meta["fissures"] = fissure_tiles
        fissure_xy = {(f[0], f[1]): f[2] for f in fissure_tiles}
        for u in living_combatants(session):
            if u.flight_altitude_feet > 0:
                continue
            if u.id == caster.id and max(session.grid.width, session.grid.height) <= 25:
                continue
            hit_cell = next((c for c in u.occupied_cells() if c in fissure_xy), None)
            if hit_cell is None:
                continue
            s3 = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                              source=caster, units=session.units.values())
            if s3.success:
                edge = nearest_open_cell(session, hit_cell, exclude_ids={u.id}, extra_blocked=set(fissure_xy))
                if edge is not None:
                    u.position = Vec3(x=edge[0], y=edge[1], z=u.position.z)
                session._push_log("save", actor=u.name, attack_name="Earthquake",
                                  text=f"{u.name} leaps onto the fissure's edge (DEX {s3.total} vs DC {dc}).")
            else:
                depth = fissure_xy[hit_cell]
                raw = dice.roll(min(10, max(1, depth // 10)), 6)
                dealt = hurt_l7_l9(session, u, raw, dice, damage_type="bludgeoning", source=caster, spell="earthquake")
                if u.hp > 0:
                    u.status_sources.append({
                        "spell": "earthquake_fissure", "source": caster.id, "side": caster.controller, "slot": 8,
                        "rounds": 9999, "permanent": True,
                        "conditions": ["prone", "restrained", "earthquake_buried"],
                    })
                    sync_status(u)
                session._push_log(
                    "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Earthquake",
                    text=f"{u.name} plunges {depth} feet into an Earthquake fissure for {dealt} Bludgeoning damage!",
                )
    return results


def resolve_earthquake(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a ground point within 500 feet for Earthquake.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = grid_sphere_cells((aim.x, aim.y), 20, session.grid)
    dc = unit_spell_save_dc(caster, "earthquake")
    area = AreaEffect(
        id=f"earthquake:{caster.id}", source_id=caster.id, ability_id="earthquake",
        origin=aim, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
        meta={"dc": dc, "rounds_left": 10, "fissures_opened": False, "fissures": []},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "earthquake"]
    caster.area_effects.append(area)
    session._push_log("spell", actor=caster.name, attack_name="Earthquake",
                      text=f"{caster.name} unleashes a cataclysmic Earthquake across the battlefield!")
    results = _earthquake_pulse(session, caster, area, open_fissures=False)
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="sound", asset="earthquake", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


def resolve_earthquake_escape(session: Any, actor: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if "earthquake_buried" not in actor.conditions:
        raise ValueError("You are not trapped in rubble or a fissure.")
    spend_l7_l9_cast(session, actor, ability)
    dice = Dice(session.rng)
    chk = resolve_skill_check(dice, actor, "athletics", dc=20, roster=list(session.units.values()))
    if chk.success:
        remove_status(actor, spell="earthquake_rubble")
        remove_status(actor, spell="earthquake_fissure")
        actor.conditions = [c for c in actor.conditions if c not in {"earthquake_buried", "restrained"}]
        sync_status(actor)
        session._push_log("check", actor=actor.name, attack_name="Earthquake",
                          text=f"{actor.name} heaves free of the Earthquake rubble (Athletics {chk.total} vs DC 20)!")
    else:
        session._push_log("check", actor=actor.name, attack_name="Earthquake",
                          text=f"{actor.name} strains against the rubble (Athletics {chk.total} vs DC 20) but remains pinned.")
    return finish_cast(session, actor)


# ---------------------------------------------------------------------------
# 6. Glibness (p. 136)
# ---------------------------------------------------------------------------

def resolve_glibness(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    rank = spend_l7_l9_cast(session, caster, ability)
    caster.status_sources.append({
        "spell": "glibness", "source": caster.id, "side": caster.controller, "slot": rank,
        "rounds": 600, "conditions": ["glibness"],
    })
    caster.timed_conditions["glibness"] = 600
    sync_status(caster)
    session._push_log(
        "buff", actor=caster.name, attack_name="Glibness",
        text=f"{caster.name} casts Glibness (1 hour): Charisma checks treat rolls below 15 as 15, and truth-detecting magic reads all speech as truthful.",
    )
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit", target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset="glibness", origin=origin, target=origin, tiles=[origin]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 7. Holy Aura (p. 141)
# ---------------------------------------------------------------------------

def resolve_holy_aura(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = emanation_cells(caster, 6, session.grid)
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    dc = unit_spell_save_dc(caster, "holy_aura")
    area = AreaEffect(
        id=f"holy_aura:{caster.id}", source_id=caster.id, ability_id="holy_aura",
        origin=origin, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
        meta={"dc": dc, "rounds_left": 10},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "holy_aura"]
    caster.area_effects.append(area)
    session._push_log(
        "buff", actor=caster.name, attack_name="Holy Aura",
        text=f"{caster.name} radiates a 30-foot Holy Aura — allies gain Advantage on all saves, attackers suffer Disadvantage, and Fiends/Undead risk Blindness on melee hits!",
    )
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit", target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset="holy_aura", origin=origin, target=origin, tiles=area.tiles),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 8. Incendiary Cloud (p. 142)
# ---------------------------------------------------------------------------

def _trigger_incendiary_cloud(session: Any, caster: Unit, area: AreaEffect, *, only_unit: Unit | None = None) -> list[CombatTargetResult]:
    tiles = {(t.x, t.y) for t in area.tiles}
    hit_list = list(area.meta.get("hit_this_turn", ()))
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "incendiary_cloud")))
    dice = Dice(session.rng)
    candidates = [only_unit] if only_unit is not None else living_combatants(session)
    results: list[CombatTargetResult] = []
    for u in candidates:
        if u is None or u.dead or u.hp <= 0 or u.controller == "scenery" or u.id in hit_list:
            continue
        if not (set(u.occupied_cells()) & tiles):
            continue
        hit_list.append(u.id)
        save = resolve_save(dice, target=u, score=u.dexterity, dc=dc, ability="DEX",
                            source=caster, units=session.units.values())
        raw = dice.roll(10, 8)
        dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                           damage_type="fire", source=caster, spell="incendiary_cloud")
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Incendiary Cloud",
            text=f"Incendiary Cloud sears {u.name} for {dealt} Fire damage (DEX {save.total} vs DC {dc})!",
        )
        results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="fire", outcome="hit", save_success=save.success, downed=u.hp <= 0))
    area.meta["hit_this_turn"] = hit_list
    return results


def _drift_incendiary_cloud(session: Any, caster: Unit, area: AreaEffect) -> None:
    dx = int(area.meta.get("drift_dx", 0))
    dy = int(area.meta.get("drift_dy", 0))
    if dx == 0 and dy == 0:
        ddx = area.origin.x - caster.position.x
        ddy = area.origin.y - caster.position.y
        dx = (1 if ddx > 0 else -1 if ddx < 0 else 0) * 2
        dy = (1 if ddy > 0 else -1 if ddy < 0 else 0) * 2
        if dx == 0 and dy == 0:
            dy = -2
    nx = max(0, min(session.grid.width - 1, area.origin.x + dx))
    ny = max(0, min(session.grid.height - 1, area.origin.y + dy))
    area.origin = Vec2(x=nx, y=ny)
    cells = grid_sphere_cells((nx, ny), 4, session.grid)
    area.tiles = [Vec2(x=x, y=y) for x, y in cells]
    session._refresh_area_projection()
    _trigger_incendiary_cloud(session, caster, area)


def resolve_incendiary_cloud(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 150 feet for Incendiary Cloud.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 30:
        raise ValueError("Incendiary Cloud must be centered within 150 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = grid_sphere_cells((aim.x, aim.y), 4, session.grid)
    dc = unit_spell_save_dc(caster, "incendiary_cloud")
    area = AreaEffect(
        id=f"incendiary_cloud:{caster.id}", source_id=caster.id, ability_id="incendiary_cloud",
        origin=aim, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
        meta={"dc": dc, "rounds_left": 10, "hit_this_turn": [], "drift_dx": 0, "drift_dy": 0},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "incendiary_cloud"]
    caster.area_effects.append(area)
    results = _trigger_incendiary_cloud(session, caster, area)
    if not results:
        session._push_log("spell", actor=caster.name, attack_name="Incendiary Cloud",
                          text=f"{caster.name} conjures a billowing Incendiary Cloud at ({aim.x}, {aim.y})!")
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="fire",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="incendiary_cloud", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


def resolve_incendiary_cloud_steer(session: Any, caster: Unit, _ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    area = next((a for a in caster.area_effects if a.ability_id == "incendiary_cloud"), None)
    if area is None or aim is None:
        raise ValueError("Choose a direction tile to steer your Incendiary Cloud.")
    ddx = aim.x - area.origin.x
    ddy = aim.y - area.origin.y
    area.meta["drift_dx"] = (1 if ddx > 0 else -1 if ddx < 0 else 0) * 2
    area.meta["drift_dy"] = (1 if ddy > 0 else -1 if ddy < 0 else 0) * 2
    session._push_log("spell", actor=caster.name, attack_name="Incendiary Cloud",
                      text=f"{caster.name} redirects the Incendiary Cloud's drift toward ({aim.x}, {aim.y}).")
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 9. Maze (p. 148)
# ---------------------------------------------------------------------------

def _return_from_maze(session: Any, target: Unit, reason: str) -> None:
    meta = target.spell_modifiers.pop("maze", None)
    remove_status(target, spell="maze")
    target.conditions = [c for c in target.conditions if c != "maze_banished"]
    if isinstance(meta, dict):
        orig = tuple(meta.get("orig_pos", (target.position.x, target.position.y)))
        spot = nearest_open_cell(session, orig, footprint=(target.footprint_w, target.footprint_h), exclude_ids={target.id})
        if spot is not None:
            target.position = Vec3(x=spot[0], y=spot[1], z=0)
    sync_status(target)
    session._push_log("spell", actor=target.name, attack_name="Maze",
                      text=f"{target.name} returns from the Maze ({reason}) at ({target.position.x}, {target.position.y})!")


def resolve_maze(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a visible creature within 60 feet for Maze.")
    target = targets[0]
    if target.dead or target.hp <= 0:
        raise ValueError("Target must be a living creature.")
    if min_cell_dist(caster, target) > 12:
        raise ValueError("Target is beyond 60 feet.")
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [target])
    orig = (target.position.x, target.position.y)
    target.spell_modifiers["maze"] = {"caster_id": caster.id, "orig_pos": [orig[0], orig[1]]}
    target.status_sources.append({
        "spell": "maze", "source": caster.id, "side": caster.controller, "slot": rank,
        "rounds": 100, "concentration": True,
        "conditions": ["maze_banished", "incapacitated"],
    })
    # Move target off-grid cleanly (same off-grid pattern as Banishment)
    target.position = Vec3(x=-99, y=-99, z=0)
    sync_status(target)
    session._push_log(
        "spell", actor=caster.name, target=target.name, attack_name="Maze",
        text=f"{caster.name} banishes {target.name} into a labyrinthine demiplane with Maze (no initial save; DC 20 Investigation to escape)!",
    )
    o_pos = Vec2(x=orig[0], y=orig[1])
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", target_ids=[target.id],
        impact=ImpactSpec(style="buff", asset="maze", origin=Vec2(x=caster.position.x, y=caster.position.y), target=o_pos, tiles=[o_pos]),
    )
    return finish_cast(session, caster)


def resolve_maze_escape(session: Any, actor: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if "maze_banished" not in actor.conditions:
        raise ValueError("You are not banished in a Maze.")
    spend_l7_l9_cast(session, actor, ability)
    dice = Dice(session.rng)
    chk = resolve_skill_check(dice, actor, "investigation", dc=20, roster=list(session.units.values()))
    if chk.success:
        meta = actor.spell_modifiers.get("maze") or {}
        caster = session.units.get(str(meta.get("caster_id", "")))
        _return_from_maze(session, actor, f"escaped with Investigation {chk.total} vs DC 20")
        if caster is not None and caster.concentrating_ability == "maze":
            session._end_concentration(caster.id)
    else:
        session._push_log("check", actor=actor.name, attack_name="Maze",
                          text=f"{actor.name} searches the Maze (Investigation {chk.total} vs DC 20) but remains trapped.")
    return finish_cast(session, actor)


# ---------------------------------------------------------------------------
# 10. Mind Blank (p. 149)
# ---------------------------------------------------------------------------

def resolve_mind_blank(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    target = targets[0] if targets else caster
    if target.dead or target.hp <= 0:
        raise ValueError("Mind Blank targets a living willing creature.")
    if target.id != caster.id and min_cell_dist(caster, target) > 1:
        raise ValueError("Mind Blank requires Touch reach.")
    rank = spend_l7_l9_cast(session, caster, ability)
    target.status_sources.append({
        "spell": "mind_blank", "source": caster.id, "side": caster.controller, "slot": rank,
        "rounds": 14400, "conditions": ["mind_blank"],
    })
    target.timed_conditions["mind_blank"] = 14400
    remove_status(target, condition="charmed")
    sync_status(target)
    session._push_log(
        "buff", actor=caster.name, target=target.name, attack_name="Mind Blank",
        text=f"{caster.name} wards {target.name} with Mind Blank (24 hours): Immune to Psychic damage, Charmed, scrying, and mental control.",
    )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", target_ids=[target.id],
        impact=ImpactSpec(style="buff", asset="mind_blank", origin=t_pos, target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 11. Power Word Stun (p. 154)
# ---------------------------------------------------------------------------

def resolve_power_word_stun(session: Any, caster: Unit, ability: Any, targets: list[Unit], *, aim: Vec2 | None = None):
    if not targets:
        raise ValueError("Choose a visible creature within 60 feet for Power Word Stun.")
    target = targets[0]
    if target.dead or target.hp <= 0:
        raise ValueError("Target must be a living creature.")
    if min_cell_dist(caster, target) > 12:
        raise ValueError("Target is beyond 60 feet.")
    spend_l7_l9_cast(session, caster, ability)
    dc = unit_spell_save_dc(caster, "power_word_stun")
    if target.hp <= 150:
        target.status_sources.append({
            "spell": "power_word_stun", "source": caster.id, "side": caster.controller, "slot": 8,
            "rounds": 9999, "permanent": True,
            "conditions": ["stunned", "power_word_stun"],
        })
        target.spell_modifiers["power_word_stun"] = {"caster_id": caster.id, "dc": dc}
        sync_status(target)
        session._push_log(
            "spell", actor=caster.name, target=target.name, attack_name="Power Word Stun",
            text=f"Power Word Stun overwhelms {target.name} ({target.hp} HP <= 150) — it is Stunned (end-of-turn CON save vs DC {dc})!",
        )
    else:
        # SRD 5.2 p. 154: Otherwise, its Speed is 0 until the start of your next turn.
        target.status_sources.append({
            "spell": "power_word_stun_slowed", "source": caster.id, "side": caster.controller, "slot": 8,
            "rounds": 1,
            "conditions": ["power_word_stun_slowed"],
        })
        target.spell_modifiers["power_word_stun_slowed"] = {"caster_id": caster.id}
        target.movement_remaining = 0
        sync_status(target)
        session._push_log(
            "spell", actor=caster.name, target=target.name, attack_name="Power Word Stun",
            text=f"Power Word Stun staggers {target.name} ({target.hp} HP > 150) — its Speed is 0 until the start of {caster.name}'s next turn!",
        )
    t_pos = Vec2(x=target.position.x, y=target.position.y)
    session._queue_ability_playback(
        caster, target, ability=ability, outcome="hit", target_ids=[target.id],
        target_results=[CombatTargetResult(unit_id=target.id, outcome="hit")],
        impact=ImpactSpec(style="sound", asset="power_word_stun", origin=Vec2(x=caster.position.x, y=caster.position.y), target=t_pos, tiles=[t_pos]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 12. Sunburst (p. 167)
# ---------------------------------------------------------------------------

def resolve_sunburst(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if aim is None:
        raise ValueError("Choose a center point within 150 feet for Sunburst.")
    if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 30:
        raise ValueError("Sunburst must be centered within 150 feet.")
    spend_l7_l9_cast(session, caster, ability)
    cells = grid_sphere_cells((aim.x, aim.y), 12, session.grid)
    cell_set = set(cells)
    dc = unit_spell_save_dc(caster, "sunburst")
    dice = Dice(session.rng)
    raw = dice.roll(12, 6)
    # Dispel ALL spell-created Darkness overlapping area (p. 167)
    dispelled = 0
    for src in session.units.values():
        kept = []
        for area in src.area_effects:
            if area.ability_id == "darkness" and ({(t.x, t.y) for t in area.tiles} & cell_set):
                dispelled += 1
                if src.concentrating_ability == "darkness":
                    src.concentrating_ability = ""
                    src.concentration_rounds_left = 0
            else:
                kept.append(area)
        src.area_effects = kept
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if not (set(u.occupied_cells()) & cell_set):
            continue
        disadv = _creature_type(u) in {"undead", "ooze"}
        save = resolve_save(dice, target=u, score=u.constitution, dc=dc, ability="CON",
                            disadvantage=disadv, source=caster, units=session.units.values())
        bonus = session._l6_12_spell_damage_bonus(caster, "sunburst", "radiant", is_cantrip=False) if hasattr(session, "_l6_12_spell_damage_bonus") else 0
        dealt = hurt_l7_l9(session, u, (raw + bonus) // 2 if save.success else (raw + bonus), dice,
                           damage_type="radiant", source=caster, spell="sunburst")
        if not save.success and u.hp > 0 and not u.dead:
            u.status_sources.append({
                "spell": "sunburst_blind", "source": caster.id, "side": caster.controller, "slot": 8,
                "rounds": 10,
                "conditions": ["blinded", "sunburst_blind"],
            })
            u.timed_conditions["sunburst_blind"] = 10
            u.spell_modifiers["sunburst_blind"] = {"caster_id": caster.id, "dc": dc}
            sync_status(u)
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Sunburst",
            text=f"Sunburst sears {u.name} for {dealt} Radiant damage (CON {save.total} vs DC {dc})"
                 + (" and Blinds it for 1 minute!" if not save.success and u.hp > 0 else "."),
        )
        results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="radiant", outcome="hit", save_success=save.success, downed=u.hp <= 0))
    if dispelled:
        session._push_log("spell", actor=caster.name, attack_name="Sunburst",
                          text=f"Sunburst's brilliance dispels {dispelled} magical Darkness effect(s)!")
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="radiant",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="sunburst", origin=aim, target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells]),
    )
    return finish_cast(session, caster)


# ---------------------------------------------------------------------------
# 13. Tsunami (p. 171 — 1-minute cast; Wish-castable in combat + wave hooks)
# ---------------------------------------------------------------------------

def _tsunami_wall_cells(origin: tuple[int, int], dir_xy: tuple[int, int], grid: Any) -> list[tuple[int, int]]:
    """Build a bounded crashing wave wall (thick along dir_xy, spanning perpendicular)."""
    ox, oy = origin
    dx, dy = dir_xy
    cells: list[tuple[int, int]] = []
    if abs(dx) >= abs(dy):
        # Sweeping east/west: 3 tiles thick in X, full grid height (clamped up to 60 tiles) in Y
        step_x = 1 if dx >= 0 else -1
        xs = [ox + step_x * k for k in range(3) if 0 <= ox + step_x * k < grid.width]
        for x in xs:
            for y in range(grid.height):
                cells.append((x, y))
    else:
        step_y = 1 if dy >= 0 else -1
        ys = [oy + step_y * k for k in range(3) if 0 <= oy + step_y * k < grid.height]
        for y in ys:
            for x in range(grid.width):
                cells.append((x, y))
    return cells


def _tsunami_hit_creatures(session: Any, caster: Unit, area: AreaEffect, dice_count: int) -> list[CombatTargetResult]:
    tiles = {(t.x, t.y) for t in area.tiles}
    hit_round = list(area.meta.get("hit_this_round", ()))
    dc = int(area.meta.get("dc", unit_spell_save_dc(caster, "tsunami")))
    dice = Dice(session.rng)
    results: list[CombatTargetResult] = []
    for u in living_combatants(session):
        if u.id in hit_round or not (set(u.occupied_cells()) & tiles):
            continue
        if u.size == "gargantuan":
            continue
        hit_round.append(u.id)
        save = resolve_save(dice, target=u, score=u.strength, dc=dc, ability="STR",
                            source=caster, units=session.units.values())
        raw = dice.roll(max(1, dice_count), 10)
        dealt = hurt_l7_l9(session, u, raw // 2 if save.success else raw, dice,
                           damage_type="bludgeoning", source=caster, spell="tsunami")
        if u.hp > 0:
            u.status_sources.append({
                "spell": "tsunami_caught", "source": caster.id, "side": caster.controller, "slot": 8,
                "rounds": 6, "concentration": True, "conditions": ["tsunami_caught"],
            })
            u.spell_modifiers["tsunami_caught"] = {"dc": dc, "caster_id": caster.id}
            sync_status(u)
        session._push_log(
            "damage", actor=caster.name, target=u.name, damage=dealt, attack_name="Tsunami",
            text=f"Tsunami ({dice_count}d10) slams {u.name} for {dealt} Bludgeoning damage (STR {save.total} vs DC {dc})!",
        )
        results.append(CombatTargetResult(unit_id=u.id, damage=dealt, damage_type="bludgeoning", outcome="hit", save_success=save.success, downed=u.hp <= 0))
    area.meta["hit_this_round"] = hit_round
    return results


def resolve_tsunami(session: Any, caster: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    if not getattr(session, "_wish_duplicating", False) and ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    if aim is None:
        aim = Vec2(x=min(session.grid.width - 1, caster.position.x + 3), y=caster.position.y)
    rank = spend_l7_l9_cast(session, caster, ability)
    session._begin_concentration(caster, ability, [caster])
    ddx = aim.x - caster.position.x
    ddy = aim.y - caster.position.y
    dir_xy = (1 if ddx >= 0 else -1, 0) if abs(ddx) >= abs(ddy) else (0, 1 if ddy >= 0 else -1)
    cells = _tsunami_wall_cells((aim.x, aim.y), dir_xy, session.grid)
    dc = unit_spell_save_dc(caster, "tsunami")
    area = AreaEffect(
        id=f"tsunami:{caster.id}", source_id=caster.id, ability_id="tsunami",
        origin=aim, tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
        meta={"dc": dc, "height_ft": 300, "dice": 6, "dir": list(dir_xy), "hit_this_round": [], "rounds_left": 6},
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "tsunami"]
    caster.area_effects.append(area)
    results = _tsunami_hit_creatures(session, caster, area, 6)
    session._push_log("spell", actor=caster.name, attack_name="Tsunami",
                      text=f"{caster.name} summons a 300-foot-tall Tsunami rushing across the field!")
    session._queue_ability_playback(
        caster, session.units.get(results[0].unit_id) if results else None,
        ability=ability, outcome="hit", damage=sum(r.damage for r in results), damage_type="bludgeoning",
        target_ids=[r.unit_id for r in results], target_results=results,
        impact=ImpactSpec(style="column", asset="tsunami", origin=aim, target=aim, tiles=area.tiles),
    )
    return finish_cast(session, caster)


def resolve_tsunami_swim(session: Any, actor: Unit, ability: Any, _targets: list[Unit] = (), *, aim: Vec2 | None = None):
    meta = actor.spell_modifiers.get("tsunami_caught") or {}
    dc = int(meta.get("dc", 18))
    spend_l7_l9_cast(session, actor, ability)
    chk = resolve_skill_check(Dice(session.rng), actor, "athletics", dc=dc, roster=list(session.units.values()))
    if chk.success:
        remove_status(actor, spell="tsunami_caught")
        actor.conditions = [c for c in actor.conditions if c != "tsunami_caught"]
        actor.spell_modifiers.pop("tsunami_caught", None)
        session._push_log("check", actor=actor.name, attack_name="Tsunami",
                          text=f"{actor.name} battles free of the Tsunami's current (Athletics {chk.total} vs DC {dc})!")
    else:
        actor.movement_remaining = 0
        session._push_log("check", actor=actor.name, attack_name="Tsunami",
                          text=f"{actor.name} fails to swim against the Tsunami (Athletics {chk.total} vs DC {dc}) and cannot move.")
    return finish_cast(session, actor)


# ---------------------------------------------------------------------------
# Level 8 Lifecycle Hooks
# ---------------------------------------------------------------------------

def on_turn_start(session: Any, unit: Unit) -> None:
    # Reset Incendiary Cloud per-turn ledger
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id == "incendiary_cloud":
                area.meta["hit_this_turn"] = []

    if unit.dead or unit.controller == "scenery":
        return

    # Power Word Stun (>150 HP Speed 0) expires at start of caster's next turn (p. 154)
    for other in session.units.values():
        if "power_word_stun_slowed" in other.conditions:
            meta = other.spell_modifiers.get("power_word_stun_slowed") or {}
            if meta.get("caster_id") == unit.id:
                remove_status(other, spell="power_word_stun_slowed")
                other.conditions = [c for c in other.conditions if c != "power_word_stun_slowed"]
                other.spell_modifiers.pop("power_word_stun_slowed", None)
    if "power_word_stun_slowed" in unit.conditions:
        unit.movement_remaining = 0

    # Antipathy/Sympathy immunity countdown & aura trigger
    imm = unit.spell_modifiers.get("antipathy_sympathy_immune")
    if isinstance(imm, dict):
        rem = int(imm.get("rounds", 0)) - 1
        if rem <= 0:
            unit.spell_modifiers.pop("antipathy_sympathy_immune", None)
        else:
            imm["rounds"] = rem
    for host in list(session.units.values()):
        if not host.dead and isinstance(host.spell_modifiers.get("antipathy_sympathy"), dict):
            _trigger_antipathy_sympathy(session, host, unit)

    # Incendiary Cloud drifts 10 ft at start of caster's turn (p. 142)
    for area in list(unit.area_effects):
        if area.ability_id == "incendiary_cloud":
            _drift_incendiary_cloud(session, unit, area)

    # Tsunami advances 50 ft (clamped to grid) & carries/slams creatures at start of caster's turn (p. 171)
    for area in list(unit.area_effects):
        if area.ability_id == "tsunami":
            area.meta["hit_this_round"] = []
            dx, dy = area.meta.get("dir", [1, 0])
            old_tiles = {(t.x, t.y) for t in area.tiles}
            step = 3  # Bounded tactical wave advance across battle map
            nx = max(0, min(session.grid.width - 1, area.origin.x + dx * step))
            ny = max(0, min(session.grid.height - 1, area.origin.y + dy * step))
            # Push creatures currently inside the wave along with it
            for u in living_combatants(session):
                if set(u.occupied_cells()) & old_tiles and u.size != "gargantuan":
                    tx = max(0, min(session.grid.width - u.footprint_w, u.position.x + dx * step))
                    ty = max(0, min(session.grid.height - u.footprint_h, u.position.y + dy * step))
                    spot = nearest_open_cell(session, (tx, ty), footprint=(u.footprint_w, u.footprint_h), exclude_ids={u.id})
                    if spot is not None:
                        u.position = Vec3(x=spot[0], y=spot[1], z=u.position.z)
            area.origin = Vec2(x=nx, y=ny)
            new_cells = _tsunami_wall_cells((nx, ny), (dx, dy), session.grid)
            area.tiles = [Vec2(x=x, y=y) for x, y in new_cells]
            session._refresh_area_projection()
            dice_n = max(1, int(area.meta.get("dice", 5)) - 1)
            _tsunami_hit_creatures(session, unit, area, dice_n)

    # AI Maze auto-escape attempt (Study action DC 20 Investigation, p. 148)
    if "maze_banished" in unit.conditions and unit.controller == "ai":
        dice = Dice(session.rng)
        chk = resolve_skill_check(dice, unit, "investigation", dc=20, roster=list(session.units.values()))
        if chk.success:
            meta = unit.spell_modifiers.get("maze") or {}
            caster = session.units.get(str(meta.get("caster_id", "")))
            _return_from_maze(session, unit, f"Investigation {chk.total} vs DC 20")
            if caster is not None and caster.concentrating_ability == "maze":
                session._end_concentration(caster.id)


def on_turn_end(session: Any, unit: Unit) -> None:
    if unit.dead or unit.controller == "scenery":
        return
    dice = Dice(session.rng)

    # Earthquake end-of-caster-turn pulse + fissures opening on cast turn (p. 127)
    for area in list(unit.area_effects):
        if area.ability_id == "earthquake":
            _earthquake_pulse(session, unit, area, open_fissures=True)

    # Tsunami shrinks by 50 ft and -1d10 at end of caster's turn; ends at 0 ft (p. 171)
    for area in list(unit.area_effects):
        if area.ability_id == "tsunami":
            area.meta["height_ft"] = int(area.meta.get("height_ft", 300)) - 50
            area.meta["dice"] = max(0, int(area.meta.get("dice", 6)) - 1)
            if area.meta["height_ft"] <= 0:
                session._push_log("spell", actor=unit.name, attack_name="Tsunami",
                                  text="The Tsunami subsides into foaming surf and ends.")
                if unit.concentrating_ability == "tsunami":
                    session._end_concentration(unit.id)
                else:
                    unit.area_effects = [a for a in unit.area_effects if a.id != area.id]

    # Incendiary Cloud end-of-turn burn (p. 142)
    if unit.hp > 0:
        for src in list(session.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "incendiary_cloud":
                    _trigger_incendiary_cloud(session, src, area, only_unit=unit)

    # Power Word Stun end-of-turn CON retry (p. 154)
    if "power_word_stun" in unit.conditions and unit.hp > 0:
        meta = unit.spell_modifiers.get("power_word_stun") or {}
        dc = int(meta.get("dc", 18))
        caster = session.units.get(str(meta.get("caster_id", "")))
        save = resolve_save(dice, target=unit, score=unit.constitution, dc=dc, ability="CON",
                            source=caster, units=session.units.values())
        if save.success:
            remove_status(unit, spell="power_word_stun")
            unit.conditions = [c for c in unit.conditions if c not in {"power_word_stun", "stunned"}]
            unit.spell_modifiers.pop("power_word_stun", None)
            session._push_log("save", actor=unit.name, attack_name="Power Word Stun",
                              text=f"{unit.name} shakes off Power Word Stun (CON {save.total} vs DC {dc})!")

    # Sunburst Blinded end-of-turn CON retry (p. 167)
    if "sunburst_blind" in unit.conditions and unit.hp > 0:
        meta = unit.spell_modifiers.get("sunburst_blind") or {}
        dc = int(meta.get("dc", 18))
        caster = session.units.get(str(meta.get("caster_id", "")))
        save = resolve_save(dice, target=unit, score=unit.constitution, dc=dc, ability="CON",
                            source=caster, units=session.units.values())
        if save.success:
            remove_status(unit, spell="sunburst_blind")
            unit.conditions = [c for c in unit.conditions if c not in {"sunburst_blind", "blinded"}]
            unit.spell_modifiers.pop("sunburst_blind", None)
            session._push_log("save", actor=unit.name, attack_name="Sunburst",
                              text=f"{unit.name} recovers its sight from Sunburst (CON {save.total} vs DC {dc})!")

    # Holy Aura Fiend/Undead Blindness expires at end of attacker's next turn (p. 141)
    if "holy_aura_blind" in unit.conditions:
        meta = unit.spell_modifiers.get("holy_aura_blind") or {}
        rem = int(meta.get("turns", 1)) - 1
        if rem <= 0:
            remove_status(unit, spell="holy_aura_blind")
            unit.conditions = [c for c in unit.conditions if c not in {"holy_aura_blind", "blinded"}]
            unit.spell_modifiers.pop("holy_aura_blind", None)
        else:
            meta["turns"] = rem

    # Antipathy/Sympathy end-of-turn save if > 120 ft away (p. 110)
    vmeta = unit.spell_modifiers.get("antipathy_sympathy_victim")
    if isinstance(vmeta, dict) and unit.hp > 0:
        host = session.units.get(str(vmeta.get("host_id", "")))
        if host is None or host.dead or min_cell_dist(host, unit) > 24:
            dc = int(vmeta.get("dc", 18))
            save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                                source=host, units=session.units.values())
            if save.success:
                remove_status(unit, spell="antipathy_sympathy")
                unit.spell_modifiers.pop("antipathy_sympathy_victim", None)
                unit.spell_modifiers["antipathy_sympathy_immune"] = {"host_id": vmeta.get("host_id"), "rounds": 10}
                session._push_log("save", actor=unit.name, attack_name="Antipathy/Sympathy",
                                  text=f"{unit.name} breaks free of Antipathy/Sympathy (WIS {save.total} vs DC {dc})!")


def on_damage(session: Any, unit: Unit, amount: int, *, source: Unit | None = None, melee: bool = False) -> None:
    if amount <= 0 or unit.dead or unit.hp <= 0:
        return
    dice = Dice(session.rng)
    # Dominate Monster: repeat WIS save whenever target takes damage (p. 125)
    if "dominate_monster" in unit.conditions:
        meta = unit.spell_modifiers.get("dominate_monster") or {}
        dc = int(meta.get("dc", 18))
        caster = session.units.get(str(meta.get("caster_id", "")))
        save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                            condition="charmed", source=caster, units=session.units.values())
        if save.success:
            remove_status(unit, spell="dominate_monster")
            unit.spell_modifiers.pop("dominate_monster", None)
            if caster is not None and caster.concentrating_ability == "dominate_monster":
                session._end_concentration(caster.id)
            session._push_log("save", actor=unit.name, attack_name="Dominate Monster",
                              text=f"Pain breaks Dominate Monster's hold on {unit.name} (WIS {save.total} vs DC {dc})!")

    # Sympathy: if target damages Charmed creature, it repeats WIS save (p. 109–110)
    vmeta = unit.spell_modifiers.get("antipathy_sympathy_victim")
    if isinstance(vmeta, dict) and vmeta.get("mode") == "sympathy" and source is not None and source.id == vmeta.get("host_id"):
        dc = int(vmeta.get("dc", 18))
        save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                            source=source, units=session.units.values())
        if save.success:
            remove_status(unit, spell="antipathy_sympathy")
            unit.spell_modifiers.pop("antipathy_sympathy_victim", None)
            unit.spell_modifiers["antipathy_sympathy_immune"] = {"host_id": source.id, "rounds": 10}
            session._push_log("save", actor=unit.name, attack_name="Antipathy/Sympathy",
                              text=f"{unit.name} shakes off Sympathy after being hurt by {source.name} (WIS {save.total} vs DC {dc})!")


def on_attack_hit(session: Any, attacker: Unit, defender: Unit, *, dice: Dice, critical: bool = False, melee: bool = True) -> None:
    """Holy Aura (p. 141): Fiend or Undead hitting a protected creature in melee makes CON save or Blinded."""
    if not melee or attacker.dead or attacker.hp <= 0:
        return
    if _creature_type(attacker) not in {"fiend", "undead"}:
        return
    protected, caster = is_protected_by_holy_aura(defender, session.units.values())
    if not protected or caster is None:
        return
    dc = unit_spell_save_dc(caster, "holy_aura")
    save = resolve_save(dice, target=attacker, score=attacker.constitution, dc=dc, ability="CON",
                        source=caster, units=session.units.values())
    if not save.success:
        attacker.status_sources.append({
            "spell": "holy_aura_blind", "source": caster.id, "side": caster.controller, "slot": 8,
            "rounds": 2,
            "conditions": ["blinded", "holy_aura_blind"],
        })
        attacker.spell_modifiers["holy_aura_blind"] = {"turns": 1}
        sync_status(attacker)
        session._push_log(
            "spell", actor=caster.name, target=attacker.name, attack_name="Holy Aura",
            text=f"Holy Aura flashes! {attacker.name} fails CON save ({save.total} vs DC {dc}) and is Blinded until the end of its next turn!",
        )


def on_unit_moved(session: Any, unit: Unit) -> None:
    # Recenter self-emanations (Antimagic Field, Holy Aura, Antipathy/Sympathy)
    changed = False
    for area in unit.area_effects:
        if area.ability_id == "antimagic_field":
            area.origin = Vec2(x=unit.position.x, y=unit.position.y)
            area.tiles = [Vec2(x=x, y=y) for x, y in emanation_cells(unit, 2, session.grid)]
            changed = True
        elif area.ability_id == "holy_aura":
            area.origin = Vec2(x=unit.position.x, y=unit.position.y)
            area.tiles = [Vec2(x=x, y=y) for x, y in emanation_cells(unit, 6, session.grid)]
            changed = True
        elif area.ability_id == "antipathy_sympathy":
            area.origin = Vec2(x=unit.position.x, y=unit.position.y)
            area.tiles = [Vec2(x=x, y=y) for x, y in emanation_cells(unit, 4, session.grid)]
            changed = True
    if changed:
        session._refresh_area_projection()
    if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
        return
    # Incendiary Cloud entry trigger
    for src in list(session.units.values()):
        for area in list(src.area_effects):
            if area.ability_id == "incendiary_cloud":
                _trigger_incendiary_cloud(session, src, area, only_unit=unit)
        if not src.dead and isinstance(src.spell_modifiers.get("antipathy_sympathy"), dict):
            _trigger_antipathy_sympathy(session, src, unit)


def on_end_concentration(session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False) -> None:
    caster = session.units.get(caster_id)
    if ability_id == "maze":
        for u in list(session.units.values()):
            meta = u.spell_modifiers.get("maze")
            if isinstance(meta, dict) and meta.get("caster_id") == caster_id:
                _return_from_maze(session, u, "Concentration ended")
    elif ability_id == "dominate_monster":
        for u in session.units.values():
            remove_status(u, spell="dominate_monster", source=caster_id)
            u.spell_modifiers.pop("dominate_monster", None)
    elif ability_id == "tsunami":
        for u in session.units.values():
            remove_status(u, spell="tsunami_caught", source=caster_id)
            u.spell_modifiers.pop("tsunami_caught", None)
    if caster is not None and ability_id in {"antimagic_field", "earthquake", "holy_aura", "incendiary_cloud", "tsunami"}:
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != ability_id]


def difficult_terrain_for_unit(session: Any, unit: Unit) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    if unit.flight_altitude_feet > 0:
        return cells
    for src in session.units.values():
        for area in src.area_effects:
            if area.ability_id == "earthquake":
                cells.update((t.x, t.y) for t in area.tiles)
    return cells


def spell_blocked_reason(session: Any, caster: Unit, ability: Any, target_cells: set[tuple[int, int]], *, targets: list[Unit] = ()) -> str | None:
    # Antimagic Field (p. 109): blocks spells/Magic actions inside or targeting into the aura
    # Prismatic Wall (p. 155) is immune to Antimagic Field.
    if ability.id != "prismatic_wall" and ability.kind in {"spell", "cantrip"}:
        if in_antimagic_field(caster, session.units.values()):
            return "Antimagic Field suppresses spellcasting inside the aura."
        for src in session.units.values():
            if src.dead or src.hp <= 0:
                continue
            for area in src.area_effects:
                if area.ability_id == "antimagic_field":
                    am_tiles = {(t.x, t.y) for t in area.tiles}
                    if target_cells & am_tiles:
                        return "Antimagic Field blocks spells from targeting or extending into its aura."
    # Mind Blank (p. 149): blocks divination, scrying, and mind-control spells (even Wish)
    if ability.id in MIND_BLANK_BLOCKED_SPELLS and targets:
        if all("mind_blank" in t.conditions for t in targets):
            return f"Mind Blank shields {targets[0].name} from divination and mental control."
    return None


def teleport_blocked_reason(session: Any, unit: Unit, dest: tuple[int, int]) -> str | None:
    """Antimagic Field (p. 109): no one can teleport into or out of the aura."""
    if in_antimagic_field(unit, session.units.values()):
        return "Antimagic Field prevents teleporting out of the aura."
    for src in session.units.values():
        if src.dead or src.hp <= 0:
            continue
        for area in src.area_effects:
            if area.ability_id == "antimagic_field":
                if dest in {(t.x, t.y) for t in area.tiles}:
                    return "Antimagic Field prevents teleporting into the aura."
    return None


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    aid = ability.id
    if aid in {"earthquake", "incendiary_cloud", "incendiary_cloud_steer", "sunburst", "tsunami"}:
        rng = 500 if aid in {"earthquake", "tsunami"} else 150
        return valid_range_origins(session, caster, rng, requires_los=(aid == "earthquake"))
    return None


def area_preview(session: Any, caster: Unit, ability: Any, aim: Vec2):
    aid = ability.id
    pt = (aim.x, aim.y)
    if aid == "earthquake":
        cells = grid_sphere_cells(pt, 20, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if u.flight_altitude_feet == 0 and set(u.occupied_cells()) & cset]
    if aid in {"incendiary_cloud", "incendiary_cloud_steer"}:
        cells = grid_sphere_cells(pt, 4, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "sunburst":
        cells = grid_sphere_cells(pt, 12, session.grid)
        cset = set(cells)
        return cells, [u for u in living_combatants(session) if set(u.occupied_cells()) & cset]
    if aid == "tsunami":
        ddx, ddy = pt[0] - caster.position.x, pt[1] - caster.position.y
        dir_xy = (1 if ddx >= 0 else -1, 0) if abs(ddx) >= abs(ddy) else (0, 1 if ddy >= 0 else -1)
        cells = _tsunami_wall_cells(pt, dir_xy, session.grid)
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
    _entry("antimagic_field", resolve_antimagic_field),
    _entry("antipathy_sympathy", resolve_antipathy_sympathy),
    _entry("befuddlement", resolve_befuddlement),
    _entry("dominate_monster", resolve_dominate_monster),
    _entry("dominate_monster_command", resolve_dominate_monster_command),
    _entry("earthquake", resolve_earthquake),
    _entry("earthquake_escape", resolve_earthquake_escape),
    _entry("glibness", resolve_glibness),
    _entry("holy_aura", resolve_holy_aura),
    _entry("incendiary_cloud", resolve_incendiary_cloud),
    _entry("incendiary_cloud_steer", resolve_incendiary_cloud_steer),
    _entry("maze", resolve_maze),
    _entry("maze_escape", resolve_maze_escape),
    _entry("mind_blank", resolve_mind_blank),
    _entry("power_word_stun", resolve_power_word_stun),
    _entry("sunburst", resolve_sunburst),
    _entry("tsunami", resolve_tsunami),
    _entry("tsunami_swim", resolve_tsunami_swim),
)
