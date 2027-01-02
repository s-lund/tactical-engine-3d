"""Backend-authoritative tactical target previews (P9.2).

Presentation-only calculations derived strictly from live engine rules,
sheets, cover, saving throws, and damage traits. Never mutates RNG or game
state, and never exposes concealed/out-of-visibility actors (the caller
filters by `visible_unit_ids`).

Canonical rules baseline: rules/SRD_CC_v5.2.pdf; attribution: root NOTICE.
"""

from __future__ import annotations

from typing import Literal

from combat import attack_roll_preview, effective_ac, is_dodging
from los import cover_between, cover_bonus
from models import AttackableUnit, ImplicitEffectView, Unit
from srd.abilities import (
    AbilityDef,
    is_ranged_ability,
    spellcasting_modifier,
    unit_spell_attack_bonus,
    unit_spell_save_dc,
)
from srd.c2_catalog import ATTACKS as C2_ATTACKS
from srd.c5_cantrips import damage_count as cantrip_damage_count
from srd.dice import ability_modifier
from srd.saves import estimated_save_fail_chance
from srd.effects import sneak_implicit_effects
from srd.sneak import evaluate_sneak
from srd.status import active_sources, damage_after_traits

DamageTrait = Literal["none", "resistant", "vulnerable", "immune"]
CoverDegree = Literal["none", "half", "three_quarters", "total"]

_ABILITY_SCORE_ATTR = {
    "STR": "strength",
    "DEX": "dexterity",
    "CON": "constitution",
    "INT": "intelligence",
    "WIS": "wisdom",
    "CHA": "charisma",
}

_SAVE_CONDITION = {
    "charm_person": "charmed",
    "charm_monster": "charmed",
    "dominate_person": "charmed",
    "geas": "charmed",
    "animal_friendship": "charmed",
    "fear": "frightened",
    "abjure_foes": "frightened",
    "phantasmal_killer": "frightened",
    "hypnotic_pattern": "charmed",
    "ray_of_sickness": "poisoned",
    "stinking_cloud": "poisoned",
    "contagion": "poisoned",
    "sleep": "incapacitated",
    "hideous_laughter": "incapacitated",
    "hold_person": "paralyzed",
    "hold_monster": "paralyzed",
    "irresistible_dance": "charmed",
    "intimidating_presence": "frightened",
    "dominate_monster": "charmed",
    "weird": "frightened",
}


def format_dice_formula(
    dice_count: int,
    die_sides: int,
    modifier: int = 0,
) -> str:
    """Format a dice expression like '2d6+3', '1d10', '1d4-1', or flat '1'."""
    if dice_count <= 0 or die_sides <= 1:
        return str(max(0, modifier))
    base = f"{dice_count}d{die_sides}"
    if modifier > 0:
        return f"{base}+{modifier}"
    if modifier < 0:
        return f"{base}{modifier}"
    return base


def damage_trait_for(
    target: Unit,
    damage_type: str,
    *,
    attacker: Unit | None = None,
    units=(),
    session=None,
) -> DamageTrait:
    """Classify the target's active defense against `damage_type`.

    Mirrors srd.status.damage_after_traits (Resistance and Vulnerability,
    rules/SRD_CC_v5.2.pdf). When both Resistance and Vulnerability apply,
    damage_min/damage_max reflect the exact halved-then-doubled result while
    the badge stays neutral ('none').
    """
    kind = damage_type.strip().lower()
    if not kind or kind == "elemental":
        return "none"
    if kind == "thunder" and any(e.get("spell") == "silence" for e in target.status_sources):
        return "immune"
    if kind in target.damage_immunities or "all" in target.damage_immunities:
        return "immune"

    from srd.barbarian import raging
    from srd.c5_l6_12_classes import l6_12_damage_resistances
    from srd.c5_tier4 import irresistible_offense_ignores_resistance, tier4_damage_resistances

    pfe_type = (
        str((target.spell_modifiers.get("protection_from_energy") or {}).get("damage_type", "")).lower()
        if "protection_from_energy" in target.conditions
        else ""
    )
    fire_shield_mode = (
        str((target.spell_modifiers.get("fire_shield") or {}).get("mode", "warm")).lower()
        if "fire_shield" in target.conditions
        else ""
    )
    resistant = False if irresistible_offense_ignores_resistance(attacker, kind) else bool(
        kind in target.damage_resistances
        or kind in l6_12_damage_resistances(target)
        or tier4_damage_resistances(target, kind, units, session=session)
        or "all" in target.damage_resistances
        or "petrified" in target.conditions
        or "warding_bond" in target.conditions
        or (kind == "poison" and "protection_from_poison" in target.conditions)
        or (pfe_type and kind == pfe_type)
        or (kind in {"bludgeoning", "piercing", "slashing"} and (raging(target) or "stoneskin" in target.conditions))
        or (fire_shield_mode == "warm" and kind == "cold")
        or (fire_shield_mode == "chill" and kind == "fire")
    )
    vulnerable = bool(
        kind in target.damage_vulnerabilities or "all" in target.damage_vulnerabilities
    )
    if resistant and not vulnerable:
        return "resistant"
    if vulnerable and not resistant:
        return "vulnerable"
    return "none"


def _apply_damage_bounds(
    target: Unit,
    components: list[tuple[int, int, str]],
    *,
    attacker: Unit | None = None,
    units=(),
    session=None,
) -> tuple[int, int]:
    """Sum trait-adjusted (min, max) across one or more (raw_min, raw_max, type) parts."""
    from srd.c5_l6_12_classes import l6_12_damage_resistances
    from srd.c5_tier4 import tier4_damage_resistances
    total_min = 0
    total_max = 0
    for raw_min, raw_max, dtype in components:
        rmin = max(0, raw_min)
        rmax = max(rmin, raw_max)
        kind = dtype.strip().lower() if dtype else ""
        if kind and kind != "elemental":
            extra_res = bool(
                kind in l6_12_damage_resistances(target)
                or tier4_damage_resistances(target, kind, units, session=session)
            )
            total_min += damage_after_traits(
                target, rmin, kind, source=attacker, extra_resistant=extra_res
            )
            total_max += damage_after_traits(
                target, rmax, kind, source=attacker, extra_resistant=extra_res
            )
        else:
            total_min += rmin
            total_max += rmax
    return total_min, total_max


def _cover_info(
    attacker: Unit,
    target: Unit,
    units,
    *,
    botanical_context=None,
    ignore_cover: bool = False,
) -> tuple[CoverDegree, int]:
    if ignore_cover:
        return "none", 0
    from srd.c5_tier4 import tier4_half_cover_bonus
    deg = cover_between(attacker, target, units, botanical_context=botanical_context)
    bonus = cover_bonus(attacker, target, units, botanical_context=botanical_context)
    t4_cov = tier4_half_cover_bonus(target, units)
    if t4_cov > bonus:
        return "half", t4_cov
    return deg, bonus  # type: ignore[return-value]


def weapon_target_preview(
    session,
    attacker: Unit,
    defender: Unit,
    *,
    preview=None,
    weapon_armed: bool = False,
    reckless: bool = False,
) -> AttackableUnit:
    """Build a full XCOM-style AttackableUnit preview for a weapon (or held torch) strike."""
    from game_botanical_support_actions import attack_preview_value
    from srd.barbarian import raging, strength_weapon_attack
    from srd.hunter_devotion import sacred_active
    from srd.wave_c import choose_preferred_damage_type, shillelagh_active, shillelagh_die

    units = list(session.units.values())
    gb_adv = defender.guiding_bolt_advantage_sides > 0
    bless_est = 2 if "blessed" in attacker.conditions else 0
    dark = set(defender.occupied_cells()).issubset(attacker.unlit_cells)
    curse_meta = attacker.spell_modifiers.get("bestow_curse") or {}
    curse_dis = (
        "bestow_curse" in attacker.conditions
        and curse_meta.get("mode") == "attack"
        and curse_meta.get("caster") == defender.id
    )
    roll = attack_roll_preview(
        attacker,
        defender,
        units,
        advantage=gb_adv or (reckless and strength_weapon_attack(attacker)),
        extra_bonus=bless_est,
        extra_disadvantage=dark or "vicious_mockery" in attacker.conditions or curse_dis,
        botanical_context=session.botanical_context,
        preview=preview,
    )

    cover_deg, cov_bonus = _cover_info(
        attacker, defender, units, botanical_context=session.botanical_context
    )
    target_ac = effective_ac(defender) + cov_bonus

    # Keep sneak_applied & implicit_effects gated on weapon_armed to preserve
    # existing HUD contract (test_sneak_flag_absent_until_weapon_armed), while
    # always exposing sneak_formula & full damage bounds for hover previews.
    sneak_on = False
    implicit: list[ImplicitEffectView] = []
    if weapon_armed:
        sneak_on, implicit = sneak_implicit_effects(
            attacker,
            defender,
            already_used=attacker.id in session._sneak_used_this_turn,
            advantage=roll.advantage,
        )
    sneak_check = (
        evaluate_sneak(
            attacker,
            defender,
            defender_facing=defender.facing,
            already_used=attacker.id in session._sneak_used_this_turn,
            advantage=roll.advantage,
        )
        if preview is None
        else None
    )
    sneak_dice = sneak_check.dice_count if (sneak_check and sneak_check.applied) else 0
    sneak_formula = f"+{sneak_dice}d6" if sneak_dice > 0 else ""

    kind = attack_preview_value(attacker, preview, "attack_kind")
    strength_attack = strength_weapon_attack(attacker, kind)
    if preview is not None and preview.weapon_properties is not None:
        strength_attack = kind == "melee" and (
            "finesse" not in preview.weapon_properties
            or ability_modifier(attacker.strength) >= ability_modifier(attacker.dexterity)
        )

    eff_dice = attack_preview_value(attacker, preview, "damage_dice")
    eff_die = attack_preview_value(attacker, preview, "damage_die")
    eff_mod = attack_preview_value(attacker, preview, "damage_modifier")
    from srd.barbarian import rage_damage_bonus
    from srd.c5_l6_12_classes import has_fighting_style, is_two_handed_melee_grip
    if preview is None and session._uses_light_attack(attacker) and not has_fighting_style(attacker, "two_weapon_fighting"):
        eff_mod = min(0, eff_mod)

    shillelagh_on = preview is None and shillelagh_active(attacker) is not None
    if shillelagh_on:
        eff_dice, eff_die = shillelagh_die(attacker.class_level)
        eff_mod = max(eff_mod, spellcasting_modifier(attacker, "shillelagh"))

    if preview is None:
        if raging(attacker) and strength_attack:
            eff_mod += rage_damage_bonus(attacker.class_level)
        if (
            "magic_weapon" in attacker.conditions
            or attacker.concentrating_ability == "magic_weapon"
        ) and kind in {"melee", "ranged_weapon"}:
            eff_mod += 1
        from srd.regional_preps import edge_damage_bonus
        eff_mod += edge_damage_bonus(attacker, kind)

    gwf = (
        preview is None
        and has_fighting_style(attacker, "great_weapon_fighting")
        and is_two_handed_melee_grip(attacker, kind)
    )
    min_face = 3 if gwf and eff_die >= 3 else 1

    if preview is not None:
        weapon_type = str(attack_preview_value(attacker, preview, "damage_type") or "").lower()
    else:
        weapon_type = str(attacker.damage_type or "").lower()
        if sacred_active(attacker):
            # Oath of Devotion -> Sacred Weapon, rules/SRD_CC_v5.2.pdf: damage type
            # choice happens on hit; preview must remain pure and never prompt AwaitCheck.
            weapon_type = choose_preferred_damage_type(defender, "radiant", weapon_type).lower()
        if shillelagh_on:
            weapon_type = choose_preferred_damage_type(defender, "force", weapon_type).lower()

    if eff_dice > 0 and eff_die > 1:
        raw_min = max(0, eff_dice * min_face + eff_mod)
        raw_max = max(0, eff_dice * eff_die + eff_mod)
    else:
        raw_min = max(0, eff_mod)
        raw_max = max(0, eff_mod)

    base_formula = format_dice_formula(eff_dice, eff_die, eff_mod)
    extra_parts: list[str] = []

    # Same-type bonus dice (Sneak Attack, Enlarged/Reduced, Colossus Slayer)
    same_min = raw_min
    same_max = raw_max
    if sneak_dice > 0:
        same_min += sneak_dice
        same_max += sneak_dice * 6

    if preview is None:
        if (
            attacker.class_kit == "ranger"
            and attacker.hunters_prey == "colossus_slayer"
            and defender.hp < defender.hp_max
            and not attacker.feature_uses.get("colossus_used_turn")
        ):
            same_min += 1
            same_max += 8
            extra_parts.append("+1d8")
        if "enlarged" in attacker.conditions:
            same_min += 1
            same_max += 4
            extra_parts.append("+1d4")
        elif "reduced" in attacker.conditions and same_max > 0:
            same_min = max(1, same_min - 4)
            same_max = max(1, same_max - 1)
            extra_parts.append("-1d4")
        if "enfeebled" in attacker.conditions:
            same_min = max(0, same_min - 8)
            same_max = max(0, same_max - 1)

    components: list[tuple[int, int, str]] = [(same_min, same_max, weapon_type)]

    if preview is None:
        if (
            attacker.concentrating_ability == "hunters_mark"
            and defender.id in attacker.concentration_target_ids
        ):
            from srd.c5_l6_12_classes import hunters_mark_damage_die
            hm_die = hunters_mark_damage_die(attacker)
            components.append((1, hm_die, "force"))
            extra_parts.append(f"+1d{hm_die} force")
        from srd.c5_l6_12_classes import brutal_strike_armed_effect
        if brutal_strike_armed_effect(attacker) and strength_attack:
            b_dice = 2 if attacker.class_level >= 17 else 1
            components.append((b_dice, b_dice * 10, weapon_type))
            extra_parts.append(f"+{b_dice}d10")
        if (
            attacker.concentrating_ability == "hex"
            and defender.id in attacker.concentration_target_ids
        ):
            components.append((1, 6, "necrotic"))
            extra_parts.append("+1d6 necrotic")
        if "divine_favor" in attacker.conditions:
            components.append((1, 4, "radiant"))
            extra_parts.append("+1d4 radiant")
        from srd.c5_l6_12_classes import (
            blessed_strikes_choice,
            elemental_fury_choice,
            has_radiant_strikes,
        )
        from srd.c5_warlock import has_invocation, pact_blade_active
        if has_radiant_strikes(attacker) and kind == "melee":
            components.append((1, 8, "radiant"))
            extra_parts.append("+1d8 radiant")
        if blessed_strikes_choice(attacker) == "divine_strike" and "divine_strike" not in attacker.mastery_used:
            ds_dice = 2 if attacker.class_level >= 14 else 1
            components.append((ds_dice, ds_dice * 8, "radiant"))
            extra_parts.append(f"+{ds_dice}d8 radiant")
        if elemental_fury_choice(attacker) == "primal_strike" and "primal_strike" not in attacker.mastery_used:
            ps_dice = 2 if attacker.class_level >= 15 else 1
            components.append((ps_dice, ps_dice * 8, "elemental"))
            extra_parts.append(f"+{ps_dice}d8 elemental")
        if (
            pact_blade_active(attacker)
            and attacker.class_level >= 9
            and has_invocation(attacker, "lifedrinker")
            and "lifedrinker" not in attacker.mastery_used
        ):
            components.append((1, 6, "necrotic"))
            extra_parts.append("+1d6 necrotic")

    dmg_min, dmg_max = _apply_damage_bounds(defender, components, attacker=attacker, units=units, session=session)
    trait = damage_trait_for(defender, weapon_type, attacker=attacker, units=units, session=session)
    formula = " ".join([base_formula, *extra_parts]) if extra_parts else base_formula

    return AttackableUnit(
        unit_id=defender.id,
        hit_chance=roll.hit_chance,
        attack_bonus=roll.effective_attack_bonus,
        target_ac=target_ac,
        attack_name=attack_preview_value(attacker, preview, "attack_name"),
        advantage=roll.advantage,
        disadvantage=roll.disadvantage,
        cover_degree=cover_deg,
        cover_bonus=cov_bonus,
        damage_formula=formula,
        damage_type=weapon_type,
        damage_min=dmg_min,
        damage_max=dmg_max,
        damage_trait=trait,
        sneak_applied=sneak_on,
        sneak_formula=sneak_formula,
        implicit_effects=implicit,
    )


def _spell_damage_or_heal_spec(
    session,
    caster: Unit,
    ability: AbilityDef,
    target: Unit,
) -> dict[str, object]:
    """Return damage/heal formula, raw min/max, damage_type, and save_half_on_success."""
    aid = ability.id
    rank = ability.slot_level or 1
    c_level = max(1, caster.class_level)
    spell_mod = spellcasting_modifier(caster, aid)
    transmuted_type = str(caster.metamagic_cast.get("damage_type", "")).lower()

    units_all = list(session.units.values())
    from srd.c5_tier4 import (
        divine_spark_dice_count,
        has_supreme_healing,
        overchannel_armed,
    )
    from srd.spell_access import SPELLS as _SPELLS_P9
    _overchannel_active = (
        overchannel_armed(caster)
        and ability.resource != "wand_charges"
        and 1 <= rank <= 5
        and "wizard" in (_SPELLS_P9.get(aid) or {}).get("classes", [])
    )
    _supreme_heal = has_supreme_healing(caster) and (
        ability.kind == "spell" or aid == "divine_spark_heal"
    )

    def dmg(
        count: int,
        die: int,
        dtype: str,
        mod: int = 0,
        *,
        half_on_save: bool = False,
        formula_override: str | None = None,
    ) -> dict[str, object]:
        eff_type = transmuted_type or dtype
        raw_max = max(0, count * die + mod) if (count > 0 and die > 1) else max(0, mod)
        raw_min = raw_max if _overchannel_active else (max(0, count + mod) if (count > 0 and die > 1) else max(0, mod))
        adj_min, adj_max = _apply_damage_bounds(target, [(raw_min, raw_max, eff_type)], attacker=caster, units=units_all, session=session)
        base_f = formula_override or format_dice_formula(count, die, mod)
        if _overchannel_active and count > 0 and die > 1:
            base_f = f"{base_f} (Overchannel MAX)"
        return {
            "damage_formula": base_f,
            "damage_type": eff_type,
            "damage_min": adj_min,
            "damage_max": adj_max,
            "damage_trait": damage_trait_for(target, eff_type, attacker=caster, units=units_all, session=session),
            "save_half_on_success": half_on_save,
        }

    def heal(count: int, die: int, mod: int = 0, *, formula_override: str | None = None) -> dict[str, object]:
        hmax = max(0, count * die + mod) if (count > 0 and die > 1) else max(0, mod)
        hmin = hmax if _supreme_heal else (max(0, count + mod) if (count > 0 and die > 1) else max(0, mod))
        base_f = formula_override or format_dice_formula(count, die, mod)
        if _supreme_heal and count > 0 and die > 1:
            base_f = f"{base_f} (Supreme MAX)"
        return {
            "heal_formula": base_f,
            "heal_min": hmin,
            "heal_max": hmax,
        }

    # --- Attack-roll cantrips & spells ---
    if aid == "eldritch_blast":
        from srd.c5_warlock import agonizing_blast_bonus, eldritch_blast_beams
        beams = eldritch_blast_beams(c_level)
        ag = agonizing_blast_bonus(caster, aid)
        has_hex = caster.concentrating_ability == "hex" and target.id in caster.concentration_target_ids
        beam_str = format_dice_formula(1, 10, ag) + (" + 1d6 nec" if has_hex else "")
        formula = f"{beam_str} × {beams}" if beams > 1 else beam_str
        parts = [(max(1, 1 + ag) * beams, max(1, 10 + ag) * beams, "force")]
        if has_hex:
            parts.append((beams, 6 * beams, "necrotic"))
        adj_min, adj_max = _apply_damage_bounds(target, parts, attacker=caster, units=units_all, session=session)
        return {
            "damage_formula": formula,
            "damage_type": "force",
            "damage_min": adj_min,
            "damage_max": adj_max,
            "damage_trait": damage_trait_for(target, "force", attacker=caster, units=units_all, session=session),
            "save_half_on_success": False,
        }
    if aid in {"martial_arts_strike", "flurry_of_blows"}:
        from srd.c5_monk import monk_flurry_strike_count, monk_unarmed_profile
        prof = monk_unarmed_profile(caster, target)
        strikes = monk_flurry_strike_count(caster) if aid == "flurry_of_blows" else 1
        die = int(prof["damage_die"])
        mod = int(prof["damage_modifier"])
        dtype = str(prof["damage_type"])
        base_f = format_dice_formula(1, die, mod)
        return dmg(
            strikes,
            die,
            dtype,
            mod=mod * strikes,
            formula_override=f"{base_f} × {strikes}" if strikes > 1 else base_f,
        )
    if aid == "fire_bolt":
        return dmg(cantrip_damage_count(aid, c_level, 1), 10, "fire")
    if aid == "hurl_flame":
        return dmg(cantrip_damage_count(aid, c_level, 1), 8, "fire")
    if aid == "shocking_grasp":
        return dmg(cantrip_damage_count(aid, c_level, 1), 8, "lightning")
    if aid == "starry_wisp":
        return dmg(cantrip_damage_count(aid, c_level, 1), 8, "radiant")
    if aid == "sorcerous_burst":
        return dmg(cantrip_damage_count(aid, c_level, 1), 8, "elemental")
    if aid == "chromatic_orb":
        return dmg(2 + rank, 8, "elemental")
    if aid in C2_ATTACKS:
        base_n, die, kind, _melee = C2_ATTACKS[aid]
        n = (base_n + rank - 1) if ability.slot_level else cantrip_damage_count(aid, c_level, base_n)
        return dmg(n, die, kind)
    if aid == "guiding_bolt":
        return dmg(3 + rank, 6, "radiant")
    if aid == "scorching_ray":
        rays = rank + 1
        return dmg(2, 6, "fire", formula_override=f"2d6 × {rays} rays")
    if aid == "acid_arrow":
        return dmg(rank + 2, 4, "acid")
    if aid == "spiritual_weapon":
        return dmg(max(1, rank - 1), 8, "force", mod=spell_mod)
    if aid == "flame_blade_attack":
        source = caster.spell_modifiers.get("flame_blade", {})
        eff_rank = int(source.get("effective_rank", 2))
        kind = str(source.get("damage_type", "fire")).lower()
        return dmg(1 + eff_rank, 6, kind)
    if aid in {"vampiric_touch", "vampiric_touch_strike"}:
        return dmg(3 + max(0, rank - 3), 6, "necrotic")
    if aid == "alter_self_strike":
        from srd.focused_spells import natural_profile
        profile = natural_profile(caster)
        if profile:
            return dmg(
                int(profile.get("damage_dice", 1)),
                int(profile.get("damage_die", 6)),
                str(profile.get("damage_type", "slashing")).lower(),
                mod=int(profile.get("damage_modifier", 0)),
            )

    # --- Auto-hit Force darts ---
    if aid == "magic_missile":
        darts = 2 + rank
        if caster.magic_missile_split:
            return dmg(1, 4, "force", mod=1, formula_override=f"1d4+1 / dart ({darts} total)")
        return dmg(darts, 4, "force", mod=darts, formula_override=f"{darts}×(1d4+1)")
    if ability.resource == "wand_charges":
        darts = ability.resource_cost + 2
        if caster.magic_missile_split:
            return dmg(1, 4, "force", mod=1, formula_override=f"1d4+1 / dart ({darts} total)")
        return dmg(darts, 4, "force", mod=darts, formula_override=f"{darts}×(1d4+1)")

    # --- Saving-throw single-target & area damage spells ---
    if aid == "sacred_flame":
        from srd.c5_l6_12_classes import blessed_strikes_potent_cantrip_bonus
        return dmg(
            cantrip_damage_count(aid, c_level, 1),
            8,
            "radiant",
            mod=blessed_strikes_potent_cantrip_bonus(caster, aid),
            half_on_save=False,
        )
    if aid == "vicious_mockery":
        return dmg(cantrip_damage_count(aid, c_level, 1), 4, "psychic", half_on_save=False)
    if aid == "dissonant_whispers":
        return dmg(2 + rank, 6, "psychic", half_on_save=True)
    if aid == "inflict_wounds":
        return dmg(rank + 1, 10, "necrotic", half_on_save=True)
    if aid == "acid_splash":
        return dmg(cantrip_damage_count(aid, c_level, 1), 6, "acid", half_on_save=False)
    if aid == "burning_hands":
        return dmg(2 + rank, 6, "fire", half_on_save=True)
    if aid == "thunderwave":
        return dmg(1 + rank, 8, "thunder", half_on_save=True)
    if aid == "shatter":
        return dmg(1 + rank, 8, "thunder", half_on_save=True)
    if aid == "fireball":
        return dmg(5 + rank, 6, "fire", half_on_save=True)
    if aid == "lightning_bolt":
        return dmg(5 + rank, 6, "lightning", half_on_save=True)
    if aid in {"call_lightning", "call_lightning_bolt"}:
        return dmg(max(3, rank), 10, "lightning", half_on_save=True)
    if aid in {"moonbeam", "move_moonbeam"}:
        return dmg(max(2, rank), 10, "radiant", half_on_save=True)
    if aid in {"flaming_sphere", "move_flaming_sphere"}:
        return dmg(max(2, rank), 6, "fire", half_on_save=True)
    if aid == "spirit_guardians":
        return dmg(max(3, rank), 8, "radiant", half_on_save=True)
    if aid == "exhale_dragon_breath":
        breath = next((e for e in active_sources(caster) if e.get("spell") == "dragons_breath"), None)
        slot = int(breath.get("slot", 2)) if breath else 2
        kind = str(breath.get("damage_type", "fire")).lower() if breath else "fire"
        return dmg(slot + 1, 6, kind, half_on_save=True)
    if aid == "divine_spark_harm":
        return dmg(divine_spark_dice_count(c_level), 8, "radiant", mod=ability_modifier(caster.wisdom), half_on_save=True)
    if aid == "divine_spark_necrotic":
        return dmg(divine_spark_dice_count(c_level), 8, "necrotic", mod=ability_modifier(caster.wisdom), half_on_save=True)
    if aid == "breath_weapon":
        from srd.c5_species import dragonborn_breath_damage_type, dragonborn_breath_dice
        return dmg(dragonborn_breath_dice(c_level), 10, dragonborn_breath_damage_type(caster), half_on_save=True)
    if aid == "hellish_rebuke":
        return dmg(1 + rank, 10, "fire", half_on_save=True)
    if aid == "phantasmal_force":
        return dmg(2, 8, "psychic", half_on_save=False)

    # --- Level 3–6 C5 damage spells (SRD 5.2) ---
    if aid == "conjure_animals":
        return dmg(3 + max(0, rank - 3), 10, "slashing", half_on_save=False)
    if aid == "wind_wall":
        return dmg(4, 8, "bludgeoning", half_on_save=True)
    if aid == "blight":
        return dmg(8 + max(0, rank - 4), 8, "necrotic", half_on_save=True)
    if aid == "ice_storm":
        b_dice = 2 + max(0, rank - 4)
        parts = [(b_dice, b_dice * 8, "bludgeoning"), (4, 24, "cold")]
        adj_min, adj_max = _apply_damage_bounds(target, parts, attacker=caster, units=units_all, session=session)
        return {
            "damage_formula": f"{b_dice}d8 bludg + 4d6 cold",
            "damage_type": "cold",
            "damage_min": adj_min,
            "damage_max": adj_max,
            "damage_trait": damage_trait_for(target, "cold", attacker=caster, units=units_all, session=session),
            "save_half_on_success": True,
        }
    if aid == "vitriolic_sphere":
        return dmg(10 + 2 * max(0, rank - 4), 4, "acid", half_on_save=True)
    if aid == "wall_of_fire":
        return dmg(5 + max(0, rank - 4), 8, "fire", half_on_save=True)
    if aid == "phantasmal_killer":
        return dmg(4 + max(0, rank - 4), 10, "psychic", half_on_save=True)
    if aid == "guardian_of_faith":
        return dmg(0, 1, "radiant", mod=20, half_on_save=True, formula_override="20 radiant")
    if aid == "cone_of_cold":
        return dmg(8 + max(0, rank - 5), 8, "cold", half_on_save=True)
    if aid == "flame_strike":
        f_dice = 5 + max(0, rank - 5)
        parts = [(f_dice, f_dice * 6, "fire"), (5, 30, "radiant")]
        adj_min, adj_max = _apply_damage_bounds(target, parts, attacker=caster, units=units_all, session=session)
        return {
            "damage_formula": f"{f_dice}d6 fire + 5d6 radiant",
            "damage_type": "fire",
            "damage_min": adj_min,
            "damage_max": adj_max,
            "damage_trait": damage_trait_for(target, "fire", attacker=caster, units=units_all, session=session),
            "save_half_on_success": True,
        }
    if aid == "cloudkill":
        return dmg(5 + max(0, rank - 5), 8, "poison", half_on_save=True)
    if aid == "insect_plague":
        return dmg(4 + max(0, rank - 5), 10, "piercing", half_on_save=True)
    if aid == "blade_barrier":
        return dmg(6, 10, "force", half_on_save=True)
    if aid == "chain_lightning":
        return dmg(10, 8, "lightning", half_on_save=True)
    if aid == "circle_of_death":
        return dmg(8 + 2 * max(0, rank - 6), 8, "necrotic", half_on_save=True)
    if aid == "disintegrate":
        extra_dice = 3 * max(0, rank - 6)
        return dmg(10 + extra_dice, 6, "force", mod=40, half_on_save=False)
    if aid == "harm":
        return dmg(14, 6, "necrotic", half_on_save=True)
    if aid in {"sunbeam", "sunbeam_bolt"}:
        return dmg(6, 8, "radiant", half_on_save=True)
    if aid in {"freezing_sphere", "freezing_sphere_hurl"}:
        return dmg(10 + max(0, rank - 6), 6, "cold", half_on_save=True)
    if aid == "wall_of_thorns":
        return dmg(7 + max(0, rank - 6), 8, "piercing", half_on_save=True)

    # --- Level 7–9 Tier-4 Spells & Features (SRD 5.2) ---
    if aid == "quivering_palm_end":
        return dmg(10, 12, "force", half_on_save=True)
    if aid == "finger_of_death":
        return dmg(7, 8, "necrotic", mod=30, half_on_save=True)
    if aid == "fire_storm":
        return dmg(7, 10, "fire", half_on_save=True)
    if aid == "befuddlement":
        return dmg(10, 12, "psychic", half_on_save=True)
    if aid == "sunburst":
        return dmg(12, 6, "radiant", half_on_save=True)
    if aid == "weird":
        return dmg(10, 10, "psychic", half_on_save=True)
    if aid == "power_word_kill":
        if target.hp <= 100:
            return dmg(0, 1, "psychic", mod=target.hp, half_on_save=False, formula_override="Slay (≤100 HP)")
        return dmg(12, 12, "psychic", half_on_save=False)
    if aid == "meteor_swarm":
        parts = [(20, 120, "fire"), (20, 120, "bludgeoning")]
        adj_min, adj_max = _apply_damage_bounds(target, parts, attacker=caster, units=units_all, session=session)
        return {
            "damage_formula": "20d6 fire + 20d6 bludg",
            "damage_type": "fire",
            "damage_min": adj_min,
            "damage_max": adj_max,
            "damage_trait": damage_trait_for(target, "fire", attacker=caster, units=units_all, session=session),
            "save_half_on_success": True,
        }
    if aid == "power_word_heal":
        missing = max(0, target.hp_max - max(0, target.hp))
        return heal(0, 1, mod=missing, formula_override=f"Full HP (+{missing}) + Cleanse")
    if aid == "mass_heal":
        return heal(0, 1, mod=700, formula_override="Up to 700 HP (party)")

    # --- Healing abilities ---
    from srd.feature_rules import disciple_healing

    if aid == "mass_cure_wounds":
        return heal(5 + max(0, rank - 5), 8, mod=spell_mod + disciple_healing(caster, ability))
    if aid == "heal":
        flat = 70 + 10 * max(0, rank - 6) + disciple_healing(caster, ability)
        return heal(0, 1, mod=flat, formula_override=f"{flat} HP")
    if aid == "wholeness_of_body":
        from srd.c5_monk import martial_arts_die
        return heal(1, martial_arts_die(c_level), mod=ability_modifier(caster.wisdom))

    if aid == "cure_wounds":
        return heal(2 * rank, 8, mod=spell_mod + disciple_healing(caster, ability))
    if aid == "healing_word":
        return heal(2 * rank, 4, mod=spell_mod + disciple_healing(caster, ability))
    if aid == "mass_healing_word":
        return heal(max(1, rank - 1), 4, mod=spell_mod + disciple_healing(caster, ability))
    if aid == "potion_healing":
        return heal(2, 4, mod=2)
    if aid == "divine_spark_heal":
        return heal(divine_spark_dice_count(c_level), 8, mod=ability_modifier(caster.wisdom))
    if aid == "second_wind":
        return heal(1, 10, mod=c_level)
    if aid == "lands_aid":
        from srd.wave_d2 import lands_aid_dice
        return heal(lands_aid_dice(c_level), 6, mod=0)
    if aid == "lay_on_hands":
        pool = int(caster.feature_uses.get("lay_on_hands", 0))
        if pool > 0:
            missing = max(0, target.hp_max - target.hp)
            amount = min(pool, missing) if missing > 0 else pool
            return heal(0, 1, mod=amount, formula_override=f"up to {pool} HP")

    return {}


def _save_preview_for(
    session,
    caster: Unit,
    ability: AbilityDef,
    target: Unit,
) -> tuple[int | None, str | None, int | None, bool]:
    """Return (save_dc, save_ability, save_fail_chance, ignore_cover)."""
    if not ability.save_ability:
        return None, None, None, False
    save_ab = ability.save_ability
    dc = unit_spell_save_dc(caster, ability.id)
    if ability.id == "exhale_dragon_breath":
        breath = next((e for e in active_sources(caster) if e.get("spell") == "dragons_breath"), None)
        if breath and "dc" in breath:
            dc = int(breath["dc"])
    elif ability.id == "breath_weapon":
        from srd.c5_species import dragonborn_breath_dc
        dc = dragonborn_breath_dc(caster)
    elif ability.id == "intimidating_presence":
        dc = 8 + ability_modifier(caster.strength) + caster.proficiency_bonus
    elif ability.id == "quivering_palm_end":
        from srd.c5_monk import focus_save_dc
        dc = focus_save_dc(caster)
    ignore_cover = ability.id == "sacred_flame"
    score_attr = _ABILITY_SCORE_ATTR.get(save_ab, "dexterity")
    score = getattr(target, score_attr, 10)
    adv = (save_ab == "DEX" and is_dodging(target)) or (
        ability.id == "dominate_monster" and target.controller != caster.controller
    )
    from srd.w4_wards import effective_creature_type
    ctype = effective_creature_type(target)
    disadv = (
        (ability.id == "shatter" and ctype == "construct")
        or (ability.id == "sunburst" and ctype in {"undead", "ooze"})
    )
    preview = estimated_save_fail_chance(
        score=score,
        dc=dc,
        ability=save_ab,
        advantage=adv,
        disadvantage=disadv,
        target=target,
        condition=_SAVE_CONDITION.get(ability.id),
        source=caster,
        units=session.units.values(),
        ignore_cover=ignore_cover,
        botanical_context=session.botanical_context,
    )
    return dc, save_ab, preview.fail_chance, ignore_cover


def ability_target_preview(
    session,
    caster: Unit,
    ability: AbilityDef,
    target: Unit,
    *,
    selected: bool = False,
    is_area_occupant: bool = False,
) -> AttackableUnit:
    """Build a full XCOM-style AttackableUnit preview for any targeted or area ability."""
    units = list(session.units.values())
    save_dc, save_ab, save_fail, ignore_save_cover = _save_preview_for(session, caster, ability, target)
    gb_adv = target.guiding_bolt_advantage_sides > 0
    bless_est = 2 if "blessed" in caster.conditions else 0

    is_auto_hit = ability.id == "magic_missile" or ability.resource == "wand_charges"
    is_spell_atk = (
        not is_area_occupant
        and not is_auto_hit
        and (
            is_ranged_ability(ability)
            or ability.id in {"shocking_grasp", "chill_touch", "spiritual_weapon", "flame_blade_attack", "vampiric_touch", "vampiric_touch_strike", "chromatic_orb"}
        )
    )
    is_melee_spell_atk = ability.id in {
        "shocking_grasp",
        "chill_touch",
        "spiritual_weapon",
        "flame_blade_attack",
        "vampiric_touch",
        "vampiric_touch_strike",
    }
    # SRD 5.2 Cover applies to attack rolls and DEX saving throws (not Sacred Flame, auto-hit, buffs/heals, or non-DEX saves).
    cover_relevant = (is_spell_atk or ability.id == "alter_self_strike") or (
        save_ab == "DEX" and not ignore_save_cover
    )
    cover_deg, cov_bonus = _cover_info(
        caster,
        target,
        units,
        botanical_context=session.botanical_context,
        ignore_cover=not cover_relevant,
    )
    target_ac = effective_ac(target) + cov_bonus

    chance = 0
    adv = False
    disadv = False
    bonus = 0

    if is_auto_hit:
        chance = 100
        bonus = 0
    elif ability.id in {"martial_arts_strike", "flurry_of_blows"}:
        from game_botanical_support_actions import AttackPreviewProfile
        from srd.c5_monk import monk_unarmed_profile

        profile = monk_unarmed_profile(caster, target)
        roll = attack_roll_preview(
            caster,
            target,
            units,
            preview=AttackPreviewProfile(attack_bonus=int(profile["attack_bonus"]), attack_kind="melee"),
            advantage=gb_adv,
            extra_bonus=bless_est,
            attack_kind="melee",
            botanical_context=session.botanical_context,
        )
        chance = roll.hit_chance
        adv = roll.advantage
        disadv = roll.disadvantage
        bonus = roll.effective_attack_bonus
    elif ability.id == "alter_self_strike":
        from game_botanical_support_actions import AttackPreviewProfile
        from srd.focused_spells import natural_profile

        profile = natural_profile(caster)
        if profile:
            atk_preview = AttackPreviewProfile(
                attack_bonus=profile["attack_bonus"],
                attack_kind=profile["attack_kind"],
                weapon_properties=tuple(profile["weapon_properties"]),
            )
            roll = attack_roll_preview(
                caster,
                target,
                units,
                preview=atk_preview,
                advantage=gb_adv,
                extra_bonus=bless_est,
                botanical_context=session.botanical_context,
            )
            chance = roll.hit_chance
            adv = roll.advantage
            disadv = roll.disadvantage
            bonus = roll.effective_attack_bonus
    elif is_spell_atk:
        from game_botanical_support_actions import AttackPreviewProfile
        from srd.metamagic import sorcerer_spell

        spell_bonus = unit_spell_attack_bonus(caster, ability.id)
        innate_adv = "innate_sorcery" in caster.conditions and sorcerer_spell(caster, ability.id)
        dark = set(target.occupied_cells()).issubset(caster.unlit_cells)
        atk_kind = "melee" if is_melee_spell_atk else "ranged_spell"
        roll = attack_roll_preview(
            caster,
            target,
            units,
            preview=AttackPreviewProfile(attack_bonus=spell_bonus, attack_kind=atk_kind),
            advantage=gb_adv or innate_adv,
            extra_bonus=bless_est,
            attack_kind=atk_kind,
            extra_disadvantage=dark or "vicious_mockery" in caster.conditions,
            botanical_context=session.botanical_context,
        )
        chance = roll.hit_chance
        adv = roll.advantage
        disadv = roll.disadvantage
        bonus = roll.effective_attack_bonus
    else:
        bonus = caster.attack_bonus if not is_area_occupant else 0

    spec = _spell_damage_or_heal_spec(session, caster, ability, target)

    return AttackableUnit(
        unit_id=target.id,
        hit_chance=chance,
        attack_bonus=bonus,
        target_ac=target_ac,
        attack_name=ability.label,
        advantage=adv,
        disadvantage=disadv,
        selected=selected,
        save_dc=save_dc,
        save_ability=save_ab,
        save_fail_chance=save_fail,
        save_half_on_success=bool(spec.get("save_half_on_success", False)),
        cover_degree=cover_deg,
        cover_bonus=cov_bonus,
        damage_formula=str(spec.get("damage_formula", "")),
        damage_type=str(spec.get("damage_type", "")),
        damage_min=spec.get("damage_min"),  # type: ignore[arg-type]
        damage_max=spec.get("damage_max"),  # type: ignore[arg-type]
        heal_formula=str(spec.get("heal_formula", "")),
        heal_min=spec.get("heal_min"),  # type: ignore[arg-type]
        heal_max=spec.get("heal_max"),  # type: ignore[arg-type]
        damage_trait=spec.get("damage_trait", "none"),  # type: ignore[arg-type]
    )
