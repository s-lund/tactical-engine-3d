"""W4/W5 exploration utility and ritual spells for Blackmarsh district campaigns.

Canonical rules: Spell Descriptions (Aid p. 107, Alarm p. 107, Alter Self
pp. 107-108, Arcane Lock p. 109, Arcanist's Magic Aura p. 109, Augury p. 110,
Comprehend Languages p. 117, Continual Flame p. 119, Create or Destroy Water
p. 121, Dancing Lights p. 121, Darkvision p. 122, Daylight p. 122, Death Ward
p. 122, Detect Evil and Good p. 123, Detect Magic p. 123, Detect Poison and
Disease pp. 123-124, Disguise Self p. 124, Druidcraft p. 126, Elementalism
p. 127, Enhance Ability p. 127, False Life p. 129, Find Familiar p. 130,
Find Steed pp. 130-131, Find Traps p. 131, Floating Disk p. 133, Freedom of
Movement p. 134, Gentle Repose p. 135, Goodberry p. 137, Greater Restoration
p. 138, Guidance p. 139, Heal p. 140, Heroes' Feast p. 140, Identify p. 142,
Knock p. 143, Lesser Restoration p. 144, Light p. 144, Locate Animals or
Plants p. 144, Locate Object pp. 144-145, Longstrider p. 145, Mage Armor
p. 145, Mage Hand p. 145, Mass Cure Wounds p. 147, Mending p. 148, Message
p. 148, Minor Illusion p. 149, Nondetection p. 151, Pass without Trace p. 152,
Prayer of Healing p. 154, Prestidigitation p. 155, Produce Flame p. 156,
Protection from Poison p. 157, Purify Food and Drink p. 157, Raise Dead p. 158,
Remove Curse p. 158, Rope Trick p. 159, Silent Image p. 162, Speak with Animals
p. 164, Thaumaturgy p. 168, Tiny Hut p. 169, Tongues pp. 169-170, True Seeing
p. 171, Unseen Servant p. 171, Water Breathing p. 173, Water Walk pp. 173-174),
Spellcasting -> Rituals (p. 104), Wizard -> Ritual Adept (p. 78), Druid ->
Wild Companion (p. 43), Paladin -> Faithful Steed (p. 59), and Life Domain ->
Disciple of Life (p. 39), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

All state is stored inside existing durable Unit/State fields (status_sources,
timed_conditions, spell_modifiers, feature_uses, familiar_state, containers,
party.currency_gp) plus the Schema-13 K3 travel supply ledger for Create Food and
Water, keeping v1-v12 saves lossless on upgrade.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import gear
from adventure import candidate as c
from adventure import district_devices as devices
from adventure import district_services as services
from adventure.district_state import State
from models import Unit
from srd.abilities import (
    WILD_SHAPE_FORM_REASON,
    get_ability,
    spellcasting_modifier,
)
from srd.barbarian import raging
from srd.c5_aid import plan_aid_cast
from srd.c5_l3_remaining import (
    EIGHT_HOURS_ROUNDS,
    NONDETECTION_COST_GP,
    TEN_MINUTES_ROUNDS,
    TWENTY_FOUR_HOURS_ROUNDS,
    can_cast_l3_ritual,
    has_active_curse,
)
from srd.c5_slots import available_ranks
from srd.c5_species import consume_species_free_cast, species_free_cast_available
from srd.c5_warlock import consume_warlock_free_cast, warlock_free_cast_available
from srd.carried_light import FUEL_ROUNDS, held, projection, quantity
from srd.dice import Dice
from srd.dying import recover_consciousness
from srd.feature_rules import disciple_healing
from srd.magic_initiate import free_cast_available, free_use_key_for_spell
from srd.monsters import BLOCKS
from srd.monsters_v5 import V5_BLOCKS
from srd.monsters_v6 import resolve as resolve_v6_monster
from srd.spell_benefits import age_held_globe, end_feast_hp, feast_expired, start_feast
from srd.status import remove_status, sync_status
from srd.w4_divination import ONE_MINUTE_ROUNDS
from srd.w4_survival import (
    CONTINUAL_FLAME_COST_GP,
    FLOATING_DISK_CAPACITY_LB,
    ONE_HOUR_ROUNDS,
    TEN_DAYS_ROUNDS,
    is_continual_flame_active,
    is_continual_flame_covered,
    is_continual_flame_lit,
    is_floating_disk_active,
    is_gentle_repose_active,
)
from srd.w4_utility import (
    RITUAL_EXTRA_ROUNDS,
    can_cast_ritual,
    is_dancing_lights_active,
    is_detect_magic_active,
    is_light_active,
    is_speak_with_animals_active,
    item_magic_aura,
    spell_school,
    unit_ability_ids_readonly as granted_ability_ids_for,
)
from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor
from srd.wave_d2 import (
    FIND_FAMILIAR_CAST_ROUNDS,
    FIND_FAMILIAR_INCENSE_GP,
    UNSEEN_SERVANT_DURATION_ROUNDS,
)

# Party, camp, survival, restoration, buff, companion & magical light spells
# that work while inside an active Blackmarsh regional arc (independent of the
# parked Castle Blackmarsh district location).
REGIONAL_UTILITY_SPELLS: frozenset[str] = frozenset({
    # Camp & survival
    "tiny_hut",
    "rope_trick",
    "alarm",
    "goodberry",
    "create_food_and_water",
    "purify_food_and_drink",
    "create_or_destroy_water",
    "water_breathing",
    "water_walk",
    # Healing, curing & restoration
    "prayer_of_healing",
    "mass_cure_wounds",
    "heal",
    "lesser_restoration",
    "greater_restoration",
    "remove_curse",
    "gentle_repose",
    "raise_dead",
    # Party buffs, companions & magical light
    "aid",
    "mage_armor",
    "false_life",
    "longstrider",
    "darkvision",
    "protection_from_poison",
    "death_ward",
    "freedom_of_movement",
    "heroes_feast",
    "pass_without_trace",
    "enhance_ability",
    "nondetection",
    "true_seeing",
    "find_familiar",
    "wild_companion",
    "find_steed",
    "aura_of_life",
    "light",
    "dancing_lights",
    "continual_flame",
    "daylight",
    "produce_flame",
})


def is_regional_utility_spell(spell: str, mode: str = "slot") -> bool:
    """Return True when `(spell, mode)` is safe and supported inside a regional arc."""
    if spell not in REGIONAL_UTILITY_SPELLS:
        return False
    if mode == "w5" and spell != "aura_of_life":
        return False
    return True


# Magical light durations & permanent sentinel.
PERMANENT_LIGHT_ROUNDS = 999_999
O1_STATUS_SPELLS: frozenset[str] = frozenset({
    "continual_flame",
    "gentle_repose",
    "arcanists_magic_aura",
})

# Consumed material costs (gp, SRD 5.2).
ARCANE_LOCK_COST_GP = 25
GREATER_RESTORATION_COST_GP = 100
RAISE_DEAD_COST_GP = 500
TRUE_SEEING_COST_GP = 25
HEROES_FEAST_COST_GP = 1000

_EVIL_GOOD_TYPES: frozenset[str] = frozenset({
    "aberration",
    "celestial",
    "elemental",
    "fey",
    "fiend",
    "undead",
})

_ENHANCE_ABILITIES: tuple[tuple[str, str], ...] = (
    ("str", "Strength"),
    ("dex", "Dexterity"),
    ("con", "Constitution"),
    ("int", "Intelligence"),
    ("wis", "Wisdom"),
    ("cha", "Charisma"),
)

_LESSER_RESTORATION_CONDITIONS: tuple[str, ...] = (
    "blinded",
    "deafened",
    "paralyzed",
    "poisoned",
)


# ------------------------------------------------------------------
# Durable state queries (used across district_services/devices/combat)
# ------------------------------------------------------------------


def unit_magical_light_rounds(unit: Unit) -> int:
    """Return remaining rounds of active magical light provided by `unit`."""
    if unit.hp <= 0 or unit.dead or unit.wild_shape_backup:
        return 0
    best = 0
    if is_continual_flame_lit(unit):
        best = max(best, PERMANENT_LIGHT_ROUNDS)
    for eff in unit.status_sources:
        sp = eff.get("spell")
        if sp in {"light", "daylight"}:
            best = max(best, int(eff.get("rounds", 0)))
        elif sp == "dancing_lights":
            if unit.concentrating_ability == "dancing_lights":
                best = max(best, max(int(unit.concentration_rounds_left), int(eff.get("rounds", 0))))
            else:
                best = max(best, int(eff.get("rounds", 0)))
    if "produce_flame" in unit.conditions:
        best = max(best, int(unit.timed_conditions.get("produce_flame", 0)))
    if unit.sacred_weapon and unit.timed_conditions.get("sacred_weapon", 0) > 0:
        best = max(best, int(unit.timed_conditions.get("sacred_weapon", 0)))
    return best


def magical_light_rounds(state: State) -> int:
    """Maximum remaining rounds of active magical light from any eligible hero."""
    best = 0
    for hero_id, unit in state.party.units.items():
        if not services.eligible(state, hero_id) or unit.wild_shape_backup:
            continue
        best = max(best, unit_magical_light_rounds(unit))
    return best


def floating_disk_bonus_lb(state: State) -> float:
    """Total extra cargo capacity (+500 lb per active Floating Disk on a conscious hero)."""
    total = 0.0
    for hero_id, unit in state.party.units.items():
        if not services.eligible(state, hero_id) or unit.wild_shape_backup:
            continue
        if is_floating_disk_active(unit):
            total += FLOATING_DISK_CAPACITY_LB
    return total


def excess_carry_lb(
    state: State,
    program,
    *,
    extra_hero: str | None = None,
    extra_weight: float = 0.0,
) -> float:
    """Total party overload above individual STR capacities (covered by Floating Disk)."""
    total = 0.0
    for key, record in state.party.records.items():
        load = services.source_load(state, program, key)
        if key == extra_hero:
            load += extra_weight
        cap = gear.capacity(record)
        if load > cap:
            total += load - cap
    return total


def _has_unresolved_encounter_here(state: State, program) -> bool:
    return any(
        enc.location == state.location and state.encounters.get(enc.id) == "unresolved"
        for enc in program.encounters
    )


def shelter_rest_profile(state: State, program) -> Any | None:
    """Virtual RestProfile when Rope Trick or Tiny Hut is open in a cleared room."""
    if _has_unresolved_encounter_here(state, program):
        return None
    best_kind: str | None = None
    for hero_id, unit in state.party.units.items():
        if not services.eligible(state, hero_id):
            continue
        shelter = unit.spell_modifiers.get("district_shelter")
        if not isinstance(shelter, dict):
            continue
        if shelter.get("location") != state.location:
            continue
        if int(shelter.get("expires_round", 0)) <= state.elapsed_rounds:
            continue
        kind = str(shelter.get("kind", ""))
        if kind == "tiny_hut":
            best_kind = "tiny_hut"
            break
        if kind == "rope_trick" and best_kind is None:
            best_kind = "rope_trick"
    if best_kind == "tiny_hut":
        return SimpleNamespace(short_rest=True, long_rest_gp=0, requires=None)
    if best_kind == "rope_trick":
        return SimpleNamespace(short_rest=True, long_rest_gp=None, requires=None)
    return None


def resolve_wilderness_campsite_rest(
    state: State,
    program,
    *,
    kind: str,
    rng,
    interrupt_chance_pct: int = 25,
    interrupt_encounter_id: str | None = None,
    watch_perception_succeeded: bool = False,
    watch_order: list[str] | tuple[str, ...] = (),
    work=None,
):
    """Resolve a non-authored wilderness campsite rest via `k3_travel.resolve_wilderness_rest`.

    Honors strict SRD 5.2 camp & survival spells stored in `Unit.spell_modifiers` and
    `State.k3_travel.supplies` (`Tiny Hut` p. 169, `Rope Trick` p. 159, `Alarm` p. 107,
    `Goodberry` p. 137, `Create Food and Water` p. 120, `rules/SRD_CC_v5.2.pdf`).
    """
    from adventure.k3_travel import (
        BLACKMARSH_ALL_CLOCKS,
        BLACKMARSH_BORDERS_SIGNALS,
        resolve_wilderness_rest,
    )
    from adventure.resources import recover, recover_short_rest
    from srd.mastery import capacity

    if state.mode != "explore" or kind not in {"short", "long"}:
        raise ValueError("rest_unavailable")
    if _has_unresolved_encounter_here(state, program):
        raise ValueError("rest_unavailable")
    units = state.party.units
    if any({"searing_smite", "acid_arrow"} & set(unit.conditions) for unit in units.values()):
        raise ValueError("rest_ongoing_damage")
    participants = [key for key, unit in units.items() if unit.hp > 0 and not unit.dead]
    if not participants:
        raise ValueError("rest_requires_living_party")
    if kind == "short":
        if state.short_rest_heroes:
            raise ValueError("short_rest_already_open")
        if any(unit.wild_shape_backup for unit in units.values()):
            raise ValueError("short_rest_requires_normal_form")

    known_clocks = {
        cid: BLACKMARSH_ALL_CLOCKS[cid]
        for cid in state.k3_travel.clocks
        if cid in BLACKMARSH_ALL_CLOCKS
    }
    known_signals = {
        sid: BLACKMARSH_BORDERS_SIGNALS[sid]
        for sid in state.k3_travel.signals
        if sid in BLACKMARSH_BORDERS_SIGNALS
    }
    outcome, _new_round = resolve_wilderness_rest(
        state.k3_travel,
        location_id=state.location,
        rest_kind=kind,  # type: ignore[arg-type]
        fortified=False,
        current_round=state.elapsed_rounds,
        units=units,
        party_size=len(participants),
        clock_specs=known_clocks,
        signal_specs=known_signals,
        interrupt_chance_pct=interrupt_chance_pct,
        interrupt_encounter_id=interrupt_encounter_id,
        watch_perception_succeeded=watch_perception_succeeded,
        watch_order=watch_order,
        hero_ids=participants,
        rng=rng,
    )

    if kind == "long":
        simulation = services._simulation(state, rng)
        for unit in units.values():
            simulation._end_concentration(unit.id)
            if unit.wild_shape_backup:
                simulation._leave_wild_shape(unit)
                unit.timed_conditions.pop("wild_shape", None)
        state.short_rest_heroes = []

    # Advance party timers, carried light fuel, and state.elapsed_rounds once without
    # double-ticking K3 clocks/signals already advanced by resolve_wilderness_rest.
    services.elapse(state, outcome.rounds_elapsed, rng, program=program, work=work, advance_k3=False)
    if state.mode == "defeated" or not outcome.completed_undisturbed:
        return outcome

    if kind == "short":
        state.short_rest_heroes = [key for key in participants if units[key].hp > 0 and not units[key].dead]
        for key in state.short_rest_heroes:
            recover_short_rest(units[key])
        return outcome

    for key in participants:
        unit = units[key]
        if unit.hp <= 0 or unit.dead:
            continue
        recover(unit, unit.model_copy(deep=True))
        if capacity(unit.class_kit, unit.class_level):
            unit.mastery_rest_pending = True
            unit.spell_choice_revision += 1
        if unit.spell_selection is not None and unit.class_kit in {"wizard", "cleric", "druid", "paladin", "ranger"}:
            unit.spell_rest_pending = True
            unit.spell_choice_revision += 1
    state.last_rest_round = state.elapsed_rounds
    on_long_rest(state)
    services._sync_hp(state)
    return outcome


def clear_location_shelters(state: State) -> None:
    """Tiny Hut / Rope Trick shelters do not move when the party leaves the room."""
    for unit in state.party.units.values():
        shelter = unit.spell_modifiers.get("district_shelter")
        if isinstance(shelter, dict) and shelter.get("location") != state.location:
            unit.spell_modifiers.pop("district_shelter", None)


def alarm_active_at(state: State, location_id: str) -> dict | None:
    """Return active Alarm ward metadata for `location_id`, if any."""
    for unit in state.party.units.values():
        if unit.dead:
            continue
        alarm = unit.spell_modifiers.get("district_alarm")
        if not isinstance(alarm, dict):
            continue
        if alarm.get("location") != location_id:
            continue
        if int(alarm.get("expires_round", 0)) <= state.elapsed_rounds:
            continue
        return alarm
    return None


def tick_o1_effects(state: State, rounds: int) -> None:
    """O(1) maintenance for long-duration W4 effects after `state.elapsed_rounds` advances."""
    if rounds <= 0:
        return
    now = state.elapsed_rounds
    for unit in state.party.units.values():
        # O(1) Gentle Repose countdown on dead/living units.
        changed = False
        kept = []
        for eff in unit.status_sources:
            if eff.get("spell") == "gentle_repose":
                left = max(0, int(eff.get("rounds", 0)) - rounds)
                if left > 0:
                    eff["rounds"] = left
                    kept.append(eff)
                else:
                    changed = True
            else:
                kept.append(eff)
        if changed:
            unit.status_sources = kept
            sync_status(unit)
        if feast_expired(unit, now):
            end_feast_hp(unit)
            remove_status(unit, spell="heroes_feast")
            if record := state.party.records.get(unit.id):
                record.hp, record.hp_max = unit.hp, unit.hp_max
        age_held_globe(unit, rounds)  # Set down and left behind before it bursts.
        # Clean up expired shelters, alarms, and 24-hr goodberries.
        shelter = unit.spell_modifiers.get("district_shelter")
        if isinstance(shelter, dict) and int(shelter.get("expires_round", 0)) <= now:
            unit.spell_modifiers.pop("district_shelter", None)
        alarm = unit.spell_modifiers.get("district_alarm")
        if isinstance(alarm, dict) and int(alarm.get("expires_round", 0)) <= now:
            unit.spell_modifiers.pop("district_alarm", None)
        berries = unit.spell_modifiers.get("goodberries")
        if isinstance(berries, dict) and (
            int(berries.get("expires_round", 0)) <= now or int(berries.get("count", 0)) <= 0
        ):
            unit.spell_modifiers.pop("goodberries", None)
    from adventure import district_w5_spells
    district_w5_spells.tick_effects(state, rounds)


def on_long_rest(state: State) -> None:
    """Reset per-Long-Rest W4/W5 utility trackers on party units."""
    for unit in state.party.units.values():
        unit.feature_uses.pop("augury_casts", None)
        unit.feature_uses.pop("prayer_of_healing_rested", None)
        shelter = unit.spell_modifiers.get("district_shelter")
        if isinstance(shelter, dict) and int(shelter.get("expires_round", 0)) <= state.elapsed_rounds:
            unit.spell_modifiers.pop("district_shelter", None)
    from adventure import district_w5_spells
    district_w5_spells.on_long_rest(state)


# ------------------------------------------------------------------
# Shared eligibility, slot, ritual, and status helpers
# ------------------------------------------------------------------


def _caster_reason(state: State, hero_id: str) -> str | None:
    unit = state.party.units.get(hero_id)
    if unit is None:
        return "Choose a hero in this party."
    if not services.eligible(state, hero_id):
        return f"{unit.name} cannot act right now."
    if raging(unit):
        return "You cannot cast spells while Raging."
    if unit.wild_shape_backup or "wild_shape" in unit.conditions:
        return WILD_SHAPE_FORM_REASON
    if unit_untrained_armor(unit):
        return UNTRAINED_ARMOR_CAST_REASON
    return None


def _can_ritual(unit: Unit, spell_id: str, record) -> bool:
    return can_cast_ritual(unit, spell_id, record) or can_cast_l3_ritual(unit, spell_id, record)


def _slot_status(caster: Unit, spell_id: str, min_level: int) -> tuple[bool, str | None, str]:
    if min_level == 0:
        return True, None, "cantrip"
    if min_level == 1 and free_cast_available(caster, spell_id):
        return True, None, "Magic Initiate free cast"
    if warlock_free_cast_available(caster, spell_id) or species_free_cast_available(caster, spell_id):
        return True, None, "free cast"
    ranks = available_ranks(caster, min_level, ability_id=spell_id)
    if ranks:
        return True, None, f"L{ranks[0]} slot"
    if min_level == 1 and free_use_key_for_spell(caster, spell_id) is not None and caster.spell_slots_1_max == 0:
        return False, "Free Magic Initiate cast used (recharges on Long Rest).", "free use"
    return False, f"No level {min_level}+ spell slots remaining.", f"L{min_level} slot"


def _spend_slot(caster: Unit, spell_id: str, min_level: int) -> tuple[int, str]:
    if min_level == 0:
        return 0, "cantrip"
    if min_level == 1 and free_cast_available(caster, spell_id):
        key = free_use_key_for_spell(caster, spell_id)
        if key:
            caster.feature_uses[key] = max(0, caster.feature_uses.get(key, 0) - 1)
            return 1, "Magic Initiate free cast"
    # Mystic Arcanum, invocations and species spells spend their own use, never a slot.
    if consume_warlock_free_cast(caster, spell_id) or consume_species_free_cast(caster, spell_id):
        return min_level, "free cast"
    ranks = available_ranks(caster, min_level, ability_id=spell_id)
    if not ranks:
        raise ValueError(f"{caster.name} has no level {min_level}+ spell slot remaining.")
    rank = ranks[0]
    from srd.epic_boons import spend_cast_spell_slot
    import random
    recalled = spend_cast_spell_slot(caster, rank, random.Random())
    return rank, (f"L{rank} slot (recalled)" if recalled else f"L{rank} slot")


def _end_concentration(state: State, caster: Unit) -> None:
    if not caster.concentrating_ability:
        return
    for other in state.party.units.values():
        other.status_sources = [
            e for e in other.status_sources
            if not (e.get("source") == caster.id and e.get("concentration"))
        ]
        sync_status(other)
    caster.concentrating_ability = None
    caster.concentration_rounds_left = 0
    caster.concentration_target_ids = []
    caster.area_effects = [a for a in caster.area_effects if a.meta.get("non_concentration")]


def _apply_status(
    state: State,
    caster: Unit,
    target: Unit,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    concentration: bool = False,
    slot: int = 0,
    permanent: bool = False,
    covered: bool | None = None,
) -> None:
    if concentration:
        _end_concentration(state, caster)
    remove_status(target, spell=spell, source=caster.id)
    entry: dict[str, Any] = {
        "spell": spell,
        "source": caster.id,
        "side": "player",
        "conditions": list(conditions),
        "rounds": int(rounds),
        "concentration": bool(concentration),
        "slot": int(slot),
    }
    if permanent:
        entry["permanent"] = True
    if covered is not None:
        entry["covered"] = bool(covered)
    target.status_sources.append(entry)
    sync_status(target)
    if concentration:
        caster.concentrating_ability = spell
        caster.concentration_rounds_left = int(rounds)
        if target.id not in caster.concentration_target_ids:
            caster.concentration_target_ids.append(target.id)


def _combatant_creature_type(spec) -> str:
    creature = spec.creature
    if isinstance(creature, c.ExactCreature):
        ref = creature.srd_ref
        if ref in BLOCKS:
            blk = BLOCKS[ref]
            ct = blk.get("creature_type", "humanoid") if isinstance(blk, dict) else getattr(blk, "creature_type", "humanoid")
            return str(ct).lower()
        if ref in V5_BLOCKS:
            blk = V5_BLOCKS[ref]
            ct = blk.get("creature_type", "humanoid") if isinstance(blk, dict) else getattr(blk, "creature_type", "humanoid")
            return str(ct).lower()
        try:
            blk = resolve_v6_monster(ref)
            return str(getattr(blk, "creature_type", "humanoid")).lower()
        except (KeyError, ValueError):
            pass
        low = ref.lower()
        for kind in ("undead", "beast", "plant", "fiend", "fey", "celestial", "elemental", "aberration"):
            if kind in low:
                return kind
        if any(w in low for w in ("skeleton", "zombie", "ghoul", "specter", "wight", "ghost")):
            return "undead"
        if any(w in low for w in ("spider", "wolf", "rat", "bear", "boar", "dog")):
            return "beast"
        if any(w in low for w in ("tree", "shrub", "vine", "blight")):
            return "plant"
    return "humanoid"


def _adjacent_locations(program, location_id: str) -> set[str]:
    adj: set[str] = set()
    for route in program.routes:
        if route.start == location_id:
            adj.add(route.end)
        elif route.end == location_id:
            adj.add(route.start)
    return adj


def _is_daylight_active(unit: Unit) -> bool:
    return "daylight" in unit.conditions or any(e.get("spell") == "daylight" for e in unit.status_sources)


def _has_unlit_torch(record) -> bool:
    return quantity(record, "torch") > 0 and record.light_state.get("lit") != "torch"


def _torch_ignite_reason(record) -> str | None:
    """Why a carried Torch cannot be lit now, as for the ordinary light action: only a held light shines."""
    # held() normalizes weapon sets; building a view must not mutate state.
    if "torch" not in held(record.model_copy(deep=True)):
        return "Equip this light in a hand first."
    if record.light_state.get("lit"):
        return "Extinguish the current light first."
    return None


def _has_lit_torch(record) -> bool:
    return record.light_state.get("lit") == "torch"


def _total_goodberries(state: State) -> int:
    total = 0
    for unit in state.party.units.values():
        b = unit.spell_modifiers.get("goodberries")
        if isinstance(b, dict) and int(b.get("expires_round", 0)) > state.elapsed_rounds:
            total += max(0, int(b.get("count", 0)))
    return total


# ------------------------------------------------------------------
# Backend-authoritative service projection
# ------------------------------------------------------------------


def options(session, state: State, *, regional_only: bool = False) -> list[dict[str, Any]]:
    """Build backend-authoritative W4 utility & ritual service rows for `CampaignView.services`."""
    if state.mode != "explore":
        return []
    program = session.program
    rows: list[dict[str, Any]] = []
    names = {k: r.name for k, r in state.party.records.items()}
    here_unresolved = False if regional_only else _has_unresolved_encounter_here(state, program)

    def add(
        *,
        key: str,
        label: str,
        hero: str,
        spell: str,
        mode: str = "slot",
        target: str | None = None,
        reason: str | None = None,
        icon: str | None = None,
        category: str = "utility:general",
        confirmation: str | None = None,
    ) -> None:
        rows.append({
            "id": key,
            "label": label,
            "hero": hero,
            "spell": spell,
            "mode": mode,
            "target": target,
            "enabled": reason is None,
            "reason": reason,
            "icon": icon or spell,
            "category": category,
            "confirmation": confirmation,
        })

    # Goodberry consumption rows (available to any injured living hero when berries exist).
    berries_left = _total_goodberries(state)
    if berries_left > 0:
        for tid, target_unit in state.party.units.items():
            if not target_unit.dead and 0 < target_unit.hp < target_unit.hp_max:
                add(
                    key=f"w4:goodberry:eat:{tid}",
                    label=f"Eat Goodberry — {names[tid]} (+1 HP, {berries_left} left)",
                    hero=tid,
                    spell="goodberry",
                    mode="eat",
                    target=tid,
                    reason=None if services.eligible(state, tid) else f"{names[tid]} cannot eat right now.",
                    icon="goodberry",
                    category="utility:survival",
                )

    for hero_id, record in state.party.records.items():
        caster = state.party.units[hero_id]
        granted = set(granted_ability_ids_for(caster))
        base_reason = _caster_reason(state, hero_id)
        if base_reason and caster.dead:
            continue

        # ---------------- Magical Light & Fire Cantrips (category="light") ----------------
        if "light" in granted:
            if is_light_active(caster):
                add(
                    key=f"w4:light:dismiss:{hero_id}",
                    label=f"Dismiss Light — {caster.name}",
                    hero=hero_id, spell="light", mode="dismiss",
                    reason=base_reason, category="light",
                )
            else:
                add(
                    key=f"w4:light:cantrip:{hero_id}",
                    label=f"Cast Light — {caster.name} (1 hr, hands free)",
                    hero=hero_id, spell="light", mode="cantrip",
                    reason=base_reason, category="light",
                )
        if "dancing_lights" in granted:
            if is_dancing_lights_active(caster):
                add(
                    key=f"w4:dancing_lights:dismiss:{hero_id}",
                    label=f"Dismiss Dancing Lights — {caster.name}",
                    hero=hero_id, spell="dancing_lights", mode="dismiss",
                    reason=base_reason, category="light",
                )
            else:
                add(
                    key=f"w4:dancing_lights:cantrip:{hero_id}",
                    label=f"Cast Dancing Lights — {caster.name} (1 min, Conc.)",
                    hero=hero_id, spell="dancing_lights", mode="cantrip",
                    reason=base_reason, category="light",
                )
        if "continual_flame" in granted or is_continual_flame_active(caster):
            if is_continual_flame_active(caster):
                if is_continual_flame_covered(caster):
                    add(
                        key=f"w4:continual_flame:uncover:{hero_id}",
                        label=f"Uncover Continual Flame — {caster.name}",
                        hero=hero_id, spell="continual_flame", mode="uncover",
                        reason=base_reason, category="light",
                    )
                else:
                    add(
                        key=f"w4:continual_flame:cover:{hero_id}",
                        label=f"Cover Continual Flame — {caster.name}",
                        hero=hero_id, spell="continual_flame", mode="cover",
                        reason=base_reason, category="light",
                    )
            elif "continual_flame" in granted:
                ok_slot, slot_reason, slot_lbl = _slot_status(caster, "continual_flame", 2)
                gold_reason = (
                    None if state.party.currency_gp >= CONTINUAL_FLAME_COST_GP
                    else f"Requires {CONTINUAL_FLAME_COST_GP} gp of ruby dust (consumed)."
                )
                add(
                    key=f"w4:continual_flame:slot:{hero_id}",
                    label=f"Cast Continual Flame — {caster.name} ({slot_lbl}, {CONTINUAL_FLAME_COST_GP} gp)",
                    hero=hero_id, spell="continual_flame", mode="slot",
                    reason=base_reason or (None if ok_slot else slot_reason) or gold_reason,
                    category="light",
                )
        if "daylight" in granted:
            if _is_daylight_active(caster):
                add(
                    key=f"w4:daylight:dismiss:{hero_id}",
                    label=f"Dismiss Daylight — {caster.name}",
                    hero=hero_id, spell="daylight", mode="dismiss",
                    reason=base_reason, category="light",
                )
            else:
                ok_slot, slot_reason, slot_lbl = _slot_status(caster, "daylight", 3)
                add(
                    key=f"w4:daylight:slot:{hero_id}",
                    label=f"Cast Daylight — {caster.name} ({slot_lbl}, 1 hr)",
                    hero=hero_id, spell="daylight", mode="slot",
                    reason=base_reason or (None if ok_slot else slot_reason),
                    category="light",
                )
        if "produce_flame" in granted:
            if "produce_flame" in caster.conditions:
                add(
                    key=f"w4:produce_flame:dismiss:{hero_id}",
                    label=f"Extinguish Produce Flame — {caster.name}",
                    hero=hero_id, spell="produce_flame", mode="dismiss",
                    reason=base_reason, category="light",
                )
            else:
                add(
                    key=f"w4:produce_flame:cantrip:{hero_id}",
                    label=f"Cast Produce Flame — {caster.name} (10 min)",
                    hero=hero_id, spell="produce_flame", mode="cantrip",
                    reason=base_reason, category="light",
                )
        for fire_cantrip in ("prestidigitation", "druidcraft", "elementalism"):
            if fire_cantrip in granted:
                if _has_unlit_torch(record):
                    add(
                        key=f"w4:{fire_cantrip}:ignite:{hero_id}",
                        label=f"{get_ability(fire_cantrip).label}: Light Torch — {caster.name}",
                        hero=hero_id, spell=fire_cantrip, mode="ignite", target="torch",
                        reason=base_reason or _torch_ignite_reason(record), category="light",
                    )
                elif _has_lit_torch(record) and fire_cantrip in {"prestidigitation", "druidcraft"}:
                    add(
                        key=f"w4:{fire_cantrip}:snuff:{hero_id}",
                        label=f"{get_ability(fire_cantrip).label}: Snuff Torch — {caster.name}",
                        hero=hero_id, spell=fire_cantrip, mode="snuff", target="torch",
                        reason=base_reason, category="light",
                    )

        # ---------------- Detection & Divination (category="utility:divination") ----------------
        def add_slot_and_ritual(spell_id: str, min_level: int, cat: str, *, suffix: str = "", ritual_mins: int = 10, extra_reason: str | None = None):
            lbl = get_ability(spell_id).label
            if spell_id in granted:
                ok_s, s_reason, s_lbl = _slot_status(caster, spell_id, min_level)
                add(
                    key=f"w4:{spell_id}:slot:{hero_id}",
                    label=f"{lbl} — {caster.name} ({s_lbl}{suffix})",
                    hero=hero_id, spell=spell_id, mode="slot",
                    reason=base_reason or extra_reason or (None if ok_s else s_reason),
                    category=cat,
                )
            if _can_ritual(caster, spell_id, record):
                add(
                    key=f"w4:{spell_id}:ritual:{hero_id}",
                    label=f"{lbl} (Ritual, {ritual_mins} min) — {caster.name}{suffix}",
                    hero=hero_id, spell=spell_id, mode="ritual",
                    reason=base_reason or extra_reason,
                    category=cat,
                )

        add_slot_and_ritual("detect_magic", 1, "utility:divination")
        if "detect_evil_and_good" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "detect_evil_and_good", 1)
            add(
                key=f"w4:detect_evil_and_good:slot:{hero_id}",
                label=f"Detect Evil and Good — {caster.name} ({s_lbl})",
                hero=hero_id, spell="detect_evil_and_good", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:divination",
            )
        add_slot_and_ritual("detect_poison_and_disease", 1, "utility:divination")
        if "find_traps" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "find_traps", 2)
            add(
                key=f"w4:find_traps:slot:{hero_id}",
                label=f"Find Traps — {caster.name} ({s_lbl})",
                hero=hero_id, spell="find_traps", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:divination",
            )
        add_slot_and_ritual("identify", 1, "utility:divination", ritual_mins=11)
        add_slot_and_ritual("comprehend_languages", 1, "utility:divination")
        add_slot_and_ritual("augury", 2, "utility:divination", ritual_mins=11)
        if "locate_object" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "locate_object", 2)
            add(
                key=f"w4:locate_object:slot:{hero_id}",
                label=f"Locate Object — {caster.name} ({s_lbl})",
                hero=hero_id, spell="locate_object", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:divination",
            )
        add_slot_and_ritual("locate_animals_or_plants", 2, "utility:divination")

        # ---------------- Locks, Traps & Manipulation (category="utility:locks") ----------------
        if "knock" in granted:
            locked_here = [
                box for box in program.containers
                if box.location == state.location and state.containers[box.id].status == "locked"
            ]
            ok_s, s_reason, s_lbl = _slot_status(caster, "knock", 2)
            for box in locked_here:
                box_name = session._text(box.name).text
                noise = box.force.noise if getattr(box, "force", None) else None
                confirm_text = None
                if noise and state.encounters.get(noise.encounter) == "unresolved":
                    enc = next((e for e in program.encounters if e.id == noise.encounter), None)
                    enc_loc_obj = session.locations.get(enc.location) if enc is not None else None
                    enc_loc = session._text(enc_loc_obj.name).text if enc_loc_obj is not None else None
                    where = f" in {enc_loc}" if enc_loc else " nearby"
                    confirm_text = (
                        f"Knock unlocks {box_name} in one Action from 60 ft (bypassing touch lock traps), "
                        f"but creates a loud knock audible up to 300 feet away. "
                        f"Hostile creatures{where} will hear it and come."
                    )
                light_reason = (
                    "Light is required to target this locked container."
                    if box.requires_light and not services.has_light(state, 1)
                    else None
                )
                add(
                    key=f"w4:knock:slot:{hero_id}:{box.id}",
                    label=f"Knock: Unlock {box_name} — {caster.name} ({s_lbl}, 60 ft)",
                    hero=hero_id, spell="knock", mode="slot", target=box.id,
                    reason=base_reason or light_reason or (None if ok_s else s_reason),
                    category="utility:locks",
                    confirmation=confirm_text,
                )
        if "mage_hand" in granted:
            add(
                key=f"w4:mage_hand:cantrip:{hero_id}",
                label=f"Mage Hand — {caster.name} (30 ft, 1 min)",
                hero=hero_id, spell="mage_hand", mode="cantrip",
                reason=base_reason, category="utility:locks",
            )
        if caster.timed_conditions.get("unseen_servant_explore", 0) > 0:
            mins = max(1, (caster.timed_conditions["unseen_servant_explore"] + 9) // 10)
            add(
                key=f"w4:unseen_servant:dismiss:{hero_id}",
                label=f"Dismiss Unseen Servant — {caster.name} ({mins} min left)",
                hero=hero_id, spell="unseen_servant", mode="dismiss",
                reason=base_reason, category="utility:locks",
            )
        else:
            add_slot_and_ritual("unseen_servant", 1, "utility:locks")

        # ---------------- Survival, Rest & Summons (category="utility:survival") ----------------
        if "goodberry" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "goodberry", 1)
            add(
                key=f"w4:goodberry:slot:{hero_id}",
                label=f"Goodberry — {caster.name} ({s_lbl}, 10 berries)",
                hero=hero_id, spell="goodberry", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:survival",
            )
        if "prayer_of_healing" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "prayer_of_healing", 2)
            poh_reason = (
                "Clear hostiles in this room before casting Prayer of Healing."
                if here_unresolved
                else (
                    "All party members already benefitted from Prayer of Healing since their last Long Rest."
                    if not any(
                        not u.dead and u.hp > 0 and not u.feature_uses.get("prayer_of_healing_rested")
                        for u in state.party.units.values()
                    )
                    else None
                )
            )
            add(
                key=f"w4:prayer_of_healing:slot:{hero_id}",
                label=f"Prayer of Healing — {caster.name} ({s_lbl}, 10 min, Short Rest + 2d8)",
                hero=hero_id, spell="prayer_of_healing", mode="slot",
                reason=base_reason or poh_reason or (None if ok_s else s_reason),
                category="utility:survival",
            )
        add_slot_and_ritual("floating_disk", 1, "utility:survival", suffix=", +500 lb")
        if "rope_trick" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "rope_trick", 2)
            rt_reason = "Clear hostiles here before opening a Rope Trick shelter." if here_unresolved else None
            add(
                key=f"w4:rope_trick:slot:{hero_id}",
                label=f"Rope Trick — {caster.name} ({s_lbl}, 1-hr Short Rest shelter)",
                hero=hero_id, spell="rope_trick", mode="slot",
                reason=base_reason or rt_reason or (None if ok_s else s_reason),
                category="utility:survival",
            )
        hut_reason = "Clear hostiles here before raising a Tiny Hut." if here_unresolved else None
        add_slot_and_ritual("tiny_hut", 3, "utility:survival", suffix=", 8-hr shelter", ritual_mins=11, extra_reason=hut_reason)

        # Familiar / Wild Companion / Find Steed
        fstate = caster.familiar_state or {}
        if fstate.get("active"):
            if fstate.get("dismissed"):
                add(
                    key=f"w4:find_familiar:reappear:{hero_id}",
                    label=f"Call Familiar Back — {caster.name}",
                    hero=hero_id, spell="find_familiar", mode="reappear",
                    reason=base_reason, icon="find_familiar", category="utility:survival",
                )
            else:
                add(
                    key=f"w4:find_familiar:dismiss:{hero_id}",
                    label=f"Dismiss Familiar to Pocket — {caster.name}",
                    hero=hero_id, spell="find_familiar", mode="dismiss",
                    reason=base_reason, icon="find_familiar", category="utility:survival",
                )
        if "find_familiar" in granted or _can_ritual(caster, "find_familiar", record):
            gold_reason = (
                None if state.party.currency_gp >= FIND_FAMILIAR_INCENSE_GP
                else f"Requires {FIND_FAMILIAR_INCENSE_GP} gp of burning incense."
            )
            if "find_familiar" in granted:
                ok_s, s_reason, s_lbl = _slot_status(caster, "find_familiar", 1)
                add(
                    key=f"w4:find_familiar:slot:{hero_id}",
                    label=f"Find Familiar (Owl) — {caster.name} ({s_lbl}, {FIND_FAMILIAR_INCENSE_GP} gp)",
                    hero=hero_id, spell="find_familiar", mode="slot", target="fey",
                    reason=base_reason or gold_reason or (None if ok_s else s_reason),
                    category="utility:survival",
                )
            if _can_ritual(caster, "find_familiar", record):
                add(
                    key=f"w4:find_familiar:ritual:{hero_id}",
                    label=f"Find Familiar (Ritual, 70 min, {FIND_FAMILIAR_INCENSE_GP} gp) — {caster.name}",
                    hero=hero_id, spell="find_familiar", mode="ritual", target="fey",
                    reason=base_reason or gold_reason,
                    category="utility:survival",
                )
        if "wild_companion" in granted:
            ws_left = caster.feature_uses.get("wild_shape", 0)
            add(
                key=f"w4:wild_companion:wild_shape:{hero_id}",
                label=f"Wild Companion (Fey Owl, Wild Shape) — {caster.name}",
                hero=hero_id, spell="wild_companion", mode="wild_shape",
                reason=base_reason or (None if ws_left > 0 else "No Wild Shape uses remaining."),
                icon="find_familiar", category="utility:survival",
            )
        if "find_steed" in granted:
            free_steed = caster.feature_uses.get("find_steed_free", 0) > 0
            ok_s, s_reason, s_lbl = _slot_status(caster, "find_steed", 2)
            cost_lbl = "Faithful Steed free use" if free_steed else s_lbl
            add(
                key=f"w4:find_steed:slot:{hero_id}",
                label=f"Find Steed (Otherworldly Steed) — {caster.name} ({cost_lbl})",
                hero=hero_id, spell="find_steed", mode="slot", target="celestial",
                reason=base_reason or (None if (free_steed or ok_s) else s_reason),
                category="utility:survival",
            )

        # Gentle Repose on dead heroes
        if "gentle_repose" in granted or _can_ritual(caster, "gentle_repose", record):
            for tid, body in state.party.units.items():
                if body.dead and not is_gentle_repose_active(body):
                    if "gentle_repose" in granted:
                        ok_s, s_reason, s_lbl = _slot_status(caster, "gentle_repose", 2)
                        add(
                            key=f"w4:gentle_repose:slot:{hero_id}:{tid}",
                            label=f"Gentle Repose on {names[tid]} — {caster.name} ({s_lbl})",
                            hero=hero_id, spell="gentle_repose", mode="slot", target=tid,
                            reason=base_reason or (None if ok_s else s_reason),
                            category="utility:survival",
                        )
                    if _can_ritual(caster, "gentle_repose", record):
                        add(
                            key=f"w4:gentle_repose:ritual:{hero_id}:{tid}",
                            label=f"Gentle Repose (Ritual) on {names[tid]} — {caster.name}",
                            hero=hero_id, spell="gentle_repose", mode="ritual", target=tid,
                            reason=base_reason, category="utility:survival",
                        )

        if "mending" in granted:
            add(
                key=f"w4:mending:cantrip:{hero_id}",
                label=f"Mending — {caster.name} (1 min)",
                hero=hero_id, spell="mending", mode="cantrip",
                reason=base_reason, category="utility:survival",
            )
        add_slot_and_ritual("purify_food_and_drink", 1, "utility:survival")
        if "create_or_destroy_water" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "create_or_destroy_water", 1)
            add(
                key=f"w4:create_or_destroy_water:slot:{hero_id}",
                label=f"Create or Destroy Water — {caster.name} ({s_lbl})",
                hero=hero_id, spell="create_or_destroy_water", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:survival",
            )
        if "create_food_and_water" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "create_food_and_water", 3)
            add(
                key=f"w4:create_food_and_water:slot:{hero_id}",
                label=f"Create Food and Water — {caster.name} ({s_lbl})",
                hero=hero_id, spell="create_food_and_water", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:survival",
            )
        if "druidcraft" in granted:
            add(
                key=f"w4:druidcraft:weather:{hero_id}",
                label=f"Druidcraft: Predict Weather — {caster.name}",
                hero=hero_id, spell="druidcraft", mode="weather",
                reason=base_reason, category="utility:survival",
            )
        if "prestidigitation" in granted:
            add(
                key=f"w4:prestidigitation:trick:{hero_id}",
                label=f"Prestidigitation — {caster.name}",
                hero=hero_id, spell="prestidigitation", mode="trick",
                reason=base_reason, category="utility:survival",
            )

        # ---------------- Restoration & Healing (category="utility:restoration") ----------------
        if "lesser_restoration" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "lesser_restoration", 2)
            for tid, target_unit in state.party.units.items():
                if not target_unit.dead and any(cnd in target_unit.conditions for cnd in _LESSER_RESTORATION_CONDITIONS):
                    conds = ", ".join(cnd.title() for cnd in _LESSER_RESTORATION_CONDITIONS if cnd in target_unit.conditions)
                    add(
                        key=f"w4:lesser_restoration:slot:{hero_id}:{tid}",
                        label=f"Lesser Restoration ({conds}) on {names[tid]} — {caster.name} ({s_lbl})",
                        hero=hero_id, spell="lesser_restoration", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:restoration",
                    )
        if "remove_curse" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "remove_curse", 3)
            for tid, target_unit in state.party.units.items():
                if not target_unit.dead and has_active_curse(target_unit):
                    add(
                        key=f"w4:remove_curse:slot:{hero_id}:{tid}",
                        label=f"Remove Curse on {names[tid]} — {caster.name} ({s_lbl})",
                        hero=hero_id, spell="remove_curse", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:restoration",
                    )
        if "greater_restoration" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "greater_restoration", 5)
            gold_reason = (
                None if state.party.currency_gp >= GREATER_RESTORATION_COST_GP
                else f"Requires {GREATER_RESTORATION_COST_GP} gp of diamond dust."
            )
            for tid, target_unit in state.party.units.items():
                needs_gr = (
                    not target_unit.dead
                    and (
                        target_unit.hp_max_reduction > 0
                        or target_unit.feature_uses.get("exhaustion", 0) > 0
                        or "exhaustion" in target_unit.conditions
                        or has_active_curse(target_unit)
                        or bool({"charmed", "petrified"} & set(target_unit.conditions))
                        or any(e.get("spell") == "contact_other_plane" for e in target_unit.status_sources)
                        or (
                            isinstance(target_unit.spell_modifiers.get("ability_reductions"), dict)
                            and bool(target_unit.spell_modifiers["ability_reductions"])
                        )
                    )
                )
                if needs_gr:
                    add(
                        key=f"w4:greater_restoration:slot:{hero_id}:{tid}",
                        label=f"Greater Restoration on {names[tid]} — {caster.name} ({s_lbl}, {GREATER_RESTORATION_COST_GP} gp)",
                        hero=hero_id, spell="greater_restoration", mode="slot", target=tid,
                        reason=base_reason or gold_reason or (None if ok_s else s_reason),
                        category="utility:restoration",
                    )
        if "mass_cure_wounds" in granted:
            if any(not u.dead and u.hp < u.hp_max for u in state.party.units.values()):
                ok_s, s_reason, s_lbl = _slot_status(caster, "mass_cure_wounds", 5)
                add(
                    key=f"w4:mass_cure_wounds:slot:{hero_id}",
                    label=f"Mass Cure Wounds (Party) — {caster.name} ({s_lbl})",
                    hero=hero_id, spell="mass_cure_wounds", mode="slot",
                    reason=base_reason or (None if ok_s else s_reason),
                    category="utility:restoration",
                )
        if "heal" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "heal", 6)
            for tid, target_unit in state.party.units.items():
                if not target_unit.dead and (
                    target_unit.hp < target_unit.hp_max
                    or "blinded" in target_unit.conditions
                    or "deafened" in target_unit.conditions
                    or "poisoned" in target_unit.conditions
                ):
                    add(
                        key=f"w4:heal:slot:{hero_id}:{tid}",
                        label=f"Heal (+70 HP) on {names[tid]} — {caster.name} ({s_lbl})",
                        hero=hero_id, spell="heal", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:restoration",
                    )
        if "raise_dead" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "raise_dead", 5)
            gold_reason = (
                None if state.party.currency_gp >= RAISE_DEAD_COST_GP
                else f"Requires a {RAISE_DEAD_COST_GP} gp diamond (consumed)."
            )
            for tid, body in state.party.units.items():
                if body.dead:
                    add(
                        key=f"w4:raise_dead:slot:{hero_id}:{tid}",
                        label=f"Raise Dead on {names[tid]} — {caster.name} ({s_lbl}, {RAISE_DEAD_COST_GP} gp, 1 hr)",
                        hero=hero_id, spell="raise_dead", mode="slot", target=tid,
                        reason=base_reason or gold_reason or (None if ok_s else s_reason),
                        category="utility:restoration",
                    )

        # ---------------- Buffs, Wards & Social (category="utility:buffs") ----------------
        if "aid" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "aid", 2)
            add(
                key=f"w4:aid:slot:{hero_id}",
                label=f"Aid (Up to 3 allies, +HP/Max HP) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="aid", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "mage_armor" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "mage_armor", 1)
            for tid, target_unit in state.party.units.items():
                trec = state.party.records[tid]
                if not target_unit.dead and trec.equipped.armor is None and "mage_armor" not in target_unit.conditions:
                    whom = "(self)" if tid == hero_id else f"on {names[tid]}"
                    add(
                        key=f"w4:mage_armor:slot:{hero_id}:{tid}",
                        label=f"Mage Armor {whom} — {caster.name} ({s_lbl}, 8 hr)",
                        hero=hero_id, spell="mage_armor", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:buffs",
                    )
        if "false_life" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "false_life", 1)
            add(
                key=f"w4:false_life:slot:{hero_id}",
                label=f"False Life (2d4+4 Temp HP) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="false_life", mode="slot", target=hero_id,
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "longstrider" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "longstrider", 1)
            add(
                key=f"w4:longstrider:slot:{hero_id}:{hero_id}",
                label=f"Longstrider (+10 ft Speed, 1 hr) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="longstrider", mode="slot", target=hero_id,
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "darkvision" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "darkvision", 2)
            for tid, target_unit in state.party.units.items():
                if not target_unit.dead and target_unit.darkvision_feet < 150:
                    whom = "(self)" if tid == hero_id else f"on {names[tid]}"
                    add(
                        key=f"w4:darkvision:slot:{hero_id}:{tid}",
                        label=f"Darkvision (150 ft, 8 hr) {whom} — {caster.name} ({s_lbl})",
                        hero=hero_id, spell="darkvision", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:buffs",
                    )
        if "protection_from_poison" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "protection_from_poison", 2)
            for tid, target_unit in state.party.units.items():
                if not target_unit.dead and "protection_from_poison" not in target_unit.conditions:
                    whom = "(self)" if tid == hero_id else f"on {names[tid]}"
                    add(
                        key=f"w4:protection_from_poison:slot:{hero_id}:{tid}",
                        label=f"Protection from Poison {whom} — {caster.name} ({s_lbl}, 1 hr)",
                        hero=hero_id, spell="protection_from_poison", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:buffs",
                    )
        if "death_ward" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "death_ward", 4)
            for tid, target_unit in state.party.units.items():
                if not target_unit.dead and "death_ward" not in target_unit.conditions:
                    whom = "(self)" if tid == hero_id else f"on {names[tid]}"
                    add(
                        key=f"w4:death_ward:slot:{hero_id}:{tid}",
                        label=f"Death Ward {whom} — {caster.name} ({s_lbl}, 8 hr)",
                        hero=hero_id, spell="death_ward", mode="slot", target=tid,
                        reason=base_reason or (None if ok_s else s_reason),
                        category="utility:buffs",
                    )
        if "freedom_of_movement" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "freedom_of_movement", 4)
            add(
                key=f"w4:freedom_of_movement:slot:{hero_id}:{hero_id}",
                label=f"Freedom of Movement — {caster.name} ({s_lbl}, 1 hr)",
                hero=hero_id, spell="freedom_of_movement", mode="slot", target=hero_id,
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "heroes_feast" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "heroes_feast", 6)
            gold_reason = (
                None if state.party.currency_gp >= HEROES_FEAST_COST_GP
                else f"Requires a {HEROES_FEAST_COST_GP} gp gem-encrusted bowl (consumed)."
            )
            add(
                key=f"w4:heroes_feast:slot:{hero_id}",
                label=f"Heroes' Feast (Party, 10 min, {HEROES_FEAST_COST_GP} gp) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="heroes_feast", mode="slot",
                reason=base_reason or gold_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        add_slot_and_ritual("water_breathing", 3, "utility:buffs")
        add_slot_and_ritual("water_walk", 3, "utility:buffs")
        if "tongues" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "tongues", 3)
            add(
                key=f"w4:tongues:slot:{hero_id}",
                label=f"Tongues — {caster.name} ({s_lbl}, 1 hr)",
                hero=hero_id, spell="tongues", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "nondetection" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "nondetection", 3)
            gold_reason = (
                None if state.party.currency_gp >= NONDETECTION_COST_GP
                else f"Requires {NONDETECTION_COST_GP} gp of diamond dust (consumed)."
            )
            add(
                key=f"w4:nondetection:slot:{hero_id}",
                label=f"Nondetection — {caster.name} ({s_lbl}, {NONDETECTION_COST_GP} gp, 8 hr)",
                hero=hero_id, spell="nondetection", mode="slot",
                reason=base_reason or gold_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "true_seeing" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "true_seeing", 6)
            gold_reason = (
                None if state.party.currency_gp >= TRUE_SEEING_COST_GP
                else f"Requires {TRUE_SEEING_COST_GP} gp of mushroom powder (consumed)."
            )
            add(
                key=f"w4:true_seeing:slot:{hero_id}",
                label=f"True Seeing — {caster.name} ({s_lbl}, {TRUE_SEEING_COST_GP} gp, 1 hr)",
                hero=hero_id, spell="true_seeing", mode="slot",
                reason=base_reason or gold_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "guidance" in granted:
            add(
                key=f"w4:guidance:cantrip:{hero_id}",
                label=f"Guidance (+1d4 next ability check) — {caster.name}",
                hero=hero_id, spell="guidance", mode="cantrip", target=hero_id,
                reason=base_reason, category="utility:buffs",
            )
        if "enhance_ability" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "enhance_ability", 2)
            add(
                key=f"w4:enhance_ability:slot:{hero_id}",
                label=f"Enhance Ability (Advantage on ability checks, 1 hr) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="enhance_ability", mode="slot", target=hero_id,
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "pass_without_trace" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "pass_without_trace", 2)
            add(
                key=f"w4:pass_without_trace:slot:{hero_id}",
                label=f"Pass without Trace (Party +10 Stealth, 1 hr) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="pass_without_trace", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "thaumaturgy" in granted:
            add(
                key=f"w4:thaumaturgy:cantrip:{hero_id}",
                label=f"Thaumaturgy — {caster.name}",
                hero=hero_id, spell="thaumaturgy", mode="cantrip",
                reason=base_reason, category="utility:buffs",
            )
        add_slot_and_ritual("speak_with_animals", 1, "utility:buffs")
        if "disguise_self" in granted:
            if "disguise_self" in caster.conditions:
                add(
                    key=f"w4:disguise_self:dismiss:{hero_id}",
                    label=f"Dismiss Disguise Self — {caster.name}",
                    hero=hero_id, spell="disguise_self", mode="dismiss",
                    reason=base_reason, category="utility:buffs",
                )
            else:
                ok_s, s_reason, s_lbl = _slot_status(caster, "disguise_self", 1)
                add(
                    key=f"w4:disguise_self:slot:{hero_id}",
                    label=f"Disguise Self (1 hr) — {caster.name} ({s_lbl})",
                    hero=hero_id, spell="disguise_self", mode="slot",
                    reason=base_reason or (None if ok_s else s_reason),
                    category="utility:buffs",
                )
        if "alter_self" in granted:
            if "alter_self" in caster.conditions:
                add(
                    key=f"w4:alter_self:dismiss:{hero_id}",
                    label=f"Dismiss Alter Self — {caster.name}",
                    hero=hero_id, spell="alter_self", mode="dismiss",
                    reason=base_reason, category="utility:buffs",
                )
            else:
                ok_s, s_reason, s_lbl = _slot_status(caster, "alter_self", 2)
                add(
                    key=f"w4:alter_self:slot:{hero_id}",
                    label=f"Alter Self: Change Appearance (1 hr, Conc.) — {caster.name} ({s_lbl})",
                    hero=hero_id, spell="alter_self", mode="slot",
                    reason=base_reason or (None if ok_s else s_reason),
                    category="utility:buffs",
                )
        add_slot_and_ritual("alarm", 1, "utility:buffs", suffix=", 8 hr ward", ritual_mins=11)
        if "arcane_lock" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "arcane_lock", 2)
            gold_reason = (
                None if state.party.currency_gp >= ARCANE_LOCK_COST_GP
                else f"Requires {ARCANE_LOCK_COST_GP} gp of gold dust (consumed)."
            )
            add(
                key=f"w4:arcane_lock:slot:{hero_id}",
                label=f"Arcane Lock ({ARCANE_LOCK_COST_GP} gp) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="arcane_lock", mode="slot",
                reason=base_reason or gold_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        if "arcanists_magic_aura" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "arcanists_magic_aura", 2)
            add(
                key=f"w4:arcanists_magic_aura:slot:{hero_id}",
                label=f"Arcanist's Magic Aura (24 hr) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="arcanists_magic_aura", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )
        for cantrip_id in ("minor_illusion", "message"):
            if cantrip_id in granted:
                add(
                    key=f"w4:{cantrip_id}:cantrip:{hero_id}",
                    label=f"{get_ability(cantrip_id).label} — {caster.name}",
                    hero=hero_id, spell=cantrip_id, mode="cantrip",
                    reason=base_reason, category="utility:buffs",
                )
        if "silent_image" in granted:
            ok_s, s_reason, s_lbl = _slot_status(caster, "silent_image", 1)
            add(
                key=f"w4:silent_image:slot:{hero_id}",
                label=f"Silent Image (10 min, Conc.) — {caster.name} ({s_lbl})",
                hero=hero_id, spell="silent_image", mode="slot",
                reason=base_reason or (None if ok_s else s_reason),
                category="utility:buffs",
            )

    from adventure import district_w5_spells
    if regional_only:
        rows = [row for row in rows if is_regional_utility_spell(row["spell"], row["mode"])]
        rows.extend(district_w5_spells.options(session, state, only_spells=frozenset({"aura_of_life"})))
    else:
        rows.extend(district_w5_spells.options(session, state))
    return rows


# ------------------------------------------------------------------
# Authoritative transaction execution
# ------------------------------------------------------------------


def _require_spell(caster: Unit, record, spell: str, mode: str) -> None:
    granted = set(granted_ability_ids_for(caster))
    if mode == "ritual":
        if not _can_ritual(caster, spell, record):
            raise ValueError(f"{caster.name} cannot cast {get_ability(spell).label} as a Ritual.")
        return
    if spell not in granted:
        raise ValueError(f"{caster.name} does not have {get_ability(spell).label} ready.")


def _pay_or_cast_slot_ritual(caster: Unit, record, spell: str, mode: str, min_level: int, base_rounds: int = 1) -> tuple[int, int, str]:
    """Validate & spend slot or ritual time. Returns (effective_slot, elapsed_rounds, cost_note)."""
    if mode == "ritual":
        _require_spell(caster, record, spell, "ritual")
        return min_level, base_rounds + RITUAL_EXTRA_ROUNDS, f"{(base_rounds + RITUAL_EXTRA_ROUNDS) // 10}-minute Ritual"
    if mode == "slot":
        _require_spell(caster, record, spell, "slot")
        rank, note = _spend_slot(caster, spell, min_level)
        return rank, base_rounds, note
    raise ValueError("Unsupported casting mode.")


def cast(
    session,
    work,
    hero_id: str,
    spell: str,
    mode: str = "slot",
    target: str | None = None,
    confirmed: bool = False,
) -> str:
    """Execute one W4/W5 exploration utility/ritual spell atomically on `work`."""
    from adventure.district import IntentError

    state: State = work.state
    program = session.program
    rng = work.rng
    in_region = bool(hasattr(session, "active_regional_arc") and session.active_regional_arc() != "none")
    active_location = (
        session.active_regional_location()
        if in_region and hasattr(session, "active_regional_location")
        else None
    ) or state.location
    here_unresolved = False if in_region else _has_unresolved_encounter_here(state, program)

    if state.mode != "explore":
        raise IntentError("utility_spell_requires_exploration")
    if hero_id not in state.party.units or hero_id not in state.party.records:
        raise IntentError("Choose a hero in this party.")

    caster = state.party.units[hero_id]
    record = state.party.records[hero_id]

    # Special case: eating a conjured Goodberry does not require spellcasting eligibility.
    if spell == "goodberry" and mode == "eat":
        recipient_id = target or hero_id
        if recipient_id not in state.party.units:
            raise IntentError("Choose a hero in this party.")
        recipient = state.party.units[recipient_id]
        if not services.eligible(state, recipient_id) or recipient.dead:
            raise IntentError(f"{recipient.name} cannot eat a Goodberry right now.")
        if recipient.hp >= recipient.hp_max:
            raise IntentError(f"{recipient.name} is already at full Hit Points.")
        if "healing_blocked" in recipient.conditions:
            raise IntentError("Chill Touch prevents regaining Hit Points.")
        holder = next(
            (
                u for u in state.party.units.values()
                if isinstance(u.spell_modifiers.get("goodberries"), dict)
                and int(u.spell_modifiers["goodberries"].get("expires_round", 0)) > state.elapsed_rounds
                and int(u.spell_modifiers["goodberries"].get("count", 0)) > 0
            ),
            None,
        )
        if holder is None:
            raise IntentError("The party has no fresh Goodberries remaining.")
        berries = holder.spell_modifiers["goodberries"]
        berries["count"] = int(berries["count"]) - 1
        left = berries["count"]
        if left <= 0:
            holder.spell_modifiers.pop("goodberries", None)
        recipient.hp = min(recipient.hp_max, recipient.hp + 1)
        services._sync_hp(state)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{recipient.name} eats a Goodberry and regains 1 Hit Point ({recipient.hp}/{recipient.hp_max} HP; {left} left)."

    # Bridged Level 4–6 exploration spells (TKT-145): checked before `_caster_reason`
    # so soul-in-vessel (Magic Jar), trance controls (Dream), and portal/cloud follow-ups
    # enforce each spell's own exact SRD 5.2 eligibility rules.
    from adventure import district_w5_spells
    if mode == "w5" or spell in district_w5_spells.BRIDGED_ALL_HIGH_SPELLS:
        return district_w5_spells.cast(
            session,
            work,
            hero_id,
            spell,
            mode=mode,
            target=target,
            confirmed=confirmed,
        )

    failure = _caster_reason(state, hero_id)
    if failure:
        raise IntentError(failure)

    # ---------------- Magical Light & Fire Cantrips ----------------
    if spell == "light":
        if mode == "dismiss":
            if not is_light_active(caster):
                raise IntentError("Light is not active on this hero.")
            remove_status(caster, spell="light", source=caster.id)
            return f"{caster.name} dismisses Light."
        _require_spell(caster, record, "light", "cantrip")
        _apply_status(state, caster, caster, "light", ["light"], rounds=ONE_HOUR_ROUNDS)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Light (20-ft Bright / 20-ft Dim Light, 1 hour, hands free)."

    if spell == "dancing_lights":
        if mode == "dismiss":
            if not is_dancing_lights_active(caster):
                raise IntentError("Dancing Lights is not active.")
            if caster.concentrating_ability == "dancing_lights":
                _end_concentration(state, caster)
            remove_status(caster, spell="dancing_lights", source=caster.id)
            return f"{caster.name} dismisses Dancing Lights."
        _require_spell(caster, record, "dancing_lights", "cantrip")
        _apply_status(state, caster, caster, "dancing_lights", ["dancing_lights"], rounds=ONE_MINUTE_ROUNDS, concentration=True)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Dancing Lights (Dim Light, Concentration up to 1 minute)."

    if spell == "continual_flame":
        if mode in {"cover", "uncover"}:
            if not is_continual_flame_active(caster):
                raise IntentError("Continual Flame is not active on this hero.")
            covered = mode == "cover"
            _apply_status(
                state, caster, caster, "continual_flame",
                ["continual_flame_covered"] if covered else ["continual_flame"],
                rounds=0, slot=2, permanent=True, covered=covered,
            )
            return (
                f"{caster.name} covers the Continual Flame, hiding its light."
                if covered
                else f"{caster.name} uncovers the Continual Flame; steady torchlight fills the room."
            )
        _require_spell(caster, record, "continual_flame", "slot")
        if state.party.currency_gp < CONTINUAL_FLAME_COST_GP:
            raise IntentError(f"Continual Flame requires {CONTINUAL_FLAME_COST_GP} gp of ruby dust (consumed).")
        rank, note = _spend_slot(caster, "continual_flame", 2)
        devices.pay(state, CONTINUAL_FLAME_COST_GP)
        _apply_status(
            state, caster, caster, "continual_flame", ["continual_flame"],
            rounds=0, slot=rank, permanent=True, covered=False,
        )
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Continual Flame ({note}, {CONTINUAL_FLAME_COST_GP} gp ruby dust consumed): permanent, heatless light."

    if spell == "daylight":
        if mode == "dismiss":
            if not _is_daylight_active(caster):
                raise IntentError("Daylight is not active.")
            remove_status(caster, spell="daylight", source=caster.id)
            return f"{caster.name} dismisses Daylight."
        _require_spell(caster, record, "daylight", "slot")
        rank, note = _spend_slot(caster, "daylight", 3)
        _apply_status(state, caster, caster, "daylight", ["daylight"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Daylight ({note}): 60-ft Bright Light and 60-ft Dim Light for 1 hour."

    if spell == "produce_flame":
        if mode == "dismiss":
            if "produce_flame" not in caster.conditions:
                raise IntentError("Produce Flame is not active.")
            caster.conditions = [cnd for cnd in caster.conditions if cnd != "produce_flame"]
            caster.timed_conditions.pop("produce_flame", None)
            return f"{caster.name} lets the flickering Produce Flame vanish."
        _require_spell(caster, record, "produce_flame", "cantrip")
        if "produce_flame" not in caster.conditions:
            caster.conditions.append("produce_flame")
        caster.timed_conditions["produce_flame"] = TEN_MINUTES_ROUNDS
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} conjures a harmless Produce Flame (20-ft Bright / 20-ft Dim Light, 10 minutes)."

    if spell in {"prestidigitation", "druidcraft", "elementalism"} and mode in {"ignite", "snuff"}:
        _require_spell(caster, record, spell, "cantrip")
        if mode == "ignite":
            if not _has_unlit_torch(record):
                raise IntentError(f"{caster.name} carries no unlit Torch to ignite.")
            reason = _torch_ignite_reason(record)
            if reason:
                raise IntentError(reason)
            fuel = record.light_state.setdefault("fuel", {})
            if fuel.get("torch", 0) <= 0:
                fuel["torch"] = FUEL_ROUNDS["torch"]
            record.light_state["lit"] = "torch"
            caster.carried_light = projection(record)
            services.elapse(state, 1, rng, program=program, work=work)
            return f"{caster.name} uses {get_ability(spell).label} to ignite a Torch instantly."
        if not _has_lit_torch(record):
            raise IntentError(f"{caster.name} has no lit Torch to snuff.")
        record.light_state.pop("lit", None)
        caster.carried_light = projection(record)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} uses {get_ability(spell).label} to snuff the Torch."

    # ---------------- Detection & Divination ----------------
    if spell == "detect_magic":
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, "detect_magic", mode, 1, 1)
        _apply_status(state, caster, caster, "detect_magic", ["detect_magic"], rounds=TEN_MINUTES_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, rounds, rng, program=program, work=work)
        findings: list[str] = []
        # Check magical traps here (e.g. Fire-Casting Statue -> Evocation).
        for trap in program.traps:
            if not devices.trap_accessible(program, trap, state.location):
                continue
            if state.traps[trap.id].status == "armed":
                tname = session._text(trap.name).text if getattr(trap, "name", None) else trap.id
                if "fire" in tname.lower() or getattr(trap.damage, "damage_type", "") == "fire":
                    findings.append(f"{tname} (Evocation aura)")
        # Check magic items on party or in open containers here.
        for hero_key, hrec in state.party.records.items():
            for st in hrec.stash:
                aura = item_magic_aura(st.id)
                if aura:
                    findings.append(f"{hrec.name}'s {aura[0]} ({aura[1]})")
            u = state.party.units[hero_key]
            for eff in u.status_sources:
                sp = eff.get("spell")
                if sp and sp != "detect_magic":
                    sch = spell_school(sp)
                    if sch:
                        findings.append(f"{u.name}: {sp.replace('_', ' ').title()} ({sch})")
        for box in program.containers:
            if box.location == state.location and state.containers[box.id].status == "open" and not state.containers[box.id].taken:
                for it in box.contents.items:
                    aura = item_magic_aura(it)
                    if aura:
                        findings.append(f"{session._text(box.name).text}: {aura[0]} ({aura[1]})")
        detail = "; ".join(dict.fromkeys(findings)) if findings else "no magical auras within 30 feet"
        return f"{caster.name} casts Detect Magic ({note}): {detail}."

    if spell == "detect_evil_and_good":
        _require_spell(caster, record, "detect_evil_and_good", "slot")
        rank, note = _spend_slot(caster, "detect_evil_and_good", 1)
        _apply_status(state, caster, caster, "detect_evil_and_good", ["detect_evil_and_good"], rounds=TEN_MINUTES_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        nearby = {state.location} | _adjacent_locations(program, state.location)
        sensed: list[str] = []
        for enc in program.encounters:
            if enc.location not in nearby or state.encounters.get(enc.id) != "unresolved":
                continue
            types = sorted({
                _combatant_creature_type(sp).title()
                for sp in enc.combatants
                if state.actor_outcomes.get(sp.actor) == "alive"
                and _combatant_creature_type(sp) in _EVIL_GOOD_TYPES
            })
            if types:
                loc_name = session._text(session.locations[enc.location].name).text
                where = "here" if enc.location == state.location else f"beyond this room ({loc_name})"
                sensed.append(f"{'/'.join(types)} {where}")
        detail = "; ".join(sensed) if sensed else "no Aberrations, Celestials, Elementals, Fey, Fiends, or Undead within 30 feet"
        return f"{caster.name} casts Detect Evil and Good ({note}): {detail}."

    if spell == "detect_poison_and_disease":
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, "detect_poison_and_disease", mode, 1, 1)
        _apply_status(state, caster, caster, "detect_poison_and_disease", ["detect_poison_and_disease"], rounds=TEN_MINUTES_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, rounds, rng, program=program, work=work)
        sensed: list[str] = []
        for trap in program.traps:
            if not devices.trap_accessible(program, trap, state.location) or state.traps[trap.id].status != "armed":
                continue
            dmg_type = getattr(trap.damage, "damage_type", "")
            cond = getattr(getattr(trap, "condition", None), "condition", "")
            if dmg_type == "poison" or cond == "poisoned":
                tname = session._text(trap.name).text if getattr(trap, "name", None) else trap.id.split(".")[-1].replace("_", " ").title()
                sensed.append(f"venomous poison on a nearby mechanism ({tname})")
        for u in state.party.units.values():
            if not u.dead and "poisoned" in u.conditions:
                sensed.append(f"{u.name} is afflicted with poison")
        detail = "; ".join(sensed) if sensed else "no poison, venomous creatures, or magical diseases within 30 feet"
        return f"{caster.name} casts Detect Poison and Disease ({note}): {detail}."

    if spell == "find_traps":
        _require_spell(caster, record, "find_traps", "slot")
        _, note = _spend_slot(caster, "find_traps", 2)
        services.elapse(state, 1, rng, program=program, work=work)
        natures: list[str] = []
        for trap in program.traps:
            if not devices.trap_accessible(program, trap, state.location) or state.traps[trap.id].status != "armed":
                continue
            dmg = getattr(trap.damage, "damage_type", "physical")
            cond = getattr(getattr(trap, "condition", None), "condition", None)
            extra = f" and {cond}" if cond else ""
            natures.append(f"a constructed {dmg}{extra} hazard")
        detail = (
            f"senses {len(natures)} armed trap(s) in line of sight ({'; '.join(natures)}) — search to locate and disarm"
            if natures
            else "senses no constructed traps within line of sight"
        )
        return f"{caster.name} casts Find Traps ({note}): {detail}."

    if spell == "identify":
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "identify", mode, 1, ONE_MINUTE_ROUNDS)
        services.elapse(state, rounds, rng, program=program, work=work)
        notes: list[str] = []
        for hrec in state.party.records.values():
            for st in hrec.stash:
                if st.id == "item.potion_healing":
                    notes.append(f"{hrec.name}'s Potion of Healing (restores 2d4+2 HP as a Bonus Action)")
                elif "wand" in st.id:
                    notes.append(f"{hrec.name}'s {st.name} (Evocation magic item)")
        detail = "; ".join(dict.fromkeys(notes)) if notes else "no unidentified magical items or spells in reach"
        return f"{caster.name} casts Identify ({note}): {detail}."

    if spell == "comprehend_languages":
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, "comprehend_languages", mode, 1, 1)
        _apply_status(state, caster, caster, "comprehend_languages", ["comprehend_languages"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts Comprehend Languages ({note}): literal understanding of spoken and written languages for 1 hour."

    if spell == "augury":
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "augury", mode, 2, ONE_MINUTE_ROUNDS)
        prior_casts = int(caster.feature_uses.get("augury_casts", 0))
        caster.feature_uses["augury_casts"] = prior_casts + 1
        services.elapse(state, rounds, rng, program=program, work=work)
        fail_chance = min(100, prior_casts * 25)
        dice = Dice(rng)
        if fail_chance > 0 and dice.d(100) <= fail_chance:
            omen = rng.choice(["Weal", "Woe", "Weal and Woe", "Indifference"])
            return f"{caster.name} casts Augury ({note}): the omen blurs ({fail_chance}% cumulative risk) — {omen}."
        nearby = {state.location} | _adjacent_locations(program, state.location)
        danger = any(
            enc.location in nearby and state.encounters.get(enc.id) == "unresolved"
            for enc in program.encounters
        ) or any(
            devices.trap_accessible(program, tr, state.location) and state.traps[tr.id].status == "armed"
            for tr in program.traps
        )
        gain = any(
            box.location in nearby and not state.containers[box.id].taken
            for box in program.containers
        ) or any(
            ch.location in nearby and not state.caches[ch.id].collected
            for ch in program.caches
        )
        if danger and gain:
            omen = "Weal and Woe (both peril and reward lie within the next 30 minutes)"
        elif danger:
            omen = "Woe (unresolved danger or armed traps lie ahead)"
        elif gain:
            omen = "Weal (unclaimed goods or safe progress lie close at hand)"
        else:
            omen = "Indifference (neither clear fortune nor immediate peril looms nearby)"
        return f"{caster.name} casts Augury ({note}): {omen}."

    if spell == "locate_object":
        _require_spell(caster, record, "locate_object", "slot")
        rank, note = _spend_slot(caster, "locate_object", 2)
        _apply_status(state, caster, caster, "locate_object", ["locate_object"], rounds=TEN_MINUTES_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        hits: list[str] = []
        for src in program.item_sources:
            st = state.sources.get(src.id)
            if st is not None and st.status == "available":
                loc_name = session._text(session.locations[src.location].name).text
                item_name = session._text(session.items[src.item].name).text
                hits.append(f"{item_name} ({'here' if src.location == state.location else loc_name})")
        for box in program.containers:
            if not state.containers[box.id].taken:
                loc_name = session._text(session.locations[box.location].name).text
                hits.append(f"{session._text(box.name).text} ({'here' if box.location == state.location else loc_name})")
        detail = "; ".join(hits[:4]) if hits else "no unclaimed target objects sensed within 1,000 feet"
        return f"{caster.name} casts Locate Object ({note}): {detail}."

    if spell == "locate_animals_or_plants":
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "locate_animals_or_plants", mode, 2, 1)
        services.elapse(state, rounds, rng, program=program, work=work)
        hits: list[str] = []
        for enc in program.encounters:
            if state.encounters.get(enc.id) != "unresolved":
                continue
            names_bp = sorted({
                sp.creature.srd_ref
                for sp in enc.combatants
                if state.actor_outcomes.get(sp.actor) == "alive"
                and isinstance(sp.creature, c.ExactCreature)
                and _combatant_creature_type(sp) in {"beast", "plant"}
            })
            if names_bp:
                loc_name = session._text(session.locations[enc.location].name).text
                hits.append(f"{', '.join(names_bp)} ({'here' if enc.location == state.location else loc_name})")
        detail = "; ".join(hits) if hits else "no wild Beasts or awakened Plants sensed nearby"
        return f"{caster.name} casts Locate Animals or Plants ({note}): {detail}."

    # ---------------- Locks, Traps & Manipulation ----------------
    if spell == "knock":
        _require_spell(caster, record, "knock", "slot")
        if not target:
            raise IntentError("Choose a locked container to unlock with Knock.")
        box = next((b for b in program.containers if b.id == target), None)
        if box is None or box.location != state.location:
            raise IntentError("container_not_here")
        box_state = state.containers[box.id]
        if box_state.status != "locked":
            raise IntentError("container_not_locked")
        if box.requires_light and not services.has_light(state, 1):
            raise IntentError("container_requires_light")
        noise = box.force.noise if getattr(box, "force", None) else None
        triggers_encounter = noise.encounter if (noise and state.encounters.get(noise.encounter) == "unresolved") else None
        if triggers_encounter and confirmed is not True:
            raise IntentError("confirmation_required")
        # Preflight slot & container capacity before mutating anything.
        ok_s, s_reason, _ = _slot_status(caster, "knock", 2)
        if not ok_s:
            raise IntentError(s_reason or "No level 2+ spell slots remaining.")
        if box.contents_policy == "granted_on_open" and devices.receiver(state, program, box, hero_id) is None:
            raise IntentError("no_capacity")
        # Precombat checkpoint BEFORE spending the slot or starting noise combat (matches ForceContainer).
        if triggers_encounter:
            from game_botanical_quiet import current_quiet_geometry_owner
            quiet = current_quiet_geometry_owner(work, program)
            checkpoint_state = (
                quiet.portable_state() if quiet is not None else state.model_copy(deep=True)
            )
            work.checkpoint = (checkpoint_state, rng.getstate())
        _, note = _spend_slot(caster, "knock", 2)
        # Knock unlocks from 60 ft without touching the lock -> LockTrigger needle traps do NOT fire!
        box_state.status = "open"
        box_state.opened_by = "spell"
        devices._grant_on_open(state, program, box, box_state, hero_id)
        services.elapse(state, 1, rng, program=program, work=work)
        box_name = session._text(box.name).text
        trap_note = (
            " (unlocking from 60 ft without triggering its lock mechanism)"
            if box.trap and state.traps[box.trap].status == "armed"
            else ""
        )
        if triggers_encounter and state.mode == "explore":
            session._start_encounter(work, triggers_encounter)
            return f"{caster.name} casts Knock ({note}) on {box_name}{trap_note}. The 300-ft crack draws nearby hostiles!"
        return f"{caster.name} casts Knock ({note}) on {box_name}{trap_note}; the lock springs open with a loud knock."

    if spell == "mage_hand":
        _require_spell(caster, record, "mage_hand", "cantrip")
        if "mage_hand" not in caster.conditions:
            caster.conditions.append("mage_hand")
        caster.timed_conditions["mage_hand"] = ONE_MINUTE_ROUNDS
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} conjures a spectral Mage Hand (30-ft range, up to 10 lb, 1 minute)."

    if spell == "unseen_servant":
        if mode == "dismiss":
            if caster.timed_conditions.get("unseen_servant_explore", 0) <= 0:
                raise IntentError("No active Unseen Servant to dismiss.")
            caster.timed_conditions.pop("unseen_servant_explore", None)
            return f"{caster.name} dismisses their Unseen Servant."
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "unseen_servant", mode, 1, 1)
        caster.timed_conditions["unseen_servant_explore"] = UNSEEN_SERVANT_DURATION_ROUNDS
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} conjures an Unseen Servant ({note}, 1 hour)."

    # ---------------- Survival, Rest & Summons ----------------
    if spell == "goodberry":
        _require_spell(caster, record, "goodberry", "slot")
        _, note = _spend_slot(caster, "goodberry", 1)
        services.elapse(state, 1, rng, program=program, work=work)
        caster.spell_modifiers["goodberries"] = {
            "count": 10,
            "expires_round": state.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS,
        }
        return f"{caster.name} casts Goodberry ({note}), conjuring 10 nourishing berries (24 hours)."

    if spell == "prayer_of_healing":
        from adventure.resources import recover_short_rest
        _require_spell(caster, record, "prayer_of_healing", "slot")
        if here_unresolved:
            raise IntentError("Clear hostiles in this room before casting Prayer of Healing.")
        beneficiaries = [
            u for u in state.party.units.values()
            if not u.dead and u.hp > 0 and not u.feature_uses.get("prayer_of_healing_rested")
        ]
        if not beneficiaries:
            raise IntentError("All party members already benefitted from Prayer of Healing since their last Long Rest.")
        rank, note = _spend_slot(caster, "prayer_of_healing", 2)
        services.elapse(state, TEN_MINUTES_ROUNDS, rng, program=program, work=work)
        if state.mode == "defeated":
            return f"{caster.name}'s Prayer of Healing was interrupted."
        dice = Dice(rng)
        ability = get_ability("prayer_of_healing")
        extra_bonus = disciple_healing(caster, ability)
        healed_parts: list[str] = []
        for u in beneficiaries:
            if u.dead or u.hp <= 0:
                continue
            roll = dice.roll(2, 8) + extra_bonus
            gained = min(roll, max(0, u.hp_max - u.hp))
            if "healing_blocked" not in u.conditions:
                u.hp += gained
            recover_short_rest(u)
            u.feature_uses["prayer_of_healing_rested"] = 1
            healed_parts.append(f"{u.name} +{gained} HP ({u.hp}/{u.hp_max})")
        services._sync_hp(state)
        return f"{caster.name} completes Prayer of Healing ({note}, 10 min): Short Rest granted; " + ", ".join(healed_parts) + "."

    if spell == "floating_disk":
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, "floating_disk", mode, 1, 1)
        _apply_status(state, caster, caster, "floating_disk", ["floating_disk"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts Floating Disk ({note}): carries up to 500 lb for 1 hour."

    if spell == "rope_trick":
        _require_spell(caster, record, "rope_trick", "slot")
        if here_unresolved:
            raise IntentError("Clear hostiles here before opening a Rope Trick shelter.")
        _, note = _spend_slot(caster, "rope_trick", 2)
        services.elapse(state, 1, rng, program=program, work=work)
        caster.spell_modifiers["district_shelter"] = {
            "kind": "rope_trick",
            "location": active_location,
            "expires_round": state.elapsed_rounds + ONE_HOUR_ROUNDS,
        }
        return f"{caster.name} casts Rope Trick ({note}): a 1-hour extradimensional shelter opens here (Short Rest unlocked)."

    if spell == "tiny_hut":
        if here_unresolved:
            raise IntentError("Clear hostiles here before raising a Tiny Hut.")
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "tiny_hut", mode, 3, ONE_MINUTE_ROUNDS)
        services.elapse(state, rounds, rng, program=program, work=work)
        caster.spell_modifiers["district_shelter"] = {
            "kind": "tiny_hut",
            "location": active_location,
            "expires_round": state.elapsed_rounds + EIGHT_HOURS_ROUNDS,
        }
        return f"{caster.name} raises a Tiny Hut ({note}): a protective 8-hour dome unlocks Short and Long Rest here."

    if spell == "find_familiar":
        if mode in {"dismiss", "reappear"}:
            if not (caster.familiar_state or {}).get("active"):
                raise IntentError("No active familiar to toggle.")
            caster.familiar_state = {**caster.familiar_state, "dismissed": mode == "dismiss"}
            services.elapse(state, 1, rng, program=program, work=work)
            return (
                f"{caster.name} dismisses their Owl familiar into its pocket dimension."
                if mode == "dismiss"
                else f"{caster.name}'s Owl familiar reappears beside them."
            )
        ctype = target if target in {"fey", "celestial", "fiend"} else "fey"
        if state.party.currency_gp < FIND_FAMILIAR_INCENSE_GP:
            raise IntentError(f"Find Familiar requires {FIND_FAMILIAR_INCENSE_GP} gp of burning incense.")
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "find_familiar", mode, 1, FIND_FAMILIAR_CAST_ROUNDS)
        devices.pay(state, FIND_FAMILIAR_INCENSE_GP)
        caster.familiar_state = {
            "active": True,
            "dismissed": False,
            "form": "owl",
            "creature_type": ctype,
            "source": "find_familiar",
            "expires_on_long_rest": False,
        }
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts Find Familiar ({note}, {FIND_FAMILIAR_INCENSE_GP} gp incense): summons a {ctype.title()} Owl familiar."

    if spell == "wild_companion":
        _require_spell(caster, record, "wild_companion", "slot")
        if mode == "wild_shape":
            if caster.feature_uses.get("wild_shape", 0) <= 0:
                raise IntentError("No Wild Shape uses remaining.")
            caster.feature_uses["wild_shape"] -= 1
            cost_note = "Wild Shape"
        else:
            _, cost_note = _spend_slot(caster, "find_familiar", 1)
        caster.familiar_state = {
            "active": True,
            "dismissed": False,
            "form": "owl",
            "creature_type": "fey",
            "source": "wild_companion",
            "expires_on_long_rest": True,
        }
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} uses Wild Companion ({cost_note}), summoning a Fey Owl familiar until Long Rest."

    if spell == "find_steed":
        _require_spell(caster, record, "find_steed", "slot")
        stype = target if target in {"celestial", "fey", "fiend"} else "celestial"
        if caster.feature_uses.get("find_steed_free", 0) > 0:
            caster.feature_uses["find_steed_free"] -= 1
            rank, cost_note = 2, "Faithful Steed free cast"
        else:
            rank, cost_note = _spend_slot(caster, "find_steed", 2)
        caster.spell_modifiers["steed_state"] = {
            "active": True,
            "steed_type": stype,
            "slot_level": rank,
            "bonus_used": False,
        }
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Find Steed ({cost_note}), summoning a loyal {stype.title()} Otherworldly Steed."

    if spell == "gentle_repose":
        if not target or target not in state.party.units:
            raise IntentError("Choose a fallen party member for Gentle Repose.")
        body = state.party.units[target]
        if not body.dead:
            raise IntentError("Gentle Repose targets a corpse.")
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, "gentle_repose", mode, 2, 1)
        _apply_status(state, caster, body, "gentle_repose", ["gentle_repose"], rounds=TEN_DAYS_ROUNDS, slot=rank)
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts Gentle Repose ({note}) on {body.name}'s remains: preserved for 10 days."

    if spell == "mending":
        _require_spell(caster, record, "mending", "cantrip")
        services.elapse(state, ONE_MINUTE_ROUNDS, rng, program=program, work=work)
        # SRD 5.2 Black Pudding (p. 262) & Mending (p. 148): removes acid corrosion
        # penalties on non-destroyed weapons and armor; destroyed gear cannot be mended.
        from srd.creatures_borders import mend_unit_corroded_gear
        repaired_notes: list[str] = []
        destroyed_notes: list[str] = []
        targets = (
            [state.party.units[target]]
            if target and target in state.party.units
            else list(state.party.units.values())
        )
        for u in targets:
            rep, dest = mend_unit_corroded_gear(u)
            for item in rep:
                repaired_notes.append(f"{u.name}'s {item}")
            for item in dest:
                destroyed_notes.append(f"{u.name}'s {item}")
        if repaired_notes:
            note = f"{caster.name} spends 1 minute casting Mending, restoring corroded gear: {', '.join(repaired_notes)}."
            if destroyed_notes:
                note += f" Completely destroyed gear cannot be mended ({', '.join(destroyed_notes)})."
            return note
        if destroyed_notes:
            return f"{caster.name} spends 1 minute casting Mending, but completely destroyed gear cannot be repaired ({', '.join(destroyed_notes)})."
        return f"{caster.name} spends 1 minute casting Mending, seamlessly repairing torn gear and small breaks."

    if spell == "purify_food_and_drink":
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "purify_food_and_drink", mode, 1, 1)
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts Purify Food and Drink ({note}): all carried rations and water within 10 feet are free of poison and rot."

    if spell == "create_or_destroy_water":
        _require_spell(caster, record, "create_or_destroy_water", "slot")
        _, note = _spend_slot(caster, "create_or_destroy_water", 1)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Create or Destroy Water ({note}): conjures 10 gallons of clean water or clears damp fog nearby."

    if spell == "create_food_and_water":
        _require_spell(caster, record, "create_food_and_water", "slot")
        _, note = _spend_slot(caster, "create_food_and_water", 3)
        services.elapse(state, 1, rng, program=program, work=work)
        from adventure.k3_travel import register_create_food_and_water
        register_create_food_and_water(state.k3_travel, current_round=state.elapsed_rounds)
        return f"{caster.name} casts Create Food and Water ({note}): conjures 45 lb of nourishing food and 30 gallons of clean water (sustains up to 15 Humanoids for 24 hours)."

    if spell == "druidcraft":
        _require_spell(caster, record, "druidcraft", "cantrip")
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Druidcraft: a tiny elemental orb predicts damp marsh mist over Blackmarsh for the next 24 hours."

    if spell == "prestidigitation":
        _require_spell(caster, record, "prestidigitation", "cantrip")
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Prestidigitation, cleaning mud and damp from the party's cloaks and gear."

    # ---------------- Restoration & Healing ----------------
    if spell == "lesser_restoration":
        _require_spell(caster, record, "lesser_restoration", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living party member for Lesser Restoration.")
        tunit = state.party.units[tid]
        present = [cnd for cnd in _LESSER_RESTORATION_CONDITIONS if cnd in tunit.conditions]
        if not present:
            raise IntentError(f"{tunit.name} is not Blinded, Deafened, Paralyzed, or Poisoned.")
        _, note = _spend_slot(caster, "lesser_restoration", 2)
        cured = present[0]
        remove_status(tunit, condition=cured)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Lesser Restoration ({note}) on {tunit.name}, curing {cured.title()}."

    if spell == "remove_curse":
        _require_spell(caster, record, "remove_curse", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living party member for Remove Curse.")
        tunit = state.party.units[tid]
        if not has_active_curse(tunit):
            raise IntentError(f"{tunit.name} has no active curse.")
        _, note = _spend_slot(caster, "remove_curse", 3)
        for cname in ("bestow_curse", "cursed"):
            remove_status(tunit, spell=cname)
            remove_status(tunit, condition=cname)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Remove Curse ({note}), lifting the curse from {tunit.name}."

    if spell == "greater_restoration":
        _require_spell(caster, record, "greater_restoration", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living party member for Greater Restoration.")
        tunit = state.party.units[tid]
        trec = state.party.records[tid]
        if (
            tunit.hp_max_reduction <= 0
            and tunit.feature_uses.get("exhaustion", 0) <= 0
            and "exhaustion" not in tunit.conditions
            and not has_active_curse(tunit)
            and not ({"charmed", "petrified"} & set(tunit.conditions))
            and not any(e.get("spell") == "contact_other_plane" for e in tunit.status_sources)
            and not (
                isinstance(tunit.spell_modifiers.get("ability_reductions"), dict)
                and bool(tunit.spell_modifiers["ability_reductions"])
            )
        ):
            raise IntentError(f"{tunit.name} has no drained Hit Point maximum, curse, or petrification to restore.")
        if state.party.currency_gp < GREATER_RESTORATION_COST_GP:
            raise IntentError(f"Greater Restoration requires {GREATER_RESTORATION_COST_GP} gp of diamond dust.")
        _, note = _spend_slot(caster, "greater_restoration", 5)
        devices.pay(state, GREATER_RESTORATION_COST_GP)
        restored: list[str] = []
        if tunit.hp_max_reduction > 0:
            delta = tunit.hp_max_reduction
            tunit.hp_max += delta
            tunit.hp_max_reduction = 0
            trec.hp_max = tunit.hp_max
            trec.hp_max_reduction = 0
            restored.append(f"+{delta} Max HP restored ({tunit.hp_max} max)")
        if tunit.feature_uses.get("exhaustion", 0) > 0 or "exhaustion" in tunit.conditions:
            cur_ex = int(tunit.feature_uses.get("exhaustion", 1))
            nxt_ex = max(0, cur_ex - 1)
            if nxt_ex:
                tunit.feature_uses["exhaustion"] = nxt_ex
            else:
                tunit.feature_uses.pop("exhaustion", None)
                tunit.conditions = [cnd for cnd in tunit.conditions if cnd != "exhaustion"]
            restored.append("1 Exhaustion level removed")
        if any(e.get("spell") == "contact_other_plane" for e in tunit.status_sources):
            remove_status(tunit, spell="contact_other_plane")
            restored.append("Contact Other Plane ended")
        for cname in ("charmed", "petrified", "bestow_curse", "cursed"):
            if cname in tunit.conditions or any(e.get("spell") == cname for e in tunit.status_sources):
                remove_status(tunit, spell=cname)
                remove_status(tunit, condition=cname)
                restored.append(f"{cname.replace('_', ' ').title()} ended")
        if isinstance(tunit.spell_modifiers.get("ability_reductions"), dict) and tunit.spell_modifiers["ability_reductions"]:
            reds = tunit.spell_modifiers.pop("ability_reductions", {})
            for ab_attr, delta in reds.items():
                if hasattr(tunit, ab_attr):
                    setattr(tunit, ab_attr, int(getattr(tunit, ab_attr)) + int(delta))
            restored.append("Ability reductions restored")
        services._sync_hp(state)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Greater Restoration ({note}, {GREATER_RESTORATION_COST_GP} gp) on {tunit.name}: {', '.join(restored)}."

    if spell == "mass_cure_wounds":
        _require_spell(caster, record, "mass_cure_wounds", "slot")
        injured = [u for u in state.party.units.values() if not u.dead and u.hp < u.hp_max]
        if not injured:
            raise IntentError("No living party member needs healing.")
        rank, note = _spend_slot(caster, "mass_cure_wounds", 5)
        dice = Dice(rng)
        ability = get_ability("mass_cure_wounds")
        mod = spellcasting_modifier(caster, "mass_cure_wounds") + disciple_healing(caster, ability)
        total_roll = max(0, dice.roll(rank, 8) + mod)
        parts: list[str] = []
        for u in injured[:6]:
            if "healing_blocked" in u.conditions:
                continue
            was_down = u.hp <= 0
            gained = min(total_roll, max(0, u.hp_max - max(0, u.hp)))
            u.hp = max(0, u.hp) + gained
            if was_down and u.hp > 0:
                recover_consciousness(u)
            parts.append(f"{u.name} +{gained} ({u.hp}/{u.hp_max})")
        services._sync_hp(state)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Mass Cure Wounds ({note}): " + ", ".join(parts) + "."

    if spell == "heal":
        _require_spell(caster, record, "heal", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living party member for Heal.")
        tunit = state.party.units[tid]
        if tunit.hp >= tunit.hp_max and not {"blinded", "deafened", "poisoned"} & set(tunit.conditions):
            raise IntentError(f"{tunit.name} is already at full Hit Points and unaffected.")
        rank, note = _spend_slot(caster, "heal", 6)
        ability = get_ability("heal")
        amount = 70 + 10 * max(0, rank - 6) + disciple_healing(caster, ability)
        was_down = tunit.hp <= 0
        gained = 0 if "healing_blocked" in tunit.conditions else min(amount, max(0, tunit.hp_max - max(0, tunit.hp)))
        tunit.hp = max(0, tunit.hp) + gained
        if was_down and tunit.hp > 0:
            recover_consciousness(tunit)
        for condition in ("blinded", "deafened", "poisoned"):
            remove_status(tunit, condition=condition)
        services._sync_hp(state)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Heal ({note}) on {tunit.name}: +{gained} HP ({tunit.hp}/{tunit.hp_max} HP)."

    if spell == "raise_dead":
        _require_spell(caster, record, "raise_dead", "slot")
        if not target or target not in state.party.units:
            raise IntentError("Choose a fallen party member for Raise Dead.")
        body = state.party.units[target]
        if not body.dead:
            raise IntentError(f"{body.name} is not dead.")
        if state.party.currency_gp < RAISE_DEAD_COST_GP:
            raise IntentError(f"Raise Dead requires a {RAISE_DEAD_COST_GP} gp diamond (consumed).")
        _, note = _spend_slot(caster, "raise_dead", 5)
        devices.pay(state, RAISE_DEAD_COST_GP)
        services.elapse(state, ONE_HOUR_ROUNDS, rng, program=program, work=work)
        if state.mode == "defeated":
            return f"{caster.name}'s Raise Dead ritual was interrupted."
        body.dead = False
        body.hp = max(1, min(body.hp_max, 1))
        body.death_round = None
        body.death_cause = "unknown"
        body.death_successes = 0
        body.death_failures = 0
        remove_status(body, spell="zero_hp")
        remove_status(body, spell="gentle_repose")
        remove_status(body, condition="poisoned")
        recover_consciousness(body)
        state.native_corpse_stamps.pop(target, None)
        services._sync_hp(state)
        return f"{caster.name} completes Raise Dead ({note}, {RAISE_DEAD_COST_GP} gp diamond, 1 hour): {body.name} returns to life with {body.hp}/{body.hp_max} HP."

    # ---------------- Buffs, Wards & Social ----------------
    if spell == "aid":
        _require_spell(caster, record, "aid", "slot")
        living = [u for u in state.party.units.values() if not u.dead and u.hp_max > 0]
        if not living:
            raise IntentError("No living party members for Aid.")
        chosen = living[:3]
        rank, note = _spend_slot(caster, "aid", 2)
        simulation = services._simulation(state, rng)
        bonus = 5 * (rank - 1)
        for u in chosen:
            plan = plan_aid_cast(u, caster_id=caster.id, effective_rank=rank, duration_rounds=EIGHT_HOURS_ROUNDS)
            simulation._aid_apply_plan(u, plan, now_round=state.elapsed_rounds)
        services._sync_hp(state)
        services.elapse(state, 1, rng, program=program, work=work)
        target_names = ", ".join(u.name for u in chosen)
        return f"{caster.name} casts Aid ({note}): {target_names} gain +{bonus} current and maximum Hit Points for 8 hours."

    if spell == "mage_armor":
        _require_spell(caster, record, "mage_armor", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living unarmored ally for Mage Armor.")
        if state.party.records[tid].equipped.armor is not None:
            raise IntentError(f"{state.party.records[tid].name} is wearing armor.")
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "mage_armor", 1)
        _apply_status(state, caster, tunit, "mage_armor", ["mage_armor"], rounds=EIGHT_HOURS_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Mage Armor ({note}) on {tunit.name} (base AC 13 + DEX for 8 hours)."

    if spell == "false_life":
        _require_spell(caster, record, "false_life", "slot")
        rank, note = _spend_slot(caster, "false_life", 1)
        gained = Dice(rng).roll(2, 4) + 4 + 5 * max(0, rank - 1)
        caster.temp_hp = max(caster.temp_hp, gained)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts False Life ({note}) and gains {gained} Temporary Hit Points ({caster.temp_hp} Temp HP)."

    if spell == "longstrider":
        _require_spell(caster, record, "longstrider", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living ally for Longstrider.")
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "longstrider", 1)
        _apply_status(state, caster, tunit, "longstrider", ["longstrider"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Longstrider ({note}) on {tunit.name} (+10 ft Speed for 1 hour)."

    if spell == "darkvision":
        _require_spell(caster, record, "darkvision", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living ally for Darkvision.")
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "darkvision", 2)
        _apply_status(state, caster, tunit, "darkvision", ["darkvision"], rounds=EIGHT_HOURS_ROUNDS, slot=rank)
        tunit.darkvision_feet = max(tunit.darkvision_feet, 150)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Darkvision ({note}) on {tunit.name} (150-ft Darkvision for 8 hours)."

    if spell == "protection_from_poison":
        _require_spell(caster, record, "protection_from_poison", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living ally for Protection from Poison.")
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "protection_from_poison", 2)
        cured_note = ""
        if "poisoned" in tunit.conditions:
            remove_status(tunit, condition="poisoned")
            cured_note = " Poisoned neutralized;"
        _apply_status(state, caster, tunit, "protection_from_poison", ["protection_from_poison"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Protection from Poison ({note}) on {tunit.name}:{cured_note} Poison resistance and save Advantage for 1 hour."

    if spell == "death_ward":
        _require_spell(caster, record, "death_ward", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living ally for Death Ward.")
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "death_ward", 4)
        _apply_status(state, caster, tunit, "death_ward", ["death_ward"], rounds=EIGHT_HOURS_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Death Ward ({note}) on {tunit.name} (protected from dropping to 0 HP once for 8 hours)."

    if spell == "freedom_of_movement":
        _require_spell(caster, record, "freedom_of_movement", "slot")
        tid = target or hero_id
        if tid not in state.party.units or state.party.units[tid].dead:
            raise IntentError("Choose a living ally for Freedom of Movement.")
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "freedom_of_movement", 4)
        _apply_status(state, caster, tunit, "freedom_of_movement", ["freedom_of_movement"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Freedom of Movement ({note}) on {tunit.name} (1 hour)."

    if spell == "heroes_feast":
        _require_spell(caster, record, "heroes_feast", "slot")
        if state.party.currency_gp < HEROES_FEAST_COST_GP:
            raise IntentError(f"Heroes' Feast requires a {HEROES_FEAST_COST_GP} gp gem-encrusted bowl (consumed).")
        rank, note = _spend_slot(caster, "heroes_feast", 6)
        devices.pay(state, HEROES_FEAST_COST_GP)
        # 10 minutes to cast and 1 hour to dine, p. 140, rules/SRD_CC_v5.2.pdf.
        services.elapse(state, TEN_MINUTES_ROUNDS + ONE_HOUR_ROUNDS, rng, program=program, work=work)
        if state.mode == "defeated":
            return f"{caster.name}'s Heroes' Feast was interrupted."
        hp_bonus = Dice(rng).roll(2, 10)
        for u in state.party.units.values():
            if u.dead or u.hp <= 0:
                continue
            remove_status(u, condition="poisoned")
            remove_status(u, condition="frightened")
            start_feast(u, hp_bonus, state.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS)
            remove_status(u, spell="heroes_feast")
            _apply_status(state, caster, u, "heroes_feast", ["heroes_feast"], rounds=TWENTY_FOUR_HOURS_ROUNDS, slot=rank, permanent=True)
        services._sync_hp(state)
        return f"{caster.name} serves Heroes' Feast ({note}, {HEROES_FEAST_COST_GP} gp): party gains +{hp_bonus} HP and maximum HP, Resistance to Poison damage, and Immunity to Frightened and Poisoned for 24 hours."

    if spell in {"water_breathing", "water_walk"}:
        dur = TWENTY_FOUR_HOURS_ROUNDS if spell == "water_breathing" else ONE_HOUR_ROUNDS
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, spell, mode, 3, 1)
        for u in state.party.units.values():
            if not u.dead:
                _apply_status(state, caster, u, spell, [spell], rounds=dur, slot=rank, permanent=(spell == "water_breathing"))
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts {get_ability(spell).label} ({note}) on the party."

    if spell == "tongues":
        _require_spell(caster, record, "tongues", "slot")
        rank, note = _spend_slot(caster, "tongues", 3)
        _apply_status(state, caster, caster, "tongues", ["tongues"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Tongues ({note}): understands and speaks any spoken language for 1 hour."

    if spell == "nondetection":
        _require_spell(caster, record, "nondetection", "slot")
        if state.party.currency_gp < NONDETECTION_COST_GP:
            raise IntentError(f"Nondetection requires {NONDETECTION_COST_GP} gp of diamond dust.")
        rank, note = _spend_slot(caster, "nondetection", 3)
        devices.pay(state, NONDETECTION_COST_GP)
        _apply_status(state, caster, caster, "nondetection", ["nondetection"], rounds=EIGHT_HOURS_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Nondetection ({note}, {NONDETECTION_COST_GP} gp): hidden from Divination magic for 8 hours."

    if spell == "true_seeing":
        _require_spell(caster, record, "true_seeing", "slot")
        if state.party.currency_gp < TRUE_SEEING_COST_GP:
            raise IntentError(f"True Seeing requires {TRUE_SEEING_COST_GP} gp of mushroom powder.")
        rank, note = _spend_slot(caster, "true_seeing", 6)
        devices.pay(state, TRUE_SEEING_COST_GP)
        _apply_status(state, caster, caster, "true_seeing", ["true_seeing"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts True Seeing ({note}, {TRUE_SEEING_COST_GP} gp): 120-ft Truesight for 1 hour."

    if spell == "guidance":
        _require_spell(caster, record, "guidance", "cantrip")
        tid = target or hero_id
        tunit = state.party.units.get(tid, caster)
        _apply_status(state, caster, tunit, "guidance", ["guidance"], rounds=ONE_MINUTE_ROUNDS, concentration=True)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Guidance on {tunit.name} (+1d4 to the chosen ability check, Concentration up to 1 minute)."

    if spell == "enhance_ability":
        _require_spell(caster, record, "enhance_ability", "slot")
        tid = target if (target in state.party.units) else hero_id
        tunit = state.party.units[tid]
        rank, note = _spend_slot(caster, "enhance_ability", 2)
        _apply_status(state, caster, tunit, "enhance_ability", ["enhance_ability"], rounds=ONE_HOUR_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Enhance Ability ({note}) on {tunit.name} (Advantage on chosen ability checks, 1 hour, Concentration)."

    if spell == "pass_without_trace":
        _require_spell(caster, record, "pass_without_trace", "slot")
        rank, note = _spend_slot(caster, "pass_without_trace", 2)
        _end_concentration(state, caster)
        for u in state.party.units.values():
            if not u.dead:
                remove_status(u, spell="pass_without_trace", source=caster.id)
                u.status_sources.append({
                    "spell": "pass_without_trace",
                    "source": caster.id,
                    "side": "player",
                    "conditions": ["pass_without_trace"],
                    "rounds": ONE_HOUR_ROUNDS,
                    "concentration": True,
                    "slot": rank,
                })
                sync_status(u)
                caster.concentration_target_ids.append(u.id)
        caster.concentrating_ability = "pass_without_trace"
        caster.concentration_rounds_left = ONE_HOUR_ROUNDS
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Pass without Trace ({note}): the party gains +10 to Dexterity (Stealth) checks for 1 hour (Concentration)."

    if spell == "thaumaturgy":
        _require_spell(caster, record, "thaumaturgy", "cantrip")
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Thaumaturgy, manifesting a minor sign of supernatural power."

    if spell == "speak_with_animals":
        rank, rounds, note = _pay_or_cast_slot_ritual(caster, record, "speak_with_animals", mode, 1, 1)
        _apply_status(state, caster, caster, "speak_with_animals", ["speak_with_animals"], rounds=TEN_MINUTES_ROUNDS, slot=rank)
        services.elapse(state, rounds, rng, program=program, work=work)
        return f"{caster.name} casts Speak with Animals ({note}): can comprehend and speak with Beasts for 10 minutes."

    if spell == "disguise_self":
        if mode == "dismiss":
            if "disguise_self" not in caster.conditions:
                raise IntentError("Disguise Self is not active.")
            remove_status(caster, spell="disguise_self", source=caster.id)
            return f"{caster.name} dismisses Disguise Self."
        _require_spell(caster, record, "disguise_self", "slot")
        rank, note = _spend_slot(caster, "disguise_self", 1)
        _apply_status(state, caster, caster, "disguise_self", ["disguise_self"], rounds=ONE_HOUR_ROUNDS, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Disguise Self ({note}): illusory appearance lasts 1 hour."

    if spell == "alter_self":
        if mode == "dismiss":
            if "alter_self" not in caster.conditions:
                raise IntentError("Alter Self is not active.")
            if caster.concentrating_ability == "alter_self":
                _end_concentration(state, caster)
            remove_status(caster, spell="alter_self", source=caster.id)
            return f"{caster.name} dismisses Alter Self."
        _require_spell(caster, record, "alter_self", "slot")
        rank, note = _spend_slot(caster, "alter_self", 2)
        _apply_status(state, caster, caster, "alter_self", ["alter_self"], rounds=ONE_HOUR_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Alter Self: Change Appearance ({note}, physical transformation, Concentration up to 1 hour)."

    if spell == "alarm":
        _, rounds, note = _pay_or_cast_slot_ritual(caster, record, "alarm", mode, 1, ONE_MINUTE_ROUNDS)
        services.elapse(state, rounds, rng, program=program, work=work)
        alert_mode = "audible" if target == "audible" else "mental"
        caster.spell_modifiers["district_alarm"] = {
            "location": active_location,
            "mode": alert_mode,
            "expires_round": state.elapsed_rounds + EIGHT_HOURS_ROUNDS,
        }
        place_word = "camp" if in_region else "room"
        return f"{caster.name} sets a {alert_mode} Alarm ({note}) guarding this {place_word} for 8 hours (prevents party Surprise)."

    if spell == "arcane_lock":
        _require_spell(caster, record, "arcane_lock", "slot")
        if state.party.currency_gp < ARCANE_LOCK_COST_GP:
            raise IntentError(f"Arcane Lock requires {ARCANE_LOCK_COST_GP} gp of gold dust (consumed).")
        _, note = _spend_slot(caster, "arcane_lock", 2)
        devices.pay(state, ARCANE_LOCK_COST_GP)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Arcane Lock ({note}, {ARCANE_LOCK_COST_GP} gp gold dust consumed), sealing a doorway or container (+10 break/pick DC)."

    if spell == "arcanists_magic_aura":
        _require_spell(caster, record, "arcanists_magic_aura", "slot")
        rank, note = _spend_slot(caster, "arcanists_magic_aura", 2)
        _apply_status(state, caster, caster, "arcanists_magic_aura", ["arcanists_magic_aura"], rounds=TWENTY_FOUR_HOURS_ROUNDS, slot=rank, permanent=True)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Arcanist's Magic Aura ({note}), masking their magical aura for 24 hours."

    if spell == "minor_illusion":
        _require_spell(caster, record, "minor_illusion", "cantrip")
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Minor Illusion, shaping a brief sensory decoy for 1 minute."

    if spell == "silent_image":
        _require_spell(caster, record, "silent_image", "slot")
        rank, note = _spend_slot(caster, "silent_image", 1)
        _apply_status(state, caster, caster, "silent_image", ["silent_image"], rounds=TEN_MINUTES_ROUNDS, concentration=True, slot=rank)
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} casts Silent Image ({note}, Concentration up to 10 minutes)."

    if spell == "message":
        _require_spell(caster, record, "message", "cantrip")
        services.elapse(state, 1, rng, program=program, work=work)
        return f"{caster.name} whispers a silent Message to an ally within 120 feet."

    raise IntentError(f"Unsupported exploration utility spell: {spell}")
