"""Ability and skill checks. SRD 5.2 Playing the Game → D20 Tests.

Difficulty Class (same section): Easy 10, Medium 15, Hard 20.
Skill Proficiencies and Expertise: Playing the Game → Proficiency;
Rules Glossary → Expertise. rules/SRD_CC_v5.2.pdf.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from models import Unit

from srd.dice import Dice, ability_modifier

DC_BY_DIFFICULTY = {"easy": 10, "medium": 15, "hard": 20}

# Playing the Game → Skills table. rules/SRD_CC_v5.2.pdf.
SKILL_ABILITY: dict[str, str] = {
    "acrobatics": "dexterity",
    "animal_handling": "wisdom",
    "arcana": "intelligence",
    "athletics": "strength",
    "deception": "charisma",
    "history": "intelligence",
    "insight": "wisdom",
    "intimidation": "charisma",
    "investigation": "intelligence",
    "medicine": "wisdom",
    "nature": "intelligence",
    "perception": "wisdom",
    "performance": "charisma",
    "persuasion": "charisma",
    "religion": "intelligence",
    "sleight_of_hand": "dexterity",
    "stealth": "dexterity",
    "survival": "wisdom",
}

TOOL_ABILITY: dict[str, str] = {
    "thieves_tools": "dexterity",
    # Equipment → Tools (including separate variants), rules/SRD_CC_v5.2.pdf.
    'alchemists_supplies': 'intelligence', 'brewers_supplies': 'intelligence',
    'calligraphers_supplies': 'dexterity', 'carpenters_tools': 'strength',
    'cartographers_tools': 'wisdom', 'cobblers_tools': 'dexterity',
    'cooks_utensils': 'wisdom', 'glassblowers_tools': 'intelligence',
    'jewelers_tools': 'intelligence', 'leatherworkers_tools': 'dexterity',
    'masons_tools': 'strength', 'painters_supplies': 'wisdom',
    'potters_tools': 'intelligence', 'smiths_tools': 'strength',
    'tinkers_tools': 'dexterity', 'weavers_tools': 'dexterity',
    'woodcarvers_tools': 'dexterity', 'disguise_kit': 'charisma',
    'forgery_kit': 'dexterity', 'herbalism_kit': 'intelligence',
    'navigators_tools': 'wisdom', 'poisoners_kit': 'intelligence',
    **dict.fromkeys(('dice', 'dragonchess', 'playing_cards', 'three_dragon_ante'), 'wisdom'),
    **dict.fromkeys(('bagpipes', 'drum', 'dulcimer', 'flute', 'horn', 'lute',
                     'lyre', 'pan_flute', 'shawm', 'viol'), 'charisma'),
}

KEEN_SENSES_SKILLS: tuple[str, ...] = ("insight", "perception", "survival")

HIDE_DC = 15


@dataclass(frozen=True, slots=True)
class CheckResult:
    d20: int
    d20_low: int | None
    modifier: int
    total: int
    dc: int | None
    opposed_total: int | None
    success: bool
    disadvantage: bool
    advantage: bool = False
    extra_bonus: int = 0
    skill: str = ""


def dc_for(difficulty: str) -> int:
    key = difficulty.strip().lower()
    if key not in DC_BY_DIFFICULTY:
        raise ValueError(f"Unknown difficulty: {difficulty}")
    return DC_BY_DIFFICULTY[key]


def proficiency_bonus_for_level(level: int) -> int:
    """Character Advancement Proficiency Bonus column. rules/SRD_CC_v5.2.pdf."""
    if level >= 17:
        return 6
    if level >= 13:
        return 5
    if level >= 9:
        return 4
    if level >= 5:
        return 3
    return 2


def ability_for(skill_or_tool: str) -> str:
    if skill_or_tool in SKILL_ABILITY:
        return SKILL_ABILITY[skill_or_tool]
    if skill_or_tool in TOOL_ABILITY:
        return TOOL_ABILITY[skill_or_tool]
    raise ValueError(f"Unknown skill or tool: {skill_or_tool}")


def _list_field(actor: Any, name: str) -> list[str]:
    raw = getattr(actor, name, None) or []
    return [str(item) for item in raw]


def actor_proficiency_bonus(actor: Any) -> int:
    pb = getattr(actor, "proficiency_bonus", None)
    if isinstance(pb, int):
        return pb
    level = int(getattr(actor, "class_level", 1) or 1)
    return proficiency_bonus_for_level(level)


def check_bonus(actor: Any, skill_or_tool: str) -> int:
    """Ability modifier plus PB if proficient (doubled with Expertise).

    Playing the Game → Skill Proficiencies / Proficiency Bonus.
    Expertise doubles PB for that skill; PB is multiplied only once.
    """
    ability = ability_for(skill_or_tool)
    score = int(getattr(actor, ability))
    modifier = ability_modifier(score)
    pb = actor_proficiency_bonus(actor)
    skills = _list_field(actor, "skills")
    tools = _list_field(actor, "tools")
    expertise = _list_field(actor, "expertise_skills")
    proficient = skill_or_tool in skills or skill_or_tool in tools
    if skill_or_tool in expertise and proficient:
        total = modifier + (pb * 2)
    elif proficient:
        total = modifier + pb
    # Classes → Bard → Level 2: Jack of All Trades, rules/SRD_CC_v5.2.pdf.
    elif getattr(actor, 'class_kit', getattr(actor, 'class_id', '')) == 'bard' and getattr(actor, 'class_level', 1) >= 2 and skill_or_tool in SKILL_ABILITY:
        total = modifier + pb // 2
    else:
        total = modifier
    # Classes → Druid → Level 1: Primal Order (Magician), rules/SRD_CC_v5.2.pdf p. 42:
    # add Wisdom modifier (minimum +1) to Intelligence (Arcana or Nature) checks.
    if (
        getattr(actor, 'class_kit', getattr(actor, 'class_id', '')) == 'druid'
        and getattr(actor, 'primal_order', '') == 'magician'
        and skill_or_tool in {'arcana', 'nature'}
    ):
        total += max(1, ability_modifier(int(getattr(actor, 'wisdom', 10))))
    if getattr(actor, 'wild_shape_backup', None):
        from srd.wild_shape import active_form
        form = active_form(actor)
        if form is not None:
            total = max(total, dict(form.skills).get(skill_or_tool, total))
    return total


def passive_perception(actor: Any) -> int:
    """Rules Glossary → Passive Perception. 10 + Wisdom (Perception) bonus."""
    return 10 + check_bonus(actor, "perception")


def guidance_d4(actor: Any, skill: str, roster: list[Any], dice: Dice) -> int:
    """Spell Descriptions → Guidance. +1d4 on checks using the chosen skill."""
    actor_id = getattr(actor, "id", None)
    if not actor_id:
        return 0
    for caster in roster:
        if getattr(caster, "concentrating_ability", "") != "guidance":
            continue
        targets = getattr(caster, "concentration_target_ids", None) or []
        if actor_id not in targets:
            continue
        if getattr(caster, "guidance_skill", "") != skill:
            continue
        return dice.roll(1, 4)
    return 0


def resolve_check(
    dice: Dice,
    modifier: int,
    *,
    dc: int,
    disadvantage: bool = False,
    advantage: bool = False,
    extra_bonus: int = 0,
    skill: str = "",
) -> CheckResult:
    first = dice.d20()
    other: int | None = None
    face = first
    has_adv = advantage and not disadvantage
    has_dis = disadvantage and not advantage
    if has_adv or has_dis:
        rolled = dice.d20()
        face = max(first, rolled) if has_adv else min(first, rolled)
        other = min(first, rolled) if has_adv else max(first, rolled)
    total = face + modifier + extra_bonus
    return CheckResult(
        d20=face,
        d20_low=other,
        modifier=modifier + extra_bonus,
        total=total,
        dc=dc,
        opposed_total=None,
        success=total >= dc,
        disadvantage=has_dis,
        advantage=has_adv,
        extra_bonus=extra_bonus,
        skill=skill,
    )


def resolve_ability_check(
    dice: Dice,
    score: int,
    *,
    dc: int,
    disadvantage: bool = False,
    advantage: bool = False,
    extra_bonus: int = 0,
) -> CheckResult:
    return resolve_check(
        dice,
        ability_modifier(score),
        dc=dc,
        disadvantage=disadvantage,
        advantage=advantage,
        extra_bonus=extra_bonus,
    )


def resolve_skill_check(
    dice: Dice,
    actor: Any,
    skill: str,
    *,
    dc: int,
    disadvantage: bool = False,
    advantage: bool = False,
    extra_bonus: int = 0,
    roster: list[Any] | None = None,
    sense: str | None = None,
    interaction_target: Any = None,
    primal_knowledge: bool = False,
) -> CheckResult:
    conditions = set(getattr(actor, "conditions", []))
    from srd.champion import is_champion
    advantage |= skill == 'athletics' and is_champion(actor)
    # Spell Descriptions → Thaumaturgy (Booming Voice), rules/SRD_CC_v5.2.pdf p. 169.
    advantage |= skill == "intimidation" and "thaumaturgy" in conditions
    # Character Species → Goliath → Large Form (p. 86): Advantage on Strength checks.
    advantage |= ability_for(skill) == "strength" and "large_form" in conditions
    advantage |= "foresight" in conditions
    disadvantage |= "resurrection_taxed" in conditions
    # Spell Descriptions → Hex (p. 140): Disadvantage on ability checks with chosen ability.
    _hex_meta = (getattr(actor, "spell_modifiers", None) or {}).get("hexed") or {}
    _ab_code = {"strength": "STR", "dexterity": "DEX", "constitution": "CON", "intelligence": "INT", "wisdom": "WIS", "charisma": "CHA"}.get(ability_for(skill))
    if "hexed" in conditions and _hex_meta.get("ability") == _ab_code:
        disadvantage = True
    disadvantage |= "poisoned" in conditions
    if "frightened" in conditions and roster is not None:
        from srd.status import active_sources
        from srd.hide import observer_can_see, would_have_los
        sources = {e["source"] for e in active_sources(actor) if e["spell"] == "fear"}
        if getattr(actor, "frightened_of", ""):
            sources.add(actor.frightened_of)
        disadvantage |= any(u.id in sources and observer_can_see(actor, u, roster) and would_have_los(actor, u, roster) for u in roster)
    if interaction_target is not None:
        from srd.status import charmed_by
        advantage |= charmed_by(interaction_target, actor) and skill in {"persuasion", "deception", "intimidation", "performance"}
    if (sense == "sight" and "blinded" in conditions or sense == "hearing" and "deafened" in conditions
            or "unconscious" in conditions):
        return CheckResult(0, None, 0, 0, dc, None, False, False, skill=skill)
    guided = 0
    if roster is not None:
        guided = guidance_d4(actor, skill, roster, dice)
    modifier = check_bonus(actor, skill)
    _rd_pen = int((getattr(actor, "feature_uses", None) or {}).get("raise_dead_penalty", 0) or 0)
    if _rd_pen > 0:
        extra_bonus -= _rd_pen
    if isinstance(actor, Unit):
        from srd.magic_items import unit_magic_meta
        mmeta = unit_magic_meta(actor)
        if skill == "stealth" and mmeta.get("stealth_advantage"):
            advantage = True
        if skill == "perception" and mmeta.get("perception_advantage"):
            advantage = True
        sbon = mmeta.get("skill_bonus") or {}
        if skill in sbon:
            extra_bonus += int(sbon[skill])
        if "*" in sbon:
            extra_bonus += int(sbon["*"])
    if isinstance(actor, Unit):
        from srd.barbarian import raging, can_use_primal_knowledge
        if primal_knowledge:
            if not can_use_primal_knowledge(actor, skill):
                raise ValueError('Primal Knowledge requires Rage and an eligible skill.')
            modifier += ability_modifier(actor.strength) - ability_modifier(getattr(actor, ability_for(skill)))
        advantage |= raging(actor) and (ability_for(skill) == 'strength' or primal_knowledge)
    result = resolve_check(
        dice,
        modifier,
        dc=dc,
        disadvantage=disadvantage,
        advantage=advantage,
        extra_bonus=extra_bonus + guided,
        skill=skill,
    )
    if result.d20 == 1:
        from dataclasses import replace as _replace_hl
        from srd.c5_species import halfling_luck_reroll
        rerolled, did_reroll = halfling_luck_reroll(actor, result.d20, dice)
        if did_reroll:
            total = rerolled + result.modifier
            result = _replace_hl(result, d20=rerolled, total=total, success=total >= dc)
    if isinstance(actor, Unit):
        from dataclasses import replace as _replace
        from srd.c5_l6_12_classes import apply_reliable_talent_d20
        from srd.c5_tier4 import apply_indomitable_might
        floored = apply_reliable_talent_d20(actor, result.d20, skill)
        # Glibness p. 136, rules/SRD_CC_v5.2.pdf: replace any Charisma check d20 roll below 15 with 15.
        if "glibness" in conditions and ability_for(skill) == "charisma":
            floored = max(floored, 15)
        if floored != result.d20:
            total = floored + result.modifier
            result = _replace(result, d20=floored, total=total, success=total >= dc)
        if ability_for(skill) == "strength" or primal_knowledge:
            mighty_total = apply_indomitable_might(actor, result.total)
            if mighty_total != result.total:
                result = _replace(result, total=mighty_total, success=mighty_total >= dc)
    from tactical_checks import finish_check
    return finish_check(dice, actor, result)


def resolve_contested_check(
    dice: Dice,
    actor_score: int,
    opposed_score: int,
    *,
    actor_disadvantage: bool = False,
) -> CheckResult:
    """Contested d20 test. Higher total wins; ties go to the opposed side."""
    actor = resolve_ability_check(
        dice, actor_score, dc=0, disadvantage=actor_disadvantage
    )
    opposed_mod = ability_modifier(opposed_score)
    opposed_total = dice.d20() + opposed_mod
    return CheckResult(
        d20=actor.d20,
        d20_low=actor.d20_low,
        modifier=actor.modifier,
        total=actor.total,
        dc=None,
        opposed_total=opposed_total,
        success=actor.total > opposed_total,
        disadvantage=actor_disadvantage,
        advantage=actor.advantage,
        extra_bonus=actor.extra_bonus,
    )


def skill_label(skill: str) -> str:
    return skill.replace("_", " ").title().replace("Of", "of")
