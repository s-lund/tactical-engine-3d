"""Shared combat damage resolution, concentration damage checks, and death/aftermath lifecycle (R6 C4a).

Isolates creature and authored-object damage settlement, multi-component trait/resistance
evaluation, concentration-on-damage checks, Savage Attacker rerolls, death cleanup, and
combat-over aftermath behind explicit area, creature, concentration, reaction, and death
callbacks while preserving exact state ownership, roll order, and wire schemas.

Zero top-level runtime imports from `game` or `game_*` mixins to avoid circular imports.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Callable, Iterable

from models import Unit
from srd.barbarian import end_rage, raging as _raging
from srd.creatures_borders import is_regenerating_at_zero
from srd.dice import Dice
from srd.dying import damage_at_zero, mark_zero_hp
from srd.feature_rules import has_feat
from srd.grapple import refresh_grapples
from srd.metamagic import ELEMENTS, save_context
from srd.saves import resolve_save
from srd.status import damage_after_traits, remove_status
from srd.underwater import is_unit_underwater, underwater_meta


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _return_false(*args: Any, **kwargs: Any) -> bool:
    return False


def _return_zero(*args: Any, **kwargs: Any) -> int:
    return 0


@dataclass(frozen=True)
class AreaDamageCallbacks:
    """Explicit area/environmental callbacks invoked during damage resolution."""

    ignite_webs: Callable[[Iterable[tuple[int, int]], Unit | None, float | None], None] = _noop
    aura_of_life_protects: Callable[[Unit], bool] = _return_false
    sync_warding_bonds: Callable[[], None] = _noop
    on_object_support_loss: Callable[[str], Any] = _noop


@dataclass(frozen=True)
class CreatureDamageCallbacks:
    """Explicit creature-trait, status, and regional damage callbacks."""

    damage_after_traits: Callable[[Unit, int, str], int] = damage_after_traits
    on_smoking_bay_damage: Callable[[Unit, list[tuple[int, str]]], None] = _noop
    on_resistance_reduction: Callable[[Unit, list[tuple[int, str]], Dice], int] = _return_zero
    on_status_damage: Callable[[Unit, int, Unit | None], None] = _noop
    on_calm_emotions_witness: Callable[[Unit, int], None] = _noop
    on_warding_bond_transfer: Callable[[Unit, int, Dice], None] = _noop
    on_hideous_laughter_damage: Callable[[Unit, int], None] = _noop
    on_break_sanctuary: Callable[[Unit, str], None] = _noop
    on_end_turned_undead: Callable[[Unit], None] = _noop
    on_leave_wild_shape: Callable[[Unit], None] = _noop
    on_l4_l6_damage: Callable[[Unit, int, Unit | None], None] = _noop
    on_l6_12_damage_taken: Callable[..., Any] = _noop
    on_relentless_endurance: Callable[..., bool] = _return_false
    on_gift_of_the_protectors: Callable[..., bool] = _return_false
    on_undead_fortitude: Callable[..., None] = _noop
    on_borders_after_hurt: Callable[..., None] = _noop
    on_raven_after_hurt: Callable[..., None] = _noop
    on_log: Callable[..., None] = _noop


@dataclass(frozen=True)
class ConcentrationDamageCallbacks:
    """Explicit concentration callbacks invoked on damage and unit death."""

    on_concentration_damage: Callable[[Unit, int, Dice], None] = _noop
    on_end_concentration: Callable[[str], None] = _noop
    on_clear_turned_undead: Callable[[str], None] = _noop


@dataclass(frozen=True)
class ReactionDamageCallbacks:
    """Explicit reaction callbacks offered after non-lethal creature damage."""

    on_species_damage_reaction: Callable[[Unit, Unit | None, int], None] = _noop
    on_warlock_hellish_rebuke: Callable[[Unit, Unit | None, int], None] = _noop
    on_superior_hunters_defense: Callable[[Unit, int, str], None] = _noop


@dataclass(frozen=True)
class DeathCallbacks:
    """Explicit death, summon cleanup, selection, and aftermath callbacks."""

    on_remove_summon: Callable[[Unit, bool], None] = _noop
    on_remove_steed: Callable[[Unit], None] = _noop
    on_warlock_enemy_downed: Callable[[Unit, Unit | None], None] = _noop
    on_observe_death: Callable[[Unit, bool, str], None] = _noop
    on_end_hide: Callable[[Unit, str], None] = _noop
    on_end_concentration: Callable[[str], None] = _noop
    on_clear_selection: Callable[[str], None] = _noop
    on_check_surrender: Callable[[], None] = _noop
    on_check_combat_over: Callable[[], None] = _noop
    on_advance_queue: Callable[[], Any] = _noop


@dataclass(frozen=True)
class DamageCallbacks:
    """Complete explicit callback bundle for creature damage and death resolution."""

    area: AreaDamageCallbacks = field(default_factory=AreaDamageCallbacks)
    creature: CreatureDamageCallbacks = field(default_factory=CreatureDamageCallbacks)
    concentration: ConcentrationDamageCallbacks = field(default_factory=ConcentrationDamageCallbacks)
    reaction: ReactionDamageCallbacks = field(default_factory=ReactionDamageCallbacks)
    death: DeathCallbacks = field(default_factory=DeathCallbacks)


def session_damage_callbacks(session: Any) -> DamageCallbacks:
    """Bind explicit area, creature, concentration, reaction, and death callbacks to `session`."""

    def _ignite_webs(tiles: Iterable[tuple[int, int]], source: Unit | None, height_feet: float | None) -> None:
        if height_feet is not None:
            session._ignite_webs(tiles, source, height_feet=height_feet)
        else:
            session._ignite_webs(tiles, source)

    def _aura_of_life_protects(unit: Unit) -> bool:
        fn = getattr(session, "_aura_of_life_protects", None)
        return bool(fn(unit)) if fn is not None else False

    def _on_object_support_loss(object_id: str) -> Any:
        fn = getattr(session, "_settle_object_support_loss", None)
        return fn(object_id) if fn is not None else None

    def _damage_after_traits(unit: Unit, value: int, kind: str, *, source: Unit | None = None) -> int:
        fn = getattr(session, "_l6_12_damage_after_traits", None)
        return fn(unit, value, kind, source=source) if fn is not None else damage_after_traits(unit, value, kind)

    def _on_smoking_bay_damage(unit: Unit, post_trait: list[tuple[int, str]]) -> None:
        fn = getattr(session, "_smoking_bay_on_damage", None)
        if fn is not None:
            fn(unit, post_trait)

    def _on_relentless_endurance(unit: Unit, *, hp_before: int, instant_death: bool) -> bool:
        fn = getattr(session, "_species_relentless_endurance", None)
        return bool(fn(unit, hp_before=hp_before, instant_death=instant_death)) if fn is not None else False

    def _on_gift_of_the_protectors(unit: Unit, *, hp_before: int, instant_death: bool) -> bool:
        fn = getattr(session, "_warlock_gift_of_the_protectors", None)
        return bool(fn(unit, hp_before=hp_before, instant_death=instant_death)) if fn is not None else False

    def _on_species_damage_reaction(unit: Unit, source: Unit | None, amount: int) -> None:
        fn = getattr(session, "_species_on_damage_reaction", None)
        if fn is not None:
            fn(unit, source, amount)

    def _on_warlock_hellish_rebuke(unit: Unit, source: Unit | None, amount: int) -> None:
        fn = getattr(session, "_warlock_offer_hellish_rebuke", None)
        if fn is not None:
            fn(unit, source, amount)

    def _on_superior_hunters_defense(unit: Unit, amount: int, damage_type: str) -> None:
        fn = getattr(session, "_tier4_offer_superior_hunters_defense", None)
        if fn is not None:
            fn(unit, amount, damage_type)

    def _on_warlock_enemy_downed(unit: Unit, source: Unit | None) -> None:
        fn = getattr(session, "_warlock_on_enemy_downed", None)
        if fn is not None:
            fn(unit, source)

    def _on_remove_summon(unit: Unit, clear_familiar_state: bool) -> None:
        session._remove_summon_unit(unit, clear_familiar_state=clear_familiar_state)

    def _on_observe_death(unit: Unit, was_dead: bool, cause: str) -> None:
        if cause == "combat":
            session._observe_native_death(unit, was_dead=was_dead)
        else:
            session._observe_native_death(unit, was_dead=was_dead, cause=cause)

    def _on_clear_selection(unit_id: str) -> None:
        if session.selected_unit_id == unit_id:
            session.selected_unit_id = None
            session._reachable = {}

    return DamageCallbacks(
        area=AreaDamageCallbacks(
            ignite_webs=_ignite_webs,
            aura_of_life_protects=_aura_of_life_protects,
            sync_warding_bonds=session._sync_warding_bonds,
            on_object_support_loss=_on_object_support_loss,
        ),
        creature=CreatureDamageCallbacks(
            damage_after_traits=_damage_after_traits,
            on_smoking_bay_damage=_on_smoking_bay_damage,
            on_resistance_reduction=session._apply_resistance_reduction,
            on_status_damage=session._status_damage,
            on_calm_emotions_witness=session._calm_emotions_witness_damage,
            on_warding_bond_transfer=session._warding_bond_transfer,
            on_hideous_laughter_damage=session._hideous_laughter_damage_save,
            on_break_sanctuary=lambda src, reason: session._break_sanctuary_if_active(src, reason=reason),
            on_end_turned_undead=session._end_turned_undead,
            on_leave_wild_shape=session._leave_wild_shape,
            on_l4_l6_damage=lambda unit, amt, source=None: session._c5_l4_l6_on_damage(unit, amt, source=source),
            on_l6_12_damage_taken=session._l6_12_on_damage_taken,
            on_relentless_endurance=_on_relentless_endurance,
            on_gift_of_the_protectors=_on_gift_of_the_protectors,
            on_undead_fortitude=session._undead_fortitude,
            on_borders_after_hurt=session._borders_after_hurt,
            on_raven_after_hurt=session._raven_after_hurt,
            on_log=session._push_log,
        ),
        concentration=ConcentrationDamageCallbacks(
            on_concentration_damage=session._concentration_damage,
            on_end_concentration=session._end_concentration,
            on_clear_turned_undead=session._clear_turned_undead,
        ),
        reaction=ReactionDamageCallbacks(
            on_species_damage_reaction=_on_species_damage_reaction,
            on_warlock_hellish_rebuke=_on_warlock_hellish_rebuke,
            on_superior_hunters_defense=_on_superior_hunters_defense,
        ),
        death=DeathCallbacks(
            on_remove_summon=_on_remove_summon,
            on_remove_steed=session._remove_steed_unit,
            on_warlock_enemy_downed=_on_warlock_enemy_downed,
            on_observe_death=_on_observe_death,
            on_end_hide=session._end_hide_if_any,
            on_end_concentration=session._end_concentration,
            on_clear_selection=_on_clear_selection,
            on_check_surrender=session._check_surrender,
            on_check_combat_over=session._check_combat_over,
            on_advance_queue=session._advance_queue,
        ),
    )


def apply_savage_attacker(
    attacker: Unit,
    defender: Unit,
    dice: Dice,
    result: Any,
    *,
    savage_used_this_turn: set[str],
    push_log: Callable[..., None],
) -> Any:
    """Feats -> Origin Feats -> Savage Attacker, rules/SRD_CC_v5.2.pdf."""
    if not has_feat(attacker, "savage_attacker"):
        return result
    if attacker.attack_name == "Unarmed Strike":
        return result  # Savage Attacker requires a weapon, including under Alter Self.
    if attacker.attack_kind not in ("melee", "ranged_weapon"):
        return result
    if attacker.id in savage_used_this_turn:
        return result
    first = tuple(result.damage_faces)
    n = attacker.damage_dice * (2 if result.critical else 1)
    if n <= 0:
        return result
    alt = tuple(dice.roll_faces(n, attacker.damage_die))
    savage_used_this_turn.add(attacker.id)
    kept = alt if sum(alt) > sum(first) else first
    if kept != first:
        result = replace(
            result,
            damage=result.damage - sum(first) + sum(kept),
            damage_faces=kept,
        )
        push_log(
            "check",
            actor=attacker.name,
            target=defender.name,
            text=(
                f"{attacker.name} Savage Attacker weapon dice "
                f"{'+'.join(str(face) for face in first)} vs "
                f"{'+'.join(str(face) for face in alt)}; keeps second."
            ),
        )
    return result


def apply_weapon_damage_cut(
    result: Any,
    sneak_extra: int,
    mark_extra: int,
    dealt: int,
    force_extra: int,
    cut_total: int,
) -> tuple[Any, int, int, int, int]:
    """Distribute a damage-roll reduction (e.g. Cutting Words) across weapon damage components."""
    reduction = dealt + force_extra - cut_total
    display_reduction = reduction
    reduced = min(result.damage, display_reduction)
    result = replace(result, damage=result.damage - reduced)
    display_reduction -= reduced
    reduced = min(sneak_extra, display_reduction)
    sneak_extra -= reduced
    display_reduction -= reduced
    mark_extra = max(0, mark_extra - display_reduction)
    remaining = max(0, reduction - dealt)
    dealt = max(0, dealt - reduction)
    force_extra = max(0, force_extra - remaining)
    return result, sneak_extra, mark_extra, dealt, force_extra


def settle_authored_object_damage(
    program: Any,
    state: Any,
    key: str,
    amount: int,
    *,
    damage_type: str = "",
    components: list[tuple[int, str]] | tuple[tuple[int, str], ...] | None = None,
    maximum: int | None = None,
) -> int:
    """Same actual Source HP/container settlement for local and retained remote rows.

    Breaking Objects p178, rules/SRD_CC_v5.2.pdf; see NOTICE. Fixed authored
    objects have the Source-owned Poison/Psychic immunities and no resistance,
    vulnerability, creature condition or rage authority. Caller already proves
    any current projection; this primitive neither invents one nor changes room.
    """
    from adventure.botanical_object_burning import _actual_state, _record
    from adventure import candidate_v6 as c6

    rows = _actual_state(program, state)
    definition = rows.get(key)
    own = program.owner.get(key)
    package = next((p for p in program.packages if p.id == own), None)
    if (
        type(definition) is not c6.AuthoredObject
        or package is None
        or not any(row is definition for row in package.ir.authored_objects)
        or any(
            program.owner.get(k) != own
            for k in (definition.location, definition.container, definition.noise_encounter)
        )
    ):
        raise ValueError("actual_source_object_damage_owner_required")
    c6.AuthoredObject.model_validate(definition.model_dump(mode="python"))
    row, _marker = _record(state, key)
    box = state.containers.get(definition.container)
    if (
        box is None
        or definition.noise_encounter not in state.encounters
        or row.hp > definition.hp_max
        or (row.hp == 0) != (box.opened_by == "damage")
    ):
        raise ValueError("actual_source_object_damage_state_required")
    values = components or [(amount, damage_type)]
    if (
        type(values) not in (list, tuple)
        or any(type(value) is not int or value < 0 or type(kind) is not str for value, kind in values)
        or (maximum is not None and (type(maximum) is not int or maximum < 0))
    ):
        raise ValueError("actual_nonnegative_object_damage_required")
    taken = sum(0 if kind.lower() in definition.immunities else value for value, kind in values)
    if maximum is not None:
        taken = min(taken, maximum)
    hp = max(0, row.hp - taken)
    retained = row.model_dump(mode="python")
    retained["hp"] = hp
    if hp == 0 and "burning" in retained:
        retained["burning"] = None
    next_row = type(row).model_validate(retained)
    next_box = (
        type(box).model_validate(dict(box.model_dump(), status="open", opened_by="damage"))
        if hp == 0
        else box
    )
    state.authored_objects[key], state.containers[definition.container] = next_row, next_box
    return taken


def resolve_authored_object_hurt(
    unit: Unit,
    amount: int,
    *,
    damage_type: str = "",
    components=None,
    maximum: int | None = None,
    check_projection: Callable[[Unit], None],
    get_owner: Callable[[], Any],
    has_support_loss: Callable[[str], bool],
    on_support_loss: Callable[[str], Any],
) -> int:
    """Resolve damage against a live authored-object projection with explicit support-loss callback."""
    check_projection(unit)
    owner = get_owner()
    taken = settle_authored_object_damage(
        owner.program,
        owner.state,
        unit.id,
        amount,
        damage_type=damage_type,
        components=components,
        maximum=maximum,
    )
    unit.hp = owner.state.authored_objects[unit.id].hp
    # Update the retained scalar mirrors before settling any supported hero.
    # A full spatial projection requires that destruction fall to finish first.
    unit.object_burning = owner.state.authored_objects[unit.id].burning is not None
    if unit.hp == 0 and has_support_loss(unit.id):
        on_support_loss(unit.id)
    return taken


def apply_object_strike_damage(
    actor: Unit,
    target: Unit,
    dice: Dice,
    result: Any,
    *,
    damage_type: str,
    unarmed: bool,
    apply_savage_attacker_fn: Callable[[Unit, Unit, Dice, Any], Any],
    cut_damage_roll_fn: Callable[[Unit, Dice, int, str], int],
    hurt_fn: Callable[..., int],
) -> Any:
    """Apply Savage Attacker, Enfeebled, Cutting Words, and `_hurt` for an object strike hit."""
    if result.outcome != "hit":
        return result
    # Savage Attacker p87 says target; it is not creature-only.
    if not unarmed:
        result = apply_savage_attacker_fn(actor, target, dice, result)
    damage = result.damage
    if "enfeebled" in actor.conditions:
        damage = max(0, damage - dice.roll(1, 8))
    damage = cut_damage_roll_fn(actor, dice, damage, "weapon damage")
    result = replace(result, damage=damage)
    hurt_fn(
        target,
        damage,
        dice,
        damage_type=damage_type,
        source=actor,
        critical=result.critical,
        components=[(damage, damage_type)],
    )
    return result


def remove_dead_object(units: dict[str, Unit], unit_id: str, *, expected_hp: int) -> None:
    """Remove a destroyed authored-object or monster-web projection from `units`."""
    if expected_hp != 0:
        raise ValueError("stale_object_destruction_projection")
    units.pop(unit_id)  # Tombstone/container remain in actual State.


def resolve_concentration_damage(
    unit: Unit,
    damage: int,
    dice: Dice,
    *,
    botanical_context: Any = None,
    on_end_concentration: Callable[[str], None],
) -> bool:
    """Resolve a Concentration Constitution save on taking damage; return True if ended."""
    if unit.hp <= 0:
        if unit.concentrating_ability:
            on_end_concentration(unit.id)
            return True
        return False
    if not unit.concentrating_ability:
        return False
    # Ranger Level 13: Relentless Hunter (p. 59) — taking damage cannot break Concentration on Hunter's Mark.
    from srd.c5_tier4 import has_relentless_hunter
    if unit.concentrating_ability == "hunters_mark" and has_relentless_hunter(unit):
        return False
    dc = min(30, max(10, damage // 2))
    save = resolve_save(
        dice,
        target=unit,
        score=unit.constitution,
        dc=dc,
        ability="CON",
        condition="concentration",
        advantage=unit.extended_concentration,
        metamagic_allowed=False,
        botanical_context=botanical_context,
    )
    if not save.success:
        on_end_concentration(unit.id)
        return True
    return False


def resolve_creature_hurt(
    units: dict[str, Unit],
    unit: Unit,
    amount: int,
    dice: Dice,
    *,
    damage_type: str = "",
    source: Unit | None = None,
    critical: bool = False,
    components=None,
    maximum: int | None = None,
    spell: str | None = None,
    preserve_turn: bool = False,
    arena_underwater: bool = False,
    botanical_context: Any = None,
    callbacks: DamageCallbacks,
) -> int:
    """Resolve creature damage, traits, concentration, reactions, and death callbacks in exact SRD order."""
    if unit.dead:
        return 0
    meta = save_context(unit, source) if spell else {}
    if meta.get("modifier") == "careful":
        amount = 0
        components = None
    if source is not None and spell:
        transmuted = source.spell_modifiers.get(spell, {}).get("damage_type")
        if transmuted and damage_type in ELEMENTS:
            damage_type = transmuted
    was_dead = unit.dead
    was_raging = _raging(unit)
    hp_before = unit.hp
    if any(kind == "fire" and value > 0 for value, kind in (components or [(amount, damage_type)])):
        height_feet: float | None = None
        if botanical_context is not None:
            from adventure.botanical_flight_reach import physical_foot_height

            height_feet = physical_foot_height(botanical_context.geometry, unit)
        callbacks.area.ignite_webs(unit.occupied_cells(), source, height_feet)
    # SRD 5.2 Spell Descriptions -> Aura of Life (p. 111): Necrotic Resistance inside 30-ft Emanation.
    aura_necrotic = (
        callbacks.area.aura_of_life_protects(unit)
        and "necrotic" not in unit.damage_resistances
    )
    if aura_necrotic:
        unit.damage_resistances.append("necrotic")
    # SRD 5.2 Playing the Game -> Underwater Combat -> Fire Resistance (p. 16):
    # Anything underwater has Resistance to Fire unless explicitly bypassed
    # (e.g., Dragon Turtle Bite/Steam Breath p. 278, Steam Mephit p. 305).
    source_bypasses_uw_fire = bool(
        source is not None and underwater_meta(source).get("bypasses_underwater_fire_resistance")
    )
    uw_fire_res = (
        is_unit_underwater(unit, arena_underwater=arena_underwater)
        and not source_bypasses_uw_fire
        and "fire" not in unit.damage_resistances
    )
    if uw_fire_res:
        unit.damage_resistances.append("fire")
    raw_components = list(components) if components is not None else [(amount, damage_type)]
    try:
        post_trait = []
        for value, kind in raw_components:
            try:
                adjusted = callbacks.creature.damage_after_traits(unit, value, kind, source=source)
            except TypeError:
                adjusted = callbacks.creature.damage_after_traits(unit, value, kind)
            post_trait.append((adjusted, kind))
    finally:
        if aura_necrotic and "necrotic" in unit.damage_resistances:
            unit.damage_resistances.remove("necrotic")
        if uw_fire_res and "fire" in unit.damage_resistances:
            unit.damage_resistances.remove("fire")
    callbacks.creature.on_smoking_bay_damage(unit, post_trait)
    amount = sum(value for value, _kind in post_trait)
    # SRD 5.2 Oil (p. 98): covered non-Hydra target takes +5 extra Fire damage once on next Fire hit.
    if (
        amount > 0
        and "oil_coated" in unit.conditions
        and getattr(unit, "stat_block", "") != "hydra"
        and any(kind == "fire" and value > 0 for value, kind in post_trait)
    ):
        amount += 5
        unit.conditions = [c for c in unit.conditions if c != "oil_coated"]
        unit.timed_conditions.pop("oil_coated", None)
        callbacks.creature.on_log(
            "damage",
            actor=source.name if source else "Oil",
            target=unit.name,
            damage=5,
            text=f"Oil ignites on {unit.name} for 5 extra Fire damage!",
        )
    if amount > 0:
        res_red = callbacks.creature.on_resistance_reduction(unit, post_trait, dice)
        if res_red:
            amount = max(0, amount - res_red)
    if maximum is not None:
        amount = min(amount, maximum)
    callbacks.creature.on_status_damage(unit, amount, source)
    remaining = max(0, amount)
    if unit.temp_hp > 0 and remaining:
        absorbed = min(unit.temp_hp, remaining)
        unit.temp_hp -= absorbed
        remaining -= absorbed
    if remaining > 0:
        unit.hp = max(0, unit.hp - remaining)
    if amount > 0:
        callbacks.concentration.on_concentration_damage(unit, amount, dice)
        callbacks.creature.on_calm_emotions_witness(unit, amount)
        callbacks.creature.on_warding_bond_transfer(unit, amount, dice)
        callbacks.creature.on_hideous_laughter_damage(unit, amount)
        if source is not None and source.id != unit.id:
            callbacks.creature.on_break_sanctuary(source, "dealing damage")
        # Hypnotic Pattern p141: ends immediately if affected creature takes any damage.
        if "hypnotic_pattern" in unit.conditions:
            remove_status(unit, spell="hypnotic_pattern")
            unit.conditions = [c for c in unit.conditions if c != "hypnotic_pattern"]
            callbacks.creature.on_log(
                "buff",
                actor=unit.name,
                text=f"{unit.name} snaps out of Hypnotic Pattern upon taking damage!",
            )
        # Bestow Curse p113: +1d8 Necrotic when curser damages cursed target.
        curse_meta = unit.spell_modifiers.get("bestow_curse") or {}
        if (
            source is not None
            and spell != "bestow_curse_bonus"
            and "bestow_curse" in unit.conditions
            and curse_meta.get("mode") == "damage"
            and curse_meta.get("caster") == source.id
            and unit.hp > 0
        ):
            extra_nec = damage_after_traits(unit, dice.roll(1, 8), "necrotic")
            if extra_nec > 0:
                unit.hp = max(0, unit.hp - extra_nec)
                callbacks.creature.on_log(
                    "damage",
                    actor=source.name,
                    target=unit.name,
                    damage=extra_nec,
                    attack_name="Bestow Curse",
                    text=f"Bestow Curse deals {extra_nec} extra Necrotic damage to {unit.name}.",
                )
    if unit.frightened_of and amount > 0 and not preserve_turn:
        callbacks.creature.on_end_turned_undead(unit)
    if "wild_shape" in unit.conditions and unit.hp <= 0:
        callbacks.creature.on_leave_wild_shape(unit)
    if unit.summon_kind in {"familiar", "unseen_servant"} and unit.hp <= 0:
        unit.dead = True
        callbacks.creature.on_log(
            "downed",
            actor=unit.name,
            text=f"{unit.name} drops to 0 Hit Points and vanishes.",
        )
        callbacks.death.on_remove_summon(unit, True)
        return amount
    if unit.summon_kind == "steed" and unit.hp <= 0:
        unit.dead = True
        callbacks.creature.on_log(
            "downed",
            actor=unit.name,
            text=f"{unit.name} drops to 0 Hit Points and vanishes back to its plane.",
        )
        callbacks.death.on_remove_steed(unit)
        return amount
    if amount > 0:
        from srd.spells_l4_l6.magic_jar import possessing

        if unit.hp <= 0 and possessing(unit) and "death_ward" not in unit.conditions:
            instant_death = (remaining - hp_before) >= unit.hp_max
            # Magic Jar p146, rules/SRD_CC_v5.2.pdf: the caster keeps their own traits in a
            # host. One that leaves the body at 1 HP applies before the body can die.
            callbacks.creature.on_relentless_endurance(
                unit, hp_before=hp_before, instant_death=instant_death
            ) or callbacks.creature.on_gift_of_the_protectors(
                unit, hp_before=hp_before, instant_death=instant_death
            )
        callbacks.creature.on_l4_l6_damage(unit, amount, source)
        instant_death = remaining > 0 and (remaining - hp_before) >= unit.hp_max
        callbacks.creature.on_l6_12_damage_taken(
            unit,
            source,
            amount,
            dice,
            hp_before=hp_before,
            was_raging=was_raging,
            instant_death=instant_death,
        )
        if unit.hp <= 0 and hp_before > 0 and not unit.dead:
            callbacks.creature.on_relentless_endurance(
                unit, hp_before=hp_before, instant_death=instant_death
            )
            if unit.hp <= 0:
                callbacks.creature.on_gift_of_the_protectors(
                    unit, hp_before=hp_before, instant_death=instant_death
                )
        # Rogue L14 Devious Strikes (Knock Out, p. 63): Unconscious ends on taking damage.
        if any(e.get("spell") == "cunning_strike_knock_out" for e in unit.status_sources):
            remove_status(unit, spell="cunning_strike_knock_out")
            callbacks.creature.on_log("buff", actor=unit.name, text=f"{unit.name} wakes up from Knock Out upon taking damage!")
        if unit.hp > 0:
            callbacks.reaction.on_species_damage_reaction(unit, source, amount)
            callbacks.reaction.on_warlock_hellish_rebuke(unit, source, amount)
            first_kind = next((k for v, k in post_trait if v > 0 and k), damage_type)
            if first_kind:
                callbacks.reaction.on_superior_hunters_defense(unit, amount, first_kind)
        else:
            callbacks.death.on_warlock_enemy_downed(unit, source)
    callbacks.creature.on_undead_fortitude(
        unit, amount, components or [(amount, damage_type)], critical, hp_before, dice
    )
    damage_at_zero(unit, hp_before=hp_before, hp_damage=remaining, damage=amount, critical=critical)
    callbacks.creature.on_borders_after_hurt(
        unit,
        raw_components=raw_components,
        post_trait=post_trait,
        hp_before=hp_before,
        was_dead=was_dead,
    )
    callbacks.creature.on_raven_after_hurt(
        unit,
        post_trait=post_trait,
        hp_before=hp_before,
        was_dead=was_dead,
        hp_damage_taken=remaining,
    )
    callbacks.death.on_observe_death(unit, was_dead, "combat")
    refresh_grapples(units.values())
    if unit.hp <= 0:
        callbacks.area.sync_warding_bonds()
    if unit.dead:
        from srd.c5_classes import active_steed_of

        steed = active_steed_of(unit.id, units)
        if steed is not None:
            callbacks.death.on_remove_steed(steed)
        end_rage(unit)
        callbacks.death.on_end_hide(unit, "downed")
        # Hunter's Mark p141, rules/SRD_CC_v5.2.pdf: keep Concentration active when
        # the quarry drops to 0 HP so the caster can transfer the mark as a Bonus Action.
        for other in units.values():
            if (
                other.concentrating_ability == "hunters_mark"
                and unit.id in other.concentration_target_ids
            ):
                other.concentration_target_ids = [
                    tid for tid in other.concentration_target_ids if tid != unit.id
                ]
                unit.conditions = [c for c in unit.conditions if c != "hunters_mark"]
        if unit.concentrating_ability:
            callbacks.concentration.on_clear_turned_undead(unit.id)
    return amount


def remove_dead_creature(
    units: dict[str, Unit],
    unit_id: str,
    *,
    callbacks: DeathCallbacks,
) -> None:
    """Apply zero-HP downed/death transition, end concentration, and clear selection."""
    unit = units.get(unit_id)
    if unit is None or unit.hp > 0:
        return
    was_dead = unit.dead
    mark_zero_hp(unit)
    cause = "hp_max_zero" if unit.hp_max <= 0 else "combat"
    callbacks.on_observe_death(unit, was_dead, cause)
    unit.action_available = False
    unit.bonus_available = False
    unit.reaction_available = False
    unit.movement_remaining = 0.0
    if "downed" not in unit.conditions:
        unit.conditions.append("downed")
    unit.conditions = [item for item in unit.conditions if item != "dodge"]
    unit.timed_conditions.pop("dodge", None)
    if unit.concentrating_ability:
        callbacks.on_end_concentration(unit.id)
    callbacks.on_clear_selection(unit_id)


def check_surrender(
    session: Any,
    *,
    on_vasan_yield: Callable[[], None],
) -> None:
    """Evaluate encounter-specific surrender conditions after combat damage settles."""
    if session.surrender_trigger == "holmgang_yield":
        on_vasan_yield()
        return
    if session.surrender_trigger != "one_combatant_down":
        return
    living = session._living("ai")
    if not living:
        return
    if len(living) >= session._arena_ai_start_count:
        return
    for unit in living:
        unit.surrendered = True
    session.combat_surrendered = True


def check_combat_over(
    session: Any,
    *,
    push_log: Callable[..., None],
) -> None:
    """Update lantern darkness, party-wipe, and victory/landing aftermath flags."""
    if session.pending_decision is not None or session._decision_queue:
        return
    if session.arena_encounter_id is None:
        return
    if session.lantern_ids and not any(
        unit.hp > 0
        for unit_id, unit in session.units.items()
        if unit_id in session.lantern_ids
    ):
        session.arena_dark = True
    from srd.spells_l4_l6.magic_jar import soul_only
    # A soul with no body beside it (Magic Jar p. 146) can't hold the field alone.
    heroes = [
        unit
        for unit in session.units.values()
        if unit.controller == "player"
        and not unit.summon_kind
        and not unit.bystander
        and not soul_only(unit)
        and (not unit.dead if session.initiative_order else unit.hp > 0)
    ]
    if not heroes:
        session.combat_wiped = True
        session.combat_over = True
        return
    enemies = session._living("ai")
    regenerating_ai = [
        unit
        for unit in session.units.values()
        if unit.controller == "ai"
        and not unit.surrendered
        and not unit.bystander
        and is_regenerating_at_zero(unit)
    ]
    if (
        not enemies
        and not regenerating_ai
        or all(unit.surrendered for unit in enemies)
        and not regenerating_ai
    ) and any(unit.hp > 0 for unit in heroes):
        if session._land_before_aftermath and any(
            unit.movement_mode == "flight" for unit in heroes
        ):
            if not session._aftermath_landing_announced:
                push_log(
                    "check",
                    actor="Combat",
                    text="Land airborne heroes to finish the encounter.",
                )
                session._aftermath_landing_announced = True
            return
        if session._aftermath_landing_announced and (
            session._pending is not None or session._playback_queue
        ):
            return
        session.combat_over = True


def settle_combat_aftermath(
    defender_id: str,
    attacker_id: str,
    target_ids: Iterable[str],
    *,
    native_fear_active: bool,
    remove_dead_fn: Callable[[str], None],
    callbacks: DeathCallbacks,
) -> Any:
    """Remove downed/destroyed combatants, evaluate surrender and combat-over aftermath, and advance queue."""
    remove_dead_fn(defender_id)
    remove_dead_fn(attacker_id)
    for extra_id in target_ids:
        remove_dead_fn(extra_id)
    if not native_fear_active:
        callbacks.on_check_surrender()
        callbacks.on_check_combat_over()
    return callbacks.on_advance_queue()
