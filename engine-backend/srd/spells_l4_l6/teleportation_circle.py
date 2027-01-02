"""Level 5 Conjuration: Teleportation Circle (`teleportation_circle`, TKT-96).

Canonical rules sources (`rules/SRD_CC_v5.2.1.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Teleportation Circle, `rules/SRD_CC_v5.2.1.pdf`, pp. 168-169
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.1.pdf`, p. 105
- Classes -> Bard / Sorcerer / Warlock / Wizard Spell Lists, `rules/SRD_CC_v5.2.1.pdf`, pp. 34, 68, 75, 79

User-approved gameplay adaptation contracts (`docs/c5-l4-l6-spell-adaptations.md`, A1 + A4):
- Scopes permanent teleportation circles and cross-location travel to authored
  adventure locations (`adv.hollowbeck`, `adv.drowned_mill`, and custom `AdventureIR`s),
  persisting learned sigil sequences, 1-round portal apertures, and 365-day daily
  permanence streaks on the single campaign world clock (`equipment_state`).
- Enforces the 1-minute exploration casting time (combat-restricted), consumed
  50+ GP rare inks cost, same-plane destination check, 2 initial Material Plane
  sigils, 1-minute sigil study, 1-round aperture lifetime, arrival within 5 ft
  or nearest unoccupied space, and 365 consecutive daily casts for permanence
  (resetting unfinished progress on missed/disrupted days).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import hashlib
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID = "teleportation_circle"
TELEPORTATION_CIRCLE_COST_GP = 50
TELEPORTATION_CIRCLE_CAST_ROUNDS = 10  # 1 minute = 10 6-second rounds
TELEPORTATION_CIRCLE_STUDY_ROUNDS = 10  # 1 minute to commit a new sigil sequence to memory
TELEPORTATION_CIRCLE_APERTURE_ROUNDS = 1  # Duration: 1 round (until end of caster's next turn)
TELEPORTATION_CIRCLE_RANGE_FEET = 10
TELEPORTATION_CIRCLE_RADIUS_FEET = 5
TELEPORTATION_CIRCLE_PERMANENCE_DAYS = 365
ROUNDS_PER_DAY = 14_400  # 24 hours * 600 rounds/hour
INITIAL_KNOWN_SIGIL_COUNT = 2

RARE_INKS_ITEM_IDS: tuple[str, ...] = (
    "rare_inks_50gp",
    "item.rare_inks_50gp",
    "teleportation_circle_inks",
)

TELEPORTATION_CIRCLE_DISABLED_REASON = (
    "Teleportation Circle has a 1-minute casting time and cannot be cast during combat "
    "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
)

SPELL_LIST_ENTRY: dict[str, Any] = {
    "name": "Teleportation Circle",
    "level": 5,
    "school": "conjuration",
    "classes": ["bard", "sorcerer", "warlock", "wizard"],
}
CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {SPELL_ID: SPELL_LIST_ENTRY}
EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Teleportation Circle",
    level=5,
    school="conjuration",
    srd_page=168,
    casting_time="1 minute",
    range_feet=TELEPORTATION_CIRCLE_RANGE_FEET,
    components="V, M",
    material_cost_gp=TELEPORTATION_CIRCLE_COST_GP,
    material_consumed=True,
    concentration=False,
    duration_rounds=TELEPORTATION_CIRCLE_APERTURE_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

ABILITY_DEF_KWARGS: dict[str, Any] = {
    "id": SPELL_ID,
    "label": "Teleportation Circle",
    "kind": "spell",
    "cost": "action",
    "slot_level": 5,
    "concentration": False,
    "duration_rounds": TELEPORTATION_CIRCLE_APERTURE_ROUNDS,
    "range_feet": TELEPORTATION_CIRCLE_RANGE_FEET,
    "touch": False,
    "max_targets": 0,
    "target_filter": "self",
    "multi_confirm": False,
    "icon": SPELL_ID,
    "delivery": "buff",
    "requires_los": False,
    "disabled_reason": TELEPORTATION_CIRCLE_DISABLED_REASON,
    "description": (
        "1 minute (50+ GP rare inks, consumed). Draws a 5-ft-radius sigil circle within 10 ft "
        "opening a 1-round portal to a known permanent teleportation circle on the same plane. "
        "Casting daily in the same location for 365 days creates a permanent circle."
    ),
}


def make_ability_def(definition: Any = None) -> Any:
    if definition is None:
        from srd.abilities import AbilityDef as cls
    else:
        cls = definition
    return cls(**ABILITY_DEF_KWARGS)


def __getattr__(name: str) -> Any:
    if name == "ABILITY_DEF":
        val = make_ability_def()
        globals()["ABILITY_DEF"] = val
        return val
    if name == "ABILITY_DEFS":
        val = (make_ability_def(),)
        globals()["ABILITY_DEFS"] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    abilities[SPELL_ID] = make_ability_def(definition)


@dataclass(frozen=True)
class PermanentCircleDef:
    """Authored or 365-day player-inscribed permanent teleportation circle (pp. 168-169)."""

    circle_id: str
    sigil_sequence: str
    name: str
    location_id: str
    adventure_id: str
    plane: str = "material"
    anchor_cell: tuple[int, int] = (4, 4)
    initial_known: bool = False
    player_created: bool = False
    creator_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "circle_id": self.circle_id,
            "sigil_sequence": self.sigil_sequence,
            "name": self.name,
            "location_id": self.location_id,
            "adventure_id": self.adventure_id,
            "plane": self.plane,
            "anchor_cell": [int(self.anchor_cell[0]), int(self.anchor_cell[1])],
            "initial_known": bool(self.initial_known),
            "player_created": bool(self.player_created),
            "creator_id": self.creator_id,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PermanentCircleDef:
        cell = raw.get("anchor_cell") or [4, 4]
        return cls(
            circle_id=str(raw["circle_id"]),
            sigil_sequence=str(raw["sigil_sequence"]),
            name=str(raw["name"]),
            location_id=str(raw["location_id"]),
            adventure_id=str(raw.get("adventure_id") or ""),
            plane=str(raw.get("plane") or "material"),
            anchor_cell=(int(cell[0]), int(cell[1])),
            initial_known=bool(raw.get("initial_known", False)),
            player_created=bool(raw.get("player_created", False)),
            creator_id=str(raw["creator_id"]) if raw.get("creator_id") else None,
        )


# Authored permanent circle registry per adventure (Adaptation A1; SRD 5.2 pp. 168-169).
# Each adventure provides two initial Material Plane sigils granted on gaining the spell,
# additional Material Plane circles discoverable via 1-minute study in situ, and an
# off-plane sigil entry to verify same-plane validation.
AUTHORED_PERMANENT_CIRCLES: dict[str, tuple[PermanentCircleDef, ...]] = {
    "adv.hollowbeck": (
        PermanentCircleDef(
            circle_id="circle.hollowbeck.chapel",
            sigil_sequence="AUR-VEL-3-SOL",
            name="Chapel Sanctum Circle",
            location_id="loc.chapel",
            adventure_id="adv.hollowbeck",
            plane="material",
            anchor_cell=(4, 4),
            initial_known=True,
        ),
        PermanentCircleDef(
            circle_id="circle.hollowbeck.tavern",
            sigil_sequence="KET-CRW-7-ASH",
            name="Kettle and Crow Cellar Circle",
            location_id="loc.tavern",
            adventure_id="adv.hollowbeck",
            plane="material",
            anchor_cell=(3, 3),
            initial_known=True,
        ),
        PermanentCircleDef(
            circle_id="circle.hollowbeck.crypt",
            sigil_sequence="CRP-4-OSSE-9",
            name="Hollowbeck Crypt Archive Circle",
            location_id="loc.crypt",
            adventure_id="adv.hollowbeck",
            plane="material",
            anchor_cell=(5, 5),
            initial_known=False,
        ),
        PermanentCircleDef(
            circle_id="circle.hollowbeck.sealed_shaft",
            sigil_sequence="SHF-11-DEEP-2",
            name="Sealed Shaft Waystone Circle",
            location_id="loc.m7",
            adventure_id="adv.hollowbeck",
            plane="material",
            anchor_cell=(6, 4),
            initial_known=False,
        ),
        PermanentCircleDef(
            circle_id="circle.planar.astral_reliquary",
            sigil_sequence="AST-99-VOID-0",
            name="Astral Reliquary Circle",
            location_id="loc.astral_reliquary",
            adventure_id="adv.hollowbeck",
            plane="astral",
            anchor_cell=(4, 4),
            initial_known=False,
        ),
    ),
    "adv.drowned_mill": (
        PermanentCircleDef(
            circle_id="circle.mill.floor",
            sigil_sequence="MIL-1-GRN-4",
            name="Mill Threshold Circle",
            location_id="loc.mill_floor",
            adventure_id="adv.drowned_mill",
            plane="material",
            anchor_cell=(3, 3),
            initial_known=True,
        ),
        PermanentCircleDef(
            circle_id="circle.mill.sluice",
            sigil_sequence="SLC-5-WTR-8",
            name="Sluice Gate Weir Circle",
            location_id="loc.sluice_gate",
            adventure_id="adv.drowned_mill",
            plane="material",
            anchor_cell=(4, 3),
            initial_known=True,
        ),
        PermanentCircleDef(
            circle_id="circle.mill.undercroft",
            sigil_sequence="UND-9-DRK-3",
            name="Undercroft Shrine Circle",
            location_id="loc.undercroft",
            adventure_id="adv.drowned_mill",
            plane="material",
            anchor_cell=(5, 4),
            initial_known=False,
        ),
        PermanentCircleDef(
            circle_id="circle.planar.fey_crossing",
            sigil_sequence="FEY-77-MIST-1",
            name="Feywild Crossing Circle",
            location_id="loc.fey_crossing",
            adventure_id="adv.drowned_mill",
            plane="feywild",
            anchor_cell=(4, 4),
            initial_known=False,
        ),
    ),
    "blackmarsh_opening": (
        PermanentCircleDef(
            circle_id="circle.blackmarsh.harbor",
            sigil_sequence="BMR-1-HRB-4",
            name="Castle Blackmarsh Harbor Circle",
            location_id="loc.bm.harbor",
            adventure_id="blackmarsh_opening",
            plane="material",
            anchor_cell=(4, 4),
            initial_known=True,
        ),
        PermanentCircleDef(
            circle_id="circle.blackmarsh.temple",
            sigil_sequence="BMR-2-THO-7",
            name="Temple of Thor Sanctum Circle",
            location_id="loc.bm.temple",
            adventure_id="blackmarsh_opening",
            plane="material",
            anchor_cell=(4, 4),
            initial_known=True,
        ),
        PermanentCircleDef(
            circle_id="circle.blackmarsh.chapel",
            sigil_sequence="BMR-5-CHP-3",
            name="Undercastle Chapel Circle",
            location_id="loc.bmu.chapel",
            adventure_id="blackmarsh_opening",
            plane="material",
            anchor_cell=(5, 5),
            initial_known=False,
        ),
        PermanentCircleDef(
            circle_id="circle.blackmarsh.glasshouse",
            sigil_sequence="BMR-8-GLS-6",
            name="Botanical Glasshouse Circle",
            location_id="loc.bmb.glasshouse",
            adventure_id="blackmarsh_opening",
            plane="material",
            anchor_cell=(6, 6),
            initial_known=False,
        ),
        PermanentCircleDef(
            circle_id="circle.planar.blackmarsh_astral",
            sigil_sequence="AST-88-MRSH-0",
            name="Astral Marsh Crossing Circle",
            location_id="loc.bm.astral_crossing",
            adventure_id="blackmarsh_opening",
            plane="astral",
            anchor_cell=(4, 4),
            initial_known=False,
        ),
    ),
}


def deterministic_sigil_sequence(adventure_id: str, location_id: str, salt: str = "permanent") -> str:
    """Generate a deterministic, unique rune sigil sequence for an inscribed circle."""
    digest = hashlib.sha256(f"{adventure_id}:{location_id}:{salt}".encode("utf-8")).hexdigest().upper()
    slug = location_id.replace("loc.", "").replace(".", "_").upper()[:6] or "SITE"
    return f"SIG-{slug}-{digest[:4]}-{digest[4:8]}"


def authored_circles_for_ir(ir: Any) -> tuple[PermanentCircleDef, ...]:
    """Return authored permanent circles for `ir`, falling back deterministically for custom IRs."""
    adv_id = str(getattr(getattr(ir, "adventure", None), "id", "") or "")
    if adv_id in AUTHORED_PERMANENT_CIRCLES:
        return AUTHORED_PERMANENT_CIRCLES[adv_id]
    locs = list(getattr(ir, "locations", ()) or ())
    out: list[PermanentCircleDef] = []
    for idx, loc in enumerate(locs[:3]):
        out.append(
            PermanentCircleDef(
                circle_id=f"circle.{adv_id or 'custom'}.{loc.id}",
                sigil_sequence=deterministic_sigil_sequence(adv_id or "custom", loc.id, f"authored-{idx}"),
                name=f"{loc.name} Circle",
                location_id=loc.id,
                adventure_id=adv_id or "custom",
                plane="material",
                anchor_cell=(4, 4),
                initial_known=idx < INITIAL_KNOWN_SIGIL_COUNT,
            )
        )
    return tuple(out)


def initial_known_sigils_for_circles(circles: Iterable[PermanentCircleDef]) -> tuple[str, ...]:
    """SRD 5.2 p. 169: learn two Material Plane destination sigils when gaining the spell."""
    picked: list[str] = []
    for circle in circles:
        if circle.initial_known and circle.plane == "material":
            if circle.sigil_sequence not in picked:
                picked.append(circle.sigil_sequence)
        if len(picked) >= INITIAL_KNOWN_SIGIL_COUNT:
            break
    return tuple(picked)


def day_index_from_rounds(elapsed_rounds: int) -> int:
    """Convert campaign world-clock rounds into 0-based 24-hour day index."""
    return max(0, int(elapsed_rounds)) // ROUNDS_PER_DAY


def validate_circle_destination(
    circle: PermanentCircleDef | None,
    *,
    known_sigils: Iterable[str],
    caster_plane: str = "material",
    origin_location_id: str | None = None,
    valid_location_ids: set[str] | None = None,
) -> str | None:
    """Validate destination circle sigil knowledge, same-plane rule, and distinct authored target.

    Returns `None` when legal, or a player-facing SRD refusal reason string.
    """
    if circle is None:
        return "Unknown teleportation circle destination."
    known = set(known_sigils)
    if circle.sigil_sequence not in known:
        return f"You do not know the sigil sequence for {circle.name}."
    if circle.plane != caster_plane:
        return (
            f"{circle.name} is on plane '{circle.plane}', not '{caster_plane}' "
            "(Teleportation Circle requires a destination on the same plane of existence)."
        )
    if valid_location_ids is not None and circle.location_id not in valid_location_ids:
        return f"Destination location '{circle.location_id}' is not reachable in this region."
    if origin_location_id is not None and circle.location_id == origin_location_id:
        return f"You are already at {circle.name}."
    return None


def resolve_arrival_space(
    anchor: tuple[int, int],
    occupied: set[tuple[int, int]] | None = None,
    *,
    blocked: set[tuple[int, int]] | None = None,
    bounds: tuple[int, int] | None = None,
) -> tuple[int, int]:
    """SRD 5.2 p. 168: arrive within 5 feet (1 square) of destination circle, or nearest unoccupied space."""
    occ = set(occupied or ())
    blk = set(blocked or ())

    def _in_bounds(cell: tuple[int, int]) -> bool:
        if bounds is None:
            return cell[0] >= 0 and cell[1] >= 0
        return 0 <= cell[0] < bounds[0] and 0 <= cell[1] < bounds[1]

    def _free(cell: tuple[int, int]) -> bool:
        return _in_bounds(cell) and cell not in occ and cell not in blk

    ax, ay = int(anchor[0]), int(anchor[1])
    # First check spaces within 5 feet (1 square Chebyshev ring around the circle, then center).
    within_5ft: list[tuple[int, int]] = [
        (ax, ay - 1),
        (ax + 1, ay - 1),
        (ax + 1, ay),
        (ax + 1, ay + 1),
        (ax, ay + 1),
        (ax - 1, ay + 1),
        (ax - 1, ay),
        (ax - 1, ay - 1),
        (ax, ay),
    ]
    for candidate in within_5ft:
        if _free(candidate):
            return candidate

    # Otherwise expand ring-by-ring and pick the nearest unoccupied space by squared Euclidean distance.
    max_radius = max(bounds[0], bounds[1]) if bounds is not None else 32
    for radius in range(2, max_radius + 1):
        ring: list[tuple[int, int]] = []
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if max(abs(dx), abs(dy)) != radius:
                    continue
                cell = (ax + dx, ay + dy)
                if _free(cell):
                    ring.append(cell)
        if ring:
            ring.sort(key=lambda c: ((c[0] - ax) ** 2 + (c[1] - ay) ** 2, c[1], c[0]))
            return ring[0]
    raise ValueError("No unoccupied arrival space exists near the destination teleportation circle.")


def resolve_party_arrival_spaces(
    anchor: tuple[int, int],
    member_ids: Iterable[str],
    *,
    occupied: set[tuple[int, int]] | None = None,
    blocked: set[tuple[int, int]] | None = None,
    bounds: tuple[int, int] | None = None,
) -> dict[str, tuple[int, int]]:
    """Assign each traversing creature a distinct unoccupied arrival space around `anchor`."""
    taken = set(occupied or ())
    placements: dict[str, tuple[int, int]] = {}
    for member_id in member_ids:
        space = resolve_arrival_space(anchor, taken, blocked=blocked, bounds=bounds)
        placements[str(member_id)] = space
        taken.add(space)
    return placements


@dataclass
class PermanenceProgress:
    """Tracks consecutive daily casts at one location toward 365-day permanence (SRD 5.2 p. 169)."""

    caster_id: str
    location_id: str
    plane: str
    streak_days: int
    last_cast_day: int
    disrupted: bool = False
    broken_at_streak: int = 0
    permanent_circle_id: str | None = None

    def effective_streak(self, current_day: int) -> int:
        if self.permanent_circle_id is not None:
            return TELEPORTATION_CIRCLE_PERMANENCE_DAYS
        if self.disrupted or current_day > self.last_cast_day + 1:
            return 0
        return self.streak_days

    def is_disrupted_at(self, current_day: int) -> bool:
        if self.permanent_circle_id is not None:
            return False
        return bool(self.disrupted or current_day > self.last_cast_day + 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "caster_id": self.caster_id,
            "location_id": self.location_id,
            "plane": self.plane,
            "streak_days": int(self.streak_days),
            "last_cast_day": int(self.last_cast_day),
            "disrupted": bool(self.disrupted),
            "broken_at_streak": int(self.broken_at_streak),
            "permanent_circle_id": self.permanent_circle_id,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PermanenceProgress:
        return cls(
            caster_id=str(raw["caster_id"]),
            location_id=str(raw["location_id"]),
            plane=str(raw.get("plane") or "material"),
            streak_days=int(raw.get("streak_days", 0)),
            last_cast_day=int(raw.get("last_cast_day", 0)),
            disrupted=bool(raw.get("disrupted", False)),
            broken_at_streak=int(raw.get("broken_at_streak", 0)),
            permanent_circle_id=str(raw["permanent_circle_id"]) if raw.get("permanent_circle_id") else None,
        )


def advance_daily_permanence(
    prior: PermanenceProgress | None,
    *,
    caster_id: str,
    location_id: str,
    plane: str,
    current_day: int,
    target_days: int = TELEPORTATION_CIRCLE_PERMANENCE_DAYS,
) -> tuple[PermanenceProgress, str]:
    """Update daily casting streak at `location_id` on `current_day`.

    Returns `(progress, event_kind)` where `event_kind` is one of:
    - `"already_permanent"`: location already completed its 365-day circle
    - `"started"`: day 1 of a fresh sequence
    - `"same_day"`: cast again on the same day (portal opens, streak unchanged)
    - `"continued"`: cast on consecutive next day (`streak_days + 1`)
    - `"restarted_after_disruption"`: missed >= 1 day or disrupted, restarting at day 1
    - `"completed"`: reached `target_days` (365 consecutive days)
    """
    if prior is not None and prior.permanent_circle_id is not None:
        return prior, "already_permanent"

    if prior is None:
        prog = PermanenceProgress(
            caster_id=caster_id,
            location_id=location_id,
            plane=plane,
            streak_days=1,
            last_cast_day=current_day,
        )
        kind = "completed" if prog.streak_days >= target_days else "started"
        return prog, kind

    if not prior.disrupted and current_day == prior.last_cast_day:
        return prior, "same_day"

    if not prior.disrupted and current_day == prior.last_cast_day + 1:
        next_days = prior.streak_days + 1
        prog = PermanenceProgress(
            caster_id=caster_id,
            location_id=location_id,
            plane=plane,
            streak_days=next_days,
            last_cast_day=current_day,
            disrupted=False,
            broken_at_streak=0,
        )
        kind = "completed" if next_days >= target_days else "continued"
        return prog, kind

    # Missed at least one full day (`current_day > prior.last_cast_day + 1`) or explicitly disrupted.
    broken = prior.broken_at_streak if prior.disrupted else prior.streak_days
    prog = PermanenceProgress(
        caster_id=caster_id,
        location_id=location_id,
        plane=plane,
        streak_days=1,
        last_cast_day=current_day,
        disrupted=False,
        broken_at_streak=broken,
    )
    return prog, "restarted_after_disruption"
