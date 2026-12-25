"""Divination (Level 4 Divination Ritual, Cleric/Druid/Wizard) — pure SRD 5.2 spec & helpers.

Canonical source: Spell Descriptions -> Divination (p. 125),
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation contracts A2 + A4 in docs/c5-l4-l6-spell-adaptations.md;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

DIVINATION_COST_GP = 25
DIVINATION_WINDOW_DAYS = 7
DIVINATION_PAID_ROUNDS = 1
DIVINATION_RITUAL_ROUNDS = 100  # +10 minutes (Spellcasting -> Rituals, p. 105)

SPELL_SPEC = SpellSpec(
    id="divination",
    name="Divination",
    level=4,
    school="divination",
    srd_page=125,
    casting_time="Action or Ritual",
    range_feet=0,
    components="V, S, M",
    material_cost_gp=DIVINATION_COST_GP,
    material_consumed=True,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="utility_action",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "divination": {
        "name": "Divination",
        "level": 4,
        "school": "divination",
        "classes": ["cleric", "druid", "wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"divination"})
CHOICE_IDS: frozenset[str] = frozenset({"divination"})


def divination_no_answer_chance_pct(casts_since_long_rest: int) -> int:
    """SRD p. 125: cumulative 25% chance of no answer for each casting after the first."""
    if casts_since_long_rest <= 0:
        return 0
    return min(100, int(casts_since_long_rest) * 25)


def unit_divination_casts(unit: Any) -> int:
    """Return tracked Divination casts since the caster's last Long Rest."""
    uses = getattr(unit, "feature_uses", None)
    if not isinstance(uses, dict):
        return 0
    return max(0, int(uses.get("divination_casts", 0) or 0))


def record_unit_divination_cast(unit: Any, count: int | None = None) -> int:
    """Increment (or set) the caster's per-Long-Rest Divination counter."""
    uses = getattr(unit, "feature_uses", None)
    if not isinstance(uses, dict):
        return 1
    nxt = (unit_divination_casts(unit) + 1) if count is None else max(0, int(count))
    uses["divination_casts"] = nxt
    return nxt


def reset_unit_divination_casts(unit: Any) -> None:
    """Clear the caster's Divination repeat counter on Long Rest."""
    uses = getattr(unit, "feature_uses", None)
    if isinstance(uses, dict):
        uses.pop("divination_casts", None)


def can_cast_divination_ritual(unit: Any) -> bool:
    """SRD p. 105 & p. 125: Cleric/Druid/Wizard with Divination prepared (or Wizard spellbook)."""
    kit = str(getattr(unit, "class_kit", "") or "").strip().lower()
    if kit not in {"cleric", "druid", "wizard"}:
        return False
    if "divination" in (getattr(unit, "granted_abilities", None) or ()):
        return True
    sel = getattr(unit, "spell_selection", None)
    if sel is None:
        return False
    if "divination" in (getattr(sel, "prepared", None) or ()):
        return True
    return kit == "wizard" and "divination" in (getattr(sel, "spellbook", None) or ())


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Divination in the shared ability catalog (1-Action combat + exploration/Ritual)."""
    abilities["divination"] = definition(
        id="divination",
        label="Divination",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="divination",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        description=(
            "Action or Ritual (Cleric, Druid, Wizard; SRD 5.2 p. 125). Consumes 25 GP "
            "incense during exploration. Ask one question about a supported event within 7 days "
            "for a truthful authored reply; each cast after the first before a Long Rest "
            "adds a cumulative 25% chance of no answer."
        ),
    )
