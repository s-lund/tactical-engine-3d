from __future__ import annotations
from dataclasses import dataclass, replace
from srd.status import attack_flags, charmed_by, remove_status

from collections.abc import Iterable
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from adventure.botanical_geometry import BotanicalArenaContext
    from game_botanical_support_actions import AttackPreviewProfile

from grid import NEIGHBOR_STEPS, Grid, euclidean_distance
from los import has_los, occluder_cells, cover_between, cover_bonus
from models import AttackKind, Facing, Unit
from pathfinding import MELEE_RANGE_STEPS, in_step_range
from srd.attack import AttackResult, estimated_hit_chance, resolve_attack
from srd.dice import Dice, ability_modifier
from srd.champion import critical_threshold
from srd.hide import observer_can_see, has_hide_condition
from srd.sheets import apply_sheet, range_squares

apply_kind_stats = apply_sheet

PROJECTILE_ASSET = "mage_bolt"


def is_ranged(unit: Unit, *, preview: AttackPreviewProfile | None = None) -> bool:
    from game_botanical_support_actions import attack_preview_value
    return attack_preview_value(unit, preview, 'attack_kind') in ("ranged_spell", "ranged_weapon")


def has_attack_damage(unit: Unit, *, preview: AttackPreviewProfile | None = None) -> bool:
    # Rules Glossary → Unarmed Strike, rules/SRD_CC_v5.2.pdf: flat damage,
    # unlike scenery's absence of an attack. Zero dice does not mean no attack.
    from game_botanical_support_actions import attack_preview_value
    from srd.wild_shape import active_form
    form = active_form(unit)
    return (attack_preview_value(unit, preview, 'damage_dice') > 0
            or attack_preview_value(unit, preview, 'attack_kind') == 'melee'
            and (attack_preview_value(unit, preview, 'attack_name') in {'Unarmed Strike', 'Torch'}
                 or form is not None and form.id == 'rat'
                 and attack_preview_value(unit, preview, 'attack_name') == 'Bite'))


def is_dodging(unit: Unit) -> bool:
    """Return whether the unit currently benefits from SRD 5.2 Dodge [Action].

    Rules Glossary → Dodge [Action], rules/SRD_CC_v5.2.pdf.
    Until the start of the next turn, any attack roll made against the unit has
    Disadvantage if the attacker can see it, and it makes Dexterity saving throws
    with Advantage. You lose these benefits if you have the Incapacitated condition
    or if your Speed is 0.
    """
    if "dodge" not in unit.conditions:
        return False
    if unit.hp <= 0 or "downed" in unit.conditions or "incapacitated" in unit.conditions:
        return False
    if "restrained" in unit.conditions or unit.speed_feet <= 0:
        return False
    return True


def chebyshev_distance(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def has_ranged_disadvantage(
    attacker: Unit,
    units: Iterable[Unit],
    *,
    attack_kind: AttackKind | None = None,
    botanical_context=None,
) -> bool:
    """Return whether SRD 5.2 Ranged Attacks in Close Combat applies.

    The sandbox treats an adjacent living hostile as able to see the attacker
    unless Hide / Invisible says otherwise (Rules Glossary → Invisible).
    Adjacent means one Chebyshev square, matching the grid's five-foot melee geometry.
    """
    kind = attack_kind or attacker.attack_kind
    if kind not in ("ranged_spell", "ranged_weapon"):
        return False
    if attacker.controller not in ("player", "ai"):
        return False
    origin = (attacker.position.x, attacker.position.y)
    for other in units:
        if (
            other.id == attacker.id
            or other.controller not in ("player", "ai")
            or other.controller == attacker.controller
            or other.hp <= 0
            or other.surrendered
            or "downed" in other.conditions
        ):
            continue
        other_position = (other.position.x, other.position.y)
        if botanical_context is not None:
            from adventure.botanical_flight_reach import footprint_distance_feet
            near = footprint_distance_feet(botanical_context.geometry, attacker, other) <= 5
        else:
            near = chebyshev_distance(origin, other_position) == 1
        if near:
            if not observer_can_see(other, attacker, units, botanical_context=botanical_context):
                continue
            return True
    return False


def overshoot_tile(
    origin: tuple[int, int], target: tuple[int, int]
) -> tuple[int, int]:
    """One Chebyshev tile past `target` along the origin→target vector. May be off-map."""
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    step = max(abs(dx), abs(dy))
    if step == 0:
        return target
    return (
        round(target[0] + dx / step),
        round(target[1] + dy / step),
    )


def can_ranged_from(
    origin: tuple[int, int],
    target: tuple[int, int],
    attacker_id: str,
    defender_id: str,
    units: Iterable[Unit],
    range_feet: int,
) -> bool:
    dist = euclidean_distance(origin, target)
    if dist < 1.0 - 1e-9 or dist > range_squares(range_feet) + 1e-9:
        return False
    return has_los(origin, target, occluder_cells(units, attacker_id, defender_id))


def can_attack_target(
    grid: Grid,
    attacker: Unit,
    defender: Unit,
    occupied: set[tuple[int, int]],
    units: Iterable[Unit],
    *,
    botanical_context: BotanicalArenaContext | None = None,
    preview: AttackPreviewProfile | None = None,
) -> bool:
    from srd.grapple import held_by
    from game_botanical_support_actions import attack_preview_value
    if 'two_handed' in attack_preview_value(attacker, preview, 'weapon_properties') and held_by(attacker, units):
        return False
    if charmed_by(attacker, defender) or attacker.dropped_weapon or defender.dead or cover_between(attacker, defender, units, botanical_context=botanical_context) == 'total':
        return False
    origin = (attacker.position.x, attacker.position.y)
    target = (defender.position.x, defender.position.y)
    if not has_attack_damage(attacker, preview=preview):
        return False
    if botanical_context is not None:
        # G1's measured occupied-point metric; Creature Size/Space and exact
        # Bite/Slam reach, rules/SRD_CC_v5.2.pdf. Flight remains separately held.
        from adventure.botanical_flight_reach import footprint_distance_feet
        distance = footprint_distance_feet(botanical_context.geometry, attacker, defender)
        if distance > attack_preview_value(attacker, preview, 'range_feet'):
            return False
        from adventure.botanical_sight import clear_path
        return clear_path(botanical_context, attacker, defender, list(units))
    if is_ranged(attacker, preview=preview):
        gap = abs(attacker.flight_altitude_feet - defender.flight_altitude_feet)
        if gap > (attack_preview_value(attacker, preview, 'range_feet') or 0):
            return False
        from game_spells_l7_l9 import check_attack_blocked as _l7_l9_attack_blocked
        _atk_kind = attack_preview_value(attacker, preview, 'attack_kind')
        if _l7_l9_attack_blocked(
            list(units), attacker, defender,
            is_spell=(_atk_kind == "ranged_spell"),
            is_ranged=True,
            has_reach=False,
        ):
            return False
        return can_ranged_from(
            origin,
            target,
            attacker.id,
            defender.id,
            units,
            attack_preview_value(attacker, preview, 'range_feet'),
        )
    # Levitate p146 / SRD 5.2 Flying p182 vertical melee reach check across flight_altitude_feet.
    reach_ft = attack_preview_value(attacker, preview, 'range_feet') or 5
    from srd.flight_rules import vertical_reach_gap_ok
    if not vertical_reach_gap_ok(attacker, defender, reach_ft):
        return False
    reach_steps = max(MELEE_RANGE_STEPS, reach_ft // 5)
    props = attack_preview_value(attacker, preview, 'weapon_properties') or ()
    has_reach = ('reach' in props) or reach_steps > MELEE_RANGE_STEPS
    from game_spells_l4_l6 import check_attack_blocked as _l4_l6_attack_blocked
    if _l4_l6_attack_blocked(
        list(units), attacker, defender, is_spell=False, is_ranged=False, has_reach=has_reach
    ):
        return False
    from game_spells_l7_l9 import check_attack_blocked as _l7_l9_attack_blocked
    if _l7_l9_attack_blocked(
        list(units), attacker, defender, is_spell=False, is_ranged=False, has_reach=has_reach
    ):
        return False
    large_or_reach = (
        "enlarged" in attacker.conditions
        or "enlarged" in defender.conditions
        or attacker.footprint_w > 1
        or attacker.footprint_h > 1
        or defender.footprint_w > 1
        or defender.footprint_h > 1
        or reach_steps > MELEE_RANGE_STEPS
    )
    if large_or_reach:
        own_cells = set(attacker.occupied_cells())
        target_cells = set(defender.occupied_cells())
        clear_occupied = occupied - own_cells
        return any(
            in_step_range(grid, a, b, reach_steps, clear_occupied)
            for a in own_cells
            for b in target_cells
        )
    return in_step_range(grid, origin, target, MELEE_RANGE_STEPS, occupied)


def unseen_attack_flags(
    attacker: Unit,
    defender: Unit,
    units: Iterable[Unit],
    *, botanical_context=None,
) -> tuple[bool, bool]:
    """Invisible: Advantage on your attacks; Disadvantage on attacks against you.

    Rules Glossary → Invisible [Condition], rules/SRD_CC_v5.2.pdf.
    """
    advantage = not observer_can_see(
        defender, attacker, units, botanical_context=botanical_context
    )
    disadvantage = not observer_can_see(
        attacker, defender, units, botanical_context=botanical_context
    )
    return advantage, disadvantage


def can_afford_attack(unit: Unit, *, attack_remaining: bool = False,
                      preview: AttackPreviewProfile | None = None) -> bool:
    from game_botanical_support_actions import attack_preview_value
    if not has_attack_damage(unit, preview=preview) or unit.dropped_weapon:
        return False
    if "incapacitated" in unit.conditions or "paralyzed" in unit.conditions:
        return False
    if unit.action_available or unit.extra_action or attack_remaining:
        return True
    if attack_preview_value(unit, preview, 'attack_name') == 'Torch':
        return False  # Equipment → Torch: Attack action, no Light property.
    from srd.mastery import nick_ready
    return bool(unit.light_extra_ready and (unit.bonus_available or nick_ready(unit)))


def attack_action_id(name: str) -> str:
    """Machine key for a sheet attack. Labels stay player-facing English."""
    return "_".join(name.strip().lower().split())


def effective_ac(unit: Unit) -> int:
    """Armor Class plus Shield of Faith (+2) and Mage Armor (13+DEX).

    Spell Descriptions → Shield of Faith / Mage Armor, rules/SRD_CC_v5.2.pdf.
    """
    base = unit.armor_class
    if "mage_armor" in unit.conditions:
        base = max(base, 13 + ability_modifier(unit.dexterity))
    from srd.feature_rules import is_subclass
    if unit.armor_category == 'none' and is_subclass(unit, 'sorcerer', 'draconic_sorcery'):
        base = max(base, 10 + ability_modifier(unit.dexterity) + ability_modifier(unit.charisma))
    from srd.c5_monk import is_monk, monk_unarmored, monk_unarmored_ac
    if is_monk(unit) and monk_unarmored(unit):
        base = max(base, monk_unarmored_ac(unit))
    if "barkskin" in unit.conditions:
        base = max(base, 17)
    bonus = 2 if "shield_of_faith" in unit.conditions else 0
    bonus += 5 if 'shield' in unit.conditions else 0
    bonus += 1 if "warding_bond" in unit.conditions else 0
    # Haste p. 139 (+2 AC); Slow p. 163 (−2 AC), rules/SRD_CC_v5.2.pdf.
    bonus += 2 if "hasted" in unit.conditions else 0
    bonus -= 2 if "slowed" in unit.conditions else 0
    from srd.c5_l6_12_classes import additional_fighting_style_ac_bonus
    bonus += additional_fighting_style_ac_bonus(unit)
    # SRD 5.2 Black Pudding Dissolving Pseudopod (p. 262): corroded nonmagical armor AC penalty.
    from srd.creatures_borders import unit_armor_corrosion_penalty
    corrosion_ac = unit_armor_corrosion_penalty(unit)
    if corrosion_ac < 0:
        base = max(10, base + corrosion_ac)
    return base + bonus


def _attack_roll_flags(
    attacker: Unit,
    defender: Unit,
    units: Iterable[Unit],
    *,
    kind: AttackKind,
    strength_attack: bool,
    shillelagh_on: bool,
    advantage: bool,
    extra_disadvantage: bool,
    botanical_context: BotanicalArenaContext | None,
) -> tuple[bool, bool]:
    """Sources for the same d20 roll in targeting and actual combat."""
    condition_adv, condition_dis = attack_flags(attacker, defender, units, botanical_context=botanical_context)
    unseen_adv, unseen_dis = unseen_attack_flags(attacker, defender, units, botanical_context=botanical_context)
    dodge_dis = is_dodging(defender) and observer_can_see(attacker, defender, units, botanical_context=botanical_context)
    from srd.w7_equipment import unit_untrained_armor
    from srd.wild_shape import active_form
    from srd.feature_rules import incapacitated
    from srd.grapple import distance

    form = active_form(attacker)
    from srd.creatures_legacy import block_for_any
    stat_blk = block_for_any(attacker) if attacker.stat_block else None
    has_pack = (form is not None and form.id == 'wolf') or bool(getattr(stat_blk, 'pack_tactics', False))
    pack_tactics = has_pack and any(
        ally.id != attacker.id and ally.controller == attacker.controller
        and not ally.surrendered and not ally.bystander and not incapacitated(ally)
        and distance(ally, defender) <= 1
        for ally in units
    )
    # Monsters -> Berserker, Bloodied Frenzy (p. 260, rules/SRD_CC_v5.2.pdf).
    from srd.creatures_vasan import bloodied_frenzy_active
    frenzy_adv = bloodied_frenzy_active(attacker)
    # Animals -> Giant Boar Bloodied Fury (p. 346) & Hobgoblin Captain Aura of Authority (p. 296).
    from srd.creatures_western_wilds import has_hobgoblin_aura_of_authority, is_bloodied_fury_active
    boar_fury_adv = kind == 'melee' and is_bloodied_fury_active(attacker)
    hobgoblin_aura_adv = has_hobgoblin_aura_of_authority(attacker, units)
    # Monsters -> Pirate Captain Rapier next-attack Advantage (p. 311, rules/SRD_CC_v5.2.pdf).
    from srd.creatures_southern_frontier import has_pirate_rapier_advantage
    pirate_rapier_adv = has_pirate_rapier_advantage(attacker)
    # Animals -> Hunter Shark (p. 353) / Giant Shark (p. 350): Blood Frenzy.
    from srd.creatures_smoking_bay import blood_frenzy_active
    blood_frenzy_adv = blood_frenzy_active(attacker, defender)
    # Playing the Game -> Underwater Combat (p. 16, rules/SRD_CC_v5.2.pdf).
    from srd.underwater import is_unit_underwater, underwater_weapon_attack_rule
    uw_rule = underwater_weapon_attack_rule(
        attacker,
        attack_kind=kind,
        damage_type=getattr(attacker, "damage_type", ""),
        distance_feet=euclidean_distance(
            (attacker.position.x, attacker.position.y),
            (defender.position.x, defender.position.y),
        ) * 5.0,
        normal_range_feet=getattr(attacker, "range_feet", 0),
        underwater=is_unit_underwater(attacker),
    )

    untrained_armor_dis = (kind in {'melee', 'ranged_weapon'} and not shillelagh_on
                            and unit_untrained_armor(attacker))
    authored_attack_meta = attacker.spell_modifiers.get('authored_attack_disadvantage')
    authored_dis_abilities = (
        authored_attack_meta.get('abilities', ())
        if isinstance(authored_attack_meta, dict)
        else ()
    )
    authored_attack_dis = (
        ('strength' in authored_dis_abilities and strength_attack)
        or (
            'dexterity' in authored_dis_abilities
            and kind in {'melee', 'ranged_weapon'}
            and not strength_attack
            and not shillelagh_on
        )
    )
    from srd.c5_tier4 import (
        has_elusive,
        has_studied_attack_advantage,
        precise_hunter_advantage,
        tier4_sense_range_squares,
    )
    from srd.grapple import distance as _fp_dist_t4
    _dist_t4 = _fp_dist_t4(attacker, defender)
    _t4_sees_blur = (
        _dist_t4 <= tier4_sense_range_squares(attacker, "blindsight")
        or _dist_t4 <= tier4_sense_range_squares(attacker, "truesight")
    )
    blur_dis = (
        'blur' in defender.conditions
        and not _t4_sees_blur
    )
    # SRD 5.2 Monsters -> Specter (p. 324), Wight (p. 338), Wraith (pp. 339-340),
    # Vampire Spawn (pp. 331-332), Shadow (p. 319):
    # Fast-path guard: only scan sunlight zones for stat-block attackers with Sunlight Sensitivity.
    sunlight_dis = False
    ci_adv = False
    if attacker.stat_block:
        from srd.creatures_legacy import (
            block_for_any,
            extract_sunlight_zones_from_units,
            has_sunlight_sensitivity,
            is_in_sunlight,
        )
        attacker_block = block_for_any(attacker)
        if has_sunlight_sensitivity(attacker_block):
            has_thoth_lens = any(
                u.controller == "player" and not u.dead and u.hp > 0 and "ci_thoth_sun_lens" in u.conditions
                for u in units
            )
            sunlight_dis = is_in_sunlight(
                (int(attacker.position.x), int(attacker.position.y)),
                extract_sunlight_zones_from_units(units),
                exterior_daylight=("in_sunlight" in attacker.conditions or has_thoth_lens),
            )
        if attacker.stat_block == "ci_tough_boss":
            from srd.creatures_castle_intrigue import ci_pack_tactics_active
            ci_adv = ci_pack_tactics_active(attacker, defender, units)
        elif attacker.stat_block == "ci_boar" and attacker.hp <= (attacker.hp_max // 2):
            ci_adv = True  # SRD 5.2 Boar Bloodied Fury (p. 343)
        elif attacker.stat_block == "ci_vault_mimic" and "grappled" in defender.conditions:
            ci_adv = True  # SRD 5.2 Mimic Bite Advantage vs Grappled (p. 306)
    raw_adv = (
        advantage or condition_adv or attacker.steady_aim or unseen_adv or pack_tactics or frenzy_adv
        or boar_fury_adv or hobgoblin_aura_adv or pirate_rapier_adv or blood_frenzy_adv or ci_adv
        or has_studied_attack_advantage(attacker, defender)
        or precise_hunter_advantage(attacker, defender)
        or "foresight" in attacker.conditions
        or bool({'paralyzed', 'shining_smite', 'reckless_attack'}.intersection(defender.conditions))
        or ('reckless_attack' in attacker.conditions and strength_attack)
    )
    # Rogue Level 18: Elusive (SRD 5.2 p. 63) — no attack roll has Advantage against you unless Incapacitated.
    if has_elusive(defender):
        raw_adv = False
    from srd.magic_items import unit_magic_meta
    def_magic = unit_magic_meta(defender)
    displacement_dis = (
        bool(def_magic.get("displacement"))
        and "displacement_suppressed" not in defender.conditions
        and defender.speed_feet > 0
        and not bool({"incapacitated", "restrained", "paralyzed", "stunned", "unconscious"} & set(defender.conditions))
    )
    spellguard_dis = (
        kind in {"ranged_spell", "melee_spell"}
        and bool(def_magic.get("spell_attack_disadvantage_against"))
    )
    raw_dis = (
        extra_disadvantage or condition_dis or unseen_dis or dodge_dis
        or blur_dis or displacement_dis or spellguard_dis or sunlight_dis or 'fire_aversion' in attacker.conditions
        or 'enfeebled_next' in attacker.conditions
        or "foresight" in defender.conditions
        or ('enfeebled' in attacker.conditions and strength_attack)
        or 'heat_metal_disadv' in attacker.conditions or untrained_armor_dis or authored_attack_dis
        or uw_rule.disadvantage
        or has_ranged_disadvantage(attacker, units, attack_kind=kind, botanical_context=botanical_context)
    )
    return raw_adv, raw_dis


@dataclass(frozen=True, slots=True)
class AttackRollPreview:
    hit_chance: int
    advantage: bool
    disadvantage: bool
    effective_attack_bonus: int = 0


def attack_roll_preview(
    attacker: Unit,
    defender: Unit,
    units: Iterable[Unit] = (),
    *,
    advantage: bool = False,
    extra_bonus: int = 0,
    attack_kind: AttackKind | None = None,
    extra_disadvantage: bool = False,
    botanical_context=None,
    preview: AttackPreviewProfile | None = None,
) -> AttackRollPreview:
    if preview is not None:
        from game_botanical_support_actions import checked_attack_preview
        preview = checked_attack_preview(preview)
    kind = attack_kind or (preview.attack_kind if preview is not None else None) or attacker.attack_kind
    from srd.barbarian import strength_weapon_attack
    strength_attack = strength_weapon_attack(attacker, kind)
    if preview is not None and preview.weapon_properties is not None:
        # Same Strength/finesse predicate, with separate preview properties.
        strength_attack = kind == 'melee' and ('finesse' not in preview.weapon_properties
            or ability_modifier(attacker.strength) >= ability_modifier(attacker.dexterity))
    from srd.wave_c import shillelagh_active

    shillelagh_on = preview is None and attack_kind is None and shillelagh_active(attacker) is not None
    advantage, disadvantage = _attack_roll_flags(
        attacker, defender, units, kind=kind, strength_attack=strength_attack,
        shillelagh_on=shillelagh_on,
        advantage=advantage, extra_disadvantage=extra_disadvantage, botanical_context=botanical_context,
    )
    style_bonus = extra_bonus
    if attacker.feature_uses.get("raise_dead_penalty", 0) > 0:
        style_bonus -= attacker.feature_uses["raise_dead_penalty"]
    if 'bane' in attacker.conditions:
        style_bonus -= 2
    from srd.hunter_devotion import sacred_active
    if attack_kind is None and sacred_active(attacker):
        style_bonus += max(1, ability_modifier(attacker.charisma))
    base_attack_bonus = attacker.attack_bonus if preview is None else preview.attack_bonus
    if shillelagh_on:
        from srd.abilities import unit_spell_attack_bonus
        base_attack_bonus = max(base_attack_bonus, unit_spell_attack_bonus(attacker, 'shillelagh'))
    from srd.c5_l6_12_classes import has_fighting_style
    if kind == "ranged_weapon" and has_fighting_style(attacker, "archery"):
        style_bonus += 2
    if ("magic_weapon" in attacker.conditions or attacker.concentrating_ability == "magic_weapon") and kind in {
        "melee",
        "ranged_weapon",
    }:
        style_bonus += 1
    from srd.regional_preps import ooze_attack_bonus
    style_bonus += ooze_attack_bonus(attacker, defender, kind)
    from srd.creatures_borders import unit_troll_exhaustion_penalty, unit_weapon_corrosion_penalty
    if kind in {"melee", "ranged_weapon"}:
        active_w = preview.attack_name if preview is not None else attacker.attack_name
        style_bonus += unit_weapon_corrosion_penalty(attacker, active_w)
    style_bonus += unit_troll_exhaustion_penalty(attacker)
    from srd.underwater import is_unit_underwater, suffocation_d20_penalty, underwater_weapon_attack_rule
    style_bonus += suffocation_d20_penalty(attacker)
    uw_preview_rule = underwater_weapon_attack_rule(
        attacker,
        attack_kind=kind,
        damage_type=getattr(attacker, "damage_type", ""),
        distance_feet=euclidean_distance(
            (attacker.position.x, attacker.position.y),
            (defender.position.x, defender.position.y),
        ) * 5.0,
        normal_range_feet=preview.range_feet if preview is not None else getattr(attacker, "range_feet", 0),
        underwater=is_unit_underwater(attacker),
    )
    if uw_preview_rule.auto_miss:
        return AttackRollPreview(0, False, True, base_attack_bonus + style_bonus)
    from srd.c5_tier4 import tier4_half_cover_bonus, tier4_meta
    sunder = tier4_meta(defender).get("sundering_blow")
    if isinstance(sunder, dict) and sunder.get("source") != attacker.id:
        style_bonus += 5
    cover_ac = max(
        cover_bonus(attacker, defender, units, botanical_context=botanical_context),
        tier4_half_cover_bonus(defender, units),
    )
    from srd.magic_items import unit_magic_meta
    if kind in {"ranged_spell", "melee_spell"} and cover_ac == 2 and unit_magic_meta(attacker).get("ignore_half_cover_spells"):
        cover_ac = 0
    chance = estimated_hit_chance(
        base_attack_bonus,
        effective_ac(defender) + cover_ac,
        advantage=advantage,
        disadvantage=disadvantage,
        extra_bonus=style_bonus,
        critical_threshold=critical_threshold(attacker, kind),
    )
    # SRD 5.2 Playing the Game → Advantage/Disadvantage, rules/SRD_CC_v5.2.pdf.
    return AttackRollPreview(
        chance,
        advantage and not disadvantage,
        disadvantage and not advantage,
        base_attack_bonus + style_bonus,
    )


def hit_chance(
    attacker: Unit,
    defender: Unit,
    units: Iterable[Unit] = (),
    *,
    advantage: bool = False,
    extra_bonus: int = 0,
    attack_kind: AttackKind | None = None,
    extra_disadvantage: bool = False,
    botanical_context=None,
    preview: AttackPreviewProfile | None = None,
) -> int:
    return attack_roll_preview(
        attacker, defender, units, advantage=advantage, extra_bonus=extra_bonus,
        attack_kind=attack_kind, extra_disadvantage=extra_disadvantage,
        botanical_context=botanical_context, preview=preview,
    ).hit_chance


def resolve_unit_attack(
    attacker: Unit,
    defender: Unit,
    dice: Dice,
    units: Iterable[Unit] = (),
    *,
    advantage: bool = False,
    extra_bonus: int = 0,
    extra_disadvantage: bool = False,
    attack_kind: AttackKind | None = None,
    attack_bonus: int | None = None,
    damage_dice: int | None = None,
    damage_die: int | None = None,
    damage_modifier: int | None = None,
    defer_damage: bool = False,
    botanical_context=None,
) -> AttackResult:
    kind = attack_kind or attacker.attack_kind
    from srd.barbarian import raging, strength_weapon_attack
    strength_attack = strength_weapon_attack(attacker, kind)
    from srd.wave_c import shillelagh_active, shillelagh_die

    shillelagh_on = attack_bonus is None and shillelagh_active(attacker) is not None
    advantage, disadvantage = _attack_roll_flags(
        attacker, defender, units, kind=kind, strength_attack=strength_attack,
        shillelagh_on=shillelagh_on,
        advantage=advantage, extra_disadvantage=extra_disadvantage, botanical_context=botanical_context,
    )
    style_bonus = extra_bonus
    if attacker.feature_uses.get("raise_dead_penalty", 0) > 0:
        style_bonus -= attacker.feature_uses["raise_dead_penalty"]
    if "bane" in attacker.conditions:
        style_bonus -= dice.roll(1, 4)
    eff_attack_bonus = attacker.attack_bonus if attack_bonus is None else attack_bonus
    eff_damage_dice = attacker.damage_dice if damage_dice is None else damage_dice
    eff_damage_die = attacker.damage_die if damage_die is None else damage_die
    dmg_mod = (
        attacker.damage_modifier if damage_modifier is None else damage_modifier
    )
    if shillelagh_on:
        from srd.abilities import spellcasting_modifier, unit_spell_attack_bonus
        eff_attack_bonus = max(eff_attack_bonus, unit_spell_attack_bonus(attacker, "shillelagh"))
        eff_damage_dice, eff_damage_die = shillelagh_die(attacker.class_level)
        if damage_modifier is None:
            dmg_mod = max(dmg_mod, spellcasting_modifier(attacker, "shillelagh"))
    from srd.hunter_devotion import sacred_active
    if attack_bonus is None and sacred_active(attacker):
        style_bonus += max(1, ability_modifier(attacker.charisma))
    if raging(attacker) and strength_attack:
        from srd.barbarian import rage_damage_bonus
        dmg_mod += rage_damage_bonus(attacker.class_level)
    from srd.c5_l6_12_classes import has_fighting_style
    if kind == "ranged_weapon" and has_fighting_style(attacker, "archery"):
        style_bonus += 2
    if (
        "magic_weapon" in attacker.conditions
        or attacker.concentrating_ability == "magic_weapon"
    ) and kind in {
        "melee",
        "ranged_weapon",
    }:
        style_bonus += 1
        dmg_mod += 1
    from srd.regional_preps import edge_damage_bonus, ooze_attack_bonus
    dmg_mod += edge_damage_bonus(attacker, kind)
    style_bonus += ooze_attack_bonus(attacker, defender, kind)
    from srd.creatures_borders import unit_troll_exhaustion_penalty, unit_weapon_corrosion_penalty
    if kind in {"melee", "ranged_weapon"} and attack_bonus is None:
        style_bonus += unit_weapon_corrosion_penalty(attacker, attacker.attack_name)
    style_bonus += unit_troll_exhaustion_penalty(attacker)
    from srd.underwater import is_unit_underwater, suffocation_d20_penalty, underwater_weapon_attack_rule
    style_bonus += suffocation_d20_penalty(attacker)
    uw_resolve_rule = underwater_weapon_attack_rule(
        attacker,
        attack_kind=kind,
        damage_type=getattr(attacker, "damage_type", ""),
        distance_feet=euclidean_distance(
            (attacker.position.x, attacker.position.y),
            (defender.position.x, defender.position.y),
        ) * 5.0,
        normal_range_feet=getattr(attacker, "range_feet", 0),
        underwater=is_unit_underwater(attacker),
    )
    if uw_resolve_rule.auto_miss:
        attacker.steady_aim = False
        return AttackResult(
            d20=1,
            d20_total=1,
            target_ac=effective_ac(defender) + cover_bonus(attacker, defender, units, botanical_context=botanical_context),
            outcome="miss",
            critical=False,
            damage=0,
            disadvantage=True,
            extra_bonus=style_bonus,
        )
    from srd.c5_l6_12_classes import is_two_handed_melee_grip
    gwf = (
        has_fighting_style(attacker, "great_weapon_fighting")
        and is_two_handed_melee_grip(attacker, kind)
    )
    if defender.id not in attacker.attacked_this_turn:
        attacker.attacked_this_turn.append(defender.id)
    within_five = chebyshev_distance((attacker.position.x, attacker.position.y), (defender.position.x, defender.position.y)) <= 1
    if botanical_context is not None:
        from adventure.botanical_flight_reach import footprint_distance_feet
        within_five = footprint_distance_feet(botanical_context.geometry, attacker, defender) <= 5
    from srd.c5_species import is_halfling
    from srd.c5_tier4 import (
        consume_studied_attack,
        irresistible_offense_nat20_bonus,
        mark_studied_attack,
        tier4_half_cover_bonus,
        tier4_meta,
        update_tier4_meta,
    )
    sunder = tier4_meta(defender).get("sundering_blow")
    if isinstance(sunder, dict) and sunder.get("source") != attacker.id:
        style_bonus += 5
        update_tier4_meta(defender, sundering_blow=None)
    cover_ac = max(
        cover_bonus(attacker, defender, units, botanical_context=botanical_context),
        tier4_half_cover_bonus(defender, units),
    )
    from srd.magic_items import unit_magic_meta
    if kind in {"ranged_spell", "melee_spell"} and cover_ac == 2 and unit_magic_meta(attacker).get("ignore_half_cover_spells"):
        cover_ac = 0
    result = resolve_attack(
        dice,
        attack_bonus=eff_attack_bonus,
        target_ac=effective_ac(defender) + cover_ac,
        damage_dice=eff_damage_dice,
        damage_die=eff_damage_die,
        damage_modifier=dmg_mod,
        advantage=advantage,
        disadvantage=disadvantage,
        extra_bonus=style_bonus,
        great_weapon_fighting=gwf,
        defer_damage=defer_damage,
        critical_threshold=critical_threshold(attacker, kind),
        auto_crit=bool(set(defender.conditions) & {"paralyzed", "unconscious"}) and
            within_five,
        reroll_ones=is_halfling(attacker),
        negate_critical=bool(unit_magic_meta(defender).get("negate_critical_hits")),
    )
    if attack_bonus is not None:
        from srd.metamagic import seeking
        result = seeking(attacker, result, dice, damage_dice=damage_dice or 0,
            damage_die=damage_die or 6, damage_modifier=dmg_mod,
            auto_crit=bool(set(defender.conditions) & {'paralyzed', 'unconscious'}) and
                within_five)
    from bard_checks import finish_attack
    result = finish_attack(dice, attacker, result,
        damage_dice=eff_damage_dice,
        damage_die=eff_damage_die,
        damage_modifier=dmg_mod, gwf=gwf, critical_threshold=critical_threshold(attacker, kind), defer_damage=defer_damage,
        auto_crit=bool(set(defender.conditions) & {'paralyzed', 'unconscious'}) and
            within_five)
    attacker.steady_aim = False
    from srd.mastery import consume_attack_marks
    consume_attack_marks(attacker, defender)
    consume_studied_attack(attacker, defender.id)
    if result.outcome == "miss":
        mark_studied_attack(attacker, defender.id)
    elif result.outcome == "hit" and result.d20 == 20 and not defer_damage:
        io_bonus = irresistible_offense_nat20_bonus(attacker)
        if io_bonus > 0:
            result = replace(result, damage=result.damage + io_bonus)
    from srd.epic_boons import blindsight_range_squares, has_truesight_to
    from srd.grapple import distance as _mi_dist
    _mi_bs = blindsight_range_squares(attacker)
    _bypasses_mirror = has_truesight_to(attacker, defender) or (
        _mi_bs > 0 and _mi_dist(attacker, defender) <= _mi_bs
    )
    if result.outcome == "hit" and observer_can_see(attacker, defender, units, botanical_context=botanical_context) and not _bypasses_mirror:
        mirrors = [e for e in defender.status_sources if e["spell"] == "mirror_image"]
        if mirrors:
            effect = max(mirrors, key=lambda e: e.get("duplicates", 0))
            if any(face >= 3 for face in dice.roll_faces(effect["duplicates"], 6)):
                effect["duplicates"] -= 1
                if not effect["duplicates"]:
                    remove_status(defender, spell="mirror_image", source=effect["source"])
                return replace(result, outcome="miss", damage=0, critical=False, damage_faces=(), intercepted=True)
    return result


def facing_toward(
    origin: tuple[int, int], target: tuple[int, int]
) -> Facing:
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    if dx == 0 and dy == 0:
        return "S"
    step_x = 0 if dx == 0 else (1 if dx > 0 else -1)
    step_y = 0 if dy == 0 else (1 if dy > 0 else -1)
    for neighbor_dx, neighbor_dy, _cost, facing in NEIGHBOR_STEPS:
        if neighbor_dx == step_x and neighbor_dy == step_y:
            return cast(Facing, facing)
    return "S"
