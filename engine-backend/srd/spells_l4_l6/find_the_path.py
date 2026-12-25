"""Find the Path (Level 6 Divination, Bard/Cleric/Druid) — pure SRD 5.2 spec & helpers (TKT-100).

Canonical source: Spell Descriptions -> Find the Path (p. 131),
rules/SRD_CC_v5.2.pdf (SRD 5.2); adaptation contracts A1 + A4 in
docs/c5-l4-l6-spell-adaptations.md; attribution in repo-root NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

FIND_THE_PATH_ID = "find_the_path"
FIND_THE_PATH_FOCUS_MIN_GP = 100  # non-consumed divination tools worth 100+ GP (SRD 5.2 p. 131)
FIND_THE_PATH_CASTING_ROUNDS = 10  # 1 minute = 10 rounds
FIND_THE_PATH_DURATION_ROUNDS = 14400  # 1 day = 24 hours * 600 rounds/hour

SPELL_SPEC = SpellSpec(
    id=FIND_THE_PATH_ID,
    name="Find the Path",
    level=6,
    school="divination",
    srd_page=131,
    casting_time="1 minute",
    range_feet=0,
    components="V, S, M",
    material_cost_gp=FIND_THE_PATH_FOCUS_MIN_GP,
    material_consumed=False,
    concentration=True,
    duration_rounds=FIND_THE_PATH_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    FIND_THE_PATH_ID: {
        "name": "Find the Path",
        "level": 6,
        "school": "divination",
        "classes": ["bard", "cleric", "druid"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({FIND_THE_PATH_ID})
ICON_IDS: frozenset[str] = frozenset({FIND_THE_PATH_ID})

FOCUS_ITEM_IDS: frozenset[str] = frozenset(
    {"divination_tools", "divination_tools_100gp", "find_the_path_focus"}
)

VAGUE_DESTINATION_PREFIXES: tuple[str, ...] = (
    "a ",
    "an ",
    "any ",
    "some ",
    "nearest ",
    "closest ",
)


@dataclass(frozen=True)
class DestinationValidation:
    valid: bool
    reason: str | None = None
    message: str = ""


def validate_find_the_path_destination(
    destination_id: str | None,
    *,
    destination_name: str = "",
    familiar: bool = True,
    plane: str = "material",
    caster_plane: str = "material",
    moving: bool = False,
    unspecific: bool = False,
) -> DestinationValidation:
    """Validate a Find the Path destination per SRD 5.2 p. 131.

    The spell fails if the destination is on another plane of existence, moving
    (such as a mobile fortress), unspecific (such as 'a green dragon's lair'),
    or a location the caster is not familiar with.
    """
    dest = (destination_id or "").strip()
    label = (destination_name or dest).strip()
    if unspecific or not dest or label.lower().startswith(VAGUE_DESTINATION_PREFIXES):
        return DestinationValidation(
            valid=False,
            reason="unspecific",
            message="Find the Path fails: destination must be a specific fixed place, not a vague description.",
        )
    if moving:
        return DestinationValidation(
            valid=False,
            reason="moving",
            message="Find the Path fails: cannot target a moving destination.",
        )
    if (plane or "material").strip().lower() != (caster_plane or "material").strip().lower():
        return DestinationValidation(
            valid=False,
            reason="other_plane",
            message="Find the Path fails: destination is on another plane of existence.",
        )
    if not familiar:
        return DestinationValidation(
            valid=False,
            reason="unfamiliar",
            message="Find the Path fails: you must be familiar with the named location.",
        )
    return DestinationValidation(valid=True)


def has_divination_tools_focus(unit: Any, session: Any | None = None) -> bool:
    """SRD 5.2 p. 131 & A4: non-consumed divination tools worth 100+ GP."""
    mods = getattr(unit, "spell_modifiers", None) or {}
    if isinstance(mods, dict):
        dt = mods.get("divination_tools")
        if isinstance(dt, dict) and (dt.get("owned") or int(dt.get("gp", 0) or 0) >= FIND_THE_PATH_FOCUS_MIN_GP):
            return True
        if dt is True:
            return True
        raw_gp = mods.get("divination_tools_gp", 0)
        if isinstance(raw_gp, dict):
            if int(raw_gp.get("gp", 0) or 0) >= FIND_THE_PATH_FOCUS_MIN_GP:
                return True
        elif int(raw_gp or 0) >= FIND_THE_PATH_FOCUS_MIN_GP:
            return True
    gear = getattr(unit, "recoverable_gear", None) or ()
    for item in gear:
        item_id = str(getattr(item, "id", item)).lower()
        if item_id in FOCUS_ITEM_IDS or "divination_tools" in item_id:
            return True
    if session is not None:
        eq = getattr(session, "equipment_state", None) or {}
        if isinstance(eq, dict):
            if int(eq.get("divination_tools_gp", 0) or 0) >= FIND_THE_PATH_FOCUS_MIN_GP:
                return True
            if eq.get("divination_tools") is True:
                return True
        inv = getattr(session, "inventory", None)
        if isinstance(inv, dict):
            for sid, qty in inv.items():
                key = str(sid).lower()
                if int(qty or 0) > 0 and (key in FOCUS_ITEM_IDS or "divination_tools" in key):
                    return True
        elif inv:
            for stack in inv:
                sid = str(getattr(stack, "item_id", getattr(stack, "id", ""))).lower()
                qty = int(getattr(stack, "quantity", 1) or 0)
                if qty > 0 and (sid in FOCUS_ITEM_IDS or "divination_tools" in sid):
                    return True
        # Non-consumed 100+ GP focus fallback via session._w5_gp_afford / party currency (100 GP = 1,000 sp).
        if hasattr(session, "_w5_gp_afford"):
            ok, _reason, _label = session._w5_gp_afford(FIND_THE_PATH_FOCUS_MIN_GP, "divination tools")
            if ok:
                return True
        elif int(getattr(session, "currency", 0) or 0) >= FIND_THE_PATH_FOCUS_MIN_GP * 10:
            return True
    return False


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Find the Path into the SRD ability catalog (combat-restricted 1-minute cast)."""
    abilities[FIND_THE_PATH_ID] = definition(
        id=FIND_THE_PATH_ID,
        label="Find the Path",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=FIND_THE_PATH_DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=FIND_THE_PATH_ID,
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        disabled_reason=(
            "Find the Path takes 1 minute to cast and can only be cast during exploration."
        ),
        description=(
            "1 minute, Concentration up to 1 day (Bard, Cleric, Druid; SRD 5.2 p. 131). "
            "Requires non-consumed divination tools worth 100+ GP. Sense the most direct "
            "physical route, distance, and direction to a familiar fixed location on the same plane."
        ),
    )
