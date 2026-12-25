"""Spellcasting components (V, S, M) and Subtle Spell checks.

Canonical rules: Spellcasting → Components pp105–106, Sorcerer → Subtle Spell p67,
Rules Glossary → Hide p183, Equipment → Two-Handed p214, Silence p162,
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

Accepted bounded adaptation (28 November 2026):
- Enforce Verbal (Silence / silenced) and Somatic/Material free-hand checks when
  both hands are occupied (dual weapons, weapon + carried light, weapon + shield
  on non-Holy-Symbol classes, or all free hands occupied by grapples).
- Exempt Two-Handed weapons held between attacks (SRD p214) and Cleric/Paladin
  shields (Holy Symbol focus leeway until W7 free draw/stow ships).
- Subtle Spell (1 Sorcery Point) removes V, S, and non-costly/non-consumed M;
  costly or consumed M components still require a free hand (SRD p67).
"""

from __future__ import annotations

from collections.abc import Iterable

from models import Unit
from srd.grapple import held_by
from srd.wave_b import NON_VERBAL_SPELLS, SILENCE_CAST_REASON, in_silence_sphere

FREE_HAND_CAST_REASON = "Requires a free hand for Somatic or Material components."
COSTLY_MATERIAL_HAND_REASON = (
    "Subtle Spell cannot omit a costly or consumed Material component; a free hand is required."
)

# Verified directly against rules/SRD_CC_v5.2.pdf Spell Descriptions.
# Spells whose ONLY component is Verbal (V) — no Somatic or Material component.
VERBAL_ONLY_SPELLS: frozenset[str] = frozenset({
    "blindness_deafness",
    "blur",
    "command",
    "dissonant_whispers",
    "divine_smite",
    "ensnaring_strike",
    "faerie_fire",
    "healing_word",
    "hunters_mark",
    "knock",
    "mass_healing_word",
    "misty_step",
    "prayer_of_healing",
    "searing_smite",
    "shining_smite",
    "thaumaturgy",
    "vicious_mockery",
})

# Spells whose Material (M) component specifies a cost or is consumed by the spell.
# Subtle Spell (SRD p67) removes V and S, but CANNOT omit these Material components.
# Note: True Strike's M component is the weapon already held to make the attack.
COSTLY_OR_CONSUMED_M_SPELLS: frozenset[str] = frozenset({
    "arcane_lock",
    "augury",
    "bless",
    "chromatic_orb",
    "continual_flame",
    "find_familiar",
    "gentle_repose",
    "identify",
    "illusory_script",
    "magic_mouth",
    "protection_from_evil_and_good",
    "revivify",
    "warding_bond",
})

# Already-conjured attack activations (not a fresh spell casting).
_NON_CASTING_SPELL_ACTIVATIONS: frozenset[str] = frozenset({
    "flame_blade_attack",
    "hurl_flame",
    "call_lightning_bolt",
    "vampiric_touch_strike",
})


def requires_verbal(ability_id: str, ability_kind: str = "spell") -> bool:
    """True when casting this spell requires a Verbal (V) component (SRD 5.2)."""
    if ability_kind not in {"spell", "cantrip"}:
        return False
    if ability_id in _NON_CASTING_SPELL_ACTIVATIONS:
        return False
    return ability_id not in NON_VERBAL_SPELLS


def requires_somatic_or_material(ability_id: str, ability_kind: str = "spell") -> bool:
    """True when casting this spell requires a Somatic (S) or Material (M) hand."""
    if ability_kind not in {"spell", "cantrip"}:
        return False
    if ability_id in _NON_CASTING_SPELL_ACTIVATIONS or ability_id == "true_strike":
        return False
    return ability_id not in VERBAL_ONLY_SPELLS


def has_costly_or_consumed_material(ability_id: str, ability_kind: str = "spell") -> bool:
    """True when the spell's Material component has a specified cost or is consumed."""
    if ability_kind not in {"spell", "cantrip"}:
        return False
    return ability_id in COSTLY_OR_CONSUMED_M_SPELLS


def casting_free_hands(caster: Unit, units: Iterable[Unit]) -> int:
    """Free hands available to perform Somatic or Material components.

    Two-Handed weapons require two hands only when attacking (SRD p214), so a
    unit holding a lone Two-Handed weapon still has one hand free between attacks
    unless that hand is occupied by a grapple.
    """
    base = caster.free_hands
    if (
        base == 0
        and "two_handed" in caster.weapon_properties
        and not caster.offhand_profile
        and not caster.carried_light
    ):
        base = 1
    return max(0, base - len(held_by(caster, units)))


def holy_symbol_shield_exemption(caster: Unit, units: Iterable[Unit]) -> bool:
    """Bounded shield-caster leeway (Cleric/Paladin Holy Symbol & starter Druid shield) until W7 draw/stow lands."""
    return (
        caster.class_kit in {"cleric", "paladin", "druid"}
        and caster.free_hands == 0
        and "two_handed" not in caster.weapon_properties
        and not caster.offhand_profile
        and not caster.carried_light
        and not held_by(caster, units)
    )


def subtle_spell_active(caster: Unit, ability, *, allow_readied: bool = True) -> bool:
    """True when Subtle Spell is legally applied to this spell casting."""
    if ability.kind not in {"spell", "cantrip"}:
        return False
    if (
        caster.metamagic_cast.get("spell") == ability.id
        and caster.metamagic_cast.get("modifier") == "subtle"
    ):
        return True
    readied = getattr(ability, "metamagic", "") == "subtle" or (
        allow_readied and caster.metamagic_readied == "subtle"
    )
    if not readied:
        return False
    from srd.metamagic import COSTS, known

    return known(caster, "subtle") and caster.feature_uses.get("sorcery_points", 0) >= COSTS["subtle"]


def component_block_reason(
    caster: Unit,
    ability,
    units: Iterable[Unit],
    *,
    subtle: bool | None = None,
) -> str | None:
    """Return an English blocking reason if V/S/M requirements fail, else None."""
    if ability.kind not in {"spell", "cantrip"}:
        return None
    if ability.id in _NON_CASTING_SPELL_ACTIVATIONS:
        return None
    # Equipment → Armor Training p92/p177: cannot cast spells while wearing untrained armor.
    from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor
    if unit_untrained_armor(caster):
        return UNTRAINED_ARMOR_CAST_REASON
    is_subtle = subtle_spell_active(caster, ability) if subtle is None else subtle

    if requires_verbal(ability.id, ability.kind) and not is_subtle:
        if "silenced" in caster.conditions or in_silence_sphere(caster, units):
            return SILENCE_CAST_REASON

    if requires_somatic_or_material(ability.id, ability.kind):
        roster = list(units)
        has_hand = casting_free_hands(caster, roster) > 0 or holy_symbol_shield_exemption(caster, roster)
        if not has_hand:
            if is_subtle:
                if has_costly_or_consumed_material(ability.id, ability.kind):
                    return COSTLY_MATERIAL_HAND_REASON
                return None
            return FREE_HAND_CAST_REASON

    return None


def breaks_hide_on_cast(caster: Unit, ability) -> bool:
    """Rules Glossary → Hide p183: casting breaks Hide only for Verbal spells.

    Attack-roll spells still end Hide separately on the attack roll. Non-spell
    Magic actions keep their existing Hide-breaking behavior.
    """
    if ability.kind not in {"spell", "cantrip"}:
        return True
    if not requires_verbal(ability.id, ability.kind):
        return False
    return not subtle_spell_active(caster, ability)
