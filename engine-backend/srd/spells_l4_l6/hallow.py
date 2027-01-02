"""Hallow (Level 5 Abjuration, Cleric) — pure SRD 5.2 specification and validation.

Canonical source: Spell Descriptions -> Hallow (pp. 138-139) and Longer Casting
Times (p. 105), rules/SRD_CC_v5.2.1.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

from typing import Any, Iterable

from srd.c5_l4_l6_spells import SpellSpec

HALLOW_COST_GP = 1000
HALLOW_CASTING_ROUNDS = 14400  # 24 hours (6-second rounds)
HALLOW_MAX_RADIUS_FEET = 60

# Exact SRD 5.2 p. 138 Hallowed Ward creature types.
HALLOW_WARD_TYPES: tuple[str, ...] = (
    "aberration",
    "celestial",
    "elemental",
    "fey",
    "fiend",
    "undead",
)

# Exact SRD 5.2 pp. 138-139 Extra Effect list (10 effects).
HALLOW_EXTRA_EFFECTS: tuple[str, ...] = (
    "courage",
    "darkness",
    "daylight",
    "peaceful_rest",
    "extradimensional_interference",
    "fear",
    "resistance",
    "silence",
    "tongues",
    "vulnerability",
)

HALLOW_DAMAGE_TYPES: tuple[str, ...] = (
    "acid",
    "bludgeoning",
    "cold",
    "fire",
    "force",
    "lightning",
    "necrotic",
    "piercing",
    "poison",
    "psychic",
    "radiant",
    "slashing",
    "thunder",
)

HALLOW_COMBAT_RESTRICTED_REASON = (
    "Hallow requires a 24-hour casting time during exploration "
    "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf p. 105)."
)

SPELL_SPEC = SpellSpec(
    id="hallow",
    name="Hallow",
    level=5,
    school="abjuration",
    srd_page=138,
    casting_time="24 hours",
    range_feet=5,
    components="V, S, M",
    material_cost_gp=HALLOW_COST_GP,
    material_consumed=True,
    concentration=False,
    duration_rounds=0,  # Until dispelled
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "hallow": {
        "name": "Hallow",
        "level": 5,
        "school": "abjuration",
        "classes": ["cleric"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"hallow"})


def validate_hallow_config(
    *,
    excluded_types: Iterable[str],
    extra_effect: str,
    radius_feet: int = HALLOW_MAX_RADIUS_FEET,
    affected_types: Iterable[str] = (),
    damage_type: str = "",
) -> dict[str, Any]:
    """Validate and normalize a Hallow ward configuration (SRD 5.2 pp. 138-139)."""
    if type(radius_feet) is not int or not (1 <= radius_feet <= HALLOW_MAX_RADIUS_FEET):
        raise ValueError(f"Hallow radius must be an integer from 1 to {HALLOW_MAX_RADIUS_FEET} feet.")
    norm_excluded = sorted({str(t).strip().lower() for t in excluded_types if str(t).strip()})
    if not norm_excluded or not set(norm_excluded) <= set(HALLOW_WARD_TYPES):
        raise ValueError(
            "Hallow ward types must be a non-empty subset of: "
            + ", ".join(HALLOW_WARD_TYPES)
            + "."
        )
    effect = str(extra_effect).strip().lower()
    if effect not in HALLOW_EXTRA_EFFECTS:
        raise ValueError(f"Unsupported Hallow extra effect: {extra_effect!r}.")
    dmg = str(damage_type).strip().lower()
    if effect in {"resistance", "vulnerability"}:
        if dmg not in HALLOW_DAMAGE_TYPES:
            raise ValueError(f"Hallow {effect} requires a valid damage type.")
    else:
        dmg = ""
    norm_affected = sorted({str(t).strip().lower() for t in affected_types if str(t).strip()})
    return {
        "radius_feet": radius_feet,
        "excluded_types": norm_excluded,
        "extra_effect": effect,
        "affected_types": norm_affected,
        "damage_type": dmg,
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Hallow (exploration-only due to 24-hour casting time, p. 105)."""
    abilities["hallow"] = definition(
        id="hallow",
        label="Hallow",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="hallow",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        disabled_reason=HALLOW_COMBAT_RESTRICTED_REASON,
        description=(
            "24 hours (Touch; 1,000+ GP incense consumed). Until dispelled, ward an area "
            "up to 60-ft radius against chosen Aberration, Celestial, Elemental, Fey, Fiend, "
            "or Undead types and bind one Extra Effect (Courage, Darkness, Daylight, "
            "Peaceful Rest, Extradimensional Interference, Fear, Resistance, Silence, "
            "Tongues, or Vulnerability)."
        ),
    )
