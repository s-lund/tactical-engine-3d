"""Private Sanctum (Level 4 Abjuration, Wizard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions → Private Sanctum (p. 156),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1, A4).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Literal

from srd.c5_l4_l6_spells import SpellSpec

PRIVATE_SANCTUM_RANGE_FEET = 120
PRIVATE_SANCTUM_CASTING_ROUNDS = 100  # 10 minutes
PRIVATE_SANCTUM_DURATION_ROUNDS = 14400  # 24 hours (600 rounds/hour * 24)
PRIVATE_SANCTUM_MIN_SIDE_FEET = 5
PRIVATE_SANCTUM_BASE_MAX_SIDE_FEET = 100
PRIVATE_SANCTUM_UPCAST_STEP_FEET = 100
PRIVATE_SANCTUM_PERMANENCE_DAYS = 365

ProtectionKey = Literal[
    "sound_barrier",
    "vision_barrier",
    "block_divination_sensors",
    "block_divination_targeting",
    "block_teleportation",
    "block_planar_travel",
]

ALL_PROTECTIONS: tuple[ProtectionKey, ...] = (
    "sound_barrier",
    "vision_barrier",
    "block_divination_sensors",
    "block_divination_targeting",
    "block_teleportation",
    "block_planar_travel",
)

PROTECTION_LABELS: dict[str, str] = {
    "sound_barrier": "Sound blocked at boundary",
    "vision_barrier": "Dark/foggy barrier blocks vision & Darkvision",
    "block_divination_sensors": "Divination sensors blocked",
    "block_divination_targeting": "Creatures cannot be targeted by Divination",
    "block_teleportation": "Teleportation into/out of area blocked",
    "block_planar_travel": "Planar travel blocked within area",
}

BoundaryQueryKind = Literal[
    "sound",
    "vision",
    "darkvision",
    "divination_sensor",
    "divination_target",
    "teleportation",
    "planar_travel",
]


@dataclass(frozen=True)
class PrivateSanctumState:
    """Durable Private Sanctum ward record for an authored location or arena."""

    location_id: str
    caster_id: str
    slot_level: int
    side_feet: int
    protections: tuple[str, ...]
    cast_round: int
    expires_round: int | None  # None when permanent (until dispelled)
    consecutive_days: int = 1
    last_cast_day: int = 0
    permanent: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "location_id": self.location_id,
            "caster_id": self.caster_id,
            "slot_level": self.slot_level,
            "side_feet": self.side_feet,
            "protections": list(self.protections),
            "cast_round": self.cast_round,
            "expires_round": self.expires_round,
            "consecutive_days": self.consecutive_days,
            "last_cast_day": self.last_cast_day,
            "permanent": self.permanent,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PrivateSanctumState:
        return cls(
            location_id=str(data["location_id"]),
            caster_id=str(data["caster_id"]),
            slot_level=int(data["slot_level"]),
            side_feet=int(data["side_feet"]),
            protections=tuple(str(p) for p in data.get("protections", ())),
            cast_round=int(data.get("cast_round", 0)),
            expires_round=None if data.get("expires_round") is None else int(data["expires_round"]),
            consecutive_days=int(data.get("consecutive_days", 1)),
            last_cast_day=int(data.get("last_cast_day", 0)),
            permanent=bool(data.get("permanent", False)),
        )


def max_sanctum_side_feet(slot_level: int) -> int:
    """Using a Higher-Level Spell Slot (SRD p. 156): 100 ft at L4, +100 ft per slot above 4."""
    if type(slot_level) is not int or slot_level < 4 or slot_level > 6:
        raise ValueError("Private Sanctum requires a level 4 to 6 spell slot.")
    return PRIVATE_SANCTUM_BASE_MAX_SIDE_FEET + PRIVATE_SANCTUM_UPCAST_STEP_FEET * (slot_level - 4)


def validate_sanctum_cast(
    *,
    slot_level: int,
    side_feet: int,
    protections: Iterable[str],
    distance_feet: int = 0,
) -> tuple[str, ...]:
    """Validate Private Sanctum parameters and return canonical sorted protections tuple."""
    max_side = max_sanctum_side_feet(slot_level)
    if type(side_feet) is not int or side_feet < PRIVATE_SANCTUM_MIN_SIDE_FEET or side_feet > max_side:
        raise ValueError(
            f"Private Sanctum cube side must be between {PRIVATE_SANCTUM_MIN_SIDE_FEET} and {max_side} feet at level {slot_level}."
        )
    if distance_feet < 0 or distance_feet > PRIVATE_SANCTUM_RANGE_FEET:
        raise ValueError(f"Private Sanctum must be placed within {PRIVATE_SANCTUM_RANGE_FEET} feet.")
    selected = tuple(dict.fromkeys(protections))
    invalid = [p for p in selected if p not in ALL_PROTECTIONS]
    if invalid:
        raise ValueError(f"Unknown Private Sanctum protection(s): {', '.join(invalid)}")
    return selected


def blocks_boundary(
    sanctum: PrivateSanctumState | dict[str, Any] | None,
    query: BoundaryQueryKind,
    *,
    crosses_boundary: bool = True,
    target_inside: bool = True,
    current_round: int | None = None,
) -> bool:
    """Return True iff `sanctum` is active and its selected protections block `query`."""
    if sanctum is None:
        return False
    state = PrivateSanctumState.from_dict(sanctum) if isinstance(sanctum, dict) else sanctum
    if not state.permanent and current_round is not None and state.expires_round is not None:
        if current_round >= state.expires_round:
            return False
    chosen = set(state.protections)
    if query == "sound":
        return "sound_barrier" in chosen and crosses_boundary
    if query in {"vision", "darkvision"}:
        return "vision_barrier" in chosen and crosses_boundary
    if query == "divination_sensor":
        return "block_divination_sensors" in chosen and (crosses_boundary or target_inside)
    if query == "divination_target":
        return "block_divination_targeting" in chosen and target_inside
    if query == "teleportation":
        return "block_teleportation" in chosen and crosses_boundary
    if query == "planar_travel":
        return "block_planar_travel" in chosen and (target_inside or crosses_boundary)
    return False


SPELL_SPEC = SpellSpec(
    id="private_sanctum",
    name="Private Sanctum",
    level=4,
    school="abjuration",
    srd_page=156,
    casting_time="10 minutes",
    range_feet=PRIVATE_SANCTUM_RANGE_FEET,
    components="V, S, M (a thin sheet of lead)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=PRIVATE_SANCTUM_DURATION_ROUNDS,
    save_ability="",
    damage_dice="",
    damage_type="",
    upcast_scaling="+100 ft cube side per slot level above 4",
    exploration_consumer=True,
    combat_mode="restricted",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "private_sanctum": {
        "name": "Private Sanctum",
        "level": 4,
        "school": "abjuration",
        "classes": ["wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"private_sanctum"})
ICON_IDS: tuple[str, ...] = ("private_sanctum",)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Private Sanctum (combat-restricted 10-minute exploration abjuration)."""
    abilities["private_sanctum"] = definition(
        id="private_sanctum",
        label="Private Sanctum",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=PRIVATE_SANCTUM_DURATION_ROUNDS,
        range_feet=PRIVATE_SANCTUM_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="private_sanctum",
        delivery="buff",
        disabled_reason="Casting time is 10 minutes; cast outside combat.",
        description=(
            "10 minutes. Duration 24 hours. Ward a 5–100 ft Cube (+100 ft/slot above 4) "
            "with chosen security properties blocking sound, vision/Darkvision, Divination "
            "sensors/targeting, teleportation, or planar travel. Daily casting for 365 days "
            "makes the ward permanent until dispelled."
        ),
    )
