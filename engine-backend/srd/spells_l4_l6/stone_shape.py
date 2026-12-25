"""Stone Shape (Level 4 Transmutation — Cleric, Druid, Wizard).

Spell Descriptions -> Stone Shape, rules/SRD_CC_v5.2.pdf, p. 165.
Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md:
  - Casting Time: Action
  - Range: Touch (5 feet)
  - Components: V, S, M (soft clay)
  - Duration: Instantaneous (permanent change persisted across revisit & reload)
  - Target limits: Stone object of Medium size or smaller, OR a section of
    stone no more than 5 feet in any dimension. Up to 2 hinges and 1 latch;
    finer mechanical detail is rejected.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

STONE_SHAPE_ID = "stone_shape"
STONE_SHAPE_MAX_DIMENSION_FEET = 5
STONE_SHAPE_MAX_HINGES = 2
STONE_SHAPE_MAX_LATCHES = 1
ELIGIBLE_OBJECT_SIZES: frozenset[str] = frozenset({"tiny", "small", "medium"})

STONE_SHAPE_FORMS: tuple[str, ...] = (
    "open_passage",
    "seal_door",
    "shape_weapon",
    "shape_coffer",
    "shape_statue",
)

SPELL_SPEC = SpellSpec(
    id=STONE_SHAPE_ID,
    name="Stone Shape",
    level=4,
    school="transmutation",
    srd_page=165,
    casting_time="Action",
    range_feet=5,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="terrain_reshape",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    STONE_SHAPE_ID: {
        "name": "Stone Shape",
        "level": 4,
        "school": "transmutation",
        "classes": ["cleric", "druid", "wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (STONE_SHAPE_ID,)
AREA_IDS: frozenset[str] = frozenset({STONE_SHAPE_ID})
CHOICE_IDS: tuple[str, ...] = (STONE_SHAPE_ID,)


@dataclass(frozen=True)
class StoneShapeTarget:
    """Bounded stone target descriptor for validation in combat or exploration."""

    target_id: str
    material: str = "stone"
    kind: str = "wall_section"  # "wall_section", "door", "object"
    size: str = "medium"
    max_dimension_feet: int = 5
    x: int = 0
    y: int = 0
    hinges: int = 0
    latches: int = 0
    fine_mechanism: bool = False
    is_creature: bool = False
    is_magical: bool = False


@dataclass(frozen=True)
class StoneShapeChange:
    """Permanent Stone Shape mutation persisted across revisit and reload (A1)."""

    location_id: str
    target_id: str
    form: str
    x: int
    y: int
    caster_id: str
    output_item: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "spell": STONE_SHAPE_ID,
            "location_id": self.location_id,
            "target_id": self.target_id,
            "form": self.form,
            "x": self.x,
            "y": self.y,
            "caster_id": self.caster_id,
            "output_item": self.output_item,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> StoneShapeChange:
        return cls(
            location_id=str(raw["location_id"]),
            target_id=str(raw["target_id"]),
            form=str(raw["form"]),
            x=int(raw["x"]),
            y=int(raw["y"]),
            caster_id=str(raw["caster_id"]),
            output_item=raw.get("output_item"),
        )


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build the AbilityDef for Stone Shape."""
    return {
        STONE_SHAPE_ID: definition(
            id=STONE_SHAPE_ID,
            label="Stone Shape",
            kind="spell",
            cost="action",
            slot_level=4,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="area",
            multi_confirm=False,
            icon=STONE_SHAPE_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Action. Touch, Instantaneous. Reshape a Medium-or-smaller stone object "
                "or a 5-ft section of stone into a passage, sealed door, weapon, coffer, "
                "or statue (up to 2 hinges and 1 latch; no fine mechanisms)."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def validate_stone_shape_target(
    target: StoneShapeTarget,
    form: str,
    *,
    hinges: int | None = None,
    latches: int | None = None,
    fine_mechanism: bool | None = None,
) -> str:
    """Validate SRD 5.2 p. 165 material, size/5-ft dimension, and mechanism limits."""
    chosen = form.strip().lower()
    if chosen not in STONE_SHAPE_FORMS:
        raise ValueError(f"Unknown Stone Shape form {form!r}; expected one of {STONE_SHAPE_FORMS}.")
    if target.is_creature:
        raise ValueError("Stone Shape cannot target a creature.")
    if target.is_magical:
        raise ValueError("Stone Shape cannot reshape a magical object.")
    if (target.material or "").strip().lower() != "stone":
        raise ValueError(
            f"Stone Shape only affects stone; target material is {target.material!r}."
        )
    if target.kind == "object":
        if (target.size or "").strip().lower() not in ELIGIBLE_OBJECT_SIZES:
            raise ValueError(
                f"Stone Shape only affects a stone object of Medium size or smaller; "
                f"got {target.size!r}."
            )
    else:
        if int(target.max_dimension_feet) > STONE_SHAPE_MAX_DIMENSION_FEET:
            raise ValueError(
                f"Stone Shape only affects a stone section up to 5 feet in any dimension; "
                f"got {target.max_dimension_feet} feet."
            )
    h = target.hinges if hinges is None else int(hinges)
    l = target.latches if latches is None else int(latches)
    fine = target.fine_mechanism if fine_mechanism is None else bool(fine_mechanism)
    if fine or h > STONE_SHAPE_MAX_HINGES or l > STONE_SHAPE_MAX_LATCHES:
        raise ValueError(
            "Stone Shape allows at most two hinges and a latch; finer mechanical detail is not possible."
        )
    return chosen


STONE_SHAPE_OUTPUT_ITEMS: dict[str, tuple[str, str]] = {
    "shape_weapon": ("stone_club", "Stone Club"),
    "shape_coffer": ("stone_coffer", "Stone Coffer"),
    "shape_statue": ("stone_statue", "Stone Statue"),
}

ELIGIBLE_STONE_SCENERY_KINDS: frozenset[str] = frozenset({"cracked_menhir", "mossy_cobble"})
OVERSIZED_STONE_SCENERY_KINDS: frozenset[str] = frozenset({"huge_boulder"})
NON_STONE_SCENERY_KINDS: frozenset[str] = frozenset({
    "oak_tree",
    "birch_tree",
    "pine_tree",
    "round_shrub",
    "thorny_hedge",
    "dead_scrub",
    "grain_sacks",
    "hanging_lantern",
})


def apply_stone_shape_changes_to_session(
    session: Any,
    changes: list[StoneShapeChange],
    *,
    location_id: str | None = None,
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    """Apply persisted open_passage / seal_door / object-reshape changes to `session`.

    - `open_passage`: removes stone scenery units, discards `(x, y)` from
      `session.grid.walls` (if present), `session.void_tiles`, and any
      `wall_of_stone` AreaEffect tiles so `compute_move_layers` unblocks `(x, y)`.
    - `seal_door`: adds `(x, y)` to `session.grid.walls` (if present) and places
      a Medium stone `cracked_menhir` barrier scenery unit so `compute_move_layers`
      blocks `(x, y)`.
    - `shape_weapon` / `shape_coffer` / `shape_statue`: removes the reshaped
      stone object scenery at `(x, y)` (if present) and grants a usable item to
      the caster (`recoverable_gear` + `spell_modifiers['stone_shape_items']`).
    Returns `(opened_cells, sealed_cells)`.
    """
    from models import Unit, Vec3

    opened: set[tuple[int, int]] = set()
    sealed: set[tuple[int, int]] = set()
    units = getattr(session, "units", None)
    void_tiles = getattr(session, "void_tiles", None)
    grid = getattr(session, "grid", None)
    grid_walls = getattr(grid, "walls", None)
    for change in changes:
        if location_id is not None and change.location_id != location_id:
            continue
        cell = (change.x, change.y)
        if change.form == "open_passage":
            opened.add(cell)
            sealed.discard(cell)
            if isinstance(grid_walls, set):
                grid_walls.discard(cell)
            if isinstance(void_tiles, set):
                void_tiles.discard(cell)
            if isinstance(units, dict):
                to_remove = [
                    uid
                    for uid, u in units.items()
                    if u.controller == "scenery"
                    and (u.position.x, u.position.y) == cell
                    and (
                        u.kind in ELIGIBLE_STONE_SCENERY_KINDS
                        or uid.startswith("stone_shape_seal:")
                    )
                ]
                for uid in to_remove:
                    units.pop(uid, None)
                for u in units.values():
                    for area in u.area_effects:
                        if area.ability_id == "wall_of_stone":
                            area.tiles = [t for t in area.tiles if (t.x, t.y) != cell]
        elif change.form == "seal_door":
            sealed.add(cell)
            opened.discard(cell)
            if isinstance(grid_walls, set):
                grid_walls.add(cell)
            if isinstance(units, dict):
                seal_id = f"stone_shape_seal:{change.x},{change.y}"
                if seal_id not in units:
                    units[seal_id] = Unit(
                        id=seal_id,
                        name="Sealed Stone Door",
                        kind="cracked_menhir",
                        controller="scenery",
                        position=Vec3(x=change.x, y=change.y, z=0),
                    )
        elif change.form in STONE_SHAPE_OUTPUT_ITEMS:
            item_id, item_label = STONE_SHAPE_OUTPUT_ITEMS[change.form]
            if isinstance(units, dict):
                # Remove the consumed Medium stone prop at (x, y) if present.
                to_remove = [
                    uid
                    for uid, u in units.items()
                    if u.controller == "scenery"
                    and (u.position.x, u.position.y) == cell
                    and u.kind in ELIGIBLE_STONE_SCENERY_KINDS
                ]
                for uid in to_remove:
                    units.pop(uid, None)
                caster = units.get(change.caster_id)
                if caster is not None:
                    raw_items = caster.spell_modifiers.get("stone_shape_items", {})
                    if isinstance(raw_items, dict):
                        granted: list[dict[str, Any]] = list(raw_items.get("items", []))
                    elif isinstance(raw_items, list):
                        granted = list(raw_items)
                    else:
                        granted = []
                    entry = {"id": item_id, "name": item_label, "form": change.form}
                    if not any(
                        g.get("id") == item_id and g.get("target_id") == change.target_id
                        for g in granted
                    ):
                        granted.append({**entry, "target_id": change.target_id})
                        caster.spell_modifiers["stone_shape_items"] = {"items": granted}
                    if item_id not in caster.recoverable_gear:
                        caster.recoverable_gear.append(item_id)
    return opened, sealed
