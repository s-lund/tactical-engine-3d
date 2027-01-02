"""Owned party services for the candidate runtime's transaction copies.

Invokes existing Equipment / Ability Checks / timed-effect resolvers from
rules/SRD_CC_v5.2.pdf; see NOTICE. No fixture initialization or disk writes.
"""
from __future__ import annotations

import random
from types import SimpleNamespace

import gear
from adventure.candidate import Candidate
from adventure.district_state import Roll, State
from adventure.equipment import EquipmentWorld
from adventure.lighting import LightingWorld
from adventure.resources import ROUNDS_PER_HOUR
from models import ItemStack
from srd.carried_light import consume, projection, quantity
from srd.checks import resolve_skill_check
from srd.dice import Dice
from srd.feature_rules import incapacitated


def eligible(state: State, hero_id: str, visual: bool = False) -> bool:
    unit = state.party.units.get(hero_id)
    return bool(unit is not None and unit.hp > 0 and not unit.dead and not incapacitated(unit)
                and (not visual or 'blinded' not in unit.conditions))


def has_light(state: State, minimum_rounds: int) -> bool:
    if minimum_rounds < 0:
        raise ValueError('negative_light_duration')
    from adventure.district_w4 import magical_light_rounds
    if magical_light_rounds(state) >= minimum_rounds and magical_light_rounds(state) > 0:
        return True
    for hero_id, record in state.party.records.items():
        # projection normalizes presets; a condition query must not mutate state.
        lit = record.light_state.get('lit')
        if not lit or record.light_state.get('fuel', {}).get(lit, 0) < minimum_rounds:
            continue
        if not eligible(state, hero_id) or state.party.units[hero_id].wild_shape_backup:
            continue
        light = projection(record.model_copy(deep=True))
        if light and record.light_state.get('fuel', {}).get(light['item'], 0) >= minimum_rounds:
            return True
    return False


def _has_ticking_status(unit) -> bool:
    return any(
        e.get('spell') not in {'continual_flame', 'gentle_repose', 'arcanists_magic_aura'}
        and not e.get('permanent')
        for e in unit.status_sources
    )


def _timed(state: State) -> bool:
    return any(u.concentrating_ability or u.timed_conditions or _has_ticking_status(u)
               or {'rage', 'reckless_attack'}.intersection(u.conditions)
               or (u.hp <= 0 and not u.dead) for u in state.party.units.values())


def _sync_hp(state: State) -> None:
    for key, record in state.party.records.items():
        if key in state.party.units:
            unit = state.party.units[key]
            record.hp, record.hp_max = unit.hp, unit.hp_max


def _simulation(state: State, rng):
    from game_botanical_quiet import owned_quiet_simulation
    owned=owned_quiet_simulation(state,rng)
    if owned is not None:
        return owned
    from game import GameSession
    # GameSession's diagnostic initialization scatters scenery; it must never
    # spend the authoritative transaction RNG before any actual rule roll.
    simulation = GameSession(rng=random.Random(0))
    simulation.clear_arena()
    simulation.rng = rng
    simulation.units = state.party.units
    simulation.campaign_round_origin = state.elapsed_rounds
    simulation._bind_revival_authority(state.party.records, elapsed_rounds=state.elapsed_rounds,
        corpse_stamps=state.native_corpse_stamps, quiet=True)
    return simulation


def elapse(state: State, rounds: int, rng: random.Random | None = None, *, combat: bool = False,
           program=None, work=None, advance_k3: bool = True) -> None:
    active = any(getattr(row, 'burning', None) is not None for row in state.authored_objects.values())
    if active:
        from adventure.botanical_object_burning import _actual_work, elapse_authored_object_burning
        _actual_work(program, work)
        if work.state is not state or work.rng is not rng:
            raise ValueError('object_burning_clock_actual_work_required')
        return elapse_authored_object_burning(program, work, rounds)
    return elapse_party_and_fuel(
        state,
        rounds,
        rng,
        combat=combat,
        advance_k3=advance_k3,
        game=getattr(work, 'game', None) if work is not None else None,
    )


def elapse_party_and_fuel(
    state: State,
    rounds: int,
    rng: random.Random | None = None,
    *,
    combat: bool = False,
    advance_k3: bool = True,
    game=None,
) -> None:
    """Use the same unit tick sequence as WorldSession._elapse, without its bag."""
    if rounds < 0:
        raise ValueError('negative_duration')
    if rounds == 0:
        return
    from game_botanical_scene_elapsed import current_native_elapsed, consume_native_combat_interval
    native = current_native_elapsed(state, rng)
    endpoint = None
    if combat:
        endpoint = consume_native_combat_interval(state, rng, rounds)
    elif native is not None:
        simulation = _simulation(state, rng)
        endpoint = native.run_rounds(simulation, rounds)
    else:
        if not combat and _timed(state) and rng is None:
            raise ValueError('timed_effects_require_transaction_rng')
        if not combat and _timed(state):
            from srd.barbarian import end_turn, start_turn
            from srd.dying import death_save
            simulation = _simulation(state, rng)
            for offset in range(rounds):
                simulation._revival_clock_origin = state.elapsed_rounds + offset
                if not _timed(state):
                    break
                for unit in simulation.units.values():
                    start_turn(unit)
                    end_turn(unit)
                    simulation._native_death_save(unit, Dice(rng))
                simulation._tick_concentration('player')
                simulation._tick_timed_conditions('player')
                simulation._status_tick('player')
                simulation._status_tick('ai')
                simulation._status_tick('player', end=True)
                simulation._status_tick('ai', end=True)
                from game_botanical_quiet import owned_quiet_simulation,settle_quiet_flight
                if owned_quiet_simulation(state,rng) is simulation:
                    settle_quiet_flight(simulation)
                simulation._aid_finish_elapsed_round(state.elapsed_rounds + offset + 1)
    for hero_id, record in state.party.records.items():
        item = record.light_state.get('lit')
        if item:
            fuel = record.light_state.setdefault('fuel', {})
            fuel[item] = max(0, fuel.get(item, 0) - rounds)
            if fuel[item] == 0:
                record.light_state.pop('lit', None)
                if item == 'torch' and quantity(record, item):
                    consume(record, item)
                    if not quantity(record, item):
                        gear.normalize(record)
                        for preset in record.equipped.weapon_sets:
                            if preset.main_hand == item:
                                preset.main_hand = None
                            if preset.off_hand == item:
                                preset.off_hand = None
                        gear.validate(record)
                        if not combat and hero_id in state.party.units:
                            gear.apply_stats(record, state.party.units[hero_id], record)
        if not combat and hero_id in state.party.units:
            state.party.units[hero_id].carried_light = projection(record)
    prev_day = state.elapsed_rounds // (24 * ROUNDS_PER_HOUR)
    state.elapsed_rounds += rounds
    dawns = state.elapsed_rounds // (24 * ROUNDS_PER_HOUR) - prev_day
    if dawns > 0:
        from adventure.wand_campaign import recharge_wands_for_dawns
        recharge_wands_for_dawns(state, dawns, rng, game=game)
    from adventure.district_w4 import tick_o1_effects
    tick_o1_effects(state, rounds)
    if advance_k3 and (state.k3_travel.clocks or state.k3_travel.signals):
        from adventure.k3_travel import (
            BLACKMARSH_ALL_CLOCKS,
            BLACKMARSH_BORDERS_SIGNALS,
            advance_clocks_and_signals,
        )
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
        if known_clocks or known_signals:
            advance_clocks_and_signals(
                state.k3_travel,
                delta_rounds=rounds,
                new_current_round=state.elapsed_rounds,
                clock_specs=known_clocks,
                signal_specs=known_signals,
            )
    if endpoint is not None:
        native.finish_interval(endpoint)
    if not combat:
        _sync_hp(state)
    if not combat and state.party.units and not any(u.hp > 0 and not u.dead for u in state.party.units.values()):
        defer_terminal = False
        if native is not None and native.current_game is not None:
            from game_botanical_quiet_movement import defer_completed_quiet_cost_terminal
            # Real completed cost can already owe another interval. Preserve
            # bulk elapsed semantics through that debt's actual death saves;
            # no physical scheduling or terminal capture is authorized here.
            defer_terminal = defer_completed_quiet_cost_terminal(native, simulation, endpoint, rounds)
        if not defer_terminal:
            state.mode = 'defeated'
            if native is not None and native.current_game is not None:
                native._complete_quiet_defeat(simulation, endpoint, rounds)


class _LightHost(LightingWorld):
    """Adapt owned candidate state to the existing exploration light consumer."""

    def __init__(self, state: State, ir: Candidate, rng: random.Random | None = None, *, work=None):
        self.state, self.ir, self.rng = state, ir, rng
        self.work = work
        self.mode = state.mode
        self.quest_failed = False
        self.dialogue_node = state.dialogue_actor
        self.party_slots = [SimpleNamespace(id=key, name=record.name, record=record)
                            for key, record in state.party.records.items()]
        self.party_hp = {key: (unit.hp, unit.hp_max) for key, unit in state.party.units.items()}

    def _resource_units(self):
        return self.state.party.units

    def _location(self):
        return next(loc for loc in self.ir.locations if loc.id == self.state.location)

    def _cargo_loads(self):
        return ({key: source_load(self.state, self.ir, key) for key in self.state.party.records}, {})

    def _elapse(self, rounds):
        elapse(self.state, rounds, self.rng, program=self.ir, work=self.work)

    def _note_learned(self, _text):
        # No legacy log copy enters the candidate's reviewed text catalog.
        pass


def light_control(state: State, ir: Candidate, operation: str, hero_id: str,
                  item: str, rng: random.Random, *, work=None) -> None:
    if state.mode != 'explore':
        raise ValueError('light_management_requires_exploration')
    # No fixture lantern claim or retrospective stock grant is implied by this
    # profile. Its supplies must already be owned, including packs to unpack.
    if operation not in {'ignite', 'snuff', 'hood', 'unpack'}:
        raise ValueError('unsupported_light_operation')
    if not eligible(state, hero_id) or hero_id not in state.party.records:
        raise ValueError('ineligible_light_bearer')
    _LightHost(state, ir, rng, work=work)._light_action(f'light:{operation}:{hero_id}:{item}')


def equip_gear(state: State, ir: Candidate, hero_id: str, slot: str,
               item: str | None, preset: int = 0, *, work=None) -> None:
    if state.mode != 'explore':
        raise ValueError('gear_management_requires_exploration')
    if type(preset) is not int or preset not in (0, 1):
        raise ValueError('invalid_weapon_preset')
    if any(':' in value for value in (hero_id, slot, item or '')):
        raise ValueError('invalid_gear_identifier')
    EquipmentWorld._gear_action(_LightHost(state, ir, work.rng if work is not None else None, work=work),
        f'gear:equip:{hero_id}:{slot}:{item if item is not None else "-"}:{preset}')


def transfer_gear(state: State, ir: Candidate, from_hero: str, to_hero: str, item: str, *, work=None) -> None:
    if state.mode != 'explore':
        raise ValueError('gear_management_requires_exploration')
    if any(':' in value for value in (from_hero, to_hero, item)):
        raise ValueError('invalid_gear_identifier')
    EquipmentWorld._gear_action(_LightHost(state, ir, work.rng if work is not None else None, work=work), f'gear:transfer:{from_hero}:{item}:{to_hero}')


def vendor_price_gp(state: State, base_gp: int, *, faction_id: str | None = None) -> int:
    """Apply non-blocking K1 faction price multiplier when a merchant declares `faction_id`.

    Untagged merchants (e.g. Dax, Temple of Thor) preserve exact base prices unchanged.
    """
    if base_gp <= 0 or not faction_id:
        return base_gp
    from adventure.k1_factions import faction_price_multiplier
    return max(1, round(base_gp * faction_price_multiplier(state.k1_factions, faction_id)))


def rest(state: State, ir: Candidate, kind: str, rng: random.Random, *, work=None, profile=None) -> None:
    """Consume the authored hub profile (or active Rope Trick/Tiny Hut shelter / wilderness camp) through existing recovery primitives."""
    from adventure.resources import ROUNDS_PER_HOUR, recover, recover_short_rest
    from adventure.district_w4 import on_long_rest, resolve_wilderness_campsite_rest, shelter_rest_profile
    location = next(loc for loc in ir.locations if loc.id == state.location)
    if profile is None:
        profile = location.rest or shelter_rest_profile(state, ir)
    if location.rest is None and (getattr(location, 'wilderness_camp', False) or getattr(profile, 'wilderness_camp', False)):
        resolve_wilderness_campsite_rest(
            state,
            ir,
            kind=kind,
            rng=rng,
            interrupt_chance_pct=int(getattr(location, 'camp_interrupt_chance_pct', getattr(profile, 'interrupt_chance_pct', 25))),
            interrupt_encounter_id=getattr(location, 'camp_interrupt_encounter_id', getattr(profile, 'interrupt_encounter_id', None)),
            work=work,
        )
        return
    if (state.mode != 'explore' or profile is None or kind not in {'short', 'long'}
            or kind == 'short' and not profile.short_rest):
        raise ValueError('rest_unavailable')
    units = state.party.units
    if any({'searing_smite', 'acid_arrow'} & set(unit.conditions) for unit in units.values()):
        raise ValueError('rest_ongoing_damage')
    participants = [key for key, unit in units.items() if unit.hp > 0 and not unit.dead]
    if not participants:
        raise ValueError('rest_requires_living_party')
    if kind == 'short':
        if state.short_rest_heroes:
            raise ValueError('short_rest_already_open')
        if any(unit.wild_shape_backup for unit in units.values()):
            raise ValueError('short_rest_requires_normal_form')
        elapse(state, ROUNDS_PER_HOUR, rng, program=ir, work=work)
        if state.mode == 'defeated':
            return
        state.short_rest_heroes = [key for key in participants if units[key].hp > 0 and not units[key].dead]
        for key in state.short_rest_heroes:
            recover_short_rest(units[key])
        return
    cost = profile.long_rest_gp
    if cost is None:
        raise ValueError('rest_unavailable')  # v2: this place allows no Long Rest.
    if state.party.currency_gp != sum(record.gold_gp for record in state.party.records.values()):
        raise ValueError('party_currency_mismatch')
    if state.party.currency_gp < cost:
        raise ValueError('rest_insufficient_currency')
    remaining = cost
    for key in sorted(state.party.records):
        record = state.party.records[key]
        paid = min(record.gold_gp, remaining)
        record.gold_gp -= paid
        remaining -= paid
    state.party.currency_gp -= cost
    wait = 0 if state.last_rest_round is None else max(
        0, state.last_rest_round + 16 * ROUNDS_PER_HOUR - state.elapsed_rounds)
    simulation = _simulation(state, rng)
    for unit in units.values():
        simulation._end_concentration(unit.id)
        if unit.wild_shape_backup:
            simulation._leave_wild_shape(unit)
            unit.timed_conditions.pop('wild_shape', None)
    state.short_rest_heroes = []
    prev_day = state.elapsed_rounds // (24 * ROUNDS_PER_HOUR)
    elapse(state, wait + 8 * ROUNDS_PER_HOUR, rng, program=ir, work=work)
    crossed_dawn = (state.elapsed_rounds // (24 * ROUNDS_PER_HOUR)) > prev_day
    if state.mode == 'defeated':
        return
    from srd.mastery import capacity
    for key in participants:
        unit = units[key]
        if unit.hp <= 0 or unit.dead:
            continue
        # recover uses current declared maxima and feature_capacity; no fresh
        # adventure/character is created and no advancement choices are made.
        recover(unit, unit.model_copy(deep=True))
        if capacity(unit.class_kit, unit.class_level):
            unit.mastery_rest_pending = True
            unit.spell_choice_revision += 1
        if unit.spell_selection is not None and unit.class_kit in {'wizard', 'cleric', 'druid', 'paladin', 'ranger'}:
            unit.spell_rest_pending = True
            unit.spell_choice_revision += 1
    state.last_rest_round = state.elapsed_rounds
    on_long_rest(state)
    from adventure.wand_campaign import WAND_ITEM_IDS
    from srd.magic_items import recharge_items_at_dawn
    recharge_items_at_dawn(
        state.party.records,
        state.party.units,
        Dice(rng),
        skip_ids=WAND_ITEM_IDS if crossed_dawn else frozenset(),
    )
    _sync_hp(state)


def _resting_hero(state: State, hero_id: str):
    if state.mode != 'explore' or hero_id not in state.short_rest_heroes:
        raise ValueError('hero_not_resting')
    unit = state.party.units.get(hero_id)
    if unit is None or unit.hp <= 0 or unit.dead:
        raise ValueError('ineligible_resting_hero')
    return unit


def spend_rest_die(state: State, hero_id: str, rng: random.Random) -> int:
    from adventure.resources import spend_hit_die
    result = spend_hit_die(_resting_hero(state, hero_id), Dice(rng))
    _sync_hp(state)
    return result


def arcane_rest(
    state: State, hero_id: str, first: int, second: int,
    third: int = 0, fourth: int = 0, fifth: int = 0,
) -> None:
    from adventure.resources import use_arcane_recovery
    use_arcane_recovery(_resting_hero(state, hero_id), first, second, third, fourth, fifth)


def sorcerous_restoration(state: State, hero_id: str, amount: int) -> None:
    """Sorcerous Restoration p66/Short Rest p187, rules/SRD_CC_v5.2.pdf; NOTICE."""
    from srd.c5_sorcerer import use_restoration
    use_restoration(_resting_hero(state, hero_id), amount)


def finish_rest(state: State) -> None:
    if state.mode != 'explore' or not state.short_rest_heroes:
        raise ValueError('no_open_short_rest')
    state.short_rest_heroes = []


def _source_definition(ir: Candidate, source_id: str):
    source = next((s for s in ir.item_sources if s.id == source_id), None)
    if source is None:
        raise ValueError('unknown_source')
    return source


def _source_weight(ir: Candidate, source_id: str) -> float:
    source = _source_definition(ir, source_id)
    return next(item.weight_lb for item in ir.items if item.id == source.item)


def carried_weight(record) -> float:
    """gear.weight plus per-unit weights for v2 items that table does not list
    (Spikes, Iron: 5 lb. per bundle of ten; srd/prices.py)."""
    from srd.prices import DISTRICT_WEIGHTS
    return gear.weight(record) + sum((DISTRICT_WEIGHTS[i.id] - 1) * i.qty for i in record.carried
                                     if i.id in DISTRICT_WEIGHTS and i.id not in gear.WEIGHTS)


def source_load(state: State, ir: Candidate, hero_id: str) -> float:
    if hero_id not in state.party.records:
        raise ValueError('unknown_carrier')
    return carried_weight(state.party.records[hero_id]) + sum(
        _source_weight(ir, key) for key, source in state.sources.items()
        if source.status == 'carried' and source.carrier == hero_id)


def _carrier(state: State, ir: Candidate, weight: float, hero_id: str | None) -> str:
    from adventure.district_w4 import excess_carry_lb, floating_disk_bonus_lb
    choices = [hero_id] if hero_id is not None else sorted(state.party.records)
    disk_bonus = floating_disk_bonus_lb(state)
    for key in choices:
        if key not in state.party.records or not eligible(state, key):
            continue
        if source_load(state, ir, key) + weight <= gear.capacity(state.party.records[key]):
            return key
        if disk_bonus > 0 and excess_carry_lb(state, ir, extra_hero=key, extra_weight=weight) <= disk_bonus:
            return key
    raise ValueError('no_eligible_capacity')


def take_source(state: State, ir: Candidate, source_id: str, hero_id: str | None = None) -> None:
    definition = _source_definition(ir, source_id)
    source = state.sources.get(source_id)
    if source is None or source.status != 'available' or definition.location != state.location:
        raise ValueError('source_unavailable')
    carrier = _carrier(state, ir, _source_weight(ir, source_id), hero_id)
    source.status, source.carrier = 'carried', carrier


def transfer_source(state: State, ir: Candidate, source_id: str, hero_id: str) -> None:
    source = state.sources.get(source_id)
    if source is None or source.status != 'carried' or source.carrier == hero_id:
        raise ValueError('source_not_transferable')
    carrier = _carrier(state, ir, _source_weight(ir, source_id), hero_id)
    source.carrier = carrier


def leave_source(state: State, ir: Candidate, source_id: str) -> None:
    _source_definition(ir, source_id)
    source = state.sources.get(source_id)
    if source is None or source.status != 'carried':
        raise ValueError('source_not_carried')
    # Candidate leave_policy is return_to_source; its origin never changes.
    source.status, source.carrier = 'available', None


def roll_check(state: State, rng: random.Random, hero_id: str, skill: str, dc: int) -> Roll:
    if not eligible(state, hero_id):
        raise ValueError('ineligible_hero')
    result = resolve_skill_check(Dice(rng), state.party.units[hero_id], skill, dc=dc,
                                roster=list(state.party.units.values()))
    return Roll(hero=hero_id, d20=result.d20, total=result.total, success=result.success)


def _cache_definition(ir: Candidate, cache_id: str):
    cache = next((c for c in ir.caches if c.id == cache_id), None)
    if cache is None:
        raise ValueError('unknown_cache')
    return cache


def _cache_item(state: State, cache) -> str | None:
    """Capture the existing party-fit chooser without creating a legacy world."""
    selected: list[str] = []
    host = SimpleNamespace(
        party_slots=[SimpleNamespace(record=record) for record in state.party.records.values()],
        _source=lambda _key, _label, items: selected.extend(items))
    EquipmentWorld._cache_reward(host, cache)
    return selected[0] if selected else None


def inspect_cache(state: State, ir: Candidate, cache_id: str, rng: random.Random) -> None:
    definition = _cache_definition(ir, cache_id)
    from adventure.district_v8_operations import cache_container_open
    if not cache_container_open(definition, state):
        raise ValueError('cache_container_closed')
    cache = state.caches.get(cache_id)
    if cache is None or cache.attempted or definition.location != state.location:
        raise ValueError('cache_not_inspectable')
    if not has_light(state, 0):
        raise ValueError('cache_requires_light')
    heroes = [key for key in state.party.units if eligible(state, key, visual=True)]
    if not heroes:
        raise ValueError('no_visual_inspector')
    rolls = [roll_check(state, rng, key, 'perception', definition.perception_dc) for key in heroes]
    cache.attempted = True
    cache.rolls = rolls
    cache.revealed = any(roll.success for roll in rolls)
    if cache.revealed:
        cache.item = _cache_item(state, definition)


def collect_cache(state: State, ir: Candidate, cache_id: str, hero_id: str | None = None) -> None:
    definition = _cache_definition(ir, cache_id)
    from adventure.district_v8_operations import cache_container_open, cache_collection_lighted
    if not cache_container_open(definition, state):
        raise ValueError('cache_container_closed')
    if not cache_collection_lighted(definition, state, ir):
        raise ValueError('cache_requires_light')
    cache = state.caches.get(cache_id)
    if (cache is None or not cache.revealed or cache.collected or cache.item is None
            or definition.location != state.location):
        raise ValueError('cache_not_collectable')
    carrier = _carrier(state, ir, gear.WEIGHTS[cache.item], hero_id)
    state.party.records[carrier].carried.append(ItemStack(id=cache.item, name=gear.name(cache.item)))
    cache.collected = True


def collect_salvage(state: State, ir: Candidate, encounter_id: str, item: str,
                    hero_id: str | None = None) -> None:
    encounter = next((e for e in ir.encounters if e.id == encounter_id), None)
    stock = state.salvage.get(encounter_id, {})
    here = {encounter.location, *getattr(encounter, 'noise_locations', ())} if encounter else set()
    if (state.mode != 'explore' or encounter is None or state.location not in here
            or state.encounters.get(encounter_id) != 'combat' or stock.get(item, 0) <= 0):
        raise ValueError('salvage_unavailable')
    if item not in gear.WEIGHTS:
        raise ValueError('unsupported_salvage_item')
    carrier = _carrier(state, ir, gear.WEIGHTS[item], hero_id)
    state.party.records[carrier].carried.append(ItemStack(id=item, name=gear.name(item)))
    stock[item] -= 1
