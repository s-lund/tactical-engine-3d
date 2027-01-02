"""Level 2 class spell lists and features. Classes in rules/SRD_CC_v5.2.pdf.

Full casters gain 2nd-level slots at class level 3. Paladin/Ranger at 5.
L2 spells are granted on the bar at class_level >= 2.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

# Classes → [Class] Level 2 spell lists, rules/SRD_CC_v5.2.pdf.
CLASS_L2_SPELLS: dict[str, tuple[str, ...]] = {
    "wizard": (
        "acid_arrow",
        "alter_self",
        "arcane_lock",
        "arcanists_magic_aura",
        "augury",
        "blindness_deafness",
        "blur",
        "continual_flame",
        "darkness",
        "darkvision",
        "detect_thoughts",
        "dragons_breath",
        "enhance_ability",
        "enlarge_reduce",
        "flaming_sphere",
        "gentle_repose",
        "gust_of_wind",
        "hold_person",
        "invisibility",
        "knock",
        "levitate",
        "locate_object",
        "magic_mouth",
        "magic_weapon",
        "mind_spike",
        "mirror_image",
        "misty_step",
        "ray_of_enfeeblement",
        "rope_trick",
        "scorching_ray",
        "see_invisibility",
        "shatter",
        "spider_climb",
        "suggestion",
        "web",
    ),
    "cleric": (
        "aid",
        "augury",
        "blindness_deafness",
        "calm_emotions",
        "continual_flame",
        "enhance_ability",
        "find_traps",
        "gentle_repose",
        "hold_person",
        "lesser_restoration",
        "locate_object",
        "prayer_of_healing",
        "protection_from_poison",
        "silence",
        "spiritual_weapon",
        "warding_bond",
        "zone_of_truth",
    ),
    "bard": (
        "aid",
        "animal_messenger",
        "blindness_deafness",
        "calm_emotions",
        "detect_thoughts",
        "enhance_ability",
        "enlarge_reduce",
        "enthrall",
        "heat_metal",
        "hold_person",
        "invisibility",
        "knock",
        "lesser_restoration",
        "locate_animals_or_plants",
        "locate_object",
        "magic_mouth",
        "mirror_image",
        "see_invisibility",
        "shatter",
        "silence",
        "suggestion",
        "zone_of_truth",
    ),
    "sorcerer": (
        "alter_self",
        "blindness_deafness",
        "blur",
        "darkness",
        "darkvision",
        "detect_thoughts",
        "dragons_breath",
        "enhance_ability",
        "enlarge_reduce",
        "flame_blade",
        "flaming_sphere",
        "gust_of_wind",
        "hold_person",
        "invisibility",
        "knock",
        "levitate",
        "magic_weapon",
        "mirror_image",
        "misty_step",
        "scorching_ray",
        "see_invisibility",
        "shatter",
        "spider_climb",
        "suggestion",
        "web",
    ),
    "druid": (
        "aid",
        "animal_messenger",
        "augury",
        "barkskin",
        "continual_flame",
        "darkvision",
        "enhance_ability",
        "enlarge_reduce",
        "find_traps",
        "flame_blade",
        "flaming_sphere",
        "gust_of_wind",
        "heat_metal",
        "hold_person",
        "lesser_restoration",
        "locate_animals_or_plants",
        "locate_object",
        "moonbeam",
        "pass_without_trace",
        "protection_from_poison",
        "spike_growth",
    ),
    "paladin": (
        "aid",
        "find_steed",
        "gentle_repose",
        "lesser_restoration",
        "locate_object",
        "magic_weapon",
        "prayer_of_healing",
        "protection_from_poison",
        "shining_smite",
        "warding_bond",
        "zone_of_truth",
    ),
    "ranger": (
        "aid",
        "animal_messenger",
        "barkskin",
        "darkvision",
        "enhance_ability",
        "find_traps",
        "gust_of_wind",
        "lesser_restoration",
        "locate_animals_or_plants",
        "locate_object",
        "magic_weapon",
        "pass_without_trace",
        "protection_from_poison",
        "silence",
        "spike_growth",
    ),
}

FULL_CASTERS = frozenset(
    {"wizard", "cleric", "bard", "sorcerer", "druid"}
)

# Spells this slice actually resolves. Others stay on the bar disabled.
RESOLVE_L2_SPELLS = frozenset(
    {
        "misty_step",
        "scorching_ray",
        "acid_arrow",
        "hold_person",
        "blur",
        "magic_weapon",
        "barkskin",
        "flame_blade",
        "aid",
        "lesser_restoration",
        "shining_smite",
        "mind_spike",
        "ray_of_enfeeblement",
        "spiritual_weapon",
    }
)

# Class features granted at class_level >= 2 (plus existing action_surge /
# cunning_action). Hide is a dedicated Bonus button (`cunning_hide`), not this stub.
# Unwired skill features stay HUD-disabled.
CLASS_L2_FEATURES: dict[str, tuple[str, ...]] = {
    "fighter": ("tactical_mind",),
    "rogue": ("cunning_action_disengage",),
    "cleric": ("divine_spark_heal", "divine_spark_harm", "turn_undead"),
    "wizard": ("scholar",),
    "bard": ("expertise", "jack_of_all_trades"),
    "sorcerer": (
        "font_convert_slot",
        "font_create_slot",
        "metamagic_empowered",
        "metamagic_quickened",
    ),
    "paladin": ("divine_smite",),
    "druid": ("wild_shape", "wild_shape_end", "wild_companion"),
    "ranger": ("deft_explorer",),
}


def second_level_slots(level: int, kit: str) -> int:
    """Spell slots column 2 from class Features tables, rules/SRD_CC_v5.2.pdf."""
    if kit in {"paladin", "ranger"}:
        if level >= 7:
            return 3
        return 2 if level >= 5 else 0
    if kit not in FULL_CASTERS:
        return 0
    if level >= 4:
        return 3
    if level >= 3:
        return 2
    return 0


def unique_l2_spell_ids() -> tuple[str, ...]:
    seen: list[str] = []
    for names in CLASS_L2_SPELLS.values():
        for spell_id in names:
            if spell_id not in seen:
                seen.append(spell_id)
    return tuple(seen)
