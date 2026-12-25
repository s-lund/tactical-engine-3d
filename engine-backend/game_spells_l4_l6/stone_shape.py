"""Combat resolver for Stone Shape (TKT-78).

Spell Descriptions -> Stone Shape, rules/SRD_CC_v5.2.pdf, p. 165:
  - Action, Touch (adjacent tile <= 5 ft), Instantaneous (permanent).
  - Targets ONLY genuine eligible stone (Medium-or-smaller stone objects such as
    cracked_menhir / mossy_cobble, <=5-ft stone walls / wall_of_stone sections,
    or authored StoneShapeTarget entries). Rejects empty grass, wooden/plant
    props, oversized huge_boulder, and tiles occupied by living creatures.
  - Updates grid walls, scenery, and usable items immediately.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.c5_l4_l6_spells import get_spell_slots
from srd.spells_l4_l6.stone_shape import (
    ELIGIBLE_STONE_SCENERY_KINDS,
    NON_STONE_SCENERY_KINDS,
    OVERSIZED_STONE_SCENERY_KINDS,
    STONE_SHAPE_ID,
    STONE_SHAPE_OUTPUT_ITEMS,
    StoneShapeChange,
    StoneShapeTarget,
    apply_stone_shape_changes_to_session,
    validate_stone_shape_target,
)

if TYPE_CHECKING:
    from game import GameSession


def inspect_combat_stone_target(session: GameSession, x: int, y: int) -> StoneShapeTarget | None:
    """Inspect `(x, y)` for a genuine stone target in combat.

    Returns a `StoneShapeTarget` describing what is at `(x, y)` (including
    ineligible descriptors for living creatures, wooden props, or huge boulders
    so `validate_stone_shape_target` produces an exact SRD refusal message), or
    `None` if `(x, y)` is empty grass / open ground with no stone.
    """
    cell = (x, y)
    # 1. Living / non-scenery creatures cannot be targeted by Stone Shape.
    for unit in session.units.values():
        if unit.controller != "scenery" and unit.hp > 0 and not unit.dead:
            if cell in set(unit.occupied_cells()):
                return StoneShapeTarget(
                    target_id=unit.id,
                    material="flesh",
                    kind="object",
                    size=unit.size,
                    x=x,
                    y=y,
                    is_creature=True,
                )

    # 2. Explicit authored stone targets on the session (if any).
    authored = getattr(session, "stone_targets", None)
    if isinstance(authored, dict) and cell in authored:
        return authored[cell]
    if isinstance(authored, (list, tuple)):
        for item in authored:
            if isinstance(item, StoneShapeTarget) and (item.x, item.y) == cell:
                return item

    # 3. Real grid stone walls or Wall of Stone tiles.
    grid_walls = getattr(session.grid, "walls", None)
    if isinstance(grid_walls, set) and cell in grid_walls:
        return StoneShapeTarget(
            target_id=f"wall:{x},{y}",
            material="stone",
            kind="wall_section",
            max_dimension_feet=5,
            x=x,
            y=y,
        )
    for unit in session.units.values():
        for area in unit.area_effects:
            if area.ability_id == "wall_of_stone" and any((t.x, t.y) == cell for t in area.tiles):
                return StoneShapeTarget(
                    target_id=f"wall_of_stone:{x},{y}",
                    material="stone",
                    kind="wall_section",
                    max_dimension_feet=5,
                    x=x,
                    y=y,
                )

    # 4. Scenery props at (x, y).
    for unit in session.units.values():
        if unit.controller != "scenery":
            continue
        if cell not in set(unit.occupied_cells()):
            continue
        if unit.id.startswith("stone_shape_seal:"):
            return StoneShapeTarget(
                target_id=unit.id,
                material="stone",
                kind="door",
                size="medium",
                max_dimension_feet=5,
                x=x,
                y=y,
            )
        if unit.kind in ELIGIBLE_STONE_SCENERY_KINDS:
            return StoneShapeTarget(
                target_id=unit.id,
                material="stone",
                kind="object",
                size="medium",
                max_dimension_feet=5,
                x=x,
                y=y,
            )
        if unit.kind in OVERSIZED_STONE_SCENERY_KINDS:
            return StoneShapeTarget(
                target_id=unit.id,
                material="stone",
                kind="object",
                size="huge",
                max_dimension_feet=15,
                x=x,
                y=y,
            )
        if unit.kind in NON_STONE_SCENERY_KINDS:
            return StoneShapeTarget(
                target_id=unit.id,
                material="wood",
                kind="object",
                size=unit.size,
                max_dimension_feet=5,
                x=x,
                y=y,
            )

    # 5. Empty grass / open floor has no stone to shape.
    return None


def _is_tile_eligible_for_stone_shape(session: GameSession, x: int, y: int) -> bool:
    inspected = inspect_combat_stone_target(session, x, y)
    if inspected is None:
        return False
    try:
        validate_stone_shape_target(inspected, "open_passage")
        return True
    except ValueError:
        return False


def _choose_form(caster: Unit, explicit_form: str | None) -> str:
    if explicit_form is not None:
        return explicit_form
    choice, _ = choose(
        caster,
        "stone_shape_form",
        "Stone Shape",
        "Choose how to reshape the stone (Skip cancels before spending).",
        [
            DecisionOption(id="open_passage", label="Open 5-ft passage"),
            DecisionOption(id="seal_door", label="Seal stone door shut"),
            DecisionOption(id="shape_weapon", label="Shape into stone club"),
            DecisionOption(id="shape_coffer", label="Shape into stone coffer"),
            DecisionOption(id="shape_statue", label="Shape into stone statue"),
        ],
    )
    return choice


def resolve_stone_shape(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    target: StoneShapeTarget | None = None,
    form: str | None = None,
    hinges: int | None = None,
    latches: int | None = None,
    fine_mechanism: bool | None = None,
    location_id: str = "combat_arena",
) -> GameState:
    """Cast Stone Shape in combat, validating Touch range, genuine stone limits, and slot atomically."""
    if target is None:
        if aim is None:
            raise ValueError("Choose an adjacent eligible stone tile or object to shape.")
        inspected = inspect_combat_stone_target(session, aim.x, aim.y)
        if inspected is None:
            raise ValueError(
                f"Stone Shape requires an eligible stone object or 5-ft stone section at ({aim.x}, {aim.y})."
            )
        target = inspected

    # Touch range (5 ft = 1 square Chebyshev).
    if max(abs(caster.position.x - target.x), abs(caster.position.y - target.y)) > 1:
        raise ValueError("Stone Shape has a range of Touch (must be within 5 feet of the stone).")

    # Validate target BEFORE prompting or spending resources so non-stone / oversized / creature
    # tiles fail immediately without offering a form menu.
    validate_stone_shape_target(
        target,
        form if form is not None else "open_passage",
        hinges=hinges,
        latches=latches,
        fine_mechanism=fine_mechanism,
    )

    chosen = _choose_form(caster, form)
    if chosen == "skip":
        session._disarm()
        return session.to_state()
    validated_form = validate_stone_shape_target(
        target,
        chosen,
        hinges=hinges,
        latches=latches,
        fine_mechanism=fine_mechanism,
    )

    # Atomic slot pre-check before spending Action.
    min_rank = max(4, int(ability.slot_level or 4))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")

    session._spend_l4_l6_cast(caster, ability)

    output_item = STONE_SHAPE_OUTPUT_ITEMS[validated_form][0] if validated_form in STONE_SHAPE_OUTPUT_ITEMS else None
    change = StoneShapeChange(
        location_id=location_id,
        target_id=target.target_id,
        form=validated_form,
        x=target.x,
        y=target.y,
        caster_id=caster.id,
        output_item=output_item,
    )
    changes: list[StoneShapeChange] = getattr(session, "stone_shape_changes", None) or []
    changes.append(change)
    session.stone_shape_changes = changes
    apply_stone_shape_changes_to_session(session, [change])

    session._disarm()
    session.show_deployment_zone = False
    session._refresh_area_projection()
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} casts Stone Shape ({validated_form.replace('_', ' ')}) "
            f"at ({target.x}, {target.y})."
        ),
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=STONE_SHAPE_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=target.x, y=target.y),
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{STONE_SHAPE_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == STONE_SHAPE_ID,
        resolve=resolve_stone_shape,
        group="c5_l4_l6",
        catalog_ids=(STONE_SHAPE_ID,),
    ),
)


def valid_area_origins(session: GameSession, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return ONLY adjacent in-bounds Touch tiles containing genuine eligible stone."""
    if ability.id != STONE_SHAPE_ID:
        return None
    cx, cy = caster.position.x, caster.position.y
    return [
        (x, y)
        for x in range(max(0, cx - 1), min(session.grid.width, cx + 2))
        for y in range(max(0, cy - 1), min(session.grid.height, cy + 2))
        if (x, y) != (cx, cy) and _is_tile_eligible_for_stone_shape(session, x, y)
    ]


def area_preview(
    session: GameSession, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    """Preview the single adjacent eligible stone tile targeted by Stone Shape."""
    del caster
    if ability.id != STONE_SHAPE_ID:
        return None
    if not _is_tile_eligible_for_stone_shape(session, aim.x, aim.y):
        return [], []
    return [(aim.x, aim.y)], []
