"""Explicit ability dispatch core, casting preconditions, and slot accounting (R6 C5a).

Separates three concerns previously interleaved inside `GameSession` (`game.py`)
and `StatusAbilityMixin` (`game_status.py`):

1. Shared casting preconditions:
   - Actor/turn/selection validation (`require_cast_actor`).
   - Catalog lookup, context scope checks, slot-per-turn admission, slot rank
     selection, arming-only early exit, and effective definition resolution
     (`prepare_cast_ability`, `PreparedCast`).
   - Enablement gate (`validate_ability_enabled`), single-target legality and
     familiar touch-relay checks (`validate_single_target_preconditions`), and
     area aim/selection validation (`validate_area_preconditions`, `AreaCastPlan`).
   - Pre-resolution interruption pipeline (`check_ability_interruptions`):
     Sanctuary ward check, Slow somatic disruption, and Counterspell reaction.
2. Resource and slot accounting:
   - Unified cast cost spending (`spend_ability_cast`): component validation,
     paid-slot-per-turn check, Metamagic commit, managed consumables,
     hide/invisibility/Sanctuary breaks, action/bonus/attack-strike budgets,
     class/species/warlock/Magic Initiate/scroll free uses, spell slot spend,
     and feature-use/wand-charge consumption.
3. Ordered catalog resolver lookup (`ResolverEntry`, `AbilityResolverRegistry`):
   - Deterministic phase- and order-sorted dispatch registry backed by
     `srd.abilities.ABILITIES` / `get_ability`, extensible by C5b batch
     migrations (`game_c5_aid.py`, `game_c5_l3.py`, `game_c5_l3_remaining.py`,
     `game_c5_l4_l6.py`) without altering the dispatch core API.
   - Explicit area resolver registry (`DEFAULT_AREA_REGISTRY`) driving
     `cast_status_area_dispatch` while preserving `@measured_playback` and
     subclass MRO overrides (`_area_aim_tiles`, `_area_shape`, `_area_occupants`).

Pilot abilities exercised end-to-end in C5a:
- Targeted spell: `guiding_bolt`
- Area spell: `entangle` / `fog_cloud` / `web` (`zone_area`)
- Interruptible ability: `magic_missile` (Shield reaction, Counterspell, Slow)

Zero top-level runtime imports from `game` or `game_*` mixins to avoid circular
imports. Rules baseline: rules/SRD_CC_v5.2.pdf; attribution: root NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Iterable, Literal

from combat import chebyshev_distance
from models import AreaEffect, CastAction, GameState, ImpactSpec, Unit, Vec2
from srd.abilities import (
    BONUS_SPENT_REASON,
    FULL_HP_REASON,
    HEAL_IDS,
    MAGE_ARMOR_ARMORED_REASON,
    NO_SLOTS_REASON,
    NO_USES_REASON,
    _wearing_armor,
    get_ability,
    is_magic_action,
    spellcasting_modifier,
    unit_spell_save_dc,
)
from srd.c5_slots import available_ranks, paid_definition
from srd.components import breaks_hide_on_cast, component_block_reason, requires_somatic_or_material
from srd.dice import Dice
from srd.metamagic import begin as begin_metamagic
from srd.status import charmed_by
from srd.status_catalog import CONTEXT_ACTIONS, STATUS_SPELLS

ResolverPhase = Literal["early", "mixin", "special", "core", "area"]

MANAGED_CONSUMABLE_ITEMS: dict[str, str] = {
    "potion_healing": "item.potion_healing",
    "alchemists_fire": "item.alchemists_fire",
    "oil_flask": "item.oil_flask",
}

ZONE_AREA_SPELLS: frozenset[str] = frozenset({"fog_cloud", "entangle", "web"})
C2_AREA_SPELLS: frozenset[str] = frozenset({
    "burning_hands",
    "thunderwave",
    "faerie_fire",
    "shatter",
    "acid_splash",
    "exhale_dragon_breath",
})
FOCUSED_SPELLS: frozenset[str] = frozenset({
    "command",
    "alter_self",
    "alter_self_change",
    "alter_self_strike",
})
SELF_TIMED_ABILITIES: frozenset[str] = frozenset({"innate_sorcery", "produce_flame"})
CORE_BUFF_ABILITIES: frozenset[str] = frozenset({
    "bless",
    "shield_of_faith",
    "heroism",
    "hunters_mark",
    "guidance",
})
SELECTION_STATUS_AREA_SPELLS: frozenset[str] = frozenset({"sleep", "color_spray"})


@dataclass(frozen=True)
class PreparedCast:
    """Validated cast header produced before target selection or resolution."""

    caster: Unit
    base_ability: Any
    ability: Any
    selected_slot: int | None
    armed_only_state: GameState | None = None


@dataclass(frozen=True)
class SingleTargetPlan:
    """Validated single-target ability plan including optional familiar relay."""

    target: Unit
    familiar_relay: Any = None


@dataclass(frozen=True)
class AreaCastPlan:
    """Validated area-cast aim and occupant set prior to resolver execution."""

    aim: Vec2
    candidates: list[Unit]
    confirm_ready: bool


@dataclass(frozen=True)
class ResolverEntry:
    """Single ordered resolver entry backed by the ability catalog."""

    name: str
    phase: ResolverPhase
    order: int
    match: Callable[[Any], bool]
    resolve: Callable[..., GameState | None]
    group: str = "core"
    catalog_ids: tuple[str, ...] = ()
    pilot: bool = False
    is_batch: bool = False


class AbilityResolverRegistry:
    """Deterministic phase- and order-sorted resolver registry.

    Batch mixin resolvers (e.g. `c5_l3`, `c5_l4_l6`) may return `None` to
    delegate to the next matching entry. C5b can insert or replace entries in
    reviewed batches without changing dispatch callers.
    """

    def __init__(
        self,
        entries: Iterable[ResolverEntry] = (),
        *,
        on_access: Callable[[], None] | None = None,
    ) -> None:
        self._entries: dict[str, ResolverEntry] = {}
        self._insertion_seq: dict[str, int] = {}
        self._next_seq = 0
        self._on_access = on_access
        for entry in entries:
            self.register(entry)

    def register(self, entry: ResolverEntry, *, replace_existing: bool = False) -> None:
        if entry.name in self._entries and not replace_existing:
            raise ValueError(f"Duplicate ability resolver registration: {entry.name}")
        self._entries[entry.name] = entry
        if entry.name not in self._insertion_seq:
            self._insertion_seq[entry.name] = self._next_seq
            self._next_seq += 1

    def get(self, name: str) -> ResolverEntry | None:
        if self._on_access is not None:
            self._on_access()
        return self._entries.get(name)

    def entries_for_phase(self, phase: ResolverPhase) -> list[ResolverEntry]:
        if self._on_access is not None:
            self._on_access()
        matched = [entry for entry in self._entries.values() if entry.phase == phase]
        matched.sort(key=lambda entry: (entry.order, self._insertion_seq[entry.name]))
        return matched

    def matching_entries(self, ability: Any, *, phase: ResolverPhase) -> list[ResolverEntry]:
        return [entry for entry in self.entries_for_phase(phase) if entry.match(ability)]

    def lookup(
        self,
        ability: Any,
        *,
        phase: ResolverPhase,
        include_batch: bool = False,
    ) -> ResolverEntry | None:
        matches = self.matching_entries(ability, phase=phase)
        if not include_batch:
            specific = [entry for entry in matches if not entry.is_batch]
            if specific:
                return specific[0]
        return matches[0] if matches else None

    def dispatch(
        self,
        session: Any,
        caster: Unit,
        ability: Any,
        targets: list[Unit],
        *,
        phase: ResolverPhase,
        **kwargs: Any,
    ) -> GameState | None:
        mm_candidates: list[tuple[Unit, dict[str, Any], bool]] = []
        if (
            getattr(ability, "kind", "") == "spell"
            and getattr(ability, "id", "") not in {"modify_memory", "modify_memory_narrate"}
            and targets
        ):
            for tgt in targets:
                pending = getattr(tgt, "spell_modifiers", {}).get("modify_memory_pending")
                if isinstance(pending, dict):
                    mm_candidates.append((tgt, pending, bool(pending.get("interrupted", False))))
        for entry in self.matching_entries(ability, phase=phase):
            for _tgt, pending, _prev in mm_candidates:
                pending["interrupted"] = True
            try:
                result = entry.resolve(session, caster, ability, targets, **kwargs)
            except BaseException:
                for _tgt, pending, prev in mm_candidates:
                    pending["interrupted"] = prev
                raise
            if result is not None:
                if getattr(session, "pending_decision", None) is not None:
                    for _tgt, pending, prev in mm_candidates:
                        pending["interrupted"] = prev
                    return result
                if mm_candidates:
                    from game_spells_l4_l6.modify_memory import interrupt_modify_memory

                    interrupted_any = False
                    for tgt, _pending, _prev in mm_candidates:
                        if interrupt_modify_memory(
                            session, tgt, reason=f"targeted by {getattr(ability, 'label', ability.id)}"
                        ):
                            interrupted_any = True
                    if interrupted_any:
                        return session.to_state()
                return result
            for _tgt, pending, prev in mm_candidates:
                pending["interrupted"] = prev
        return None

    def describe_routes(self) -> list[dict[str, Any]]:
        if self._on_access is not None:
            self._on_access()
        phase_rank: dict[ResolverPhase, int] = {
            "early": 0,
            "mixin": 1,
            "special": 2,
            "core": 3,
            "area": 4,
        }
        ordered = sorted(
            self._entries.values(),
            key=lambda entry: (
                phase_rank[entry.phase],
                entry.order,
                self._insertion_seq[entry.name],
            ),
        )
        return [
            {
                "name": entry.name,
                "phase": entry.phase,
                "order": entry.order,
                "group": entry.group,
                "catalog_ids": entry.catalog_ids,
                "pilot": entry.pilot,
            }
            for entry in ordered
        ]

    def validate_catalog_ids(self, catalog_ids: Iterable[str]) -> list[str]:
        known = set(catalog_ids)
        missing: list[str] = []
        for entry in self._entries.values():
            for ability_id in entry.catalog_ids:
                if ability_id not in known:
                    missing.append(f"{entry.name}:{ability_id}")
        return missing

    def clone(self) -> AbilityResolverRegistry:
        return AbilityResolverRegistry(
            sorted(
                self._entries.values(),
                key=lambda entry: (entry.order, self._insertion_seq[entry.name]),
            )
        )


# ---------------------------------------------------------------------------
# 1. Shared casting preconditions
# ---------------------------------------------------------------------------


def require_cast_actor(session: Any, unit_id: str) -> Unit:
    """Validate turn ownership, pending-decision gate, controller, and selection."""
    session._require_player_turn()
    session._require_no_pending()
    caster = session.units.get(unit_id)
    if caster is None:
        raise ValueError(f"Unknown unit: {unit_id}")
    if caster.controller != "player":
        raise ValueError("That unit is AI-controlled")
    if session.selected_unit_id != caster.id:
        raise ValueError("Unit must be selected before casting")
    return caster


def validate_ability_enabled(session: Any, caster: Unit, ability: Any) -> None:
    """Enforce session enablement checks with exact backend rejection copy."""
    enabled, reason, _detail = session._ability_enablement(
        caster, ability, session.units.values()
    )
    if not enabled:
        raise ValueError(reason or "That ability is not available")


def _no_explicit_cast_target(action: CastAction) -> bool:
    return (
        not action.target_id
        and action.target is None
        and not action.confirm
        and not action.target_ids
    )


def prepare_cast_ability(session: Any, action: CastAction) -> PreparedCast:
    """Validate shared cast preconditions, slot rank admission, and arming."""
    session._refresh_consumables()
    caster = require_cast_actor(session, action.unit_id)
    if action.ability_id not in session._available_ability_ids(caster):
        raise ValueError("That ability is not available")
    base_ability = get_ability(action.ability_id)
    scope_reason = session._wave_d2_context_block(base_ability)
    if scope_reason is not None:
        raise ValueError(scope_reason)
    # Admission precedes selected-slot/readiness changes, rolls and costs.
    session._spell_slot_turn.require(caster, base_ability)
    if base_ability.slot_level == 0 and action.slot_level:
        raise ValueError("Cantrips do not use spell slots.")
    if session._class_free_spell_use(caster, base_ability) and action.slot_level not in (
        None,
        base_ability.slot_level,
    ):
        raise ValueError("This free class use casts the spell at its base level.")
    ability = base_ability
    selected_slot = action.slot_level or (
        getattr(session, "cast_slot_level", None)
        if session.armed_action_id == ability.id
        else None
    )
    if (
        ability.slot_level
        and not session._source_activation(caster, ability)
        and not session._free_spell_use(caster, ability, rank=selected_slot)
    ):
        ranks = available_ranks(caster, ability.slot_level, ability_id=ability.id)
        slot = selected_slot or (ranks[0] if ranks else ability.slot_level)
        if slot not in ranks:
            raise ValueError("That spell slot is unavailable.")
        ability = paid_definition(ability, slot)
        session._spell_slot_turn.require(caster, ability)
        session.cast_slot_level = slot
        selected_slot = slot
        if action.slot_level and _no_explicit_cast_target(action):
            validate_ability_enabled(session, caster, ability)
            session.armed_action_id = ability.id
            session.cast_slot_level = slot
            session.selected_target_ids = []
            return PreparedCast(
                caster=caster,
                base_ability=base_ability,
                ability=ability,
                selected_slot=selected_slot,
                armed_only_state=session.to_state(),
            )
    elif ability.slot_level and action.slot_level == 1 and _no_explicit_cast_target(action):
        session.armed_action_id = ability.id
        session.cast_slot_level = 1
        session.selected_target_ids = []
        return PreparedCast(
            caster=caster,
            base_ability=base_ability,
            ability=ability,
            selected_slot=1,
            armed_only_state=session.to_state(),
        )
    effective_ability = session._effective_ability(caster, ability)
    return PreparedCast(
        caster=caster,
        base_ability=base_ability,
        ability=effective_ability,
        selected_slot=selected_slot,
    )


def validate_single_target_preconditions(
    session: Any, caster: Unit, ability: Any, target_id: str
) -> SingleTargetPlan:
    """Validate single-target cast legality and detect familiar Touch relay."""
    from game_targeting import legal_ability_target_map

    target = session.units.get(target_id)
    if target is None:
        raise ValueError("Unknown unit")
    legal = legal_ability_target_map(session, caster, ability)
    if target.id not in legal:
        raise ValueError("Cannot target that creature")
    if ability.id in HEAL_IDS and target.hp >= target.hp_max:
        can_cure_full_hp = False
        if ability.id == "lay_on_hands" and caster.feature_uses.get("lay_on_hands", 0) >= 5:
            from srd.c5_tier4 import RESTORING_TOUCH_CONDITIONS, has_restoring_touch
            can_cure_full_hp = (
                "poisoned" in target.conditions
                or (has_restoring_touch(caster) and bool(set(target.conditions) & RESTORING_TOUCH_CONDITIONS))
            )
        if not can_cure_full_hp:
            raise ValueError(FULL_HP_REASON)
    if ability.id == "mage_armor" and _wearing_armor(target):
        raise ValueError(MAGE_ARMOR_ARMORED_REASON)
    # Find Familiar p. 130: deliver Touch spells within 100 ft via familiar's Reaction.
    familiar_relay = None
    if (
        ability.touch
        and ability.kind in {"spell", "cantrip"}
        and target.id != caster.id
        and chebyshev_distance(
            (caster.position.x, caster.position.y),
            (target.position.x, target.position.y),
        )
        > 1
    ):
        from srd.wave_d2 import familiar_can_deliver_touch

        familiar_relay = familiar_can_deliver_touch(caster, target, session.units.values())
    return SingleTargetPlan(target=legal[target.id], familiar_relay=familiar_relay)


def validate_resolve_preconditions(session: Any, caster: Unit, ability: Any) -> None:
    """Enforce slot-turn economy and catalog disabled reasons before resolution."""
    session._spell_slot_turn.require(caster, ability)
    if ability.disabled_reason:
        raise ValueError(ability.disabled_reason)


def check_sanctuary_interruption(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> bool:
    """Return True if Sanctuary halts this single-target spell."""
    if len(targets) == 1 and ability.id not in {"ice_knife", "true_strike"}:
        if session._check_sanctuary_spell(caster, ability, targets[0]):
            return True
    return False


def check_ability_interruptions(session: Any, caster: Unit, ability: Any) -> bool:
    """Run Slow somatic failure and Counterspell reaction interruption checks.

    Returns True when the cast was disrupted/countered and state is ready to return.
    """
    from game_reactions import try_counterspell_reaction

    # Slow p. 163: 25% chance a Somatic spell fails (1 on d4).
    if (
        "slowed" in caster.conditions
        and ability.kind in {"spell", "cantrip"}
        and requires_somatic_or_material(ability.id, ability.kind)
        and ability.metamagic != "subtle"
        and Dice(session.rng).roll(1, 4) == 1
    ):
        session._consume_action(caster, magic=True)
        session._disarm()
        session._push_log(
            "check",
            actor=caster.name,
            attack_name=ability.label,
            text=(
                f"Slow disrupts {caster.name}'s somatic gestures — "
                f"{ability.label} fails (slot not spent)!"
            ),
        )
        return True
    # Counterspell p. 120: offer Reaction to seeing hostiles within 60 ft.
    if try_counterspell_reaction(
        caster,
        ability,
        consume_action=session._consume_action,
        disarm=session._disarm,
        counterspell_check=getattr(session, "_offer_counterspell", None),
    ):
        return True
    return False


def validate_area_preconditions(
    session: Any,
    caster: Unit,
    ability: Any,
    action: CastAction,
) -> AreaCastPlan:
    """Validate area-spell aim, botanical floor height, selection toggles, and confirm."""
    if action.effect_color is not None and ability.id != "faerie_fire":
        raise ValueError("This spell does not have an outline color choice.")
    if action.target is not None:
        if action.target not in session._area_aim_tiles(caster, ability):
            raise ValueError("Choose a point in range with a clear path.")
        if session.botanical_context is not None and ability.id in {"web", "entangle"}:
            from adventure.botanical_effect_volumes import floor_layer_height

            floor_layer_height(
                session,
                ((v.x, v.y) for v in session._area_shape(caster, ability, action.target)),
            )
        session.armed_action_id = ability.id
        session.status_aim = action.target
        candidates = session._area_occupants(caster, ability, action.target)
        session.selected_target_ids = [
            u.id
            for u in candidates
            if ability.id != "sleep" or u.controller != caster.controller
        ]
    aim = getattr(session, "status_aim", None)
    if aim is None or session.armed_action_id != ability.id:
        raise ValueError("Choose an area first.")
    candidates = session._area_occupants(caster, ability, aim)
    if action.target_id:
        if ability.id != "sleep" or action.target_id not in {u.id for u in candidates}:
            raise ValueError("Choose a creature inside the Sleep area.")
        if action.target_id in session.selected_target_ids:
            session.selected_target_ids.remove(action.target_id)
        else:
            session.selected_target_ids.append(action.target_id)
    return AreaCastPlan(aim=aim, candidates=candidates, confirm_ready=bool(action.confirm))


# ---------------------------------------------------------------------------
# 2. Shared resource and spell-slot accounting
# ---------------------------------------------------------------------------


def spend_ability_cast(session: Any, caster: Unit, ability: Any) -> None:
    """Charge components, action economy, consumables, spell slots, and feature uses.

    Exact port of `_GameSessionBase._spend_cast` preserving check and mutation order.
    """
    # Spellcasting → Components pp105–106, Subtle Spell p67, Silence p162, rules/SRD_CC_v5.2.pdf.
    if not session._source_activation(caster, ability):
        comp_reason = component_block_reason(caster, ability, session.units.values())
        if comp_reason is not None:
            raise ValueError(comp_reason)
    # Spellcasting → One Spell with a Spell Slot per Turn, SRD p105.
    # Check before Metamagic, hide, Action or Bonus mutations.
    session._spell_slot_turn.require(caster, ability)
    if not session._source_activation(caster, ability):
        begin_metamagic(session, caster, ability)
    if ability.paid_slot_level is not None:
        ability = replace(ability, slot_level=ability.paid_slot_level)
    managed_consumable = (
        ability.id in MANAGED_CONSUMABLE_ITEMS and session.consumable_stock is not None
    )
    if managed_consumable:
        if ability.cost == "bonus" and not caster.bonus_available:
            raise ValueError(BONUS_SPENT_REASON)
        session.consumable_stock.spend(caster.id, MANAGED_CONSUMABLE_ITEMS[ability.id])
        session._refresh_consumables()
    from srd.epic_boons import is_blink_steps_magic_action
    if is_blink_steps_magic_action(caster, ability) and hasattr(session, "_arm_blink_steps"):
        session._arm_blink_steps(caster, auto_prompt=True)
    if is_magic_action(ability):
        if ability.kind in {"spell", "cantrip"}:
            # Invisibility spell p142 always ends on any cast; Hide p183 ends only on Verbal spells (or attack rolls).
            session._status_break_invisibility(caster)
            if breaks_hide_on_cast(caster, ability):
                session._end_hide_if_any(caster, "Verbal spell")
        else:
            session._end_hide_if_any(caster, "Magic action")
    if ability.kind in {"spell", "cantrip"}:
        session._break_sanctuary_if_active(
            caster, reason=f"casting {ability.label}", exclude_spell=ability.id
        )
    if ability.id in {"grapple", "alchemists_fire", "oil_flask"}:
        session._consume_attack_strike(caster)
    elif ability.cost == "action" and "quickened" in caster.conditions:
        if not caster.bonus_available:
            raise ValueError(BONUS_SPENT_REASON)
        caster.bonus_available = False
        caster.conditions = [item for item in caster.conditions if item != "quickened"]
        if "quickened_used" not in caster.conditions:
            caster.conditions.append("quickened_used")
    elif ability.cost == "action":
        session._consume_action(caster, magic=is_magic_action(ability))
    elif ability.cost == "bonus":
        if not caster.bonus_available:
            raise ValueError(BONUS_SPENT_REASON)
        caster.bonus_available = False
        if "slowed" in caster.conditions:
            caster.action_available = False
        # Invisibility p143, rules/SRD_CC_v5.2.pdf: ends early immediately after casting any spell.
        if ability.kind in {"spell", "cantrip"} and not session._source_activation(caster, ability):
            session._status_break_invisibility(caster)
    # Epic Boon: Boon of the Night Spirit (p. 88) — Merge with Shadows ends after any action/BA/Reaction.
    # True Strike breaks Merge with Shadows right after its attack roll in game_wave_c.py.
    if ability.id not in {"merge_with_shadows", "true_strike"} and ability.cost in {"action", "bonus", "reaction"}:
        if hasattr(session, "_end_merge_with_shadows"):
            session._end_merge_with_shadows(caster, ability.cost.title())
    if ability.id == "hunters_mark":
        if caster.concentrating_ability == "hunters_mark" and not caster.concentration_target_ids:
            return
        free = caster.feature_uses.get("hunters_mark_free", 0)
        if free > 0:
            caster.feature_uses["hunters_mark_free"] = free - 1
            caster.leveled_spell_this_turn = True
        else:
            session._spend_spell_slot(caster, 1)
        return
    if ability.id == "divine_smite":
        free = caster.feature_uses.get("divine_smite_free", 0)
        if free > 0 and (ability.paid_slot_level is None or ability.paid_slot_level == 1):
            caster.feature_uses["divine_smite_free"] = free - 1
            caster.leveled_spell_this_turn = True
        else:
            rank = (
                ability.paid_slot_level
                if ability.paid_slot_level is not None
                else ability.slot_level
            )
            session._spend_spell_slot(caster, rank)
        # Paladin → Oath of Devotion → Level 15: Smite of Protection (p. 56) — Half Cover in Aura until next turn.
        from srd.c5_tier4 import has_smite_of_protection
        if has_smite_of_protection(caster):
            if "smite_of_protection" not in caster.conditions:
                caster.conditions = [*caster.conditions, "smite_of_protection"]
            caster.timed_conditions["smite_of_protection"] = 2
        return
    if ability.id == "spiritual_weapon" and caster.concentrating_ability == "spiritual_weapon":
        return
    if ability.slot_level >= 1 and hasattr(session, "_commit_scroll_if_active"):
        if session._commit_scroll_if_active(caster, ability):
            return
    if ability.slot_level >= 1 and (
        ability.paid_slot_level is None or ability.paid_slot_level == ability.slot_level
    ):
        from srd.c5_species import consume_species_free_cast
        from srd.c5_tier4 import consume_tier4_free_cast
        from srd.c5_warlock import consume_warlock_free_cast

        if (
            consume_warlock_free_cast(caster, ability.id)
            or consume_species_free_cast(caster, ability.id)
            or consume_tier4_free_cast(caster, ability.id, rank=ability.paid_slot_level)
        ):
            caster.leveled_spell_this_turn = True
            return
    if ability.slot_level == 1 and (
        ability.paid_slot_level is None or ability.paid_slot_level == 1
    ):
        from srd.magic_initiate import free_cast_available, free_use_key_for_spell

        if free_cast_available(caster, ability.id):
            mi_key = free_use_key_for_spell(caster, ability.id)
            assert mi_key is not None
            caster.feature_uses[mi_key] -= 1
            caster.leveled_spell_this_turn = True
            return
    paid_rank = (
        ability.paid_slot_level if ability.paid_slot_level is not None else ability.slot_level
    )
    if paid_rank >= 1:
        session._spend_spell_slot(caster, paid_rank)
    if ability.resource and not managed_consumable and ability.id not in {
        "hunters_mark",
        "lay_on_hands",
        "divine_smite",
    }:
        left = caster.feature_uses.get(ability.resource, 0)
        if left < ability.resource_cost:
            raise ValueError(NO_USES_REASON)
        # Rogue → Thief → Level 13: Use Magic Device (p. 64) — 1d6=6 preserves magic item charges.
        umd_saved = False
        is_magic_charge = ability.resource == "wand_charges" or ability.resource.startswith("item_charges:")
        if is_magic_charge:
            from srd.c5_tier4 import has_use_magic_device
            if has_use_magic_device(caster) and Dice(session.rng).roll(1, 6) == 6:
                umd_saved = True
                session._push_log("buff", actor=caster.name, text=f"{caster.name}'s Use Magic Device rolls 6 — item charge is not expended!")
        if not umd_saved:
            caster.feature_uses[ability.resource] = left - ability.resource_cost
        if not umd_saved and ability.resource == "wand_charges" and caster.feature_uses[ability.resource] == 0:
            # Magic Items → Wand of Magic Missiles, rules/SRD_CC_v5.2.1.pdf.
            if Dice(session.rng).roll(1, 20) == 1:
                caster.granted_abilities = [
                    item
                    for item in caster.granted_abilities
                    if not item.startswith("wand_magic_missiles")
                ]
                caster.feature_uses["wand_destroyed"] = 1
        elif not umd_saved and ability.resource.startswith("item_charges:") and caster.feature_uses[ability.resource] == 0:
            item_id = ability.resource.split(":", 1)[1]
            from srd.item_registry import get_item
            meta = get_item(item_id)
            if meta and meta.burnout_on_one and Dice(session.rng).roll(1, 20) == 1:
                caster.granted_abilities = [a for a in caster.granted_abilities if a not in meta.granted_abilities]
                caster.feature_uses[f"item_destroyed:{item_id}"] = 1
                session._push_log("check", actor=caster.name, text=f"{caster.name}'s {meta.name} expends its last charge, rolls 1 on d20, and crumbles to ashes!")


# ---------------------------------------------------------------------------
# 3. Ordered catalog resolver lookup (ability resolution & area spells)
# ---------------------------------------------------------------------------


def _resolve_rage_entry(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    from srd.barbarian import enter_rage, extend_rage

    if ability.id == "rage":
        enter_rage(caster)
        session._end_concentration(caster.id)
        session._l6_12_on_rage_entered(caster)
    else:
        extend_rage(caster, bonus_action=True)
    session._disarm()
    session._push_log("spell", actor=caster.name, text=f"{caster.name} uses {ability.label}.")
    return session.to_state()


def _resolve_zone_area_entry(
    session: Any,
    caster: Unit,
    ability: Any,
    candidates: list[Unit],
    *,
    aim: Vec2,
    action: CastAction,
) -> GameState:
    """Pilot area spell resolver: Fog Cloud, Entangle, and Web."""
    if action.target_ids is not None or action.target_id is not None:
        raise ValueError("This area affects its occupants; individual targets cannot be selected.")
    from runtime_ids import new_id

    cells = session._area_shape(caster, ability, aim)
    if not cells:
        raise ValueError("Choose an area with ground cells.")
    if ability.id in {"entangle", "web"} and any(
        charmed_by(caster, u) for u in candidates if u.id != caster.id
    ):
        raise ValueError("Charmed creatures cannot harm their charmer.")
    begin_metamagic(session, caster, ability, targets=candidates)
    spend_ability_cast(session, caster, ability)
    session._begin_concentration(caster, ability, candidates)
    area = AreaEffect(
        id=new_id(),
        ability_id=ability.id,
        source_id=caster.id,
        origin=aim,
        tiles=cells,
        slot_level=ability.slot_level,
    )
    caster.area_effects = [
        *[active for active in caster.area_effects if active.meta.get("non_concentration")],
        area,
    ]
    from game_botanical_scene_elapsed import register_source_area

    register_source_area(session, area)
    if ability.id == "entangle":
        for target in candidates:
            if (
                target.id != caster.id
                and "restrained" not in target.condition_immunities
                and not session._status_save(target, "STR", unit_spell_save_dc(caster, ability.id))
            ):
                session._add_status(caster, target, "entangle", ["restrained"], concentration=True)
    session._refresh_area_projection()
    session._push_log("spell", actor=caster.name, text=f"{caster.name} casts {ability.label}.")
    session._disarm()
    session._recompute_reachable(caster)
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=ability.id,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=aim,
            tiles=cells,
        ),
    )
    return session.to_state()


def _resolve_selection_status_area_entry(
    session: Any,
    caster: Unit,
    ability: Any,
    candidates: list[Unit],
    *,
    aim: Vec2,
    action: CastAction,
) -> GameState:
    if action.target_ids is not None:
        if len(set(action.target_ids)) != len(action.target_ids) or not set(
            action.target_ids
        ) <= {u.id for u in candidates}:
            raise ValueError("Invalid area selection.")
        session.selected_target_ids = list(action.target_ids)
    targets = (
        candidates
        if ability.id == "color_spray"
        else [u for u in candidates if u.id in session.selected_target_ids]
    )
    if not targets:
        raise ValueError("Choose at least one creature in the area.")

    def can_affect(unit: Unit) -> bool:
        condition = "incapacitated" if ability.id == "sleep" else "blinded"
        return condition not in unit.condition_immunities and (
            ability.id != "sleep"
            or unit.sleeps and "exhaustion" not in unit.condition_immunities
        )

    if not any(can_affect(unit) for unit in targets):
        raise ValueError("No creature in this selection can be affected.")
    if any(charmed_by(caster, u) for u in targets):
        raise ValueError("Charmed creatures cannot harm their charmer.")
    cells = session._area_shape(caster, ability, aim)
    spend_ability_cast(session, caster, ability)
    session._begin_concentration(caster, ability, targets)
    for target in targets:
        if ability.concentration and caster.concentrating_ability != ability.id:
            break
        if ability.id == "sleep" and (
            not target.sleeps or "exhaustion" in target.condition_immunities
        ):
            continue
        condition = "incapacitated" if ability.id == "sleep" else "blinded"
        if condition in target.condition_immunities:
            continue
        if not session._status_save(
            target, ability.save_ability, unit_spell_save_dc(caster, ability.id)
        ):
            session._add_status(
                caster,
                target,
                ability.id,
                [condition],
                concentration=ability.concentration,
                stage="drowsy",
                ends_left=2,
                save_ends_left=(
                    (2 if target.id == session.active_unit_id else 1)
                    if session.initiative_order
                    else (2 if target.controller == caster.controller else 1)
                ),
            )
    session._disarm()
    session._prune_status_concentration()
    session._queue_ability_playback(
        caster,
        targets[0],
        ability=ability,
        outcome="hit",
        target_ids=[u.id for u in targets],
        impact=ImpactSpec(
            style="buff",
            asset=ability.id,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=aim,
            tiles=cells,
        ),
    )
    return session.to_state()


def _counterspell_area_gate(
    session: Any, caster: Unit, ability: Any, *, followups: Iterable[str]
) -> bool:
    if (
        ability.id not in followups
        and hasattr(session, "_offer_counterspell")
        and session._offer_counterspell(caster, ability)
    ):
        session._consume_action(caster, magic=True)
        session._disarm()
        return True
    return False


def _match_area_set(provider: Callable[[], set[str] | frozenset[str]]) -> Callable[[Any], bool]:
    return lambda ability: ability.id in provider()


def _lazy_area_set(module_name: str, *attr_names: str) -> Callable[[], set[str]]:
    def _load() -> set[str]:
        import importlib

        mod = importlib.import_module(module_name)
        combined: set[str] = set()
        for attr in attr_names:
            combined.update(getattr(mod, attr))
        return combined

    return _load


def _c5_l3_remaining_guard(session: Any, caster: Unit, ability: Any) -> None:
    from srd.c5_l3_remaining import (
        L3_EXPLORATION_ONLY_COMBAT_REASONS,
        l3_remaining_disabled_reason,
    )

    aid = ability.id
    if aid in L3_EXPLORATION_ONLY_COMBAT_REASONS:
        raise ValueError(L3_EXPLORATION_ONLY_COMBAT_REASONS[aid])
    reason = l3_remaining_disabled_reason(
        caster, ability, session.units.values(), grid=session.grid
    )
    if reason is not None:
        raise ValueError(reason)


def _c5_l3_rem_entry(
    name: str,
    catalog_ids: tuple[str, ...],
    order: int,
    fn: Callable[..., GameState | None],
) -> ResolverEntry:
    id_set = frozenset(catalog_ids)

    def _resolve(
        session: Any,
        caster: Unit,
        ability: Any,
        targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        _c5_l3_remaining_guard(session, caster, ability)
        return fn(session, caster, ability, targets, aim=aim)

    return ResolverEntry(
        name=name,
        phase="mixin",
        order=order,
        group="c5_l3_remaining",
        catalog_ids=catalog_ids,
        match=lambda ability, ids=id_set: ability.id in ids,
        resolve=_resolve,
    )


def _c5_l3_rem_exploration_entry(ability_id: str, order: int) -> ResolverEntry:
    def _resolve(
        session: Any,
        caster: Unit,
        ability: Any,
        _targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        del aim
        _c5_l3_remaining_guard(session, caster, ability)
        raise ValueError(ability.disabled_reason or f"{ability.label} cannot be cast in combat.")

    return ResolverEntry(
        name=f"c5_l3_rem:{ability_id}",
        phase="mixin",
        order=order,
        group="c5_l3_remaining",
        catalog_ids=(ability_id,),
        match=lambda ability, aid=ability_id: ability.id == aid,
        resolve=_resolve,
    )


def _c5_l3_entry(
    name: str,
    catalog_ids: tuple[str, ...],
    order: int,
    fn: Callable[..., GameState | None],
) -> ResolverEntry:
    id_set = frozenset(catalog_ids)
    return ResolverEntry(
        name=name,
        phase="mixin",
        order=order,
        group="c5_l3",
        catalog_ids=catalog_ids,
        match=lambda ability, ids=id_set: ability.id in ids,
        resolve=fn,
    )


def _c5_l4_l6_entry(
    name: str,
    catalog_ids: tuple[str, ...],
    order: int,
    fn: Callable[..., GameState | None],
) -> ResolverEntry:
    id_set = frozenset(catalog_ids)
    return ResolverEntry(
        name=name,
        phase="mixin",
        order=order,
        group="c5_l4_l6",
        catalog_ids=catalog_ids,
        match=lambda ability, ids=id_set: ability.id in ids,
        resolve=fn,
    )


def _c5_l4_l6_exploration_entry(ability_id: str, order: int) -> ResolverEntry:
    def _resolve(
        _session: Any,
        _caster: Unit,
        ability: Any,
        _targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        del aim
        raise ValueError(
            ability.disabled_reason or f"{ability.label} can only be cast during exploration."
        )

    return ResolverEntry(
        name=f"c5_l4_l6:{ability_id}",
        phase="mixin",
        order=order,
        group="c5_l4_l6",
        catalog_ids=(ability_id,),
        match=lambda ability, aid=ability_id: ability.id == aid,
        resolve=_resolve,
    )


C5_L3_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _c5_l3_entry("c5_l3:font_of_inspiration", ("font_of_inspiration",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_font_of_inspiration(c, a)),
    _c5_l3_entry("c5_l3:wild_resurgence_shape", ("wild_resurgence_shape",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_wild_resurgence_shape(c, a)),
    _c5_l3_entry("c5_l3:wild_resurgence_slot", ("wild_resurgence_slot",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_wild_resurgence_slot(c, a)),
    _c5_l3_entry("c5_l3:find_steed", ("find_steed",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_find_steed(c, a, aim)),
    _c5_l3_entry("c5_l3:steed_healing_touch", ("steed_healing_touch",), 200, lambda s, c, a, t, *, aim=None: s._resolve_steed_healing_touch(c, a, t[0])),
    _c5_l3_entry("c5_l3:steed_fey_step", ("steed_fey_step",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_steed_fey_step(c, a, aim)),
    _c5_l3_entry("c5_l3:steed_fell_glare", ("steed_fell_glare",), 200, lambda s, c, a, t, *, aim=None: s._resolve_steed_fell_glare(c, a, t[0])),
    _c5_l3_entry("c5_l3:spirit_guardians", ("spirit_guardians",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_spirit_guardians(c, a)),
    _c5_l3_entry("c5_l3:lightning_bolt", ("lightning_bolt",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_lightning_bolt(c, a, aim)),
    _c5_l3_entry("c5_l3:hypnotic_pattern", ("hypnotic_pattern",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_hypnotic_pattern(c, a, aim)),
    _c5_l3_entry("c5_l3:shake_awake", ("shake_awake",), 200, lambda s, c, a, t, *, aim=None: s._resolve_shake_awake(c, a, t[0])),
    _c5_l3_entry("c5_l3:sleet_storm", ("sleet_storm",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_sleet_storm(c, a, aim)),
    _c5_l3_entry("c5_l3:stinking_cloud", ("stinking_cloud",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_stinking_cloud(c, a, aim)),
    _c5_l3_entry("c5_l3:call_lightning", ("call_lightning", "call_lightning_bolt"), 200, lambda s, c, a, _t, *, aim=None: s._resolve_call_lightning(c, a, aim)),
    _c5_l3_entry("c5_l3:haste", ("haste",), 200, lambda s, c, a, t, *, aim=None: s._resolve_haste(c, a, t[0])),
    _c5_l3_entry("c5_l3:slow", ("slow",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_slow(c, a, aim)),
    _c5_l3_entry("c5_l3:dispel_magic", ("dispel_magic",), 200, lambda s, c, a, t, *, aim=None: s._resolve_dispel_magic(c, a, t[0])),
    _c5_l3_entry("c5_l3:vampiric_touch", ("vampiric_touch", "vampiric_touch_strike"), 200, lambda s, c, a, t, *, aim=None: s._resolve_vampiric_touch(c, a, t[0])),
    _c5_l3_entry("c5_l3:beacon_of_hope", ("beacon_of_hope",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_beacon_of_hope(c, a)),
    _c5_l3_entry("c5_l3:protection_from_energy", ("protection_from_energy",), 200, lambda s, c, a, t, *, aim=None: s._resolve_protection_from_energy(c, a, t[0])),
    _c5_l3_entry("c5_l3:daylight", ("daylight",), 200, lambda s, c, a, _t, *, aim=None: s._resolve_daylight(c, a, aim)),
    _c5_l3_entry("c5_l3:bestow_curse", ("bestow_curse",), 200, lambda s, c, a, t, *, aim=None: s._resolve_bestow_curse(c, a, t[0])),
)

C5_L3_ABILITY_REGISTRY = AbilityResolverRegistry(C5_L3_ABILITY_ENTRIES)

C5_L3_REMAINING_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    # Exploration-only L3 spells fail closed with exact catalog reason.
    _c5_l3_rem_exploration_entry("clairvoyance", 210),
    _c5_l3_rem_exploration_entry("create_food_and_water", 210),
    _c5_l3_rem_exploration_entry("glyph_of_warding", 210),
    _c5_l3_rem_exploration_entry("phantom_steed", 210),
    _c5_l3_rem_exploration_entry("sending", 210),
    _c5_l3_rem_exploration_entry("speak_with_dead", 210),
    _c5_l3_rem_exploration_entry("tiny_hut", 210),
    # Combat-dispatched L3 remaining spells & follow-ups.
    _c5_l3_rem_entry("c5_l3_rem:conjure_animals", ("conjure_animals",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_conjure_animals(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:move_conjure_animals", ("move_conjure_animals",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_move_conjure_animals(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:wind_wall", ("wind_wall",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_wind_wall(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:blink", ("blink",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_blink(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:plant_growth", ("plant_growth",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_plant_growth(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:animate_dead", ("animate_dead",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_animate_dead(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:command_undead", ("command_undead",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_command_undead(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:magic_circle", ("magic_circle",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_magic_circle(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:gaseous_form", ("gaseous_form",), 210, lambda s, c, a, t, *, aim=None: s._resolve_gaseous_form(c, a, t[0] if t else c)),
    _c5_l3_rem_entry("c5_l3_rem:end_gaseous_form", ("end_gaseous_form",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_end_gaseous_form(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:remove_curse", ("remove_curse",), 210, lambda s, c, a, t, *, aim=None: s._resolve_remove_curse(c, a, t[0])),
    _c5_l3_rem_entry("c5_l3_rem:water_breathing", ("water_breathing",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_water_breathing(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:water_walk", ("water_walk",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_water_walk(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:speak_with_plants", ("speak_with_plants",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_speak_with_plants(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:tongues", ("tongues",), 210, lambda s, c, a, t, *, aim=None: s._resolve_tongues(c, a, t[0] if t else c)),
    _c5_l3_rem_entry("c5_l3_rem:major_image", ("major_image",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_major_image(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:move_major_image", ("move_major_image",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_move_major_image(c, a, aim)),
    _c5_l3_rem_entry("c5_l3_rem:meld_into_stone", ("meld_into_stone",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_meld_into_stone(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:exit_meld_into_stone", ("exit_meld_into_stone",), 210, lambda s, c, a, _t, *, aim=None: s._resolve_exit_meld_into_stone(c, a)),
    _c5_l3_rem_entry("c5_l3_rem:nondetection", ("nondetection",), 210, lambda s, c, a, t, *, aim=None: s._resolve_nondetection(c, a, t[0] if t else c)),
)

C5_L3_REMAINING_ABILITY_REGISTRY = AbilityResolverRegistry(C5_L3_REMAINING_ABILITY_ENTRIES)

C5_L4_L6_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    # Exploration-only L4-L6 spells fail closed.
    _c5_l4_l6_exploration_entry("legend_lore", 220),
    _c5_l4_l6_exploration_entry("raise_dead", 220),
    _c5_l4_l6_exploration_entry("heroes_feast", 220),
    # Level 4
    _c5_l4_l6_entry("c5_l4_l6:aura_of_life", ("aura_of_life",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_aura_of_life(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:death_ward", ("death_ward",), 220, lambda s, c, a, t, *, aim=None: s._resolve_death_ward(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:blight", ("blight",), 220, lambda s, c, a, t, *, aim=None: s._resolve_blight(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:ice_storm", ("ice_storm",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_ice_storm(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:freedom_of_movement", ("freedom_of_movement",), 220, lambda s, c, a, t, *, aim=None: s._resolve_freedom_of_movement(c, a, t)),
    _c5_l4_l6_entry("c5_l4_l6:polymorph", ("polymorph",), 220, lambda s, c, a, t, *, aim=None: s._resolve_polymorph(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:arcane_eye", ("arcane_eye",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_arcane_eye(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:charm_monster", ("charm_monster",), 220, lambda s, c, a, t, *, aim=None: s._resolve_charm_monster(c, a, t)),
    _c5_l4_l6_entry("c5_l4_l6:banishment", ("banishment",), 220, lambda s, c, a, t, *, aim=None: s._resolve_banishment(c, a, t)),
    _c5_l4_l6_entry("c5_l4_l6:black_tentacles", ("black_tentacles",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_black_tentacles(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:black_tentacles_escape", ("black_tentacles_escape",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_black_tentacles_escape(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:confusion", ("confusion",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_confusion(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:dimension_door", ("dimension_door",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_dimension_door(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:fire_shield", ("fire_shield",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_fire_shield(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:greater_invisibility", ("greater_invisibility",), 220, lambda s, c, a, t, *, aim=None: s._resolve_greater_invisibility(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:guardian_of_faith", ("guardian_of_faith",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_guardian_of_faith(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:phantasmal_killer", ("phantasmal_killer",), 220, lambda s, c, a, t, *, aim=None: s._resolve_phantasmal_killer(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:resilient_sphere", ("resilient_sphere",), 220, lambda s, c, a, t, *, aim=None: s._resolve_resilient_sphere(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:stoneskin", ("stoneskin",), 220, lambda s, c, a, t, *, aim=None: s._resolve_stoneskin(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:vitriolic_sphere", ("vitriolic_sphere",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_vitriolic_sphere(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:wall_of_fire", ("wall_of_fire",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_wall_of_fire(c, a, aim)),
    # Level 5
    _c5_l4_l6_entry("c5_l4_l6:greater_restoration", ("greater_restoration",), 220, lambda s, c, a, t, *, aim=None: s._resolve_greater_restoration(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:mass_cure_wounds", ("mass_cure_wounds",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_mass_cure_wounds(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:wall_of_stone", ("wall_of_stone",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_wall_of_stone(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:cone_of_cold", ("cone_of_cold",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_cone_of_cold(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:tree_stride", ("tree_stride",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_tree_stride(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:tree_stride_step", ("tree_stride_step",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_tree_stride_step(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:insect_plague", ("insect_plague",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_insect_plague(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:summon_dragon", ("summon_dragon",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_summon_dragon(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:dragon_rend", ("dragon_rend",), 220, lambda s, c, a, t, *, aim=None: s._resolve_dragon_rend(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:dragon_breath", ("dragon_breath",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_dragon_breath(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:cloudkill", ("cloudkill",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_cloudkill(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:contagion", ("contagion",), 220, lambda s, c, a, t, *, aim=None: s._resolve_contagion(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:dominate_person", ("dominate_person",), 220, lambda s, c, a, t, *, aim=None: s._resolve_dominate_person(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:flame_strike", ("flame_strike",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_flame_strike(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:hold_monster", ("hold_monster",), 220, lambda s, c, a, t, *, aim=None: s._resolve_hold_monster(c, a, t)),
    _c5_l4_l6_entry("c5_l4_l6:wall_of_force", ("wall_of_force",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_wall_of_force(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:dispel_evil_and_good", ("dispel_evil_and_good",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_dispel_evil_and_good(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:dispel_break_enchantment", ("dispel_break_enchantment",), 220, lambda s, c, a, t, *, aim=None: s._resolve_dispel_break_enchantment(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:dispel_dismissal", ("dispel_dismissal",), 220, lambda s, c, a, t, *, aim=None: s._resolve_dispel_dismissal(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:animate_objects", ("animate_objects",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_animate_objects(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:command_animated_object", ("command_animated_object",), 220, lambda s, c, a, t, *, aim=None: s._resolve_command_animated_object(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:animated_object_slam", ("animated_object_slam",), 220, lambda s, c, a, t, *, aim=None: s._resolve_animated_object_slam(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:telekinesis", ("telekinesis", "telekinesis_exert"), 220, lambda s, c, a, t, *, aim=None: s._resolve_telekinesis(c, a, t[0], aim=aim)),
    # Level 6
    _c5_l4_l6_entry("c5_l4_l6:blade_barrier", ("blade_barrier",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_blade_barrier(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:chain_lightning", ("chain_lightning",), 220, lambda s, c, a, t, *, aim=None: s._resolve_chain_lightning(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:circle_of_death", ("circle_of_death",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_circle_of_death(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:disintegrate", ("disintegrate",), 220, lambda s, c, a, t, *, aim=None: s._resolve_disintegrate(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:globe_of_invulnerability", ("globe_of_invulnerability",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_globe_of_invulnerability(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:harm", ("harm",), 220, lambda s, c, a, t, *, aim=None: s._resolve_harm(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:heal", ("heal",), 220, lambda s, c, a, t, *, aim=None: s._resolve_heal_spell(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:irresistible_dance", ("irresistible_dance",), 220, lambda s, c, a, t, *, aim=None: s._resolve_irresistible_dance(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:irresistible_dance_collect", ("irresistible_dance_collect",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_irresistible_dance_collect(c, a)),
    _c5_l4_l6_entry("c5_l4_l6:sunbeam", ("sunbeam", "sunbeam_bolt"), 220, lambda s, c, a, _t, *, aim=None: s._resolve_sunbeam(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:true_seeing", ("true_seeing",), 220, lambda s, c, a, t, *, aim=None: s._resolve_true_seeing(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:freezing_sphere", ("freezing_sphere", "freezing_sphere_hurl"), 220, lambda s, c, a, _t, *, aim=None: s._resolve_freezing_sphere(c, a, aim)),
    _c5_l4_l6_entry("c5_l4_l6:eyebite", ("eyebite", "eyebite_gaze"), 220, lambda s, c, a, t, *, aim=None: s._resolve_eyebite(c, a, t[0])),
    _c5_l4_l6_entry("c5_l4_l6:wall_of_thorns", ("wall_of_thorns",), 220, lambda s, c, a, _t, *, aim=None: s._resolve_wall_of_thorns(c, a, aim)),
)


_PENDING_L4_L6_MODULES: list[Any] = []
_PENDING_L7_L9_MODULES: list[Any] = []


def _load_discovered_l4_l6_entries() -> tuple[ResolverEntry, ...]:
    from game_spells_l4_l6 import collect_resolvers, discover_modules

    for mod in discover_modules():
        if getattr(getattr(mod, "__spec__", None), "_initializing", False) and mod not in _PENDING_L4_L6_MODULES:
            _PENDING_L4_L6_MODULES.append(mod)
    return collect_resolvers()


def _load_discovered_l7_l9_entries() -> tuple[ResolverEntry, ...]:
    from game_spells_l7_l9 import collect_resolvers, discover_modules

    for mod in discover_modules():
        if getattr(getattr(mod, "__spec__", None), "_initializing", False) and mod not in _PENDING_L7_L9_MODULES:
            _PENDING_L7_L9_MODULES.append(mod)
    return collect_resolvers()


def _sync_pending_l4_l6_resolvers() -> None:
    global C5_L4_L6_ABILITY_ENTRIES, C5_L7_L9_ABILITY_ENTRIES, DEFAULT_ABILITY_ENTRIES
    if _PENDING_L4_L6_MODULES and "DEFAULT_ABILITY_REGISTRY" in globals() and "C5_L4_L6_ABILITY_REGISTRY" in globals():
        for mod in list(_PENDING_L4_L6_MODULES):
            if getattr(getattr(mod, "__spec__", None), "_initializing", False):
                continue
            _PENDING_L4_L6_MODULES.remove(mod)
            for entry in getattr(mod, "RESOLVERS", ()) or ():
                if entry.name not in C5_L4_L6_ABILITY_REGISTRY._entries:
                    C5_L4_L6_ABILITY_REGISTRY.register(entry)
                    C5_L4_L6_ABILITY_ENTRIES = (*C5_L4_L6_ABILITY_ENTRIES, entry)
                if entry.name not in DEFAULT_ABILITY_REGISTRY._entries:
                    DEFAULT_ABILITY_REGISTRY.register(entry)
                    DEFAULT_ABILITY_ENTRIES = (*DEFAULT_ABILITY_ENTRIES, entry)
    if _PENDING_L7_L9_MODULES and "DEFAULT_ABILITY_REGISTRY" in globals() and "C5_L7_L9_ABILITY_REGISTRY" in globals():
        for mod in list(_PENDING_L7_L9_MODULES):
            if getattr(getattr(mod, "__spec__", None), "_initializing", False):
                continue
            _PENDING_L7_L9_MODULES.remove(mod)
            for entry in getattr(mod, "RESOLVERS", ()) or ():
                if entry.name not in C5_L7_L9_ABILITY_REGISTRY._entries:
                    C5_L7_L9_ABILITY_REGISTRY.register(entry)
                    C5_L7_L9_ABILITY_ENTRIES = (*C5_L7_L9_ABILITY_ENTRIES, entry)
                if entry.name not in DEFAULT_ABILITY_REGISTRY._entries:
                    DEFAULT_ABILITY_REGISTRY.register(entry)
                    DEFAULT_ABILITY_ENTRIES = (*DEFAULT_ABILITY_ENTRIES, entry)


C5_L4_L6_ABILITY_ENTRIES = (*C5_L4_L6_ABILITY_ENTRIES, *_load_discovered_l4_l6_entries())

C5_L4_L6_ABILITY_REGISTRY = AbilityResolverRegistry(
    C5_L4_L6_ABILITY_ENTRIES, on_access=_sync_pending_l4_l6_resolvers
)

C5_L7_L9_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = _load_discovered_l7_l9_entries()

C5_L7_L9_ABILITY_REGISTRY = AbilityResolverRegistry(
    C5_L7_L9_ABILITY_ENTRIES, on_access=_sync_pending_l4_l6_resolvers
)


def dispatch_c5_l7_l9_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState | None:
    """Dispatch a C5 Level 7–9 spell or follow-up via the explicit registry."""
    return C5_L7_L9_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="mixin", aim=aim
    )


def dispatch_c5_l3_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState | None:
    """Dispatch a C5 Level 5 class feature or Level 3 spell via the registry."""
    return C5_L3_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="mixin", aim=aim
    )


def dispatch_c5_l3_remaining_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState | None:
    """Dispatch a C5 remaining Level 3 spell via the registry with shared guards."""
    return C5_L3_REMAINING_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="mixin", aim=aim
    )


def dispatch_c5_l4_l6_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState | None:
    """Dispatch a C5 Level 4-6 spell via the registry."""
    return C5_L4_L6_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="mixin", aim=aim
    )


def _explicit_mixin_entry(
    group: str,
    ability_id: str,
    order: int,
    fn: Callable[..., GameState | None],
    *,
    phase: ResolverPhase = "mixin",
) -> ResolverEntry:
    return ResolverEntry(
        name=f"{group}:{ability_id}",
        phase=phase,
        order=order,
        group=group,
        catalog_ids=(ability_id,),
        match=lambda ability, aid=ability_id: ability.id == aid,
        resolve=fn,
    )


C5_L6_12_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _explicit_mixin_entry(
        "c5_l6_12",
        "abjure_foes",
        230,
        lambda s, c, a, t, **_kw: s._resolve_abjure_foes(c, a, t),
    ),
    _explicit_mixin_entry(
        "c5_l6_12",
        "brutal_strike",
        230,
        lambda s, c, a, _t, **kw: s._resolve_brutal_strike(
            c, a, effect=str(kw.get("effect", "forceful_blow"))
        ),
    ),
    _explicit_mixin_entry(
        "c5_l6_12",
        "tactical_master",
        230,
        lambda s, c, a, _t, **kw: s._resolve_tactical_master(
            c, a, mastery_property=str(kw.get("mastery_property", "push"))
        ),
    ),
    _explicit_mixin_entry(
        "c5_l6_12",
        "tireless",
        230,
        lambda s, c, a, _t, **_kw: s._resolve_tireless(c, a),
    ),
    _explicit_mixin_entry(
        "c5_l6_12",
        "divine_intervention",
        230,
        lambda s, c, a, t, **kw: s._resolve_divine_intervention(
            c, a, spell_id=str(kw.get("spell_id", "")), targets=t
        ),
    ),
    _explicit_mixin_entry(
        "c5_l6_12",
        "natural_recovery_cast",
        230,
        lambda s, c, a, _t, **kw: s._resolve_natural_recovery_cast(
            c, a, spell_id=str(kw.get("spell_id", ""))
        ),
    ),
    _explicit_mixin_entry(
        "c5_l6_12",
        "sorcery_incarnate",
        230,
        lambda s, c, a, _t, **_kw: s._resolve_sorcery_incarnate(c, a),
    ),
)

C5_L6_12_ABILITY_REGISTRY = AbilityResolverRegistry(C5_L6_12_ABILITY_ENTRIES)


def dispatch_c5_l6_12_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    **kwargs: Any,
) -> GameState | None:
    """Dispatch a C5 Level 6-12 active class feature via the explicit registry."""
    return C5_L6_12_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="mixin", **kwargs
    )


C5_SPECIES_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _explicit_mixin_entry(
        "c5_species",
        "breath_weapon",
        240,
        lambda s, c, a, _t, *, target=None, confirm=False: s._resolve_breath_weapon(
            c, a, target, confirm=confirm
        ),
    ),
    _explicit_mixin_entry(
        "c5_species",
        "draconic_flight",
        240,
        lambda s, c, a, _t, **_kw: s._resolve_draconic_flight(c, a),
    ),
    _explicit_mixin_entry(
        "c5_species",
        "stonecunning",
        240,
        lambda s, c, a, _t, **_kw: s._resolve_stonecunning(c, a),
    ),
    _explicit_mixin_entry(
        "c5_species",
        "clouds_jaunt",
        240,
        lambda s, c, a, _t, *, target=None, **_kw: s._resolve_clouds_jaunt(c, a, target),
    ),
    _explicit_mixin_entry(
        "c5_species",
        "large_form",
        240,
        lambda s, c, a, _t, **_kw: s._resolve_large_form(c, a),
    ),
    _explicit_mixin_entry(
        "c5_species",
        "adrenaline_rush",
        240,
        lambda s, c, a, _t, **_kw: s._resolve_adrenaline_rush(c, a),
    ),
)

C5_SPECIES_ABILITY_REGISTRY = AbilityResolverRegistry(C5_SPECIES_ABILITY_ENTRIES)


def dispatch_c5_species_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    *,
    target_id: str | None = None,
    target: Vec2 | None = None,
    confirm: bool = False,
) -> GameState | None:
    """Dispatch an active SRD 5.2 species ability via the explicit registry."""
    del target_id
    return C5_SPECIES_ABILITY_REGISTRY.dispatch(
        session, caster, ability, [], phase="mixin", target=target, confirm=confirm
    )


def _resolve_monk_flurry_entry(
    session: Any,
    caster: Unit,
    _ability: Any,
    targets: list[Unit],
    *,
    target_id: str | None = None,
) -> GameState:
    from srd.c5_monk import monk_flurry_strike_count

    resolved_target = target_id if target_id is not None else (targets[0].id if targets else None)
    return session._resolve_monk_unarmed_bonus(
        caster,
        resolved_target,
        strikes=monk_flurry_strike_count(caster),
        is_flurry=True,
    )


C5_MONK_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _explicit_mixin_entry(
        "c5_monk",
        "martial_arts_strike",
        250,
        lambda s, c, _a, t, *, target_id=None: s._resolve_monk_unarmed_bonus(
            c,
            target_id if target_id is not None else (t[0].id if t else None),
            strikes=1,
            is_flurry=False,
        ),
    ),
    _explicit_mixin_entry(
        "c5_monk",
        "flurry_of_blows",
        250,
        _resolve_monk_flurry_entry,
    ),
    _explicit_mixin_entry(
        "c5_monk",
        "patient_defense",
        250,
        lambda s, c, _a, _t, **_kw: s._resolve_patient_defense(c),
    ),
    _explicit_mixin_entry(
        "c5_monk",
        "step_of_the_wind",
        250,
        lambda s, c, _a, _t, **_kw: s._resolve_step_of_the_wind(c),
    ),
    _explicit_mixin_entry(
        "c5_monk",
        "uncanny_metabolism",
        250,
        lambda s, c, _a, _t, **_kw: s._resolve_uncanny_metabolism(c),
    ),
    _explicit_mixin_entry(
        "c5_monk",
        "wholeness_of_body",
        250,
        lambda s, c, _a, _t, **_kw: s._resolve_wholeness_of_body(c),
    ),
)

C5_MONK_ABILITY_REGISTRY = AbilityResolverRegistry(C5_MONK_ABILITY_ENTRIES)


def dispatch_c5_monk_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    *,
    target_id: str | None = None,
) -> GameState | None:
    """Dispatch an active Monk ability via the explicit registry."""
    return C5_MONK_ABILITY_REGISTRY.dispatch(
        session, caster, ability, [], phase="mixin", target_id=target_id
    )


def _warlock_target_id(targets: list[Unit], target_id: str | None) -> str | None:
    return target_id if target_id is not None else (targets[0].id if targets else None)


def _warlock_target_ids(targets: list[Unit], target_ids: list[str] | None) -> list[str] | None:
    return target_ids if target_ids is not None else ([u.id for u in targets] if targets else None)


C5_WARLOCK_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _explicit_mixin_entry(
        "c5_warlock",
        "eldritch_blast",
        260,
        lambda s, c, a, t, *, target_id=None, target_ids=None: s._resolve_eldritch_blast(
            c,
            a,
            target_id=_warlock_target_id(t, target_id),
            target_ids=_warlock_target_ids(t, target_ids),
        ),
    ),
    _explicit_mixin_entry(
        "c5_warlock",
        "hex",
        260,
        lambda s, c, a, t, *, target_id=None, **_kw: s._resolve_hex(
            c, a, target_id=_warlock_target_id(t, target_id)
        ),
    ),
    _explicit_mixin_entry(
        "c5_warlock",
        "transfer_hex",
        260,
        lambda s, c, _a, t, *, target_id=None, **_kw: s._resolve_transfer_hex(
            c, target_id=_warlock_target_id(t, target_id)
        ),
    ),
    _explicit_mixin_entry(
        "c5_warlock",
        "phantasmal_force",
        260,
        lambda s, c, a, t, *, target_id=None, **_kw: s._resolve_phantasmal_force(
            c, a, target_id=_warlock_target_id(t, target_id)
        ),
    ),
    _explicit_mixin_entry(
        "c5_warlock",
        "magical_cunning",
        260,
        lambda s, c, _a, _t, **_kw: s._resolve_magical_cunning(c),
    ),
    _explicit_mixin_entry(
        "c5_warlock",
        "pact_of_the_blade",
        260,
        lambda s, c, _a, _t, **_kw: s._resolve_pact_of_the_blade_toggle(c),
    ),
    _explicit_mixin_entry(
        "c5_warlock",
        "fiendish_resilience",
        260,
        lambda s, c, _a, _t, **_kw: s._resolve_fiendish_resilience_toggle(c),
    ),
)

C5_WARLOCK_ABILITY_REGISTRY = AbilityResolverRegistry(C5_WARLOCK_ABILITY_ENTRIES)


def dispatch_c5_warlock_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    *,
    target_id: str | None = None,
    target_ids: list[str] | None = None,
) -> GameState | None:
    """Dispatch an active Warlock/spell ability via the explicit registry."""
    return C5_WARLOCK_ABILITY_REGISTRY.dispatch(
        session,
        caster,
        ability,
        [],
        phase="mixin",
        target_id=target_id,
        target_ids=target_ids,
    )


C5_CASTER_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _explicit_mixin_entry(
        "c5_caster",
        "turn_undead",
        270,
        lambda s, c, a, t: s._resolve_c5_caster_turn_undead(c, a, t),
    ),
    _explicit_mixin_entry(
        "c5_caster",
        "sorcerous_burst",
        270,
        lambda s, c, a, t: s._resolve_c5_caster_sorcerous_burst(c, a, t),
    ),
)

C5_CASTER_ABILITY_REGISTRY = AbilityResolverRegistry(C5_CASTER_ABILITY_ENTRIES)


def dispatch_c5_caster_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
) -> GameState | None:
    """Dispatch C5 Sear Undead / Sorcerous Burst continuations via the explicit registry."""
    return C5_CASTER_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="mixin"
    )


L2_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    _explicit_mixin_entry(
        "l2",
        "misty_step",
        420,
        lambda s, c, a, _t: s._resolve_misty_step(c, a, None),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "scorching_ray",
        420,
        lambda s, c, a, t: s._resolve_scorching_ray(c, a, t),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "acid_arrow",
        420,
        lambda s, c, a, t: s._resolve_acid_arrow(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "hold_person",
        420,
        lambda s, c, a, t: s._resolve_hold_people(c, a, t),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "blur",
        420,
        lambda s, c, a, _t: s._resolve_self_buff(c, a),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "magic_weapon",
        420,
        lambda s, c, a, t: s._resolve_magic_weapon(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "barkskin",
        420,
        lambda s, c, a, t: s._resolve_barkskin(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "flame_blade",
        420,
        lambda s, c, a, _t: s._resolve_flame_blade(c, a),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "flame_blade_attack",
        420,
        lambda s, c, a, t: s._resolve_spell_attack(
            c,
            a,
            t[0],
            damage_dice=3 + s._l2_source_rank(c, "flame_blade") - 2,
            damage_die=6,
            damage_type="fire",
            damage_modifier=spellcasting_modifier(c),
            melee=True,
        ),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "starry_wisp",
        420,
        lambda s, c, a, t: s._resolve_spell_attack(
            c,
            a,
            t[0],
            damage_dice=1,
            damage_die=8,
            damage_type="radiant",
            damage_modifier=0,
        ),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "lesser_restoration",
        420,
        lambda s, c, a, t: s._resolve_lesser_restoration(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "divine_smite",
        420,
        lambda s, c, a, t: s._resolve_divine_smite(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "shining_smite",
        420,
        lambda s, c, a, t: s._resolve_shining_smite(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "mind_spike",
        420,
        lambda s, c, a, t: s._resolve_mind_spike(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "ray_of_enfeeblement",
        420,
        lambda s, c, a, t: s._resolve_ray_of_enfeeblement(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "spiritual_weapon",
        420,
        lambda s, c, a, t: s._resolve_spiritual_weapon(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "divine_spark_heal",
        420,
        lambda s, c, a, t: s._resolve_heal(
            c, a, t[0], dice_count=__import__("srd.c5_tier4", fromlist=["divine_spark_dice_count"]).divine_spark_dice_count(c.class_level), die=8, add_mod=True
        ),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "divine_spark_harm",
        420,
        lambda s, c, a, t: s._resolve_divine_spark_harm(c, a, t[0]),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "font_convert_slot",
        420,
        lambda s, c, a, _t: s._resolve_font_convert(c, a),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "font_create_slot",
        420,
        lambda s, c, a, _t: s._resolve_font_create(c, a),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "metamagic_empowered",
        420,
        lambda s, c, a, _t: s._resolve_metamagic(c, a, "empowered", 1),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "metamagic_quickened",
        420,
        lambda s, c, a, _t: s._resolve_metamagic(c, a, "quickened", 2),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "wild_shape",
        420,
        lambda s, c, a, _t: s._resolve_wild_shape(c, a),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "wild_shape_end",
        420,
        lambda s, c, a, _t: s._resolve_wild_shape_end(c, a),
        phase="core",
    ),
    _explicit_mixin_entry(
        "l2",
        "cunning_action_disengage",
        420,
        lambda s, c, a, _t: s._resolve_cunning_disengage(c, a),
        phase="core",
    ),
)

L2_ABILITY_REGISTRY = AbilityResolverRegistry(
    (
        *L2_ABILITY_ENTRIES,
        _explicit_mixin_entry(
            "l2",
            "aid",
            420,
            lambda s, c, a, t: s._resolve_aid(c, a, t),
            phase="core",
        ),
        _explicit_mixin_entry(
            "l2",
            "turn_undead",
            420,
            lambda s, c, a, _t: s._resolve_turn_undead(c, a),
            phase="core",
        ),
    )
)


def dispatch_l2_ability(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
) -> GameState | None:
    """Dispatch a Level 2 / L2AbilityMixin ability via the explicit registry."""
    return L2_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="core"
    )


def dispatch_aid_early(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
) -> GameState | None:
    """Explicit early-registry entry for Aid without MRO shadowing."""
    if ability.id != "aid":
        return None
    return DEFAULT_ABILITY_REGISTRY.dispatch(
        session, caster, ability, targets, phase="early"
    )


DEFAULT_ABILITY_ENTRIES: tuple[ResolverEntry, ...] = (
    # Phase: early (pre-Slow / pre-Counterspell)
    ResolverEntry(
        name="aid",
        phase="early",
        order=100,
        group="c5_aid",
        catalog_ids=("aid",),
        match=lambda ability: ability.id == "aid",
        resolve=lambda s, c, a, t: s._resolve_aid(c, a, t),
    ),
    ResolverEntry(
        name="mass_healing_word",
        phase="early",
        order=110,
        group="c5_l3",
        catalog_ids=("mass_healing_word",),
        match=lambda ability: ability.id == "mass_healing_word",
        resolve=lambda s, c, a, t: s._resolve_mass_word(c, a, t),
    ),
    # Phase: mixin (post-Slow/Counterspell, pre-fast_hands/generic Metamagic begin)
    # All mixin batches migrated to explicit catalog-backed ResolverEntry items.
    *C5_L3_ABILITY_ENTRIES,
    *C5_L3_REMAINING_ABILITY_ENTRIES,
    *C5_L4_L6_ABILITY_ENTRIES,
    *C5_L7_L9_ABILITY_ENTRIES,
    *C5_L6_12_ABILITY_ENTRIES,
    *C5_SPECIES_ABILITY_ENTRIES,
    *C5_MONK_ABILITY_ENTRIES,
    *C5_WARLOCK_ABILITY_ENTRIES,
    _explicit_mixin_entry(
        "c5_tier4",
        "etherealness",
        247,
        lambda s, c, a, _t, **_kw: s._resolve_etherealness(c, a),
    ),
    ResolverEntry(
        name="c5_tier4",
        phase="mixin",
        order=248,
        group="c5_tier4",
        match=_match_area_set(_lazy_area_set("srd.c5_tier4", "TIER4_ALL_ACTIVE_IDS")),
        resolve=lambda s, c, a, t: s._resolve_c5_tier4_ability(c, a, t),
    ),
    *C5_CASTER_ABILITY_ENTRIES,
    # Phase: special (post-fast_hands prefix normalization, pre-generic Metamagic begin)
    ResolverEntry(
        name="focused_spell",
        phase="special",
        order=300,
        group="focused_spells",
        catalog_ids=tuple(sorted(FOCUSED_SPELLS)),
        match=lambda ability: ability.id in FOCUSED_SPELLS,
        resolve=lambda s, c, a, t: s._resolve_focused_spell(c, a, t),
    ),
    ResolverEntry(
        name="steady_aim",
        phase="special",
        order=310,
        group="rogue",
        catalog_ids=("steady_aim",),
        match=lambda ability: ability.id == "steady_aim",
        resolve=lambda s, c, a, _t: s._steady_aim(c, a),
    ),
    ResolverEntry(
        name="status_or_context",
        phase="special",
        order=320,
        group="status",
        match=lambda ability: ability.id in STATUS_SPELLS | CONTEXT_ACTIONS,
        resolve=lambda s, c, a, t: s._resolve_status_spell(c, a, t),
    ),
    # Phase: core (post-generic Metamagic begin)
    ResolverEntry(
        name="turn_undead",
        phase="core",
        order=400,
        group="core",
        catalog_ids=("turn_undead",),
        match=lambda ability: ability.id == "turn_undead",
        resolve=lambda s, c, a, t: s._resolve_turn_undead(c, a, t),
    ),
    ResolverEntry(
        name="divine_spark_necrotic",
        phase="core",
        order=410,
        group="core",
        catalog_ids=("divine_spark_necrotic",),
        match=lambda ability: ability.id == "divine_spark_necrotic",
        resolve=lambda s, c, a, t: s._resolve_divine_spark_harm(c, a, t[0]),
    ),
    *L2_ABILITY_ENTRIES,
    ResolverEntry(
        name="rage",
        phase="core",
        order=430,
        group="core",
        catalog_ids=("rage", "extend_rage"),
        match=lambda ability: ability.id in {"rage", "extend_rage"},
        resolve=_resolve_rage_entry,
    ),
    ResolverEntry(
        name="action_surge",
        phase="core",
        order=440,
        group="core",
        catalog_ids=("action_surge",),
        match=lambda ability: ability.id == "action_surge",
        resolve=lambda s, c, a, _t: s._resolve_action_surge(c, a),
    ),
    ResolverEntry(
        name="cunning_action",
        phase="core",
        order=450,
        group="core",
        catalog_ids=("cunning_action",),
        match=lambda ability: ability.id == "cunning_action",
        resolve=lambda s, c, a, _t: s._resolve_cunning_action(c, a),
    ),
    ResolverEntry(
        name="potion_healing",
        phase="core",
        order=460,
        group="item",
        catalog_ids=("potion_healing",),
        match=lambda ability: ability.id == "potion_healing",
        resolve=lambda s, c, a, t: s._resolve_heal(
            c, a, t[0], dice_count=2, die=4, add_mod=False, extra=2
        ),
    ),
    ResolverEntry(
        name="srd_item_abilities",
        phase="core",
        order=465,
        group="item",
        match=lambda ability: getattr(ability, "kind", None) == "item" and ability.id not in {"potion_healing", "alchemists_fire", "oil_flask", "wand_magic_missiles"} and getattr(ability, "resource", None) != "wand_charges",
        resolve=lambda s, c, a, t: __import__("srd.item_abilities", fromlist=["resolve_item_ability"]).resolve_item_ability(s, c, a, t),
    ),
    ResolverEntry(
        name="fire_gear",
        phase="core",
        order=470,
        group="item",
        catalog_ids=("alchemists_fire", "oil_flask"),
        match=lambda ability: ability.id in {"alchemists_fire", "oil_flask"},
        resolve=lambda s, c, a, t: s._resolve_fire_gear_throw(c, a, t[0]),
    ),
    ResolverEntry(
        name="extinguish_burning",
        phase="core",
        order=480,
        group="core",
        catalog_ids=("extinguish_burning",),
        match=lambda ability: ability.id == "extinguish_burning",
        resolve=lambda s, c, a, _t: s._resolve_extinguish_burning(c, a),
    ),
    ResolverEntry(
        name="wand_magic_missiles",
        phase="core",
        order=490,
        group="item",
        match=lambda ability: ability.resource == "wand_charges",
        resolve=lambda s, c, a, t: s._resolve_magic_missile(c, a, t),
    ),
    ResolverEntry(
        name="thaumaturgy",
        phase="core",
        order=500,
        group="core",
        catalog_ids=("thaumaturgy",),
        match=lambda ability: ability.id == "thaumaturgy",
        resolve=lambda s, c, a, _t: s._resolve_thaumaturgy(c, a),
    ),
    ResolverEntry(
        name="cantrip_fire_play",
        phase="core",
        order=510,
        group="core",
        catalog_ids=("prestidigitation", "druidcraft"),
        match=lambda ability: ability.id in {"prestidigitation", "druidcraft"},
        resolve=lambda s, c, a, _t: s._resolve_cantrip_fire_play(c, a),
    ),
    ResolverEntry(
        name="fire_bolt",
        phase="core",
        order=520,
        group="core",
        catalog_ids=("fire_bolt",),
        match=lambda ability: ability.id == "fire_bolt",
        resolve=lambda s, c, a, t: s._resolve_spell_attack(
            c, a, t[0], damage_dice=1, damage_die=10, damage_type="fire", damage_modifier=0
        ),
    ),
    ResolverEntry(
        name="guiding_bolt",
        phase="core",
        order=530,
        group="pilot_targeted",
        catalog_ids=("guiding_bolt",),
        pilot=True,
        match=lambda ability: ability.id == "guiding_bolt",
        resolve=lambda s, c, a, t: s._resolve_spell_attack(
            c,
            a,
            t[0],
            damage_dice=3 + a.slot_level,
            damage_die=6,
            damage_type="radiant",
            damage_modifier=0,
            mark_guiding=True,
        ),
    ),
    ResolverEntry(
        name="sorcerous_burst",
        phase="core",
        order=540,
        group="core",
        catalog_ids=("sorcerous_burst",),
        match=lambda ability: ability.id == "sorcerous_burst",
        resolve=lambda s, c, a, t: s._resolve_sorcerous_burst(c, a, t[0]),
    ),
    ResolverEntry(
        name="hurl_flame",
        phase="core",
        order=550,
        group="core",
        catalog_ids=("hurl_flame",),
        match=lambda ability: ability.id == "hurl_flame",
        resolve=lambda s, c, a, t: s._resolve_spell_attack(
            c, a, t[0], damage_dice=1, damage_die=8, damage_type="fire", damage_modifier=0
        ),
    ),
    ResolverEntry(
        name="shocking_grasp",
        phase="core",
        order=560,
        group="core",
        catalog_ids=("shocking_grasp",),
        match=lambda ability: ability.id == "shocking_grasp",
        resolve=lambda s, c, a, t: s._resolve_spell_attack(
            c,
            a,
            t[0],
            damage_dice=1,
            damage_die=8,
            damage_type="lightning",
            damage_modifier=0,
            melee=True,
        ),
    ),
    ResolverEntry(
        name="sacred_flame",
        phase="core",
        order=570,
        group="core",
        catalog_ids=("sacred_flame",),
        match=lambda ability: ability.id == "sacred_flame",
        resolve=lambda s, c, a, t: s._resolve_sacred_flame(c, a, t[0]),
    ),
    ResolverEntry(
        name="vicious_mockery",
        phase="core",
        order=580,
        group="core",
        catalog_ids=("vicious_mockery",),
        match=lambda ability: ability.id == "vicious_mockery",
        resolve=lambda s, c, a, t: s._resolve_vicious_mockery(c, a, t[0]),
    ),
    ResolverEntry(
        name="dissonant_whispers",
        phase="core",
        order=590,
        group="core",
        catalog_ids=("dissonant_whispers",),
        match=lambda ability: ability.id == "dissonant_whispers",
        resolve=lambda s, c, a, t: s._resolve_dissonant_whispers(c, a, t[0]),
    ),
    ResolverEntry(
        name="magic_missile",
        phase="core",
        order=600,
        group="pilot_interruptible",
        catalog_ids=("magic_missile",),
        pilot=True,
        match=lambda ability: ability.id == "magic_missile",
        resolve=lambda s, c, a, t: s._resolve_magic_missile(c, a, t),
    ),
    ResolverEntry(
        name="cure_wounds",
        phase="core",
        order=610,
        group="core",
        catalog_ids=("cure_wounds",),
        match=lambda ability: ability.id == "cure_wounds",
        resolve=lambda s, c, a, t: s._resolve_heal(
            c, a, t[0], dice_count=2 * a.slot_level, die=8, add_mod=True
        ),
    ),
    ResolverEntry(
        name="healing_word",
        phase="core",
        order=620,
        group="core",
        catalog_ids=("healing_word",),
        match=lambda ability: ability.id == "healing_word",
        resolve=lambda s, c, a, t: s._resolve_heal(
            c, a, t[0], dice_count=2 * a.slot_level, die=4, add_mod=True
        ),
    ),
    ResolverEntry(
        name="second_wind",
        phase="core",
        order=630,
        group="core",
        catalog_ids=("second_wind",),
        match=lambda ability: ability.id == "second_wind",
        resolve=lambda s, c, a, _t: s._resolve_heal(
            c, a, c, dice_count=1, die=10, add_mod=False, extra=c.class_level
        ),
    ),
    ResolverEntry(
        name="lay_on_hands",
        phase="core",
        order=640,
        group="core",
        catalog_ids=("lay_on_hands",),
        match=lambda ability: ability.id == "lay_on_hands",
        resolve=lambda s, c, a, t: s._resolve_lay_on_hands(c, a, t[0]),
    ),
    ResolverEntry(
        name="mage_armor",
        phase="core",
        order=650,
        group="core",
        catalog_ids=("mage_armor",),
        match=lambda ability: ability.id == "mage_armor",
        resolve=lambda s, c, a, t: s._resolve_mage_armor(c, a, t[0]),
    ),
    ResolverEntry(
        name="self_timed",
        phase="core",
        order=660,
        group="core",
        catalog_ids=tuple(sorted(SELF_TIMED_ABILITIES)),
        match=lambda ability: ability.id in SELF_TIMED_ABILITIES,
        resolve=lambda s, c, a, _t: s._resolve_self_timed(c, a),
    ),
    ResolverEntry(
        name="bardic_inspiration",
        phase="core",
        order=670,
        group="core",
        catalog_ids=("bardic_inspiration",),
        match=lambda ability: ability.id == "bardic_inspiration",
        resolve=lambda s, c, a, t: s._resolve_bardic(c, a, t[0]),
    ),
    ResolverEntry(
        name="searing_smite",
        phase="core",
        order=680,
        group="core",
        catalog_ids=("searing_smite",),
        match=lambda ability: ability.id == "searing_smite",
        resolve=lambda s, c, a, t: s._resolve_searing_smite(c, a, t[0]),
    ),
    ResolverEntry(
        name="core_buff",
        phase="core",
        order=690,
        group="core",
        catalog_ids=tuple(sorted(CORE_BUFF_ABILITIES)),
        match=lambda ability: ability.id in CORE_BUFF_ABILITIES,
        resolve=lambda s, c, a, t: s._resolve_buff(c, a, t),
    ),
)

DEFAULT_ABILITY_REGISTRY = AbilityResolverRegistry(
    DEFAULT_ABILITY_ENTRIES, on_access=_sync_pending_l4_l6_resolvers
)


def _resolve_l3_remaining_area_entry(
    session: Any,
    caster: Unit,
    ability: Any,
    candidates: list[Unit],
    *,
    aim: Vec2,
    action: CastAction,
) -> GameState | None:
    from srd.c5_l3_remaining import L3_REMAINING_FOLLOWUPS

    if _counterspell_area_gate(session, caster, ability, followups=L3_REMAINING_FOLLOWUPS):
        return session.to_state()
    return session._resolve_c5_l3_remaining_ability(caster, ability, candidates, aim=aim)


def _resolve_l4_l6_area_entry(
    session: Any,
    caster: Unit,
    ability: Any,
    candidates: list[Unit],
    *,
    aim: Vec2,
    action: CastAction,
) -> GameState | None:
    from srd.c5_l4_l6_spells import L4_L6_FOLLOWUPS

    if _counterspell_area_gate(session, caster, ability, followups=L4_L6_FOLLOWUPS):
        return session.to_state()
    return session._resolve_c5_l4_l6_ability(caster, ability, candidates, aim=aim)


def _resolve_l7_l9_area_entry(
    session: Any,
    caster: Unit,
    ability: Any,
    candidates: list[Unit],
    *,
    aim: Vec2,
    action: CastAction,
) -> GameState | None:
    from srd.spells_l7_l9 import L7_L9_FOLLOWUPS

    if _counterspell_area_gate(session, caster, ability, followups=L7_L9_FOLLOWUPS):
        return session.to_state()
    return dispatch_c5_l7_l9_ability(session, caster, ability, candidates, aim=aim)


def _resolve_c5_l3_area_entry(
    session: Any,
    caster: Unit,
    ability: Any,
    candidates: list[Unit],
    *,
    aim: Vec2,
    action: CastAction,
) -> GameState | None:
    if _counterspell_area_gate(
        session, caster, ability, followups=("find_steed", "steed_fey_step")
    ):
        return session.to_state()
    return session._resolve_c5_l3_ability(caster, ability, candidates, aim=aim)


DEFAULT_AREA_ENTRIES: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c2_area",
        phase="area",
        order=100,
        group="c2_area",
        catalog_ids=tuple(sorted(C2_AREA_SPELLS)),
        match=lambda ability: ability.id in C2_AREA_SPELLS,
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_c2_area(c, a, aim, cand, action),
    ),
    ResolverEntry(
        name="l3_remaining_area",
        phase="area",
        order=200,
        group="c5_l3_remaining",
        match=_match_area_set(_lazy_area_set("srd.c5_l3_remaining", "L3_REMAINING_AREAS")),
        resolve=_resolve_l3_remaining_area_entry,
    ),
    ResolverEntry(
        name="l4_l6_area",
        phase="area",
        order=210,
        group="c5_l4_l6",
        match=_match_area_set(_lazy_area_set("srd.c5_l4_l6_spells", "L4_L6_AREAS")),
        resolve=_resolve_l4_l6_area_entry,
    ),
    ResolverEntry(
        name="l7_l9_area",
        phase="area",
        order=212,
        group="c5_l7_l9",
        match=_match_area_set(_lazy_area_set("srd.spells_l7_l9", "L7_L9_AREAS")),
        resolve=_resolve_l7_l9_area_entry,
    ),
    ResolverEntry(
        name="tier4_area",
        phase="area",
        order=215,
        group="c5_tier4",
        match=_match_area_set(_lazy_area_set("srd.c5_tier4", "TIER4_AREAS")),
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_c5_tier4_ability(c, a, cand, aim=aim),
    ),
    ResolverEntry(
        name="c5_l3_area",
        phase="area",
        order=220,
        group="c5_l3",
        match=_match_area_set(_lazy_area_set("srd.c5_l3_spells", "C5_L3_AREAS")),
        resolve=_resolve_c5_l3_area_entry,
    ),
    ResolverEntry(
        name="wave_b_area",
        phase="area",
        order=300,
        group="wave_b",
        match=_match_area_set(_lazy_area_set("srd.wave_b", "WAVE_B_AREAS")),
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_wave_b_area(
            c, a, aim, cand, action
        ),
    ),
    ResolverEntry(
        name="wave_c_area",
        phase="area",
        order=310,
        group="wave_c",
        match=_match_area_set(_lazy_area_set("srd.wave_c", "WAVE_C_AREAS")),
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_wave_c_area(
            c, a, aim, cand, action
        ),
    ),
    ResolverEntry(
        name="wave_d_area",
        phase="area",
        order=320,
        group="wave_d",
        match=_match_area_set(_lazy_area_set("srd.wave_d", "WAVE_D_AREAS")),
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_wave_d_area(
            c, a, aim, cand, action
        ),
    ),
    ResolverEntry(
        name="wave_d2_area",
        phase="area",
        order=330,
        group="wave_d2",
        match=_match_area_set(_lazy_area_set("srd.wave_d2", "WAVE_D2_AREAS")),
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_wave_d2_area(
            c, a, aim, cand, action
        ),
    ),
    ResolverEntry(
        name="w4_area",
        phase="area",
        order=340,
        group="w4",
        match=_match_area_set(
            lambda: (
                _lazy_area_set("srd.w4_utility", "W4_UTILITY_AREAS")()
                | _lazy_area_set("srd.w4_illusion", "W4_BATCH_E_AREAS")()
            )
        ),
        resolve=lambda s, c, a, cand, *, aim, action: s._resolve_w4_area(
            c, a, aim, cand, action
        ),
    ),
    ResolverEntry(
        name="zone_area",
        phase="area",
        order=400,
        group="pilot_area",
        catalog_ids=tuple(sorted(ZONE_AREA_SPELLS)),
        pilot=True,
        match=lambda ability: ability.id in ZONE_AREA_SPELLS,
        resolve=_resolve_zone_area_entry,
    ),
    ResolverEntry(
        name="selection_status_area",
        phase="area",
        order=500,
        group="status_area",
        catalog_ids=tuple(sorted(SELECTION_STATUS_AREA_SPELLS)),
        match=lambda ability: ability.id in SELECTION_STATUS_AREA_SPELLS,
        resolve=_resolve_selection_status_area_entry,
    ),
)

DEFAULT_AREA_REGISTRY = AbilityResolverRegistry(DEFAULT_AREA_ENTRIES)


def resolve_ability_dispatch(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    registry: AbilityResolverRegistry | None = None,
) -> GameState:
    """Execute the ordered ability resolution pipeline for a prepared cast."""
    active_registry = registry if registry is not None else DEFAULT_ABILITY_REGISTRY
    validate_resolve_preconditions(session, caster, ability)
    if ability.kind in {"spell", "cantrip"}:
        from game_spells_l7_l9 import check_spell_blocked, notify_time_stop_affect
        t_cells = {c for u in targets for c in u.occupied_cells()} if targets else set(caster.occupied_cells())
        blocked_reason = check_spell_blocked(session, caster, ability, t_cells, targets=targets)
        if blocked_reason:
            raise ValueError(blocked_reason)
        if targets:
            notify_time_stop_affect(session, caster, targets)
    if check_sanctuary_interruption(session, caster, ability, targets):
        return session.to_state()
    early = active_registry.dispatch(session, caster, ability, targets, phase="early")
    if early is not None:
        return early
    if check_ability_interruptions(session, caster, ability):
        return session.to_state()
    mixin_result = active_registry.dispatch(session, caster, ability, targets, phase="mixin")
    if mixin_result is not None:
        return mixin_result
    if ability.id.startswith("fast_hands_"):
        ability = replace(ability, id=ability.id.removeprefix("fast_hands_"))
    special = active_registry.dispatch(session, caster, ability, targets, phase="special")
    if special is not None:
        return special
    if not session._source_activation(caster, ability):
        begin_metamagic(session, caster, ability, targets=targets)
    core = active_registry.dispatch(session, caster, ability, targets, phase="core")
    if core is not None:
        return core
    raise ValueError("That ability is not available")


def cast_status_area_dispatch(
    session: Any,
    caster: Unit,
    ability: Any,
    action: CastAction,
    *,
    registry: AbilityResolverRegistry | None = None,
) -> GameState:
    """Execute shared area preconditions and ordered area resolver lookup."""
    if ability.id == "fear":
        return session._cast_c5_fear(caster, ability, action)
    if ability.id == "fireball":
        return session._cast_fireball_area(caster, ability, action)
    plan = validate_area_preconditions(session, caster, ability, action)
    if not plan.confirm_ready:
        return session.to_state()
    if ability.kind in {"spell", "cantrip"}:
        from game_spells_l7_l9 import check_spell_blocked, notify_time_stop_affect
        t_cells = {(plan.aim.x, plan.aim.y)} if plan.aim is not None else set()
        t_cells.update(c for u in plan.candidates for c in u.occupied_cells())
        blocked_reason = check_spell_blocked(session, caster, ability, t_cells, targets=plan.candidates)
        if blocked_reason:
            raise ValueError(blocked_reason)
        if plan.candidates:
            notify_time_stop_affect(session, caster, plan.candidates)
    active_registry = registry if registry is not None else DEFAULT_AREA_REGISTRY
    result = active_registry.dispatch(
        session,
        caster,
        ability,
        plan.candidates,
        phase="area",
        aim=plan.aim,
        action=action,
    )
    if result is not None:
        return result
    raise ValueError("That ability is not available")
