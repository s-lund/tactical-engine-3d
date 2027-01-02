"""Saving throws. SRD 5.2 Playing the Game → D20 Tests; Spells → Saving Throws.

Spell save DC = 8 + spellcasting ability modifier + Proficiency Bonus.
Never vs Armor Class. Natural 20/1 auto-hit/miss is Attack Rolls only.
"""

from __future__ import annotations

from dataclasses import dataclass

from srd.dice import Dice, ability_modifier


@dataclass(frozen=True, slots=True)
class SaveResult:
    d20: int
    d20_other: int | None
    modifier: int
    extra: int
    total: int
    dc: int
    success: bool
    ability: str
    advantage: bool
    disadvantage: bool


def spell_save_dc(proficiency_bonus: int, spellcasting_modifier: int) -> int:
    """Spells → Saving Throws, rules/SRD_CC_v5.2.pdf."""
    return 8 + spellcasting_modifier + proficiency_bonus


@dataclass(frozen=True, slots=True)
class SaveFailPreview:
    """Presentation-only estimate of a target's saving throw failure chance."""

    fail_chance: int
    target_advantage: bool
    target_disadvantage: bool
    automatic_failure: bool
    modifier: int
    extra_bonus: int


def estimated_save_fail_chance(
    *,
    score: int,
    dc: int,
    ability: str,
    advantage: bool = False,
    disadvantage: bool = False,
    target=None,
    condition: str | None = None,
    source=None,
    units=(),
    ignore_cover: bool = False,
    metamagic_allowed: bool = True,
    botanical_context=None,
    effect_cover: str | None = None,
) -> SaveFailPreview:
    """Estimate the integer percentage (0-100) that a target fails a saving throw.

    Mirrors resolve_save (SRD 5.2 Playing the Game -> D20 Tests; Spells ->
    Saving Throws, rules/SRD_CC_v5.2.pdf) without mutating RNG or game state.
    Natural 1/20 do not auto-fail/auto-succeed on saving throws.
    """
    automatic_failure = False
    extra = 0
    from srd.metamagic import save_context
    metamagic = save_context(target, source) if metamagic_allowed else {}
    if metamagic.get("modifier") == "careful":
        return SaveFailPreview(0, False, False, False, ability_modifier(score), 0)
    disadvantage |= metamagic.get("modifier") == "heightened"
    if target is not None:
        from srd.barbarian import incapacitated, raging
        conditions = set(target.conditions)
        advantage |= ability == "STR" and raging(target)
        advantage |= (
            ability == "DEX"
            and target.class_kit == "barbarian"
            and target.class_level >= 2
            and not incapacitated(target)
        )
        advantage |= ability in target.save_advantages or (
            condition is not None and condition in target.save_advantages
        )
        from srd.c5_species import species_save_advantage
        from srd.c5_warlock import has_invocation
        advantage |= species_save_advantage(target, ability, condition)
        advantage |= condition == "concentration" and has_invocation(target, "eldritch_mind")
        # Monsters -> Berserker, Bloodied Frenzy (p. 260, rules/SRD_CC_v5.2.pdf).
        from srd.creatures_vasan import bloodied_frenzy_active
        advantage |= bloodied_frenzy_active(target)
        disadvantage |= ability == "DEX" and "restrained" in conditions
        from srd.w7_equipment import unit_untrained_armor
        disadvantage |= ability in {"STR", "DEX"} and unit_untrained_armor(target)
        disadvantage |= ability == "STR" and "enfeebled" in conditions
        advantage |= ability == "STR" and "enlarged" in conditions
        disadvantage |= ability == "STR" and "reduced" in conditions
        if "warding_bond" in conditions:
            extra += 1
        if "blessed" in conditions:
            extra += 2
        if "bane" in conditions:
            extra -= 2
        advantage |= ability == "DEX" and "hasted" in conditions
        if ability == "DEX" and "slowed" in conditions:
            extra -= 2
        advantage |= ability == "WIS" and "beacon_of_hope" in conditions
        if (
            "bestow_curse" in conditions
            and (target.spell_modifiers.get("bestow_curse") or {}).get("ability") == ability
        ):
            disadvantage = True
        if (
            "contagion" in conditions
            and (target.spell_modifiers.get("contagion") or {}).get("ability") == ability
        ):
            disadvantage = True
        if ability == "DEX" and "irresistible_dance" in conditions:
            disadvantage = True
        if target.feature_uses.get("raise_dead_penalty", 0) > 0:
            extra -= target.feature_uses["raise_dead_penalty"]
        if units:
            from srd.c5_l6_12_classes import (
                aura_grants_charmed_immunity,
                aura_grants_frightened_immunity,
                aura_of_protection_bonus,
            )
            extra += aura_of_protection_bonus(target, units)
            if condition == "charmed" and aura_grants_charmed_immunity(target, units):
                return SaveFailPreview(0, False, False, False, ability_modifier(score), extra)
            if condition == "frightened" and aura_grants_frightened_immunity(target, units):
                return SaveFailPreview(0, False, False, False, ability_modifier(score), extra)
        automatic_failure = ability in {"STR", "DEX"} and bool(
            conditions & {"paralyzed", "unconscious", "stunned", "petrified"}
        )
        advantage |= condition == "poisoned" and (
            "protection_from_poison" in conditions or "ci_antitoxin_tonic" in conditions
        )
        from srd.status import protected_condition
        advantage |= protected_condition(target, source, condition)
        # Tier-4 save modifiers: Foresight (L9), Holy Ward (Paladin L20), Staggering Blow (Barbarian L13),
        # Holy Aura (L8 p. 141), Mind Blank Charmed immunity (L8 p. 149), Resurrection caster tax (L7 p. 158).
        from srd.c5_tier4 import holy_ward_save_advantage, tier4_meta
        from srd.spells_l7_l9 import is_protected_by_holy_aura
        if condition == "charmed" and "mind_blank" in conditions:
            return SaveFailPreview(0, False, False, False, ability_modifier(score), extra)
        advantage |= "foresight" in conditions
        advantage |= holy_ward_save_advantage(target, source, units)
        if units:
            advantage |= is_protected_by_holy_aura(target, units)[0]
        if "resurrection_taxed" in conditions:
            disadvantage = True
        if tier4_meta(target).get("staggering_blow"):
            disadvantage = True
        from srd.magic_items import unit_magic_meta
        mmeta = unit_magic_meta(target)
        extra += int(mmeta.get("save_bonus", 0))
        if source is not None and mmeta.get("spell_save_advantage"):
            advantage = True
        if mmeta.get("magic_freedom") and condition in {"paralyzed", "restrained"}:
            return SaveFailPreview(0, False, False, False, ability_modifier(score), extra)

    modifier = ability_modifier(score)
    from srd.monsters_v5 import block_for
    from srd.creatures_dragon_mountain import DRAGON_MOUNTAIN_BY_ID
    from srd.creatures_western_wilds import WESTERN_WILDS_BY_ID, has_hobgoblin_aura_of_authority
    from srd.creatures_southern_frontier import SOUTHERN_FRONTIER_BY_ID
    from srd.creatures_greywoods_shire import GREYWOODS_SHIRE_BY_ID
    from srd.creatures_northeast_wilds import NORTHEAST_WILDS_BY_ID
    from srd.creatures_castle_intrigue import CASTLE_INTRIGUE_BY_ID
    block = block_for(target) if target is not None else None
    dm_block = DRAGON_MOUNTAIN_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    ww_block = WESTERN_WILDS_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    sf_block = SOUTHERN_FRONTIER_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    gw_block = GREYWOODS_SHIRE_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    nw_block = NORTHEAST_WILDS_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    ci_block = CASTLE_INTRIGUE_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    save_block = block or dm_block or ww_block or sf_block or gw_block or nw_block or ci_block
    if save_block is not None and ability in save_block.saves:
        modifier = save_block.saves[ability]
    elif target is not None:
        from srd.classes import CLASS_SAVE_PROFICIENCIES, kit_of_kind
        from srd.c5_tier4 import tier4_extra_save_proficiencies
        kit = kit_of_kind(target.kind, target.class_kit)
        if ability in CLASS_SAVE_PROFICIENCIES.get(kit, ()) or ability in tier4_extra_save_proficiencies(target):
            modifier += target.proficiency_bonus
    if ((dm_block is not None and getattr(dm_block, "magic_resistance", False))
            or (ww_block is not None and getattr(ww_block, "magic_resistance", False))
            or (nw_block is not None and getattr(nw_block, "magic_resistance", False))
            or (ci_block is not None and getattr(ci_block, "magic_resistance", False))) and source is not None:
        advantage = True
    if target is not None and units and has_hobgoblin_aura_of_authority(target, units):
        advantage = True

    if ability == "DEX" and target is not None and not ignore_cover and effect_cover is not None:
        from srd.c5_tier4 import tier4_half_cover_bonus
        extra += max({"none": 0, "half": 2, "three_quarters": 5, "total": 0}.get(effect_cover, 0), tier4_half_cover_bonus(target, units))
    elif ability == "DEX" and source is not None and target is not None and not ignore_cover:
        from los import cover_bonus
        from srd.c5_tier4 import tier4_half_cover_bonus
        extra += max(cover_bonus(source, target, units, botanical_context=botanical_context), tier4_half_cover_bonus(target, units))

    effective_advantage = advantage and not disadvantage
    effective_disadvantage = disadvantage and not advantage

    if automatic_failure:
        return SaveFailPreview(100, False, False, True, modifier, extra)

    total_mod = modifier + extra
    if not effective_advantage and not effective_disadvantage:
        fails = sum(1 for face in range(1, 21) if face + total_mod < dc)
        fail_pct = fails * 5
    else:
        fails = 0
        for first in range(1, 21):
            for second in range(1, 21):
                face = max(first, second) if effective_advantage else min(first, second)
                if face + total_mod < dc:
                    fails += 1
        fail_pct = round(fails * 100 / 400)

    return SaveFailPreview(
        fail_chance=fail_pct,
        target_advantage=effective_advantage,
        target_disadvantage=effective_disadvantage,
        automatic_failure=False,
        modifier=modifier,
        extra_bonus=extra,
    )


def resolve_save(
    dice: Dice,
    *,
    score: int,
    dc: int,
    ability: str,
    extra: int = 0,
    advantage: bool = False,
    disadvantage: bool = False,
    target=None,
    condition: str | None = None,
    source=None,
    units=(),
    ignore_cover: bool = False,
    metamagic_allowed: bool = True,
    botanical_context=None,
    effect_cover: str | None = None,
) -> SaveResult:
    automatic_failure = False
    from srd.metamagic import save_context
    metamagic = save_context(target, source) if metamagic_allowed else {}
    if metamagic.get('modifier') == 'careful':
        return SaveResult(0, None, 0, 0, dc, dc, True, ability, False, False)
    disadvantage |= metamagic.get('modifier') == 'heightened'
    if target is not None:
        from srd.barbarian import incapacitated, raging
        conditions = set(target.conditions)
        advantage |= ability == 'STR' and raging(target)
        advantage |= (ability == 'DEX' and target.class_kit == 'barbarian'
                      and target.class_level >= 2 and not incapacitated(target))
        advantage |= ability in target.save_advantages or condition is not None and condition in target.save_advantages
        from srd.c5_species import species_save_advantage
        from srd.c5_warlock import has_invocation
        advantage |= species_save_advantage(target, ability, condition)
        advantage |= condition == "concentration" and has_invocation(target, "eldritch_mind")
        # Monsters -> Berserker, Bloodied Frenzy (p. 260, rules/SRD_CC_v5.2.pdf).
        from srd.creatures_vasan import bloodied_frenzy_active
        advantage |= bloodied_frenzy_active(target)
        disadvantage |= ability == "DEX" and "restrained" in conditions
        # Equipment → Armor Training p92/p177: Disadvantage on STR/DEX D20 Tests.
        from srd.w7_equipment import unit_untrained_armor
        disadvantage |= ability in {"STR", "DEX"} and unit_untrained_armor(target)
        # Ray of Enfeeblement p157, rules/SRD_CC_v5.2.pdf: Disadvantage on Strength-based D20 Tests.
        disadvantage |= ability == "STR" and "enfeebled" in conditions
        # Enlarge/Reduce p127, rules/SRD_CC_v5.2.pdf: Adv/Disadv on Strength saving throws.
        advantage |= ability == "STR" and "enlarged" in conditions
        disadvantage |= ability == "STR" and "reduced" in conditions
        # Warding Bond p173, rules/SRD_CC_v5.2.pdf: +1 bonus to saving throws.
        if "warding_bond" in conditions:
            extra += 1
        # Bane p109, rules/SRD_CC_v5.2.pdf: subtract 1d4 from saving throws.
        if "bane" in conditions:
            extra -= dice.roll(1, 4)
        # Haste p139, Slow p163, Beacon of Hope p112, Bestow Curse p112, rules/SRD_CC_v5.2.pdf.
        advantage |= ability == "DEX" and "hasted" in conditions
        if ability == "DEX" and "slowed" in conditions:
            extra -= 2
        advantage |= ability == "WIS" and "beacon_of_hope" in conditions
        if "bestow_curse" in conditions and (target.spell_modifiers.get("bestow_curse") or {}).get("ability") == ability:
            disadvantage = True
        automatic_failure = ability in {"STR", "DEX"} and bool(conditions & {"paralyzed", "unconscious", "stunned", "petrified"})
        advantage |= condition == "poisoned" and "protection_from_poison" in conditions
        from srd.status import protected_condition
        advantage |= protected_condition(target, source, condition)
        # Tier-4 save modifiers: Foresight (L9), Holy Ward (Paladin L20), Staggering Blow (Barbarian L13),
        # Holy Aura (L8 p. 141), Mind Blank Charmed immunity (L8 p. 149), Resurrection penalty/tax (L7 p. 158).
        from srd.c5_tier4 import holy_ward_save_advantage, tier4_meta
        from srd.spells_l7_l9 import is_protected_by_holy_aura
        if condition == "charmed" and "mind_blank" in conditions:
            return SaveResult(20, None, ability_modifier(score), extra, 20 + ability_modifier(score) + extra, dc, True, ability, False, False)
        if target.feature_uses.get("raise_dead_penalty", 0) > 0:
            extra -= target.feature_uses["raise_dead_penalty"]
        advantage |= "foresight" in conditions
        advantage |= holy_ward_save_advantage(target, source, units)
        if units:
            advantage |= is_protected_by_holy_aura(target, units)[0]
        if "resurrection_taxed" in conditions:
            disadvantage = True
        if tier4_meta(target).get("staggering_blow"):
            disadvantage = True
        from srd.magic_items import unit_magic_meta
        mmeta = unit_magic_meta(target)
        extra += int(mmeta.get("save_bonus", 0))
        if source is not None and mmeta.get("spell_save_advantage"):
            advantage = True
        if mmeta.get("magic_freedom") and condition in {"paralyzed", "restrained"}:
            return SaveResult(20, None, ability_modifier(score), extra, 20 + ability_modifier(score) + extra, dc, True, ability, False, False)
    from srd.monsters_v5 import block_for  # BM12 and BM20 exact blocks
    from srd.creatures_dragon_mountain import DRAGON_MOUNTAIN_BY_ID
    from srd.creatures_western_wilds import WESTERN_WILDS_BY_ID, has_hobgoblin_aura_of_authority
    from srd.creatures_southern_frontier import SOUTHERN_FRONTIER_BY_ID
    from srd.creatures_greywoods_shire import GREYWOODS_SHIRE_BY_ID
    from srd.creatures_northeast_wilds import NORTHEAST_WILDS_BY_ID
    block = block_for(target) if target is not None else None
    dm_block = DRAGON_MOUNTAIN_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    ww_block = WESTERN_WILDS_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    sf_block = SOUTHERN_FRONTIER_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    gw_block = GREYWOODS_SHIRE_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    nw_block = NORTHEAST_WILDS_BY_ID.get(target.stat_block) if (target is not None and target.stat_block) else None
    if ((dm_block is not None and getattr(dm_block, "magic_resistance", False))
            or (ww_block is not None and getattr(ww_block, "magic_resistance", False))
            or (nw_block is not None and getattr(nw_block, "magic_resistance", False))) and source is not None:
        advantage = True
    if target is not None and units and has_hobgoblin_aura_of_authority(target, units):
        advantage = True
    effective_advantage = advantage and not disadvantage
    effective_disadvantage = disadvantage and not advantage
    other: int | None = None
    if effective_advantage or effective_disadvantage:
        first, second = dice.d20(), dice.d20()
        if effective_advantage:
            face, other = max(first, second), min(first, second)
        else:
            face, other = min(first, second), max(first, second)
    else:
        face = dice.d20()
    if target is not None:
        from srd.c5_species import halfling_luck_reroll
        face, _ = halfling_luck_reroll(target, face, dice)
    modifier = ability_modifier(score)
    save_block = block or dm_block or ww_block or sf_block or gw_block or nw_block
    if save_block is not None and ability in save_block.saves:
        # Exact SRD 5.2 stat block: printed SAVE column.
        modifier = save_block.saves[ability]
    elif target is not None:
        from srd.classes import CLASS_SAVE_PROFICIENCIES, kit_of_kind
        from srd.c5_tier4 import tier4_extra_save_proficiencies
        kit = kit_of_kind(target.kind, target.class_kit)
        if ability in CLASS_SAVE_PROFICIENCIES.get(kit, ()) or ability in tier4_extra_save_proficiencies(target):
            modifier += target.proficiency_bonus
    if effect_cover is not None and effect_cover not in {'none', 'half', 'three_quarters', 'total'}:
        raise ValueError('A save requires actual effect-origin cover.')
    if ability == 'DEX' and target is not None and not ignore_cover and effect_cover is not None:
        from srd.c5_tier4 import tier4_half_cover_bonus
        extra += max({'none': 0, 'half': 2, 'three_quarters': 5, 'total': 0}[effect_cover], tier4_half_cover_bonus(target, units))
    elif ability == 'DEX' and source is not None and target is not None and not ignore_cover:
        from los import cover_bonus
        from srd.c5_tier4 import tier4_half_cover_bonus
        extra += max(cover_bonus(source, target, units, botanical_context=botanical_context), tier4_half_cover_bonus(target, units))
    total = face + modifier + extra
    if target is not None:
        from srd.c5_tier4 import apply_indomitable_might, tier4_meta, update_tier4_meta
        if tier4_meta(target).get("staggering_blow"):
            update_tier4_meta(target, staggering_blow=None)
        if ability == "STR":
            total = apply_indomitable_might(target, total)
    succeeded = metamagic.get('modifier') == 'careful' or not automatic_failure and total >= dc
    if not succeeded and target is not None:
        from srd.creatures_dragon_mountain import consume_legendary_resistance
        used_lr, _ = consume_legendary_resistance(target)
        if used_lr:
            succeeded = True
    result = SaveResult(
        d20=face,
        d20_other=other,
        modifier=modifier,
        extra=extra,
        total=total,
        dc=dc,
        success=succeeded,
        ability=ability,
        advantage=effective_advantage,
        disadvantage=effective_disadvantage,
    )

    from bard_checks import finish_save
    return finish_save(dice, target, result) if target is not None and not automatic_failure else result
