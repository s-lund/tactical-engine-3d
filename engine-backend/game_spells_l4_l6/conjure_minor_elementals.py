"""Combat resolver and runtime hooks for Conjure Minor Elementals (TKT-66).

Spell Descriptions -> Conjure Minor Elementals, rules/SRD_CC_v5.2.pdf, p. 118:
  - Action, Self, 15-ft Emanation (3 squares), Concentration up to 10 minutes.
  - Any attack the caster makes deals extra 2d8 (+1d8 per slot above 4) Acid,
    Cold, Fire, or Lightning damage (caster's choice when making the attack) on
    a hit against a creature in the Emanation. Misses and hits outside add 0.
  - Ground in the Emanation is Difficult Terrain for enemies only; moves with
    the caster and clears immediately when Concentration ends.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import AreaEffect, DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.c5_l3_spells import emanation_cells
from srd.spells_l4_l6.conjure_minor_elementals import (
    CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES,
    CONJURE_MINOR_ELEMENTALS_ID,
    CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES,
    active_conjure_minor_elementals_area,
    conjure_minor_elementals_dice_count,
    conjure_minor_elementals_enemy_difficult_cells,
    conjure_minor_elementals_extra_dice,
    target_in_conjure_minor_elementals_emanation,
)
from srd.wave_c import choose_preferred_damage_type

if TYPE_CHECKING:
    from game import GameSession


def _preferred_element_for_target(defender: Unit) -> str:
    """Pick the most effective element among Acid, Cold, Fire, Lightning."""
    best = CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES[0]
    for candidate in CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES[1:]:
        best = choose_preferred_damage_type(defender, best, candidate)
    return best


def choose_conjure_minor_elementals_damage_type(
    attacker: Unit,
    defender: Unit,
    *,
    damage_type: str | None = None,
) -> str:
    """Resolve the elemental damage type chosen when the caster makes an attack.

    Priority:
      1. Explicit `damage_type` argument (validated against the 4 SRD types).
      2. Pre-selected `attacker.spell_modifiers["conjure_minor_elementals_damage_type"]`.
      3. Interactive player decision via `feature_choices.choose(...)` when a
         check context is active.
      4. Smart fallback (avoiding target immunity/resistance) for AI or non-
         interactive contexts.
    """
    if damage_type is not None:
        normalized = damage_type.strip().lower()
        if normalized not in CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES:
            raise ValueError(
                f"Conjure Minor Elementals damage type must be one of "
                f"{CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES}, got {damage_type!r}."
            )
        return normalized

    preset = attacker.spell_modifiers.get("conjure_minor_elementals_damage_type")
    if isinstance(preset, str) and preset.lower() in CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES:
        return preset.lower()

    choice, _ = choose(
        attacker,
        "conjure_minor_elementals_damage",
        "Conjure Minor Elementals",
        "Choose elemental damage type for this hit (Acid, Cold, Fire, or Lightning).",
        [
            DecisionOption(id="acid", label="Acid"),
            DecisionOption(id="cold", label="Cold"),
            DecisionOption(id="fire", label="Fire"),
            DecisionOption(id="lightning", label="Lightning"),
        ],
    )
    if choice in CONJURE_MINOR_ELEMENTALS_DAMAGE_TYPES:
        return choice
    return _preferred_element_for_target(defender)


def resolve_conjure_minor_elementals(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Conjure Minor Elementals (p. 118, rules/SRD_CC_v5.2.pdf)."""
    del aim
    from srd.c5_l4_l6_spells import get_spell_slots

    min_rank = max(4, int(ability.slot_level or 4))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")
    rank = session._spend_l4_l6_cast(caster, ability)
    session._begin_concentration(caster, ability, [caster])
    cells = emanation_cells(caster, CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES, session.grid)
    area = AreaEffect(
        id=f"{CONJURE_MINOR_ELEMENTALS_ID}:{caster.id}",
        ability_id=CONJURE_MINOR_ELEMENTALS_ID,
        source_id=caster.id,
        slot_level=rank,
        origin=Vec2(x=caster.position.x, y=caster.position.y),
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        meta={
            "radius_squares": CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES,
            "emanation": True,
            "slot_level": rank,
            "enemy_difficult_terrain": True,
            "rounds_left": ability.duration_rounds,
        },
    )
    caster.area_effects = [
        existing for existing in caster.area_effects if existing.ability_id != CONJURE_MINOR_ELEMENTALS_ID
    ] + [area]
    if CONJURE_MINOR_ELEMENTALS_ID not in caster.conditions:
        caster.conditions.append(CONJURE_MINOR_ELEMENTALS_ID)
    session._disarm()
    session.show_deployment_zone = False
    session._refresh_area_projection()
    dice_count = conjure_minor_elementals_dice_count(rank)
    session._push_log(
        "buff",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} casts Conjure Minor Elementals (Level {rank}, 15-ft Emanation): "
            f"attacks deal +{dice_count}d8 Acid/Cold/Fire/Lightning damage on hits inside "
            f"the Emanation, and ground inside is Difficult Terrain for enemies."
        ),
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=CONJURE_MINOR_ELEMENTALS_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=x, y=y) for x, y in cells[:36]],
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


def on_unit_moved(session: GameSession, unit: Unit) -> None:
    """Keep the 15-ft Emanation centered on the caster when the caster moves."""
    area = active_conjure_minor_elementals_area(unit)
    if area is None:
        return
    cells = emanation_cells(unit, CONJURE_MINOR_ELEMENTALS_RADIUS_SQUARES, session.grid)
    area.origin = Vec2(x=unit.position.x, y=unit.position.y)
    area.tiles = [Vec2(x=x, y=y) for x, y in cells]
    session._refresh_area_projection()


def on_concentration_ended(
    session: GameSession,
    caster: Unit | str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Clear Conjure Minor Elementals condition and Emanation tiles when Concentration ends."""
    _ = full_duration_elapsed
    if ability_id != CONJURE_MINOR_ELEMENTALS_ID:
        return
    unit = session.units.get(caster) if isinstance(caster, str) else caster
    if unit is None:
        return
    unit.conditions = [c for c in unit.conditions if c != CONJURE_MINOR_ELEMENTALS_ID]
    unit.area_effects = [
        area for area in unit.area_effects if area.ability_id != CONJURE_MINOR_ELEMENTALS_ID
    ]
    unit.spell_modifiers.pop("conjure_minor_elementals_damage_type", None)
    session._refresh_area_projection()


def conjure_minor_elementals_hit_bonus(
    session: GameSession,
    attacker: Unit,
    defender: Unit,
    *,
    dice: Any,
    critical: bool = False,
    damage_type: str | None = None,
) -> tuple[int, str | None]:
    """Roll extra elemental damage for a hit inside the caster's Emanation.

    Returns `(0, None)` when the attacker is not concentrating on Conjure Minor
    Elementals, when the defender is outside the 15-ft Emanation, or when the
    defender is already at 0 HP / dead.
    """
    del session
    area = active_conjure_minor_elementals_area(attacker)
    if area is None or not target_in_conjure_minor_elementals_emanation(attacker, defender):
        return 0, None
    chosen_type = choose_conjure_minor_elementals_damage_type(
        attacker, defender, damage_type=damage_type
    )
    slot_level = int(area.slot_level or area.meta.get("slot_level", 4) or 4)
    n_dice = conjure_minor_elementals_extra_dice(slot_level, critical=critical)
    extra = dice.roll(n_dice, 8)
    return extra, chosen_type


def apply_conjure_minor_elementals_on_hit(
    session: GameSession,
    attacker: Unit,
    defender: Unit,
    *,
    dice: Any,
    critical: bool = False,
    damage_type: str | None = None,
) -> tuple[int, str | None]:
    """Roll and apply Conjure Minor Elementals bonus damage on an attack hit.

    Applies to any attack (weapon or spell attack) that hits a creature inside
    the caster's 15-ft Emanation; misses never invoke this hook and outside
    targets receive 0 damage.
    """
    extra, chosen_type = conjure_minor_elementals_hit_bonus(
        session,
        attacker,
        defender,
        dice=dice,
        critical=critical,
        damage_type=damage_type,
    )
    if extra <= 0 or chosen_type is None:
        return 0, None
    taken = session._hurt(
        defender,
        extra,
        dice,
        damage_type=chosen_type,
        source=attacker,
        critical=critical,
        components=[(extra, chosen_type)],
    )
    session._push_log(
        "damage",
        actor=attacker.name,
        target=defender.name,
        attack_name="Conjure Minor Elementals",
        text=(
            f"Conjure Minor Elementals: {taken} extra {chosen_type.title()} damage "
            f"to {defender.name}."
        ),
        damage=taken,
    )
    return taken, chosen_type


def difficult_terrain_for_unit(session: GameSession, unit: Unit) -> set[tuple[int, int]]:
    """Enemy-only Difficult Terrain cells from active Conjure Minor Elementals areas."""
    return conjure_minor_elementals_enemy_difficult_cells(session.units.values(), unit)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{CONJURE_MINOR_ELEMENTALS_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == CONJURE_MINOR_ELEMENTALS_ID,
        resolve=resolve_conjure_minor_elementals,
        group="c5_l4_l6",
        catalog_ids=(CONJURE_MINOR_ELEMENTALS_ID,),
    ),
)

MOVEMENT_HOOKS = (on_unit_moved,)
CONCENTRATION_END_HOOKS = (on_concentration_ended,)
ATTACK_HIT_HOOKS = (apply_conjure_minor_elementals_on_hit,)
DIFFICULT_TERRAIN_HOOKS = (difficult_terrain_for_unit,)
