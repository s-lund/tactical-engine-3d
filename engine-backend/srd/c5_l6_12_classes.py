"""Level 6–12 class & subclass combat/tactical rules across all 10 SRD 5.2 classes.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Barbarian / Berserker (pp. 28–30):
  - Level 6: Mindless Rage (p. 30)
  - Level 7: Feral Instinct (p. 29), Instinctive Pounce (p. 29)
  - Level 9: Brutal Strike — Forceful Blow / Hamstring Blow (pp. 29–30)
  - Level 10: Retaliation (p. 30)
  - Level 11: Relentless Rage (p. 30)
- Bard / College of Lore (pp. 31–35):
  - Level 6: Magical Discoveries (p. 35)
  - Level 7: Countercharm (p. 33)
  - Level 10: Magical Secrets (p. 33), Bardic Inspiration d10 (p. 31)
- Cleric / Life Domain (pp. 36–40):
  - Level 6: Blessed Healer (p. 40)
  - Level 7: Blessed Strikes — Divine Strike / Potent Spellcasting (p. 38)
  - Level 10: Divine Intervention (p. 38)
- Druid / Circle of the Land (pp. 41–46):
  - Level 6: Natural Recovery (p. 46)
  - Level 7: Elemental Fury — Potent Spellcasting / Primal Strike (p. 43)
  - Level 10: Nature's Ward (p. 46), Land's Aid 3d6 scaling (p. 46)
- Fighter / Champion (pp. 47–49):
  - Level 7: Additional Fighting Style (p. 49)
  - Level 9: Indomitable (p. 48), Tactical Master (p. 48)
  - Level 10: Heroic Warrior (p. 49); Rules Glossary → Heroic Inspiration (p. 183)
  - Level 11: Two Extra Attacks (p. 48)
- Paladin / Oath of Devotion (pp. 54–56):
  - Level 6: Aura of Protection (p. 55)
  - Level 7: Aura of Devotion (p. 56)
  - Level 9: Abjure Foes (p. 55)
  - Level 10: Aura of Courage (p. 55)
  - Level 11: Radiant Strikes (p. 55)
- Ranger / Hunter (pp. 58–61):
  - Level 6: Roving (p. 59)
  - Level 7: Defensive Tactics — Escape the Horde / Multiattack Defense (p. 61)
  - Level 10: Tireless (p. 59)
  - Level 11: Superior Hunter's Prey (p. 61)
- Rogue / Thief (pp. 62–64):
  - Level 7: Evasion (p. 63), Reliable Talent (p. 63)
  - Level 9: Supreme Sneak — Stealth Attack (p. 64)
  - Level 11: Improved Cunning Strike (p. 63)
- Sorcerer / Draconic Sorcery (pp. 64–70):
  - Level 6: Elemental Affinity (p. 70)
  - Level 7: Sorcery Incarnate (p. 66)
- Wizard / Evoker (pp. 78–82):
  - Level 6: Sculpt Spells (p. 82)
  - Level 10: Empowered Evocation (p. 82)

All per-unit L6–L12 state is stored cleanly inside existing `Unit.feature_uses`
and `Unit.spell_modifiers["c5_l6_12"]` so `Unit.model_fields` remains closed.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from math import isfinite
from typing import Any

from models import DecisionOption, Unit
from srd.barbarian import raging, strength_weapon_attack
from srd.c1_choices import METAMAGIC, STYLES as FIGHTING_STYLE_FEATS
from srd.c5_classes import bardic_inspiration_die, extra_attack_limit
from srd.c5_rogue import strike_options as l5_strike_options
from srd.classes import kit_of_kind
from srd.dice import Dice, ability_modifier
from srd.feature_rules import incapacitated, is_subclass
from srd.grapple import distance as footprint_distance
from srd.hide import has_hide_condition, observer_can_see, would_have_los
from srd.mastery import property_for as base_mastery_property_for
from srd.metamagic import COSTS as METAMAGIC_COSTS, known as metamagic_known
from srd.saves import SaveResult
from srd.spell_access import SPELLS
from srd.status import active_sources, remove_status, sync_status
from srd.wave_d2 import lands_aid_dice


# ---------------------------------------------------------------------------
# Shared metadata key & exported icon IDs
# ---------------------------------------------------------------------------

META_KEY = "c5_l6_12"

L6_12_CLASS_ICON_IDS: tuple[str, ...] = (
    "abjure_foes",
    "brutal_strike",
    "tactical_master",
    "tireless",
    "divine_intervention",
    "natural_recovery_cast",
    "sorcery_incarnate",
    "indomitable",
    "countercharm",
    "retaliation",
)


def _kit(unit: Unit) -> str:
    return kit_of_kind(unit.kind, unit.class_kit)


def _meta(unit: Unit) -> dict[str, Any]:
    raw = unit.spell_modifiers.get(META_KEY)
    return dict(raw) if isinstance(raw, dict) else {}


def _update_meta(unit: Unit, **updates: Any) -> dict[str, Any]:
    data = _meta(unit)
    for key, value in updates.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = value
    if data:
        unit.spell_modifiers[META_KEY] = data
    else:
        unit.spell_modifiers.pop(META_KEY, None)
    return data


def _slot_attr_max_rank(unit: Unit) -> int:
    """Return highest slot rank attribute present on `unit` (supports 1..6)."""
    highest = 0
    for rank in range(1, 10):
        if hasattr(unit, f"spell_slots_{rank}"):
            highest = rank
    return highest


# ===========================================================================
# 1. FIGHTER (CHAMPION) — rules/SRD_CC_v5.2.pdf pp. 47–49
# ===========================================================================

TACTICAL_MASTER_PROPERTIES: tuple[str, ...] = ("push", "sap", "slow")


def has_fighting_style_feature(unit: Unit, level: int | None = None) -> bool:
    """Prerequisite: Fighting Style Feature (Fighter L1, Paladin L2, Ranger L2).

    Feats → Fighting Style Feats (pp. 87–88), Fighter (p. 47), Paladin (p. 54),
    Ranger (p. 59), rules/SRD_CC_v5.2.pdf.
    """
    from srd.classes import kit_of_kind
    kit = kit_of_kind(unit.kind, unit.class_kit)
    lv = unit.class_level if level is None else level
    if kit == "fighter":
        return lv >= 1
    if kit in {"paladin", "ranger"}:
        return lv >= 2
    return False


def has_additional_fighting_style(unit: Unit) -> bool:
    """Fighter → Champion → Level 7: Additional Fighting Style, p. 49."""
    return unit.class_level >= 7 and is_subclass(unit, "fighter", "champion")


def additional_fighting_style(unit: Unit) -> str:
    lc = getattr(unit, "level_choices", None) or {}
    return str(lc.get("additional_fighting_style") or _meta(unit).get("additional_fighting_style", ""))


def set_additional_fighting_style(unit: Unit, style: str) -> None:
    """Assign Champion Level 7 Additional Fighting Style (cannot duplicate existing style)."""
    if not has_additional_fighting_style(unit):
        raise ValueError("Additional Fighting Style requires Champion Fighter level 7.")
    if style not in FIGHTING_STYLE_FEATS:
        raise ValueError(f"Unknown Fighting Style feat: {style}")
    # Feats → Parts of a Feat → Repeatable, p. 87: cannot take the same feat twice.
    if style in all_fighting_styles(unit):
        raise ValueError("Choose a different Fighting Style feat from your existing style.")
    _update_meta(unit, additional_fighting_style=style)


def all_fighting_styles(unit: Unit) -> tuple[str, ...]:
    """Return all active Fighting Style feats on `unit` (excluding class alternatives).

    Keeps Paladin Blessed Warrior / Ranger Druidic Warrior separate from the
    four SRD 5.2 Fighting Style feats (pp. 87–88).
    """
    from srd.feature_rules import has_feat

    styles: list[str] = []
    if unit.fighting_style in FIGHTING_STYLE_FEATS:
        styles.append(unit.fighting_style)
    if has_additional_fighting_style(unit):
        extra = additional_fighting_style(unit)
        if extra in FIGHTING_STYLE_FEATS and extra not in styles:
            styles.append(extra)
    for feat_style in FIGHTING_STYLE_FEATS:
        if feat_style not in styles and has_feat(unit, feat_style):
            styles.append(feat_style)
    return tuple(styles)


def has_fighting_style(unit: Unit, style: str) -> bool:
    return style in all_fighting_styles(unit)


def is_two_handed_melee_grip(unit: Unit, attack_kind: str) -> bool:
    """Melee weapon held with two hands with Two-Handed or Versatile property.

    Feats → Fighting Style Feats → Great Weapon Fighting, rules/SRD_CC_v5.2.pdf p. 88.
    """
    if attack_kind != "melee":
        return False
    props = unit.weapon_properties
    if "two_handed" in props:
        return True
    return "versatile" in props and unit.free_hands >= 1


def additional_fighting_style_ac_bonus(unit: Unit) -> int:
    """Defense feat (+1 AC while wearing armor) when set via runtime meta only.

    Level-up (`c1_choices.apply`, `level_choices`) and `unit_from_character`
    already bake Defense +1 AC into `unit.armor_class`; this returns +1 only
    when Defense was assigned solely through `_meta(unit)` so `effective_ac()`
    never double-counts.
    """
    if not has_additional_fighting_style(unit):
        return 0
    lc = getattr(unit, "level_choices", None) or {}
    if lc.get("additional_fighting_style") == "defense":
        return 0
    if _meta(unit).get("additional_fighting_style") == "defense" and unit.fighting_style != "defense":
        if unit.armor_category in {"light", "medium", "heavy"}:
            return 1
    return 0


def additional_fighting_style_attack_bonus(unit: Unit, attack_kind: str) -> int:
    """Archery feat (+2 to Ranged weapon attack rolls) when chosen as additional style."""
    if not has_additional_fighting_style(unit):
        return 0
    if additional_fighting_style(unit) == "archery" and unit.fighting_style != "archery":
        if attack_kind == "ranged_weapon":
            return 2
    return 0


def has_indomitable(unit: Unit) -> bool:
    """Fighter → Level 9: Indomitable, p. 48."""
    return _kit(unit) == "fighter" and unit.class_level >= 9


def indomitable_max_uses(unit: Unit) -> int:
    """Fighter → Level 9: Indomitable, p. 48: 1/LR (L9), 2/LR (L13), 3/LR (L17)."""
    if not has_indomitable(unit):
        return 0
    if unit.class_level >= 17:
        return 3
    if unit.class_level >= 13:
        return 2
    return 1


def indomitable_uses_remaining(unit: Unit) -> int:
    if not has_indomitable(unit):
        return 0
    return int(unit.feature_uses.get("indomitable", indomitable_max_uses(unit)))


def reset_indomitable_long_rest(unit: Unit) -> None:
    if has_indomitable(unit):
        unit.feature_uses["indomitable"] = indomitable_max_uses(unit)


def can_use_indomitable(unit: Unit, save_result: SaveResult) -> bool:
    """Fighter → Level 9: Indomitable, p. 48: reroll a failed saving throw."""
    return (
        has_indomitable(unit)
        and not unit.dead
        and not save_result.success
        and indomitable_uses_remaining(unit) > 0
    )


def resolve_indomitable_reroll(
    unit: Unit,
    save_result: SaveResult,
    dice: Dice,
) -> SaveResult:
    """Reroll a failed saving throw with +Fighter level bonus; must use new roll.

    Fighter → Level 9: Indomitable, rules/SRD_CC_v5.2.pdf p. 48.
    """
    if not can_use_indomitable(unit, save_result):
        raise ValueError("Indomitable is not available for this saving throw.")
    remaining = indomitable_uses_remaining(unit)
    unit.feature_uses["indomitable"] = remaining - 1
    face = dice.d20()
    bonus = unit.class_level
    new_extra = save_result.extra + bonus
    total = face + save_result.modifier + new_extra
    return SaveResult(
        d20=face,
        d20_other=None,
        modifier=save_result.modifier,
        extra=new_extra,
        total=total,
        dc=save_result.dc,
        success=total >= save_result.dc,
        ability=save_result.ability,
        advantage=False,
        disadvantage=False,
    )


def has_tactical_master(unit: Unit) -> bool:
    """Fighter → Level 9: Tactical Master, p. 48."""
    return _kit(unit) == "fighter" and unit.class_level >= 9


def tactical_master_override(unit: Unit) -> str:
    return str(_meta(unit).get("tactical_master_override", ""))


def tactical_master_reason(unit: Unit, weapon_name: str | None = None) -> str | None:
    if not has_tactical_master(unit):
        return "Requires Fighter level 9."
    if incapacitated(unit):
        return "Cannot use Tactical Master while incapacitated."
    if base_mastery_property_for(unit, weapon_name) is None:
        return "Requires a weapon whose mastery property you can use."
    return None


def ready_tactical_master(
    unit: Unit,
    mastery_property: str,
    *,
    weapon_name: str | None = None,
) -> str:
    """Replace a mastered weapon's mastery property with Push, Sap, or Slow for one attack.

    Fighter → Level 9: Tactical Master, rules/SRD_CC_v5.2.pdf p. 48.
    """
    reason = tactical_master_reason(unit, weapon_name)
    if reason is not None:
        raise ValueError(reason)
    prop = mastery_property.lower().strip()
    if prop not in TACTICAL_MASTER_PROPERTIES:
        raise ValueError("Tactical Master can only replace mastery with Push, Sap, or Slow.")
    _update_meta(unit, tactical_master_override=prop)
    return prop


def effective_mastery_property(unit: Unit, weapon_name: str | None = None) -> str | None:
    """Return active mastery property, honoring Fighter L9 Tactical Master override."""
    base = base_mastery_property_for(unit, weapon_name)
    if base is None:
        return None
    if has_tactical_master(unit):
        override = tactical_master_override(unit)
        if override in TACTICAL_MASTER_PROPERTIES:
            return override
    return base


def consume_tactical_master(unit: Unit) -> str | None:
    override = tactical_master_override(unit)
    if override:
        _update_meta(unit, tactical_master_override=None)
        return override
    return None


def has_heroic_warrior(unit: Unit) -> bool:
    """Fighter → Champion → Level 10: Heroic Warrior, p. 49."""
    return unit.class_level >= 10 and is_subclass(unit, "fighter", "champion")


def has_heroic_inspiration(unit: Unit) -> bool:
    """Rules Glossary → Heroic Inspiration, p. 183."""
    return bool(unit.feature_uses.get("heroic_inspiration", 0))


def grant_heroic_inspiration(unit: Unit) -> bool:
    """Grant Heroic Inspiration if the unit lacks it. Returns True if newly granted."""
    if has_heroic_inspiration(unit):
        return False
    unit.feature_uses["heroic_inspiration"] = 1
    return True


def spend_heroic_inspiration_reroll(unit: Unit, die_sides: int, dice: Dice) -> int:
    """Expend Heroic Inspiration to reroll any die; must use the new roll.

    Rules Glossary → Heroic Inspiration, rules/SRD_CC_v5.2.pdf p. 183.
    """
    if not has_heroic_inspiration(unit):
        raise ValueError("No Heroic Inspiration available.")
    if type(die_sides) is not int or die_sides < 2:
        raise ValueError("Die sides must be an integer >= 2.")
    unit.feature_uses["heroic_inspiration"] = 0
    return dice.roll(1, die_sides)


def apply_heroic_warrior_turn_start(unit: Unit, *, in_combat: bool = True) -> bool:
    """Champion L10 Heroic Warrior: gain Heroic Inspiration at combat turn start if lacking."""
    if not in_combat or not has_heroic_warrior(unit) or unit.hp <= 0 or unit.dead:
        return False
    return grant_heroic_inspiration(unit)


def l6_12_extra_attack_limit(unit: Unit, *, haste_action: bool = False) -> int:
    """Attack-action strike capacity across L1–L12 (and L20).

    - Fighter → Level 11: Two Extra Attacks (p. 48): 3 attacks per Attack action.
    - Fighter → Level 20: Three Extra Attacks (p. 48): 4 attacks per Attack action.
    - Delegates L1–L10 / Haste / Slow / Wild Shape to `srd.c5_classes.extra_attack_limit`.
    """
    if haste_action or "slowed" in unit.conditions:
        return 1
    if _kit(unit) == "fighter":
        if unit.class_level >= 20:
            return 4
        if unit.class_level >= 11:
            return 3
    if _kit(unit) == "monk" and unit.class_level >= 5:
        return 2
    if _kit(unit) == "warlock":
        from srd.c5_warlock import warlock_extra_attack_limit
        return warlock_extra_attack_limit(unit)
    return extra_attack_limit(unit, haste_action=haste_action)


# ===========================================================================
# 2. BARBARIAN (BERSERKER) — rules/SRD_CC_v5.2.pdf pp. 28–30
# ===========================================================================

BRUTAL_STRIKE_OPTIONS: tuple[str, ...] = (
    "forceful_blow",
    "hamstring_blow",
    "staggering_blow",
    "sundering_blow",
)


def has_mindless_rage(unit: Unit) -> bool:
    """Barbarian → Berserker → Level 6: Mindless Rage, p. 30."""
    return unit.class_level >= 6 and is_subclass(unit, "barbarian", "berserker")


def mindless_rage_active(unit: Unit) -> bool:
    return has_mindless_rage(unit) and raging(unit)


def mindless_rage_condition_immunities(unit: Unit) -> frozenset[str]:
    """Immunity to Charmed and Frightened while Rage is active."""
    if mindless_rage_active(unit):
        return frozenset({"charmed", "frightened"})
    return frozenset()


def apply_mindless_rage_on_rage_start(unit: Unit) -> list[str]:
    """End existing Charmed or Frightened conditions upon entering Rage.

    Barbarian → Berserker → Level 6: Mindless Rage, rules/SRD_CC_v5.2.pdf p. 30.
    """
    if not mindless_rage_active(unit):
        return []
    ended: list[str] = []
    for cond in ("charmed", "frightened"):
        had_cond = cond in unit.conditions or any(
            cond in e.get("conditions", []) for e in unit.status_sources
        )
        if had_cond:
            remove_status(unit, condition=cond)
            ended.append(cond)
    if "frightened" in ended or unit.frightened_of:
        unit.frightened_of = ""
    return ended


def has_feral_instinct(unit: Unit) -> bool:
    """Barbarian → Level 7: Feral Instinct, p. 29: Advantage on Initiative rolls."""
    return _kit(unit) == "barbarian" and unit.class_level >= 7


def l6_12_initiative_advantage(unit: Unit) -> bool:
    """True when an L6–L12 class feature or equipped magic item (Sentinel Shield / Weapon of Warning) grants Initiative Advantage."""
    from srd.magic_items import unit_magic_meta
    return has_feral_instinct(unit) or bool(unit_magic_meta(unit).get("initiative_advantage"))


def has_instinctive_pounce(unit: Unit) -> bool:
    """Barbarian → Level 7: Instinctive Pounce, p. 29."""
    return _kit(unit) == "barbarian" and unit.class_level >= 7


def instinctive_pounce_distance(unit: Unit, speed_squares: float) -> float:
    """Move up to half Speed as part of the Bonus Action taken to enter Rage.

    Barbarian → Level 7: Instinctive Pounce, rules/SRD_CC_v5.2.pdf p. 29.
    Note: SRD does not exempt this movement from Opportunity Attacks.
    """
    if not isfinite(speed_squares) or speed_squares < 0:
        raise ValueError("Effective Speed must be finite and nonnegative.")
    if not has_instinctive_pounce(unit) or incapacitated(unit):
        return 0.0
    return speed_squares / 2


def has_brutal_strike(unit: Unit) -> bool:
    """Barbarian → Level 9: Brutal Strike, pp. 29–30."""
    return _kit(unit) == "barbarian" and unit.class_level >= 9


def brutal_strike_armed_effect(unit: Unit) -> str:
    return str(_meta(unit).get("brutal_strike_effect", ""))


def brutal_strike_used_this_turn(unit: Unit) -> bool:
    return bool(unit.feature_uses.get("brutal_strike_used", 0))


def can_use_brutal_strike(
    unit: Unit,
    *,
    own_turn: bool,
    has_disadvantage: bool,
    strength_attack: bool | None = None,
    used_this_turn: bool | None = None,
) -> bool:
    """Check SRD p. 29 eligibility for Brutal Strike on a single STR attack roll."""
    already = brutal_strike_used_this_turn(unit) if used_this_turn is None else used_this_turn
    is_str = strength_weapon_attack(unit) if strength_attack is None else strength_attack
    return (
        has_brutal_strike(unit)
        and own_turn
        and not incapacitated(unit)
        and "reckless_attack" in unit.conditions
        and is_str
        and not has_disadvantage
        and not already
    )


def arm_brutal_strike(unit: Unit, effect: str, *, own_turn: bool = True) -> str:
    """Arm Brutal Strike (Forceful Blow or Hamstring Blow) on the next STR attack.

    Barbarian → Level 9: Brutal Strike, rules/SRD_CC_v5.2.pdf pp. 29–30.
    """
    if not has_brutal_strike(unit):
        raise ValueError("Brutal Strike requires Barbarian level 9.")
    if not own_turn or incapacitated(unit):
        raise ValueError("Brutal Strike can only be armed on your own turn while active.")
    if "reckless_attack" not in unit.conditions:
        raise ValueError("Brutal Strike requires Reckless Attack to be active this turn.")
    if brutal_strike_used_this_turn(unit):
        raise ValueError("Brutal Strike can only be used on one attack roll per turn.")
    choice = effect.lower().strip()
    parts = [p.strip() for p in choice.split("+") if p.strip()]
    allowed = ("forceful_blow", "hamstring_blow") + (
        ("staggering_blow", "sundering_blow") if unit.class_level >= 13 else ()
    )
    max_effects = 2 if unit.class_level >= 17 else 1
    if not parts or len(parts) > max_effects or len(set(parts)) != len(parts) or any(p not in allowed for p in parts):
        raise ValueError("Choose eligible Brutal Strike effect(s) for your Barbarian level.")
    normalized = "+".join(parts)
    _update_meta(unit, brutal_strike_effect=normalized)
    return normalized


def consume_brutal_strike_for_attack(
    unit: Unit,
    *,
    own_turn: bool,
    has_disadvantage: bool,
    strength_attack: bool | None = None,
) -> str | None:
    """Consume armed Brutal Strike when the attack roll is made (forgoing Advantage)."""
    effect = brutal_strike_armed_effect(unit)
    if not effect:
        return None
    if not can_use_brutal_strike(
        unit,
        own_turn=own_turn,
        has_disadvantage=has_disadvantage,
        strength_attack=strength_attack,
    ):
        _update_meta(unit, brutal_strike_effect=None)
        return None
    _update_meta(unit, brutal_strike_effect=None)
    unit.feature_uses["brutal_strike_used"] = 1
    return effect


def brutal_strike_damage(unit: Unit, dice: Dice, *, critical: bool = False) -> int:
    """Extra +1d10 damage (2d10 at L17; doubled on Critical Hit) of weapon's type."""
    base_dice = 2 if unit.class_level >= 17 else 1
    return dice.roll(base_dice * (2 if critical else 1), 10)


def apply_hamstring_blow(attacker: Unit, defender: Unit) -> None:
    """Reduce target's Speed by 15 ft (3 squares) until start of attacker's next turn.

    Non-stacking: replaces any previous Hamstring Blow on the target (SRD p. 30).
    Stored in `spell_modifiers["c5_l6_12"]` so `srd.effects.collect_unit_effects` stays safe.
    """
    _update_meta(
        defender,
        hamstring_blow={
            "source": attacker.id,
            "speed_penalty_squares": 3,
        },
    )


def hamstring_speed_penalty_squares(unit: Unit) -> int:
    """Return 3 squares (15 ft) when Hamstring Blow is active on `unit`, else 0."""
    entry = _meta(unit).get("hamstring_blow")
    if isinstance(entry, dict):
        return int(entry.get("speed_penalty_squares", 3))
    return 0


def clear_hamstring_blow_from(source_id: str, units: Iterable[Unit]) -> None:
    """Expire Hamstring Blow effects at the start of the Barbarian's next turn."""
    for unit in units:
        entry = _meta(unit).get("hamstring_blow")
        if isinstance(entry, dict) and entry.get("source") == source_id:
            _update_meta(unit, hamstring_blow=None)


def _step_direction(origin: tuple[int, int], target: tuple[int, int]) -> tuple[int, int]:
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    sx = 0 if dx == 0 else (1 if dx > 0 else -1)
    sy = 0 if dy == 0 else (1 if dy > 0 else -1)
    return sx, sy


def forceful_blow_push_path(
    attacker: Unit,
    defender: Unit,
    grid: Any,
    occupied: set[tuple[int, int]],
    void_tiles: set[tuple[int, int]] | None = None,
    *,
    push_squares: int = 3,
) -> list[tuple[int, int]]:
    """Compute straight-away push path up to 15 ft (3 squares) for Forceful Blow.

    Barbarian → Level 9: Brutal Strike → Forceful Blow, rules/SRD_CC_v5.2.pdf p. 29.
    """
    start = (defender.position.x, defender.position.y)
    sx, sy = _step_direction((attacker.position.x, attacker.position.y), start)
    if (sx, sy) == (0, 0):
        return [start]
    own_cells = set(defender.occupied_cells())
    blocked = (set(occupied) - own_cells) | set(void_tiles or ())
    path = [start]
    cx, cy = start
    for _ in range(push_squares):
        nx, ny = cx + sx, cy + sy
        cells = {
            (nx + ox, ny + oy)
            for ox in range(defender.footprint_w)
            for oy in range(defender.footprint_h)
        }
        if any(not grid.is_walkable(px, py, blocked) for px, py in cells):
            break
        cx, cy = nx, ny
        path.append((cx, cy))
    return path


def forceful_blow_followup_path(
    attacker: Unit,
    pushed_dest: tuple[int, int],
    speed_squares: float,
    grid: Any,
    occupied: set[tuple[int, int]],
    void_tiles: set[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    """Straight-toward follow-up path up to half Speed without provoking OAs."""
    start = (attacker.position.x, attacker.position.y)
    steps = int(speed_squares // 2)
    if steps <= 0 or incapacitated(attacker):
        return [start]
    sx, sy = _step_direction(start, pushed_dest)
    if (sx, sy) == (0, 0):
        return [start]
    own_cells = set(attacker.occupied_cells())
    blocked = (set(occupied) - own_cells) | set(void_tiles or ())
    path = [start]
    cx, cy = start
    for _ in range(steps):
        nx, ny = cx + sx, cy + sy
        if (nx, ny) == pushed_dest:
            break
        cells = {
            (nx + ox, ny + oy)
            for ox in range(attacker.footprint_w)
            for oy in range(attacker.footprint_h)
        }
        if any(not grid.is_walkable(px, py, blocked) for px, py in cells):
            break
        cx, cy = nx, ny
        path.append((cx, cy))
    return path


def has_retaliation(unit: Unit) -> bool:
    """Barbarian → Berserker → Level 10: Retaliation, p. 30."""
    return unit.class_level >= 10 and is_subclass(unit, "barbarian", "berserker")


def can_retaliate(
    defender: Unit,
    attacker: Unit | None,
    *,
    damage_taken: int,
) -> bool:
    """Reaction melee attack when damaged by a creature within 5 feet (1 square).

    Barbarian → Berserker → Level 10: Retaliation, rules/SRD_CC_v5.2.pdf p. 30.
    Does not require Rage to be active.
    """
    if (
        not has_retaliation(defender)
        or "wind_walk" in defender.conditions  # A cloud cannot attack, p. 174.
        or damage_taken <= 0
        or incapacitated(defender)
        or not defender.reaction_available
        or attacker is None
        or attacker.id == defender.id
        or attacker.dead
        or attacker.hp <= 0
        or attacker.controller == "scenery"
    ):
        return False
    return footprint_distance(defender, attacker) <= 1


def has_relentless_rage(unit: Unit) -> bool:
    """Barbarian → Level 11: Relentless Rage, p. 30."""
    return _kit(unit) == "barbarian" and unit.class_level >= 11


def relentless_rage_dc(unit: Unit) -> int:
    """DC 10 initially, increasing by +5 after each use until Short or Long Rest."""
    uses = int(unit.feature_uses.get("relentless_rage_uses", 0))
    return 10 + 5 * max(0, uses)


def reset_relentless_rage_rest(unit: Unit) -> None:
    """Reset Relentless Rage DC to 10 on Short or Long Rest (SRD p. 30)."""
    unit.feature_uses.pop("relentless_rage_uses", None)


def can_trigger_relentless_rage(
    unit: Unit,
    *,
    was_raging: bool,
    instant_death: bool = False,
) -> bool:
    """Drop to 0 HP while Raging without dying outright (SRD p. 30)."""
    return (
        has_relentless_rage(unit)
        and was_raging
        and not instant_death
        and not unit.dead
        and unit.hp <= 0
    )


def resolve_relentless_rage(
    unit: Unit,
    dice: Dice,
    *,
    was_raging: bool = True,
    instant_death: bool = False,
    save_bonus_extra: int = 0,
    units: Iterable[Unit] = (),
) -> tuple[bool, SaveResult, int]:
    """Resolve DC 10 (+5/use) CON save to remain at 2× Barbarian level HP.

    Barbarian → Level 11: Relentless Rage, rules/SRD_CC_v5.2.pdf p. 30.
    Returns `(saved, save_result, new_hp)`.
    """
    if not can_trigger_relentless_rage(unit, was_raging=was_raging, instant_death=instant_death):
        raise ValueError("Relentless Rage cannot trigger here.")
    from srd.saves import resolve_save

    dc = relentless_rage_dc(unit)
    aura_bonus = aura_of_protection_bonus(unit, units) if units else 0
    result = resolve_save(
        dice,
        score=unit.constitution,
        dc=dc,
        ability="CON",
        extra=save_bonus_extra + aura_bonus,
        target=unit,
        units=units,
    )
    unit.feature_uses["relentless_rage_uses"] = int(unit.feature_uses.get("relentless_rage_uses", 0)) + 1
    if result.success:
        restored_hp = min(unit.hp_max, 2 * unit.class_level)
        unit.hp = restored_hp
        unit.death_successes = 0
        unit.death_failures = 0
        unit.stable = False
        unit.conditions = [c for c in unit.conditions if c not in {"downed", "unconscious"}]
        return True, result, restored_hp
    return False, result, unit.hp


# ===========================================================================
# 3. PALADIN (OATH OF DEVOTION) — rules/SRD_CC_v5.2.pdf pp. 55–56
# ===========================================================================


def has_aura_of_protection(unit: Unit) -> bool:
    """Paladin → Level 6: Aura of Protection, p. 55."""
    return _kit(unit) == "paladin" and unit.class_level >= 6


def aura_radius_squares(paladin: Unit) -> int:
    """10-ft Emanation (2 squares) at L6–L17; 30-ft Emanation (6 squares) at L18+."""
    if not has_aura_of_protection(paladin):
        return 0
    return 6 if paladin.class_level >= 18 else 2


def aura_is_active(paladin: Unit) -> bool:
    """Inactive while Paladin has the Incapacitated condition (SRD p. 55)."""
    return has_aura_of_protection(paladin) and not incapacitated(paladin)


def aura_protection_bonus_from(paladin: Unit) -> int:
    """Charisma modifier, minimum +1 (SRD p. 55)."""
    if not aura_is_active(paladin):
        return 0
    return max(1, ability_modifier(paladin.charisma))


def in_paladin_aura(paladin: Unit, target: Unit) -> bool:
    """True when `target` is the Paladin or an ally inside the active Emanation."""
    if not aura_is_active(paladin):
        return False
    if target.dead or target.controller == "scenery":
        return False
    if target.controller != paladin.controller:
        return False
    return footprint_distance(paladin, target) <= aura_radius_squares(paladin)


def aura_of_protection_bonus(target: Unit, units: Iterable[Unit]) -> int:
    """Best single Aura of Protection bonus covering `target` (non-stacking, p. 55)."""
    best = 0
    for unit in units:
        if in_paladin_aura(unit, target):
            best = max(best, aura_protection_bonus_from(unit))
    return best


def has_aura_of_devotion(unit: Unit) -> bool:
    """Paladin → Oath of Devotion → Level 7: Aura of Devotion, p. 56."""
    return unit.class_level >= 7 and is_subclass(unit, "paladin", "devotion")


def aura_grants_charmed_immunity(target: Unit, units: Iterable[Unit]) -> bool:
    """Immunity to Charmed while inside an active L7+ Devotion Paladin's aura."""
    return any(
        has_aura_of_devotion(unit) and in_paladin_aura(unit, target)
        for unit in units
    )


def has_aura_of_courage(unit: Unit) -> bool:
    """Paladin → Level 10: Aura of Courage, p. 55."""
    return _kit(unit) == "paladin" and unit.class_level >= 10


def aura_grants_frightened_immunity(target: Unit, units: Iterable[Unit]) -> bool:
    """Immunity to Frightened while inside an active L10+ Paladin's aura."""
    return any(
        has_aura_of_courage(unit) and in_paladin_aura(unit, target)
        for unit in units
    )


def l6_12_condition_immune(
    target: Unit,
    condition: str,
    units: Iterable[Unit] = (),
) -> bool:
    """Unified L6–L12 immunity check across Mindless Rage, Paladin Auras, Nature's Ward."""
    cond = condition.lower()
    if cond in mindless_rage_condition_immunities(target):
        return True
    if cond in natures_ward_condition_immunities(target):
        return True
    if cond == "charmed" and aura_grants_charmed_immunity(target, units):
        return True
    if cond == "frightened" and aura_grants_frightened_immunity(target, units):
        return True
    return False


def effective_suppressed_conditions(target: Unit, units: Iterable[Unit]) -> set[str]:
    """Conditions suppressed while `target` stands in an active Paladin aura (pp. 55–56)."""
    suppressed: set[str] = set()
    if aura_grants_charmed_immunity(target, units):
        suppressed.add("charmed")
    if aura_grants_frightened_immunity(target, units):
        suppressed.add("frightened")
    return suppressed


def has_abjure_foes(unit: Unit) -> bool:
    """Paladin → Level 9: Abjure Foes, p. 55."""
    return _kit(unit) == "paladin" and unit.class_level >= 9


def abjure_foes_max_targets(unit: Unit) -> int:
    """Target count = CHA modifier (minimum 1), SRD p. 55."""
    if not has_abjure_foes(unit):
        return 0
    return max(1, ability_modifier(unit.charisma))


def abjure_foes_reason(unit: Unit) -> str | None:
    if not has_abjure_foes(unit):
        return "Requires Paladin level 9."
    if incapacitated(unit):
        return "Cannot use Abjure Foes while incapacitated."
    if not unit.action_available:
        return "Abjure Foes requires your Magic action."
    if unit.feature_uses.get("channel_divinity", 0) <= 0:
        return "No Channel Divinity uses remaining."
    return None


def abjure_foes_legal_targets(caster: Unit, units: Iterable[Unit]) -> list[Unit]:
    """Creatures caster can see within 60 ft (12 squares), SRD p. 55."""
    roster = list(units)
    targets: list[Unit] = []
    for other in roster:
        if (
            other.id == caster.id
            or other.controller == "scenery"
            or other.controller == caster.controller
            or other.dead
            or other.hp <= 0
        ):
            continue
        if footprint_distance(caster, other) > 12:
            continue
        if not (observer_can_see(caster, other, roster) and would_have_los(caster, other, roster)):
            continue
        targets.append(other)
    return targets


def is_abjured(unit: Unit) -> bool:
    return any(e.get("spell") == "abjure_foes" for e in active_sources(unit))


def abjure_foes_action_budget_check(unit: Unit, kind: str) -> str | None:
    """Enforce SRD p. 55: abjured foe can do only ONE of move, action, or bonus per turn."""
    if not is_abjured(unit):
        return None
    if kind not in {"move", "action", "bonus"}:
        raise ValueError("Abjure Foes turn budget tracks 'move', 'action', or 'bonus'.")
    used = str(_meta(unit).get("abjure_foes_turn_choice", ""))
    if used and used != kind:
        return f"Frightened by Abjure Foes: already used '{used}' this turn (only one of move, action, or Bonus Action allowed)."
    return None


def record_abjure_foes_turn_choice(unit: Unit, kind: str) -> None:
    err = abjure_foes_action_budget_check(unit, kind)
    if err is not None:
        raise ValueError(err)
    if is_abjured(unit):
        _update_meta(unit, abjure_foes_turn_choice=kind)


def clear_abjure_foes_turn_choice(unit: Unit) -> None:
    if _meta(unit).get("abjure_foes_turn_choice"):
        _update_meta(unit, abjure_foes_turn_choice=None)


def clear_abjure_foes_on_damage(unit: Unit, amount: int) -> bool:
    """Abjure Foes Frightened ends immediately if target takes any damage (p. 55)."""
    if amount <= 0 or not is_abjured(unit):
        return False
    remove_status(unit, spell="abjure_foes")
    clear_abjure_foes_turn_choice(unit)
    return True


def has_radiant_strikes(unit: Unit) -> bool:
    """Paladin → Level 11: Radiant Strikes, p. 55."""
    return _kit(unit) == "paladin" and unit.class_level >= 11


def radiant_strikes_eligible(attacker: Unit, *, attack_kind: str | None = None) -> bool:
    """Melee weapon or Unarmed Strike hit (not ranged weapon or spell attack)."""
    kind = attack_kind or attacker.attack_kind
    return has_radiant_strikes(attacker) and kind == "melee"


def radiant_strikes_damage(
    attacker: Unit,
    dice: Dice,
    *,
    attack_kind: str | None = None,
    critical: bool = False,
) -> tuple[int, str]:
    """Extra 1d8 Radiant damage on every Melee weapon / Unarmed Strike hit (2d8 crit)."""
    if not radiant_strikes_eligible(attacker, attack_kind=attack_kind):
        return 0, ""
    return dice.roll(2 if critical else 1, 8), "radiant"


# ===========================================================================
# 4. RANGER (HUNTER) — rules/SRD_CC_v5.2.pdf pp. 58–61
# ===========================================================================

DEFENSIVE_TACTICS_OPTIONS: tuple[str, ...] = ("escape_the_horde", "multiattack_defense")


def has_roving(unit: Unit) -> bool:
    """Ranger → Level 6: Roving, p. 59."""
    return _kit(unit) == "ranger" and unit.class_level >= 6


def roving_speed_bonus_squares(unit: Unit) -> int:
    """+10 feet (+2 squares) while not wearing Heavy armor (SRD p. 59)."""
    if has_roving(unit) and unit.armor_category != "heavy":
        return 2
    return 0


def roving_has_climb_speed(unit: Unit) -> bool:
    """Climb Speed equal to Speed (SRD p. 59)."""
    return has_roving(unit)


def roving_has_swim_speed(unit: Unit) -> bool:
    """Swim Speed equal to Speed (SRD p. 59)."""
    return has_roving(unit)


def has_defensive_tactics(unit: Unit) -> bool:
    """Ranger → Hunter → Level 7: Defensive Tactics, p. 61."""
    return unit.class_level >= 7 and is_subclass(unit, "ranger", "hunter")


def defensive_tactic(unit: Unit) -> str:
    if not has_defensive_tactics(unit):
        return ""
    return str(_meta(unit).get("defensive_tactic", ""))


def set_defensive_tactic(unit: Unit, tactic: str) -> str:
    """Choose Escape the Horde or Multiattack Defense (replaceable on Short/Long Rest)."""
    if not has_defensive_tactics(unit):
        raise ValueError("Defensive Tactics requires Hunter Ranger level 7.")
    choice = tactic.lower().strip()
    if choice not in DEFENSIVE_TACTICS_OPTIONS:
        raise ValueError("Choose 'escape_the_horde' or 'multiattack_defense'.")
    _update_meta(unit, defensive_tactic=choice)
    return choice


def escape_the_horde_disadvantage(defender: Unit, *, is_opportunity_attack: bool) -> bool:
    """Hunter L7 Escape the Horde: Opportunity Attacks have Disadvantage against you."""
    return (
        is_opportunity_attack
        and not defender.dead
        and defensive_tactic(defender) == "escape_the_horde"
    )


def record_hit_for_multiattack_defense(defender: Unit, attacker_id: str) -> None:
    """Hunter L7 Multiattack Defense: mark attacker as having hit defender this turn."""
    if defensive_tactic(defender) != "multiattack_defense" or not attacker_id:
        return
    hit_by = list(_meta(defender).get("multiattack_hit_by", []))
    if attacker_id not in hit_by:
        hit_by.append(attacker_id)
        _update_meta(defender, multiattack_hit_by=hit_by)


def multiattack_defense_disadvantage(attacker: Unit, defender: Unit) -> bool:
    """True when attacker already hit this Multiattack Defense Hunter this turn."""
    if defensive_tactic(defender) != "multiattack_defense":
        return False
    hit_by = _meta(defender).get("multiattack_hit_by", [])
    return attacker.id in hit_by


def clear_multiattack_defense_turn(units: Iterable[Unit]) -> None:
    """Clear per-turn Multiattack Defense hit markers at turn boundaries."""
    for unit in units:
        if _meta(unit).get("multiattack_hit_by"):
            _update_meta(unit, multiattack_hit_by=None)


def has_tireless(unit: Unit) -> bool:
    """Ranger → Level 10: Tireless, p. 59."""
    return _kit(unit) == "ranger" and unit.class_level >= 10


def tireless_max_uses(unit: Unit) -> int:
    """WIS modifier uses (minimum 1) per Long Rest (SRD p. 59)."""
    if not has_tireless(unit):
        return 0
    return max(1, ability_modifier(unit.wisdom))


def tireless_uses_remaining(unit: Unit) -> int:
    if not has_tireless(unit):
        return 0
    return int(unit.feature_uses.get("tireless", tireless_max_uses(unit)))


def tireless_reason(unit: Unit) -> str | None:
    if not has_tireless(unit):
        return "Requires Ranger level 10."
    if incapacitated(unit):
        return "Cannot use Tireless while incapacitated."
    if not unit.action_available:
        return "Tireless requires your Magic action."
    if tireless_uses_remaining(unit) <= 0:
        return "No Tireless uses remaining until Long Rest."
    return None


def roll_tireless_temp_hp(unit: Unit, dice: Dice) -> int:
    """1d8 + WIS modifier (minimum 1) Temporary Hit Points (SRD p. 59)."""
    return max(1, dice.roll(1, 8) + ability_modifier(unit.wisdom))


def reset_tireless_long_rest(unit: Unit) -> None:
    if has_tireless(unit):
        unit.feature_uses["tireless"] = tireless_max_uses(unit)


def exhaustion_level(unit: Unit) -> int:
    """Read current Exhaustion level (0–6) from unit metadata."""
    explicit = getattr(unit, "exhaustion_level", None)
    if isinstance(explicit, int):
        return max(0, explicit)
    return max(0, int(unit.feature_uses.get("exhaustion", 0)))


def set_exhaustion_level(unit: Unit, level: int) -> int:
    clamped = max(0, min(6, int(level)))
    if hasattr(unit, "exhaustion_level"):
        setattr(unit, "exhaustion_level", clamped)
    if clamped > 0:
        unit.feature_uses["exhaustion"] = clamped
        if "exhaustion" not in unit.conditions:
            unit.conditions = sorted(set(unit.conditions) | {"exhaustion"})
    else:
        unit.feature_uses.pop("exhaustion", None)
        unit.conditions = [c for c in unit.conditions if c != "exhaustion"]
    return clamped


def apply_tireless_short_rest_exhaustion(unit: Unit) -> int:
    """Ranger L10 Tireless: reduce Exhaustion level by 1 on Short Rest (p. 59).

    Returns the new Exhaustion level.
    """
    current = exhaustion_level(unit)
    if not has_tireless(unit) or current <= 0:
        return current
    return set_exhaustion_level(unit, current - 1)


def has_superior_hunters_prey(unit: Unit) -> bool:
    """Ranger → Hunter → Level 11: Superior Hunter's Prey, p. 61."""
    return unit.class_level >= 11 and is_subclass(unit, "ranger", "hunter")


def hunters_mark_damage_die(unit: Unit) -> int:
    """Hunter's Mark extra Force die: d6 (L1–19) or d10 (L20 Foe Slayer, p. 59)."""
    return 10 if _kit(unit) == "ranger" and unit.class_level >= 20 else 6


def can_trigger_superior_hunters_prey(
    ranger: Unit,
    primary_target: Unit,
    *,
    used_this_turn: bool = False,
) -> bool:
    """Once per turn when dealing damage to your Hunter's Mark quarry (SRD p. 61)."""
    return (
        has_superior_hunters_prey(ranger)
        and not incapacitated(ranger)
        and not used_this_turn
        and ranger.concentrating_ability == "hunters_mark"
        and primary_target.id in ranger.concentration_target_ids
    )


def superior_hunters_prey_candidates(
    ranger: Unit,
    primary_target: Unit,
    units: Iterable[Unit],
) -> list[Unit]:
    """Different living creatures ranger can see within 30 ft (6 squares) of primary target."""
    roster = list(units)
    result: list[Unit] = []
    for other in roster:
        if (
            other.id in {ranger.id, primary_target.id}
            or other.controller == "scenery"
            or other.dead
            or other.hp <= 0
        ):
            continue
        if footprint_distance(primary_target, other) > 6:
            continue
        if not (observer_can_see(ranger, other, roster) and would_have_los(ranger, other, roster)):
            continue
        result.append(other)
    return result


# ===========================================================================
# 5. ROGUE (THIEF) — rules/SRD_CC_v5.2.pdf pp. 62–64
# ===========================================================================

SUPREME_SNEAK_OPTION_ID = "cunning_strike_stealth_attack"

CUNNING_STRIKE_COSTS: dict[str, int] = {
    "cunning_strike_poison": 1,
    "cunning_strike_trip": 1,
    "cunning_strike_withdraw": 1,
    SUPREME_SNEAK_OPTION_ID: 1,
    # Rogue Level 14: Devious Strikes, rules/SRD_CC_v5.2.pdf p. 63.
    "cunning_strike_daze": 2,
    "cunning_strike_obscure": 3,
    "cunning_strike_knock_out": 6,
}


def has_evasion(unit: Unit) -> bool:
    """Rogue → Level 7: Evasion (p. 63) & Monk → Level 7: Evasion (p. 51)."""
    from srd.c5_monk import monk_has_evasion
    return (_kit(unit) == "rogue" and unit.class_level >= 7) or monk_has_evasion(unit)


def evasion_applies(
    unit: Unit,
    *,
    save_ability: str,
    half_on_save: bool = True,
) -> bool:
    """DEX half-damage saves while not Incapacitated (SRD p. 63)."""
    return (
        has_evasion(unit)
        and save_ability == "DEX"
        and half_on_save
        and not incapacitated(unit)
    )


def evasion_damage(
    unit: Unit,
    raw_damage: int,
    *,
    save_ability: str,
    save_succeeded: bool,
    half_on_save: bool = True,
) -> int:
    """Compute post-save damage honoring Rogue L7 Evasion (0 on pass, half on fail)."""
    amount = max(0, int(raw_damage))
    if evasion_applies(unit, save_ability=save_ability, half_on_save=half_on_save):
        return 0 if save_succeeded else amount // 2
    if save_succeeded:
        return amount // 2 if half_on_save else 0
    return amount


def has_reliable_talent(unit: Unit) -> bool:
    """Rogue → Level 7: Reliable Talent, p. 63."""
    return _kit(unit) == "rogue" and unit.class_level >= 7


def reliable_talent_applies(unit: Unit, skill_or_tool: str) -> bool:
    """Applies to any ability check using a skill or tool proficiency (p. 63)."""
    if not has_reliable_talent(unit) or not skill_or_tool:
        return False
    return (
        skill_or_tool in unit.skills
        or skill_or_tool in unit.expertise_skills
        or skill_or_tool in unit.tools
    )


def apply_reliable_talent_d20(unit: Unit, d20_roll: int, skill_or_tool: str) -> int:
    """Treat a d20 roll of 9 or lower as a 10 on proficient skill/tool checks (p. 63)."""
    if reliable_talent_applies(unit, skill_or_tool) and d20_roll <= 9:
        return 10
    return d20_roll


def has_supreme_sneak(unit: Unit) -> bool:
    """Rogue → Thief → Level 9: Supreme Sneak, p. 64."""
    return unit.class_level >= 9 and is_subclass(unit, "rogue", "thief")


def supreme_sneak_available(unit: Unit, *, was_hidden: bool = False) -> bool:
    """Requires L9+ Thief who has (or had at attack start) Hide's Invisible condition."""
    return has_supreme_sneak(unit) and (was_hidden or has_hide_condition(unit))


def has_improved_cunning_strike(unit: Unit) -> bool:
    """Rogue → Level 11: Improved Cunning Strike, p. 63."""
    return _kit(unit) == "rogue" and unit.class_level >= 11


def max_cunning_strike_effects(unit: Unit) -> int:
    """Up to 2 Cunning Strike effects at Rogue L11+, 1 at L5–10, 0 below L5."""
    if _kit(unit) != "rogue" or unit.class_level < 5:
        return 0
    return 2 if unit.class_level >= 11 else 1


def l6_12_cunning_strike_options(
    attacker: Unit,
    defender: Unit,
    *,
    sneak_dice: int,
    has_personal_kit: bool,
    was_hidden: bool = False,
) -> list[DecisionOption]:
    """Extend L5 Cunning Strike options with Thief L9 Stealth Attack (1d6) & L11 pairs."""
    options = list(
        l5_strike_options(
            attacker,
            defender,
            sneak_dice=sneak_dice,
            has_personal_kit=has_personal_kit,
        )
    )
    if options and sneak_dice >= 1 and supreme_sneak_available(attacker, was_hidden=was_hidden):
        options.append(
            DecisionOption(
                id=SUPREME_SNEAK_OPTION_ID,
                label="Stealth Attack (forgo 1d6)",
            )
        )
    if options and _kit(attacker) == "rogue" and attacker.class_level >= 14:
        # Rogue Level 14: Devious Strikes (p. 63) — Daze (2d6), Obscure (3d6), Knock Out (6d6).
        if sneak_dice >= 2:
            options.append(DecisionOption(id="cunning_strike_daze", label="Daze (forgo 2d6)"))
        if sneak_dice >= 3:
            options.append(DecisionOption(id="cunning_strike_obscure", label="Obscure (forgo 3d6)"))
        if sneak_dice >= 6:
            options.append(DecisionOption(id="cunning_strike_knock_out", label="Knock Out (forgo 6d6)"))
    if has_improved_cunning_strike(attacker) and sneak_dice >= 2:
        singles = [o for o in options if o.id != "skip"]
        for i in range(len(singles)):
            for j in range(i + 1, len(singles)):
                a, b = singles[i], singles[j]
                cost = CUNNING_STRIKE_COSTS.get(a.id, 1) + CUNNING_STRIKE_COSTS.get(b.id, 1)
                if cost <= sneak_dice:
                    a_short = a.label.split(" (")[0]
                    b_short = b.label.split(" (")[0]
                    options.append(
                        DecisionOption(
                            id=f"{a.id}+{b.id}",
                            label=f"{a_short} + {b_short} (forgo {cost}d6)",
                        )
                    )
    return options


def l6_12_cunning_strike_dice(
    attacker: Unit,
    sneak_dice: int,
    option_ids: Sequence[str],
    *,
    was_hidden: bool = False,
) -> int:
    """Compute remaining Sneak Attack dice after choosing 0..N Cunning Strike effects.

    Rogue → Cunning Strike / Improved Cunning Strike, rules/SRD_CC_v5.2.pdf p. 63.
    """
    if type(sneak_dice) is not int or sneak_dice < 0:
        raise ValueError("Sneak Attack dice must be a nonnegative integer.")
    expanded: list[str] = []
    for raw in option_ids:
        if raw == "skip":
            continue
        expanded.extend(part for part in raw.split("+") if part and part != "skip")
    chosen = expanded
    if not chosen:
        return sneak_dice
    limit = max_cunning_strike_effects(attacker)
    if len(chosen) > limit:
        raise ValueError(f"You may apply at most {limit} Cunning Strike effect(s).")
    if len(set(chosen)) != len(chosen):
        raise ValueError("Choose distinct Cunning Strike effects.")
    total_cost = 0
    for oid in chosen:
        if oid not in CUNNING_STRIKE_COSTS:
            raise ValueError(f"Unknown Cunning Strike effect: {oid}")
        if oid == SUPREME_SNEAK_OPTION_ID and not supreme_sneak_available(attacker, was_hidden=was_hidden):
            raise ValueError("Stealth Attack requires Thief level 9 and Hide's Invisible condition.")
        total_cost += CUNNING_STRIKE_COSTS[oid]
    if total_cost > sneak_dice:
        raise ValueError("Not enough Sneak Attack dice for the chosen Cunning Strike effects.")
    return sneak_dice - total_cost


def mark_stealth_attack_pending(unit: Unit) -> None:
    """Record that Stealth Attack kept Hide active pending end-of-turn cover check."""
    _update_meta(unit, stealth_attack_pending=True)


def resolve_stealth_attack_end_of_turn(
    unit: Unit,
    *,
    end_of_turn_cover: str,
) -> bool:
    """Thief L9 Supreme Sneak: keep Hide Invisible iff ending turn behind 3/4 or Total Cover.

    Returns True if Hide's Invisible condition is preserved, False if it ends.
    """
    pending = bool(_meta(unit).get("stealth_attack_pending", False))
    _update_meta(unit, stealth_attack_pending=None)
    if not pending:
        return has_hide_condition(unit)
    if end_of_turn_cover in {"three_quarters", "total"}:
        return True
    # Cover check failed: Hide's Invisible condition ends.
    unit.stealth_dc = None
    unit.conditions = [c for c in unit.conditions if c != "invisible"]
    return False


# ===========================================================================
# 6. WIZARD (EVOKER) — rules/SRD_CC_v5.2.pdf p. 82
# ===========================================================================


_FOLLOWUP_BASE_SPELL: dict[str, str] = {
    "sunbeam_bolt": "sunbeam",
    "moonbeam_move": "moonbeam",
    "flaming_sphere_ram": "flaming_sphere",
    "freezing_sphere_hurl": "freezing_sphere",
    "call_lightning_bolt": "call_lightning",
}


def has_sculpt_spells(unit: Unit) -> bool:
    """Wizard → Evoker → Level 6: Sculpt Spells, p. 82."""
    return unit.class_level >= 6 and is_subclass(unit, "wizard", "evoker")


def is_evocation_spell(spell_id: str) -> bool:
    base_id = _FOLLOWUP_BASE_SPELL.get(spell_id, spell_id)
    entry = SPELLS.get(base_id)
    return bool(entry and entry.get("school") == "evocation")


def is_wizard_evocation_spell(spell_id: str) -> bool:
    base_id = _FOLLOWUP_BASE_SPELL.get(spell_id, spell_id)
    entry = SPELLS.get(base_id)
    return bool(
        entry
        and entry.get("school") == "evocation"
        and "wizard" in entry.get("classes", [])
    )


def sculpt_spells_max_targets(caster: Unit, spell_id: str, spell_level: int) -> int:
    """Protect up to `1 + spell_level` other visible creatures on Evocation spells (p. 82)."""
    if not has_sculpt_spells(caster) or not is_evocation_spell(spell_id):
        return 0
    base_id = _FOLLOWUP_BASE_SPELL.get(spell_id, spell_id)
    base_level = int((SPELLS.get(base_id) or {}).get("level", 0))
    return 1 + max(0, int(spell_level), base_level)


def sculpt_spells_eligible_targets(
    caster: Unit,
    candidates: Iterable[Unit],
    units: Iterable[Unit],
) -> list[Unit]:
    """Other creatures caster can see within the spell's area (never self, p. 82)."""
    roster = list(units)
    return [
        u
        for u in candidates
        if u.id != caster.id
        and u.controller != "scenery"
        and not u.dead
        and observer_can_see(caster, u, roster)
        and would_have_los(caster, u, roster)
    ]


def set_sculpted_targets(
    caster: Unit,
    spell_id: str,
    spell_level: int,
    chosen_ids: Sequence[str],
    candidates: Iterable[Unit],
    units: Iterable[Unit],
) -> list[str]:
    """Validate and store Sculpt Spells protected IDs for the current cast."""
    cap = sculpt_spells_max_targets(caster, spell_id, spell_level)
    if cap <= 0:
        raise ValueError("Sculpt Spells applies only to Evocation spells cast by an Evoker L6+.")
    eligible_ids = {u.id for u in sculpt_spells_eligible_targets(caster, candidates, units)}
    unique_chosen = list(dict.fromkeys(chosen_ids))
    if len(unique_chosen) > cap:
        raise ValueError(f"Sculpt Spells can protect at most {cap} creature(s) for this spell.")
    invalid = [uid for uid in unique_chosen if uid not in eligible_ids]
    if invalid:
        raise ValueError("Sculpt Spells can only protect other creatures you can see in the area.")
    _update_meta(caster, sculpted_targets=unique_chosen)
    return unique_chosen


def is_sculpted_target(caster: Unit | None, target: Unit | None) -> bool:
    if caster is None or target is None:
        return False
    return target.id in _meta(caster).get("sculpted_targets", [])


def clear_sculpted_targets(caster: Unit) -> None:
    if _meta(caster).get("sculpted_targets") is not None:
        _update_meta(caster, sculpted_targets=None)


def sculpted_save_result(dc: int, ability: str) -> SaveResult:
    """Automatic saving throw success for a Sculpted ally (SRD p. 82)."""
    return SaveResult(
        d20=0,
        d20_other=None,
        modifier=0,
        extra=0,
        total=dc,
        dc=dc,
        success=True,
        ability=ability,
        advantage=False,
        disadvantage=False,
    )


def has_empowered_evocation(unit: Unit) -> bool:
    """Wizard → Evoker → Level 10: Empowered Evocation, p. 82."""
    return unit.class_level >= 10 and is_subclass(unit, "wizard", "evoker")


def empowered_evocation_bonus(
    caster: Unit,
    spell_id: str,
    *,
    already_applied_this_cast: bool = False,
) -> int:
    """Add INT modifier (optional -> min 0) to one damage roll of a Wizard Evocation spell."""
    if (
        already_applied_this_cast
        or not has_empowered_evocation(caster)
        or not is_wizard_evocation_spell(spell_id)
    ):
        return 0
    return max(0, ability_modifier(caster.intelligence))


# ===========================================================================
# 7. CLERIC (LIFE DOMAIN) — rules/SRD_CC_v5.2.pdf pp. 38, 40
# ===========================================================================

BLESSED_STRIKES_OPTIONS: tuple[str, ...] = ("divine_strike", "potent_spellcasting")
DIVINE_STRIKE_TYPES: tuple[str, ...] = ("radiant", "necrotic")


def has_blessed_healer(unit: Unit) -> bool:
    """Cleric → Life Domain → Level 6: Blessed Healer, p. 40."""
    return unit.class_level >= 6 and is_subclass(unit, "cleric", "life_domain")


def blessed_healer_amount(
    caster: Unit,
    *,
    slot_level: int,
    healed_recipient_ids: Iterable[str],
) -> int:
    """Heal self for `2 + slot_level` when casting a slotted heal on ≥1 other creature."""
    if not has_blessed_healer(caster) or slot_level < 1:
        return 0
    if caster.dead or caster.hp <= 0 or "healing_blocked" in caster.conditions:
        return 0
    if not any(uid != caster.id for uid in healed_recipient_ids):
        return 0
    return 2 + int(slot_level)


def has_blessed_strikes(unit: Unit) -> bool:
    """Cleric → Level 7: Blessed Strikes, p. 38."""
    return _kit(unit) == "cleric" and unit.class_level >= 7


def blessed_strikes_choice(unit: Unit) -> str:
    if not has_blessed_strikes(unit):
        return ""
    lc = getattr(unit, "level_choices", None) or {}
    return str(_meta(unit).get("blessed_strikes") or lc.get("blessed_strikes", ""))


def set_blessed_strikes_choice(unit: Unit, choice: str) -> str:
    if not has_blessed_strikes(unit):
        raise ValueError("Blessed Strikes requires Cleric level 7.")
    key = choice.lower().strip()
    if key not in BLESSED_STRIKES_OPTIONS:
        raise ValueError("Choose 'divine_strike' or 'potent_spellcasting'.")
    _update_meta(unit, blessed_strikes=key)
    return key


def divine_strike_eligible(
    attacker: Unit,
    *,
    own_turn: bool,
    is_weapon_attack: bool,
    used_this_turn: bool = False,
) -> bool:
    """Cleric L7 Divine Strike: 1/turn on your turn when hitting with a weapon."""
    return (
        blessed_strikes_choice(attacker) == "divine_strike"
        and own_turn
        and is_weapon_attack
        and not used_this_turn
        and not incapacitated(attacker)
    )


def divine_strike_damage(
    attacker: Unit,
    dice: Dice,
    *,
    damage_type: str = "radiant",
    critical: bool = False,
) -> tuple[int, str]:
    """1d8 Necrotic or Radiant (2d8 at L14; doubled on Critical Hit), SRD p. 38."""
    kind = damage_type.lower().strip()
    if kind not in DIVINE_STRIKE_TYPES:
        raise ValueError("Divine Strike deals Necrotic or Radiant damage.")
    base_dice = 2 if attacker.class_level >= 14 else 1
    return dice.roll(base_dice * (2 if critical else 1), 8), kind


def is_cleric_cantrip(spell_id: str) -> bool:
    entry = SPELLS.get(spell_id)
    return bool(entry and entry.get("level") == 0 and "cleric" in entry.get("classes", []))


def blessed_strikes_potent_cantrip_bonus(caster: Unit, spell_id: str) -> int:
    """Cleric L7 Potent Spellcasting: +WIS modifier to Cleric cantrip damage (p. 38)."""
    if blessed_strikes_choice(caster) != "potent_spellcasting":
        return 0
    if not is_cleric_cantrip(spell_id):
        return 0
    return max(0, ability_modifier(caster.wisdom))


def improved_blessed_strikes_temp_hp(caster: Unit, spell_id: str) -> int:
    """Cleric L14 Improved Blessed Strikes — Potent Spellcasting (SRD 5.2 p. 38):
    2 × WIS modifier Temporary Hit Points to self or a creature within 60 ft on Cleric cantrip damage.
    """
    if caster.class_level < 14 or blessed_strikes_choice(caster) != "potent_spellcasting":
        return 0
    if not is_cleric_cantrip(spell_id):
        return 0
    return max(0, 2 * ability_modifier(caster.wisdom))


def has_divine_intervention(unit: Unit) -> bool:
    """Cleric → Level 10: Divine Intervention, p. 38."""
    return _kit(unit) == "cleric" and unit.class_level >= 10


def divine_intervention_uses_remaining(unit: Unit) -> int:
    if not has_divine_intervention(unit):
        return 0
    return int(unit.feature_uses.get("divine_intervention", 1))


def reset_divine_intervention_long_rest(unit: Unit) -> None:
    if has_divine_intervention(unit):
        unit.feature_uses["divine_intervention"] = 1


def divine_intervention_eligible_spells(
    abilities_catalog: dict[str, Any] | None = None,
    *,
    cleric_level: int = 10,
) -> list[str]:
    """Any Cleric spell of level <= 5 that does not require a Reaction to cast (p. 38); L20 adds Wish."""
    if abilities_catalog is None:
        from srd.abilities import ABILITIES
        abilities_catalog = ABILITIES
    eligible: list[str] = []
    for spell_id, entry in sorted(SPELLS.items()):
        if "cleric" not in entry.get("classes", []):
            continue
        lvl = int(entry.get("level", 99))
        if not (0 <= lvl <= 5):
            continue
        ability = abilities_catalog.get(spell_id)
        if ability is not None and getattr(ability, "cost", None) == "reaction":
            continue
        eligible.append(spell_id)
    if cleric_level >= 20 and "wish" not in eligible:
        eligible.append("wish")
    return eligible


def divine_intervention_reason(unit: Unit) -> str | None:
    if not has_divine_intervention(unit):
        return "Requires Cleric level 10."
    if incapacitated(unit):
        return "Cannot use Divine Intervention while incapacitated."
    if not unit.action_available:
        return "Divine Intervention requires your Magic action."
    if divine_intervention_uses_remaining(unit) <= 0:
        return "Divine Intervention has already been used since your last Long Rest."
    return None


def consume_divine_intervention(
    unit: Unit,
    spell_id: str,
    *,
    abilities_catalog: dict[str, Any] | None = None,
    dice: Dice | None = None,
) -> dict[str, Any]:
    """Spend Divine Intervention (Magic action, 1/LR) to cast a L<=5 non-Reaction Cleric spell free.

    Level 20 Greater Divine Intervention (p. 38): may cast Wish, locking DI for 2d4 Long Rests.
    No spell slot and no Material components required (SRD p. 38).
    """
    reason = divine_intervention_reason(unit)
    if reason is not None:
        raise ValueError(reason)
    if spell_id not in divine_intervention_eligible_spells(abilities_catalog, cleric_level=unit.class_level):
        raise ValueError(
            "Divine Intervention requires a Cleric spell of level 5 or lower that does not take a Reaction (or Wish at level 20)."
        )
    unit.action_available = False
    unit.feature_uses["divine_intervention"] = divine_intervention_uses_remaining(unit) - 1
    cooldown = 0
    if spell_id == "wish" and unit.class_level >= 20:
        cooldown = dice.roll(2, 4) if dice is not None else 5
        unit.feature_uses["divine_intervention_cooldown_rests"] = cooldown
    grant: dict[str, Any] = {
        "spell_id": spell_id,
        "free_slot": True,
        "ignore_material": True,
    }
    if cooldown > 0:
        grant["cooldown_rests"] = cooldown
    _update_meta(unit, divine_intervention_cast=grant)
    return grant


# ===========================================================================
# 8. DRUID (CIRCLE OF THE LAND) — rules/SRD_CC_v5.2.pdf pp. 43, 46
# ===========================================================================

ELEMENTAL_FURY_OPTIONS: tuple[str, ...] = ("potent_spellcasting", "primal_strike")
PRIMAL_STRIKE_TYPES: tuple[str, ...] = ("cold", "fire", "lightning", "thunder")

# Druid → Circle of the Land Spells, rules/SRD_CC_v5.2.pdf p. 46.
CIRCLE_SPELLS_BY_LAND: dict[str, dict[int, tuple[str, ...]]] = {
    "arid": {
        3: ("blur", "burning_hands", "fire_bolt"),
        5: ("fireball",),
        7: ("blight",),
        9: ("wall_of_stone",),
    },
    "polar": {
        3: ("fog_cloud", "hold_person", "ray_of_frost"),
        5: ("sleet_storm",),
        7: ("ice_storm",),
        9: ("cone_of_cold",),
    },
    "temperate": {
        3: ("misty_step", "shocking_grasp", "sleep"),
        5: ("lightning_bolt",),
        7: ("freedom_of_movement",),
        9: ("tree_stride",),
    },
    "tropical": {
        3: ("acid_splash", "ray_of_sickness", "web"),
        5: ("stinking_cloud",),
        7: ("polymorph",),
        9: ("insect_plague",),
    },
}

# Druid → Circle of the Land → Level 10: Nature's Ward, rules/SRD_CC_v5.2.pdf p. 46.
NATURES_WARD_RESISTANCE: dict[str, str] = {
    "arid": "fire",
    "polar": "cold",
    "temperate": "lightning",
    "tropical": "poison",
}


def druid_land_type(unit: Unit) -> str:
    """Return active Circle of the Land terrain ('arid'|'polar'|'temperate'|'tropical')."""
    if unit.spell_selection is not None and unit.spell_selection.land:
        return str(unit.spell_selection.land[0]).lower()
    return str(_meta(unit).get("land_type", "")).lower()


def set_druid_land_type(unit: Unit, land: str) -> str:
    key = land.lower().strip()
    if key not in CIRCLE_SPELLS_BY_LAND:
        raise ValueError("Choose a Circle of the Land terrain: arid, polar, temperate, or tropical.")
    _update_meta(unit, land_type=key)
    return key


def circle_spells_for(
    land: str,
    level: int,
    *,
    leveled_only: bool = False,
) -> list[str]:
    """Circle of the Land spells prepared at `level` (p. 46)."""
    table = CIRCLE_SPELLS_BY_LAND.get(land.lower())
    if not table:
        return []
    spells: list[str] = []
    for req_level, names in sorted(table.items()):
        if level >= req_level:
            for name in names:
                if leveled_only:
                    entry = SPELLS.get(name)
                    if entry is not None and int(entry.get("level", 1)) == 0:
                        continue
                    if name in {"fire_bolt", "ray_of_frost", "shocking_grasp", "acid_splash"}:
                        continue
                spells.append(name)
    return spells


def has_natural_recovery(unit: Unit) -> bool:
    """Druid → Circle of the Land → Level 6: Natural Recovery, p. 46."""
    return unit.class_level >= 6 and is_subclass(unit, "druid", "circle_of_the_land")


def natural_recovery_cast_remaining(unit: Unit) -> int:
    if not has_natural_recovery(unit):
        return 0
    return int(unit.feature_uses.get("natural_recovery_cast", 1))


def natural_recovery_cast_reason(unit: Unit, spell_id: str | None = None) -> str | None:
    if not has_natural_recovery(unit):
        return "Requires Circle of the Land Druid level 6."
    if incapacitated(unit):
        return "Cannot use Natural Recovery while incapacitated."
    if natural_recovery_cast_remaining(unit) <= 0:
        return "Natural Recovery free Circle Spell has already been used since your last Long Rest."
    land = druid_land_type(unit)
    if not land:
        return "No Circle of the Land terrain selected."
    leveled = circle_spells_for(land, unit.class_level, leveled_only=True)
    if spell_id is not None and spell_id not in leveled:
        return "Natural Recovery free cast must be a level 1+ spell from your Circle Spells."
    return None


def consume_natural_recovery_cast(unit: Unit, spell_id: str) -> str:
    """Expend the 1/LR free Circle Spell cast without expending a spell slot (p. 46)."""
    reason = natural_recovery_cast_reason(unit, spell_id)
    if reason is not None:
        raise ValueError(reason)
    unit.feature_uses["natural_recovery_cast"] = natural_recovery_cast_remaining(unit) - 1
    _update_meta(unit, natural_recovery_free_spell=spell_id)
    return spell_id


def natural_recovery_slot_budget(unit: Unit) -> int:
    """Combined recovered slot levels <= ceil(Druid level / 2), max slot rank 5 (p. 46)."""
    if not has_natural_recovery(unit):
        return 0
    return (unit.class_level + 1) // 2


def natural_recovery_slots_available(unit: Unit) -> bool:
    return has_natural_recovery(unit) and not bool(unit.feature_uses.get("natural_recovery_slots_used", 0))


def use_natural_recovery_slots(unit: Unit, slot_ranks: Sequence[int]) -> list[int]:
    """Short Rest Natural Recovery: recover expended slots totaling <= ceil(level/2), max L5.

    Druid → Circle of the Land → Level 6: Natural Recovery, rules/SRD_CC_v5.2.pdf p. 46.
    """
    if not has_natural_recovery(unit):
        raise ValueError("Natural Recovery requires Circle of the Land Druid level 6.")
    if not natural_recovery_slots_available(unit):
        raise ValueError("Natural Recovery slot recovery has already been used since your last Long Rest.")
    ranks = [int(r) for r in slot_ranks]
    if not ranks:
        raise ValueError("Choose at least one expended spell slot to recover.")
    if any(r < 1 or r > 5 for r in ranks):
        raise ValueError("Natural Recovery can only recover spell slots of levels 1 through 5 (none level 6+).")
    budget = natural_recovery_slot_budget(unit)
    if sum(ranks) > budget:
        raise ValueError(f"Combined recovered slot levels ({sum(ranks)}) exceed budget ({budget}).")
    # Validate all requested slots are actually expended before mutating.
    counts: dict[int, int] = {}
    for rank in ranks:
        counts[rank] = counts.get(rank, 0) + 1
    for rank, qty in counts.items():
        cur = getattr(unit, f"spell_slots_{rank}", None)
        mx = getattr(unit, f"spell_slots_{rank}_max", None)
        if cur is None or mx is None:
            raise ValueError(f"Spell slot level {rank} is not tracked on this character.")
        if cur + qty > mx:
            raise ValueError(f"Cannot recover {qty} level {rank} slot(s); only {mx - cur} expended.")
    for rank, qty in counts.items():
        setattr(unit, f"spell_slots_{rank}", getattr(unit, f"spell_slots_{rank}") + qty)
    unit.feature_uses["natural_recovery_slots_used"] = 1
    return sorted(ranks)


def reset_natural_recovery_long_rest(unit: Unit) -> None:
    if has_natural_recovery(unit):
        unit.feature_uses["natural_recovery_cast"] = 1
        unit.feature_uses.pop("natural_recovery_slots_used", None)


def has_elemental_fury(unit: Unit) -> bool:
    """Druid → Level 7: Elemental Fury, p. 43."""
    return _kit(unit) == "druid" and unit.class_level >= 7


def elemental_fury_choice(unit: Unit) -> str:
    if not has_elemental_fury(unit):
        return ""
    lc = getattr(unit, "level_choices", None) or {}
    return str(_meta(unit).get("elemental_fury") or lc.get("elemental_fury", ""))


def set_elemental_fury_choice(unit: Unit, choice: str) -> str:
    if not has_elemental_fury(unit):
        raise ValueError("Elemental Fury requires Druid level 7.")
    key = choice.lower().strip()
    if key not in ELEMENTAL_FURY_OPTIONS:
        raise ValueError("Choose 'potent_spellcasting' or 'primal_strike'.")
    _update_meta(unit, elemental_fury=key)
    return key


def is_druid_cantrip(spell_id: str) -> bool:
    entry = SPELLS.get(spell_id)
    return bool(entry and entry.get("level") == 0 and "druid" in entry.get("classes", []))


def elemental_fury_potent_cantrip_bonus(caster: Unit, spell_id: str) -> int:
    """Druid L7 Potent Spellcasting: +WIS modifier to Druid cantrip damage (p. 43)."""
    if elemental_fury_choice(caster) != "potent_spellcasting":
        return 0
    if not is_druid_cantrip(spell_id):
        return 0
    return max(0, ability_modifier(caster.wisdom))


def primal_strike_eligible(
    attacker: Unit,
    *,
    own_turn: bool,
    is_weapon_or_beast_attack: bool,
    used_this_turn: bool = False,
) -> bool:
    """Druid L7 Primal Strike: 1/turn on weapon or Wild Shape Beast attack hit (p. 43)."""
    return (
        elemental_fury_choice(attacker) == "primal_strike"
        and own_turn
        and is_weapon_or_beast_attack
        and not used_this_turn
        and not incapacitated(attacker)
    )


def primal_strike_damage(
    attacker: Unit,
    dice: Dice,
    *,
    damage_type: str = "fire",
    critical: bool = False,
) -> tuple[int, str]:
    """1d8 Cold, Fire, Lightning, or Thunder (2d8 at L15; doubled on crit), p. 43."""
    kind = damage_type.lower().strip()
    if kind not in PRIMAL_STRIKE_TYPES:
        raise ValueError("Primal Strike deals Cold, Fire, Lightning, or Thunder damage.")
    base_dice = 2 if attacker.class_level >= 15 else 1
    return dice.roll(base_dice * (2 if critical else 1), 8), kind


def has_natures_ward(unit: Unit) -> bool:
    """Druid → Circle of the Land → Level 10: Nature's Ward, p. 46."""
    return unit.class_level >= 10 and is_subclass(unit, "druid", "circle_of_the_land")


def natures_ward_condition_immunities(unit: Unit) -> frozenset[str]:
    """Immunity to the Poisoned condition (SRD p. 46)."""
    return frozenset({"poisoned"}) if has_natures_ward(unit) else frozenset()


def natures_ward_damage_resistances(unit: Unit) -> frozenset[str]:
    """Resistance by land: Arid=Fire, Polar=Cold, Temperate=Lightning, Tropical=Poison."""
    if not has_natures_ward(unit):
        return frozenset()
    res = NATURES_WARD_RESISTANCE.get(druid_land_type(unit))
    return frozenset({res}) if res else frozenset()


def lands_aid_dice_count(unit: Unit) -> int:
    """Circle of the Land → Land's Aid scaling: 2d6 (L3–9), 3d6 (L10–13), 4d6 (L14+)."""
    return lands_aid_dice(unit.class_level)


# ===========================================================================
# 9. BARD (COLLEGE OF LORE) — rules/SRD_CC_v5.2.pdf pp. 31–35
# ===========================================================================


def bard_max_spell_slot_level(level: int) -> int:
    """Highest spell slot rank on the Bard Features table (p. 31): ceil(level / 2), max 9."""
    return min(9, (max(1, int(level)) + 1) // 2)


def has_magical_discoveries(unit: Unit) -> bool:
    """Bard → College of Lore → Level 6: Magical Discoveries, p. 35."""
    return unit.class_level >= 6 and is_subclass(unit, "bard", "college_of_lore")


def magical_discoveries_pool(level: int) -> list[str]:
    """Cantrips or spells with slots from Cleric, Druid, or Wizard lists (p. 35)."""
    max_rank = bard_max_spell_slot_level(level)
    allowed_lists = {"cleric", "druid", "wizard"}
    return sorted(
        spell_id
        for spell_id, entry in SPELLS.items()
        if allowed_lists.intersection(entry.get("classes", []))
        and 0 <= int(entry.get("level", 99)) <= max_rank
    )


def magical_discoveries(unit: Unit) -> tuple[str, ...]:
    raw = _meta(unit).get("magical_discoveries", [])
    return tuple(str(s) for s in raw) if isinstance(raw, list) else ()


def set_magical_discoveries(unit: Unit, spell_ids: Sequence[str]) -> tuple[str, ...]:
    """Select 2 always-prepared Cleric/Druid/Wizard spells for Lore Bard L6 (p. 35)."""
    if not has_magical_discoveries(unit):
        raise ValueError("Magical Discoveries requires College of Lore Bard level 6.")
    picks = [str(s) for s in spell_ids]
    if len(picks) != 2 or len(set(picks)) != 2:
        raise ValueError("Magical Discoveries requires exactly 2 distinct spells.")
    pool = set(magical_discoveries_pool(unit.class_level))
    invalid = [s for s in picks if s not in pool]
    if invalid:
        raise ValueError(f"Spell(s) not eligible for Magical Discoveries at level {unit.class_level}: {invalid}")
    _update_meta(unit, magical_discoveries=picks)
    for sid in picks:
        if sid not in unit.granted_abilities:
            unit.granted_abilities = [*unit.granted_abilities, sid]
    return tuple(picks)


def replace_magical_discovery(unit: Unit, old_spell: str, new_spell: str) -> tuple[str, ...]:
    """Replace one Magical Discoveries spell upon gaining a Bard level (p. 35)."""
    current = list(magical_discoveries(unit))
    if old_spell not in current:
        raise ValueError(f"{old_spell} is not currently in Magical Discoveries.")
    updated = [new_spell if s == old_spell else s for s in current]
    return set_magical_discoveries(unit, updated)


def has_countercharm(unit: Unit) -> bool:
    """Bard → Level 7: Countercharm, p. 33."""
    return _kit(unit) == "bard" and unit.class_level >= 7


def can_use_countercharm(
    bard: Unit,
    target: Unit,
    *,
    save_result: SaveResult,
    condition: str | None,
) -> bool:
    """Reaction when you or a creature within 30 ft fails a Charmed/Frightened save (p. 33)."""
    if (
        not has_countercharm(bard)
        or incapacitated(bard)
        or not bard.reaction_available
        or save_result.success
        or condition not in {"charmed", "frightened"}
        or target.dead
    ):
        return False
    return footprint_distance(bard, target) <= 6


def resolve_countercharm_reroll(
    bard: Unit,
    target: Unit,
    save_result: SaveResult,
    *,
    condition: str | None,
    dice: Dice,
) -> SaveResult:
    """Spend Bard's Reaction to reroll the failed Charmed/Frightened save with Advantage (p. 33)."""
    if not can_use_countercharm(bard, target, save_result=save_result, condition=condition):
        raise ValueError("Countercharm cannot be used on this saving throw.")
    bard.reaction_available = False
    from srd.epic_boons import end_merge_with_shadows
    end_merge_with_shadows(bard, reason="Reaction")
    first, second = dice.d20(), dice.d20()
    face, other = max(first, second), min(first, second)
    total = face + save_result.modifier + save_result.extra
    return SaveResult(
        d20=face,
        d20_other=other,
        modifier=save_result.modifier,
        extra=save_result.extra,
        total=total,
        dc=save_result.dc,
        success=total >= save_result.dc,
        ability=save_result.ability,
        advantage=True,
        disadvantage=False,
    )


def has_magical_secrets(unit: Unit) -> bool:
    """Bard → Level 10: Magical Secrets, p. 33."""
    return _kit(unit) == "bard" and unit.class_level >= 10


def magical_secrets_pool(level: int) -> list[str]:
    """Level 1+ spells from Bard, Cleric, Druid, or Wizard lists up to max slot level (p. 33)."""
    if level < 10:
        return []
    max_rank = bard_max_spell_slot_level(level)
    allowed_lists = {"bard", "cleric", "druid", "wizard"}
    return sorted(
        spell_id
        for spell_id, entry in SPELLS.items()
        if allowed_lists.intersection(entry.get("classes", []))
        and 1 <= int(entry.get("level", 99)) <= max_rank
    )


def bard_l6_12_inspiration_die(level: int) -> int:
    """Bard Features table (p. 31): d6 (L1–4), d8 (L5–9), d10 (L10–14), d12 (L15+)."""
    return bardic_inspiration_die(level)


# ===========================================================================
# 10. SORCERER (DRACONIC SORCERY) — rules/SRD_CC_v5.2.pdf pp. 64–70
# ===========================================================================

DRACONIC_ELEMENTS: tuple[str, ...] = ("acid", "cold", "fire", "lightning", "poison")


def has_elemental_affinity(unit: Unit) -> bool:
    """Sorcerer → Draconic Sorcery → Level 6: Elemental Affinity, p. 70."""
    return unit.class_level >= 6 and is_subclass(unit, "sorcerer", "draconic_sorcery")


def draconic_affinity_element(unit: Unit) -> str:
    if not has_elemental_affinity(unit):
        return ""
    return str(_meta(unit).get("draconic_element", "")).lower()


def set_draconic_affinity_element(unit: Unit, element: str) -> str:
    """Choose Acid, Cold, Fire, Lightning, or Poison for Draconic Elemental Affinity (p. 70)."""
    if not has_elemental_affinity(unit):
        raise ValueError("Elemental Affinity requires Draconic Sorcery Sorcerer level 6.")
    key = element.lower().strip()
    if key not in DRACONIC_ELEMENTS:
        raise ValueError("Choose Acid, Cold, Fire, Lightning, or Poison.")
    _update_meta(unit, draconic_element=key)
    return key


def elemental_affinity_resistances(unit: Unit) -> frozenset[str]:
    """Resistance to chosen draconic damage type (p. 70)."""
    elem = draconic_affinity_element(unit)
    return frozenset({elem}) if elem else frozenset()


def elemental_affinity_damage_bonus(
    caster: Unit,
    damage_type: str,
    *,
    is_spell: bool = True,
    already_applied_this_cast: bool = False,
) -> int:
    """Add CHA modifier to one damage roll of a spell dealing your draconic element (p. 70)."""
    if already_applied_this_cast or not is_spell:
        return 0
    elem = draconic_affinity_element(caster)
    if not elem or damage_type.lower() != elem:
        return 0
    return max(0, ability_modifier(caster.charisma))


def has_sorcery_incarnate(unit: Unit) -> bool:
    """Sorcerer → Level 7: Sorcery Incarnate, p. 66."""
    return _kit(unit) == "sorcerer" and unit.class_level >= 7


def innate_sorcery_active(unit: Unit) -> bool:
    return "innate_sorcery" in unit.conditions or unit.timed_conditions.get("innate_sorcery", 0) > 0


def sorcery_incarnate_activate_reason(unit: Unit) -> str | None:
    """Bonus Action + 2 SP to activate Innate Sorcery when no normal uses remain (p. 66)."""
    if not has_sorcery_incarnate(unit):
        return "Requires Sorcerer level 7."
    if incapacitated(unit):
        return "Cannot use Sorcery Incarnate while incapacitated."
    if not unit.bonus_available:
        return "Sorcery Incarnate requires your Bonus Action."
    if innate_sorcery_active(unit):
        return "Innate Sorcery is already active."
    if unit.feature_uses.get("innate_sorcery", 0) > 0:
        return "You still have normal Innate Sorcery uses remaining."
    if unit.feature_uses.get("sorcery_points", 0) < 2:
        return "Need 2 Sorcery Points to activate Innate Sorcery."
    return None


def activate_sorcery_incarnate(unit: Unit) -> None:
    """Spend Bonus Action and 2 Sorcery Points to activate Innate Sorcery for 1 minute (10 rounds)."""
    reason = sorcery_incarnate_activate_reason(unit)
    if reason is not None:
        raise ValueError(reason)
    unit.bonus_available = False
    unit.feature_uses["sorcery_points"] -= 2
    if "innate_sorcery" not in unit.conditions:
        unit.conditions = sorted(set(unit.conditions) | {"innate_sorcery"})
    unit.timed_conditions["innate_sorcery"] = 10


def max_metamagic_per_spell(unit: Unit) -> int:
    """Up to 2 Metamagic options per spell while Innate Sorcery is active at Sorcerer L7+ (p. 66)."""
    if has_sorcery_incarnate(unit) and innate_sorcery_active(unit):
        return 2
    return 1


def dual_metamagic_readied(unit: Unit) -> tuple[str, ...]:
    raw = _meta(unit).get("dual_metamagic", [])
    if isinstance(raw, list) and raw:
        return tuple(str(m) for m in raw)
    return (unit.metamagic_readied,) if unit.metamagic_readied else ()


def ready_dual_metamagic(unit: Unit, options: Sequence[str]) -> tuple[str, ...]:
    """Ready 1 or 2 Metamagic options for the next spell cast (Sorcery Incarnate p. 66)."""
    chosen = [str(opt).lower().strip() for opt in options if str(opt).strip()]
    if not chosen:
        _update_meta(unit, dual_metamagic=None)
        unit.metamagic_readied = ""
        return ()
    cap = max_metamagic_per_spell(unit)
    if len(chosen) > cap:
        raise ValueError(f"You can apply at most {cap} Metamagic option(s) to a spell right now.")
    if len(set(chosen)) != len(chosen):
        raise ValueError("Choose distinct Metamagic options.")
    total_sp = 0
    for key in chosen:
        if key not in METAMAGIC:
            raise ValueError(f"Unknown Metamagic option: {key}")
        if not metamagic_known(unit, key):
            raise ValueError(f"Metamagic option '{key}' is not known.")
        total_sp += METAMAGIC_COSTS[key]
    if unit.feature_uses.get("sorcery_points", 0) < total_sp:
        raise ValueError(f"Need {total_sp} Sorcery Points for {chosen}.")
    _update_meta(unit, dual_metamagic=chosen)
    unit.metamagic_readied = chosen[0]
    return tuple(chosen)


def consume_dual_metamagic(unit: Unit) -> tuple[str, ...]:
    """Spend SP for all readied Metamagic options and clear readiness."""
    chosen = dual_metamagic_readied(unit)
    if not chosen:
        return ()
    total_sp = sum(METAMAGIC_COSTS[k] for k in chosen)
    if unit.feature_uses.get("sorcery_points", 0) < total_sp:
        raise ValueError(f"Need {total_sp} Sorcery Points for {chosen}.")
    unit.feature_uses["sorcery_points"] -= total_sp
    _update_meta(unit, dual_metamagic=None)
    unit.metamagic_readied = ""
    return chosen


# ===========================================================================
# Cross-class unified passive helpers (resistances, speed, rest resets)
# ===========================================================================


def l6_12_damage_resistances(unit: Unit) -> frozenset[str]:
    """Passive damage resistances: Nature's Ward, Elemental Affinity, Species traits & Fiendish Resilience."""
    from srd.c5_species import species_damage_resistances
    from srd.c5_warlock import warlock_damage_resistances
    return (
        natures_ward_damage_resistances(unit)
        | elemental_affinity_resistances(unit)
        | frozenset(species_damage_resistances(unit))
        | frozenset(warlock_damage_resistances(unit))
    )


def l6_12_speed_delta_squares(unit: Unit) -> int:
    """Net L6–L12 speed delta in 5-ft squares: Roving (+2) minus Hamstring Blow (-3)."""
    return roving_speed_bonus_squares(unit) - hamstring_speed_penalty_squares(unit)


def apply_l6_12_short_rest(unit: Unit) -> None:
    """Short Rest updates for L6–L12 class features (Relentless Rage DC, Tireless Exhaustion)."""
    reset_relentless_rage_rest(unit)
    apply_tireless_short_rest_exhaustion(unit)


def apply_l6_12_long_rest(unit: Unit) -> None:
    """Long Rest updates for all L6–L12 class features."""
    reset_indomitable_long_rest(unit)
    reset_relentless_rage_rest(unit)
    reset_tireless_long_rest(unit)
    reset_divine_intervention_long_rest(unit)
    reset_natural_recovery_long_rest(unit)


# ===========================================================================
# Ability Catalog Installer
# ===========================================================================


def install_c5_l6_12_class_abilities(abilities: dict[str, Any], definition: Any = None) -> None:
    """Register all Level 6–12 active class feature abilities into `abilities`."""
    if definition is None:
        from srd.abilities import AbilityDef
        definition = AbilityDef

    abilities["abjure_foes"] = definition(
        id="abjure_foes",
        label="Abjure Foes",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=60,
        touch=False,
        max_targets=5,
        target_filter="hostile",
        multi_confirm=True,
        icon="abjure_foes",
        delivery="sound",
        save_ability="WIS",
        requires_seen=True,
        resource="channel_divinity",
        description=(
            "Magic action. Spend 1 Channel Divinity. Up to CHA mod (min 1) visible foes within 60 ft "
            "make a Wisdom save or are Frightened for 1 minute (ends on damage) and limited to one of "
            "move, action, or Bonus Action per turn."
        ),
    )
    abilities["brutal_strike"] = definition(
        id="brutal_strike",
        label="Brutal Strike",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="brutal_strike",
        delivery="buff",
        description=(
            "No Action (1/turn with Reckless Attack). Forgo Advantage on one Strength attack without "
            "Disadvantage to deal +1d10 damage and apply Forceful Blow or Hamstring Blow."
        ),
    )
    abilities["tactical_master"] = definition(
        id="tactical_master",
        label="Tactical Master",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="tactical_master",
        delivery="buff",
        description=(
            "No Action. Replace a mastered weapon's mastery property with Push, Sap, or Slow "
            "for your next attack."
        ),
    )
    abilities["tireless"] = definition(
        id="tireless",
        label="Tireless",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="tireless",
        delivery="buff",
        resource="tireless",
        description=(
            "Magic action (WIS mod/Long Rest, min 1). Gain 1d8 + WIS mod (min 1) Temporary Hit Points."
        ),
    )
    abilities["divine_intervention"] = definition(
        id="divine_intervention",
        label="Divine Intervention",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="divine_intervention",
        delivery="buff",
        resource="divine_intervention",
        description=(
            "Magic action (1/Long Rest). Cast any non-Reaction Cleric spell of level 5 or lower "
            "without expending a spell slot or needing Material components."
        ),
    )
    abilities["natural_recovery_cast"] = definition(
        id="natural_recovery_cast",
        label="Natural Recovery (Circle Spell)",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="natural_recovery_cast",
        delivery="buff",
        resource="natural_recovery_cast",
        description=(
            "No Action (1/Long Rest). Cast one prepared level 1+ Circle Spell without expending a spell slot."
        ),
    )
    abilities["sorcery_incarnate"] = definition(
        id="sorcery_incarnate",
        label="Sorcery Incarnate",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=10,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="sorcery_incarnate",
        delivery="buff",
        resource="sorcery_points",
        resource_cost=2,
        description=(
            "Bonus Action. When out of Innate Sorcery uses, spend 2 Sorcery Points to activate "
            "Innate Sorcery for 1 minute; while active, you may use up to 2 Metamagic options per spell."
        ),
    )
    abilities["indomitable"] = definition(
        id="indomitable",
        label="Indomitable",
        kind="class_feature",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="indomitable",
        delivery="buff",
        resource="indomitable",
        description=(
            "Trigger (1/Long Rest): On a failed saving throw, reroll it with a bonus equal to your "
            "Fighter level. You must use the new roll."
        ),
    )
    abilities["countercharm"] = definition(
        id="countercharm",
        label="Countercharm",
        kind="class_feature",
        cost="reaction",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="countercharm",
        delivery="sound",
        description=(
            "Reaction. When you or a creature within 30 ft fails a saving throw against Charmed "
            "or Frightened, cause the save to be rerolled with Advantage."
        ),
    )
    abilities["retaliation"] = definition(
        id="retaliation",
        label="Retaliation",
        kind="class_feature",
        cost="reaction",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon="retaliation",
        delivery="melee",
        description=(
            "Reaction. When you take damage from a creature within 5 ft, make one melee weapon "
            "or Unarmed Strike attack against that creature."
        ),
    )
