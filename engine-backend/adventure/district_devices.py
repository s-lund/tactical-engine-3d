"""Typed traps, locked containers, shops and item services for v2 districts (BM12).

Rules: Gameplay Toolbox → Traps (Fire-Casting Statue, Poisoned Needle); Equipment →
Adventuring Gear (Lock, Iron Spikes, Torch), Tools (Thieves' Tools; Tool
Proficiency), Selling Equipment; Playing the Game → Damage and Healing (Saving
Throws and Damage: roll once for all targets; Half Damage rounds down);
rules/SRD_CC_v5.2.pdf; see NOTICE. The Dax quality property and gp rounding are
declared adaptations (docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md).

Every function mutates only the caller's transaction copy and raises a stable
ValueError code before any partial write it cannot finish.
"""
from __future__ import annotations

import random

import gear
from adventure import candidate_v2 as c
from adventure import district_services as services
from adventure.district_state import ContainerState, Roll, State, TrapState
from models import ItemStack, StashItem
from srd.checks import resolve_skill_check
from srd.dice import Dice
from srd.equipment import WEAPONS
from srd.prices import BUNDLES, COST_CP, DISTRICT_WEIGHTS, MAGIC_ITEMS, buy_price_gp, sell_price_gp
from srd.saves import resolve_save

ABBREVIATION = {'strength': 'STR', 'dexterity': 'DEX', 'constitution': 'CON',
                'intelligence': 'INT', 'wisdom': 'WIS', 'charisma': 'CHA'}
POTION = ('item.potion_healing', 'Potion of Healing')
STASH_CAPACITY = 4  # Existing personal-stash policy (adventure/world.py).
QUALITY_ITEMS = frozenset({*WEAPONS, 'thieves_tools'})  # Dax: weapons and tools only.


# ------------------------------------------------------------------ inventory

carried_weight = services.carried_weight


def unit_weight(item: str) -> float:
    return DISTRICT_WEIGHTS.get(item, gear.WEIGHTS.get(item, 1))


def count(record, item: str, quality=...) -> int:
    return sum(s.qty for s in record.carried
               if s.id == item and (quality is ... or s.quality == quality))


def equipped_count(record, item: str) -> int:
    gear.normalize(record)
    body = sum(1 for slot in gear.BODY_SLOTS if getattr(record.equipped, slot) == item)
    hands = max(sum(1 for hand in (preset.main_hand, preset.off_hand) if hand == item)
                for preset in record.equipped.weapon_sets)
    return body + hands


def dax_equipped(record, item: str, copies_needed: int = 1) -> bool:
    """Equipped copies use Dax-quality stacks first (declared engine policy)."""
    return count(record, item, 'dax') >= copies_needed


def add_stack(record, item: str, qty: int = 1, quality=None, charges: int | None = None) -> None:
    if charges is None:
        for stack in record.carried:
            if stack.id == item and stack.quality == quality and stack.charges is None:
                stack.qty += qty
                return
    record.carried.append(ItemStack(id=item, name=gear.name(item), qty=qty, quality=quality, charges=charges))


def remove_units(record, item: str, qty: int, quality=...) -> int | None:
    removed_charges: int | None = None
    for stack in record.carried:
        if qty <= 0:
            break
        if stack.id == item and (quality is ... or stack.quality == quality):
            if removed_charges is None and stack.charges is not None:
                removed_charges = stack.charges
            used = min(stack.qty, qty)
            stack.qty -= used
            qty -= used
    if qty:
        raise ValueError('item_not_carried')
    record.carried = [s for s in record.carried if s.qty > 0]
    return removed_charges


def pay(state: State, amount: int) -> None:
    """Deduct from records in stable id order, as the hub Long Rest does."""
    if state.party.currency_gp != sum(r.gold_gp for r in state.party.records.values()):
        raise ValueError('party_currency_mismatch')
    if amount > state.party.currency_gp:
        raise ValueError('insufficient_gold')
    remaining = amount
    for key in sorted(state.party.records):
        record = state.party.records[key]
        paid = min(record.gold_gp, remaining)
        record.gold_gp -= paid
        remaining -= paid
    state.party.currency_gp -= amount


def receive(state: State, hero_id: str, amount: int) -> None:
    state.party.records[hero_id].gold_gp += amount
    state.party.currency_gp += amount


def _hero(state: State, hero_id: str | None):
    if hero_id is None or not services.eligible(state, hero_id) or hero_id not in state.party.records:
        raise ValueError('eligible_selected_hero_required')
    return state.party.records[hero_id], state.party.units[hero_id]


def _fits(state: State, program, hero_id: str, weight: float) -> bool:
    if services.source_load(state, program, hero_id) + weight <= gear.capacity(state.party.records[hero_id]):
        return True
    from adventure.district_w4 import excess_carry_lb, floating_disk_bonus_lb
    disk_bonus = floating_disk_bonus_lb(state)
    return disk_bonus > 0 and excess_carry_lb(state, program, extra_hero=hero_id, extra_weight=weight) <= disk_bonus


def _give_potion(state: State, program, hero_id: str) -> None:
    record = state.party.records[hero_id]
    if len(record.stash) >= STASH_CAPACITY:
        raise ValueError('personal_stash_full')
    if not _fits(state, program, hero_id, .5):
        raise ValueError('no_capacity')
    record.stash.append(StashItem(id=POTION[0], name=POTION[1], type='consumable'))

# ---------------------------------------------------------------------- traps


def definition(program, table: str, key: str):
    row = next((r for r in getattr(program, table) if r.id == key), None)
    if row is None:
        raise ValueError(f'unknown_{table[:-1]}')
    return row


def trap_accessible(program, trap, location: str) -> bool:
    """Search/disarm stand at the trap's own location. A candidate-v4 route trap
    with `access: route_ends` is also reachable from its route's other end (BM17)."""
    if trap.location == location:
        return True
    if getattr(trap, 'access', 'own_location') != 'route_ends' or not isinstance(trap.trigger, c.RouteTrigger):
        return False
    route = definition(program, 'routes', trap.trigger.route)
    return location in {route.start, route.end}


def trap_state(state: State, trap_id: str) -> TrapState:
    return state.traps[trap_id]


def armed_route_traps(program, state: State, route_id: str) -> list:
    return [t for t in program.traps if isinstance(t.trigger, c.RouteTrigger)
            and t.trigger.route == route_id and state.traps[t.id].status == 'armed']


def search(state: State, program, trap_id: str, rng: random.Random) -> list[Roll]:
    trap = definition(program, 'traps', trap_id)
    if not trap_accessible(program, trap, state.location):
        raise ValueError('trap_not_here')
    if trap.discovery.requires_light and not services.has_light(state, 0):
        raise ValueError('search_requires_light')
    heroes = [key for key in state.party.units if services.eligible(state, key, visual=True)]
    if not heroes:
        raise ValueError('no_visual_searcher')
    top = max(t.minimum_total for t in trap.discovery.tiers)
    rolls = [services.roll_check(state, rng, key, 'perception', top) for key in heroes]
    record = state.traps[trap_id]
    best = max(roll.total for roll in rolls)
    record.best_total = best if record.best_total is None else max(record.best_total, best)
    record.found = [t.id for t in trap.discovery.tiers if t.minimum_total <= record.best_total]
    record.searches += 1
    return rolls


def _tool_check(state: State, rng: random.Random, hero_id: str, skill: str, tool: str, dc: int) -> Roll:
    """Equipment → Tool Proficiency: tool proficiency adds PB; skill proficiency
    too gives Advantage. Dax-quality tools add +1 (declared adaptation)."""
    record, unit = state.party.records[hero_id], state.party.units[hero_id]
    tool_proficient = tool in unit.tools
    skill_proficient = skill in unit.skills
    extra = unit.proficiency_bonus if tool_proficient and not skill_proficient else 0
    extra += 1 if count(record, tool, 'dax') else 0
    result = resolve_skill_check(Dice(rng), unit, skill, dc=dc,
                                 advantage=tool_proficient and skill_proficient,
                                 extra_bonus=extra, roster=list(state.party.units.values()))
    return Roll(hero=hero_id, d20=result.d20, total=result.total, success=result.success)


def trigger(state: State, program, trap, targets: list[str], rng: random.Random) -> None:
    """One damage roll for all targets; each saves; half damage (rounded down) on
    a success; a failed save also applies the declared timed condition.

    Candidate v5 (BM20, Poisoned Darts): `damage.count` first rolls the number of
    darts, then each dart's damage dice, once per firing for every target; a
    success takes no damage (`on_success: no_damage`); `rearm_until` goes inert
    once the persistent firing count reaches `max_triggers`."""
    dice = Dice(rng)
    count = getattr(trap.damage, 'count', None)
    attacks = dice.roll(count.dice, count.die) if count is not None else 1
    rolled = dice.roll(trap.damage.dice * attacks, trap.damage.die)
    simulation = services._simulation(state, rng)
    ability = ABBREVIATION[trap.save.ability]
    for key in targets:
        unit = state.party.units[key]
        if unit.dead:
            continue  # "Every living hero": a dying hero crosses with the party.
        condition = trap.condition.condition if trap.condition else None
        save = resolve_save(dice, score=getattr(unit, trap.save.ability), dc=trap.save.dc,
                            ability=ability, target=unit, condition=condition)
        amount = (0 if trap.on_success == 'no_damage' else rolled // 2) if save.success else rolled
        simulation._hurt(unit, amount, dice, damage_type=trap.damage.damage_type)
        if (not save.success and trap.condition and unit.hp > 0
                and trap.condition.condition not in unit.condition_immunities):
            if trap.condition.condition not in unit.conditions:
                unit.conditions.append(trap.condition.condition)
            unit.timed_conditions[trap.condition.condition] = max(
                unit.timed_conditions.get(trap.condition.condition, 0), trap.condition.duration_rounds)
    services._sync_hp(state)
    record = state.traps[trap.id]
    record.triggers += 1
    if trap.reset == 'inert_after_trigger':
        record.status = 'inert'
    elif trap.reset == 'rearm_until' and record.triggers >= trap.max_triggers:
        record.status = 'inert'
    if state.party.units and not any(u.hp > 0 and not u.dead for u in state.party.units.values()):
        state.mode = 'defeated'


def _carries_class(record, classes) -> bool:
    for stack in record.carried:
        if stack.qty <= 0:
            continue
        if stack.id == 'thieves_tools' and 'thieves_tools' in classes:
            return True
        weapon = WEAPONS.get(stack.id)
        if weapon and f'{weapon.damage_type}_weapon' in classes:
            return True
    return False


def disarm(state: State, program, trap_id: str, method_id: str, hero_id: str | None,
           rng: random.Random) -> bool:
    trap = definition(program, 'traps', trap_id)
    record = state.traps[trap_id]
    method = next((m for m in trap.disarm if m.id == method_id), None)
    if not trap_accessible(program, trap, state.location) or method is None:
        raise ValueError('trap_not_here')
    if record.status != 'armed':
        raise ValueError('trap_not_armed')
    if method.requires_tier not in record.found:
        raise ValueError('trap_not_found')
    if trap.discovery.requires_light and not services.has_light(state, 0):
        raise ValueError('disarm_requires_light')
    living = [key for key in sorted(state.party.records) if services.eligible(state, key)]
    if isinstance(method, c.ItemClassDisarm):
        if not any(_carries_class(state.party.records[key], method.classes) for key in living):
            raise ValueError('disarm_item_required')
        record.status = 'disarmed'
        return True
    if getattr(method, 'method', '') == 'no_item':
        record.status = 'disarmed'  # v5: no roll and no item (for example plugging holes).
        return True
    if isinstance(method, c.ConsumeItemDisarm):
        carrier = next((key for key in ([hero_id] if hero_id else living)
                        if key in living and count(state.party.records[key], method.item) >= method.quantity), None)
        if carrier is None:
            raise ValueError('disarm_item_required')
        remove_units(state.party.records[carrier], method.item, method.quantity)
        record.status = 'disarmed'
        return True
    hero, _ = _hero(state, hero_id)
    if not count(hero, method.tool):
        raise ValueError('disarm_tool_required')
    roll = _tool_check(state, rng, hero_id, method.skill, method.tool, method.dc)
    if roll.success:
        record.status = 'disarmed'
        return True
    trigger(state, program, trap, [hero_id], rng)
    return False

# ------------------------------------------------------------------ containers


def _box(state: State, program, container_id: str):
    box = definition(program, 'containers', container_id)
    if box.location != state.location:
        raise ValueError('container_not_here')
    if box.requires_light and not services.has_light(state, 0):
        raise ValueError('container_requires_light')
    return box, state.containers[container_id]


def pick_lock(state: State, program, container_id: str, hero_id: str | None, rng: random.Random) -> bool:
    box, record = _box(state, program, container_id)
    if record.status != 'locked':
        raise ValueError('container_not_locked')
    hero, _ = _hero(state, hero_id)
    if not count(hero, box.lock.tool):
        raise ValueError('lock_tool_required')
    if box.trap and state.traps[box.trap].status == 'armed':
        # Poisoned Needle: opening the lock improperly triggers it first.
        trigger(state, program, definition(program, 'traps', box.trap), [hero_id], rng)
    roll = _tool_check(state, rng, hero_id, box.lock.skill, box.lock.tool, box.lock.dc)
    if roll.success:
        record.status, record.opened_by = 'open', 'pick'
        _grant_on_open(state, program, box, record, hero_id)
    return roll.success


def force(state: State, program, container_id: str) -> str | None:
    """Open with no roll; returns the encounter its noise starts, if any."""
    box, record = _box(state, program, container_id)
    if record.status != 'locked':
        raise ValueError('container_not_locked')
    if not any(services.eligible(state, key) for key in state.party.units):
        raise ValueError('eligible_exploration_party_required')
    record.status, record.opened_by = 'open', 'force'
    _grant_on_open(state, program, box, record, None)
    noise = box.force.noise
    if noise and state.encounters[noise.encounter] == 'unresolved':
        return noise.encounter
    return None


def receiver(state: State, program, box, opener: str | None) -> str | None:
    """The opener if eligible with room, else the first eligible hero with room."""
    needs = len(box.contents.items)
    order = ([opener] if opener else []) + sorted(state.party.records)
    for key in order:
        if key in state.party.records and services.eligible(state, key):
            record = state.party.records[key]
            if needs == 0 or (len(record.stash) + needs <= STASH_CAPACITY
                              and _fits(state, program, key, .5 * needs)):
                return key
    return None


def _grant_on_open(state: State, program, box, record: ContainerState, opener: str | None) -> None:
    if box.contents_policy != 'granted_on_open':
        return
    hero = receiver(state, program, box, opener)
    if hero is None:
        raise ValueError('no_capacity')
    for item in box.contents.items:
        if item == 'potion_of_healing':
            _give_potion(state, program, hero)
    receive(state, hero, box.contents.gp)
    record.taken = True


def take_contents(state: State, program, container_id: str, hero_id: str | None) -> None:
    box, record = _box(state, program, container_id)
    if record.status != 'open' or record.taken:
        raise ValueError('container_contents_unavailable')
    _hero(state, hero_id)
    for item in box.contents.items:
        if item == 'potion_of_healing':
            _give_potion(state, program, hero_id)
    receive(state, hero_id, box.contents.gp)
    record.taken = True

# -------------------------------------------------------------- shop / service


def shop_offers(program, shop, state: State | None = None) -> list[dict]:
    rows = []
    faction_id = getattr(shop, 'faction_id', None)
    for stock in shop.stock:
        if stock.item in BUNDLES:
            item, qty, cost = BUNDLES[stock.item]
        else:
            item, qty, cost = stock.item, 1, COST_CP[stock.item]
        quality = shop.quality if shop.quality and item in QUALITY_ITEMS else None
        base_price = buy_price_gp(cost, shop.markup_percent)
        price_gp = (
            services.vendor_price_gp(state, base_price, faction_id=faction_id)
            if state is not None and faction_id
            else base_price
        )
        rows.append(dict(offer=stock.item, item=item, qty=qty, quality=quality,
                         price_gp=price_gp, name=stock.name))
    return rows


def buy(state: State, program, shop_id: str, offer_id: str, hero_id: str | None) -> dict:
    shop = definition(program, 'shops', shop_id)
    if shop.location != state.location:
        raise ValueError('shop_not_here')
    offer = next((o for o in shop_offers(program, shop, state=state) if o['offer'] == offer_id), None)
    if offer is None:
        raise ValueError('not_in_stock')
    record, _ = _hero(state, hero_id)
    if not _fits(state, program, hero_id, unit_weight(offer['item']) * offer['qty']):
        raise ValueError('no_capacity')
    pay(state, offer['price_gp'])
    add_stack(record, offer['item'], offer['qty'], offer['quality'])
    return offer


def sale_price(item: str) -> int | None:
    """Selling Equipment: floor(cost / 2) in whole gp; None when not saleable."""
    cost = COST_CP.get(item)
    if item in MAGIC_ITEMS or cost is None:
        return None
    price = sell_price_gp(cost)
    return price or None


def saleable(record, item: str, quality) -> int:
    """Unequipped copies of this exact (item, quality) that may be sold."""
    owned, dax = count(record, item, quality), count(record, item, 'dax')
    equipped = equipped_count(record, item)
    if quality == 'dax':
        return max(0, owned - min(owned, equipped))
    return max(0, owned - max(0, equipped - dax))


def shop_buys_item(shop, item: str) -> bool:
    if getattr(shop, 'buys_scope', 'priced_equipment') != 'stock':
        return True
    return item in {BUNDLES[s.item][0] if s.item in BUNDLES else s.item for s in shop.stock}


def sell(state: State, program, shop_id: str, hero_id: str | None, item: str, quality=None) -> int:
    shop = definition(program, 'shops', shop_id)
    if shop.location != state.location or shop.buys is None:
        raise ValueError('shop_not_buying')
    record, unit = _hero(state, hero_id)
    price = sale_price(item)
    if price is None or not shop_buys_item(shop, item):
        raise ValueError('not_saleable')
    if record.light_state.get('lit') == item:
        raise ValueError('item_in_use')
    if saleable(record, item, quality) < 1:
        raise ValueError('item_equipped_or_missing')
    remove_units(record, item, 1, quality)
    gear.validate(record)
    gear.apply_stats(record, unit, record)
    receive(state, hero_id, price)  # Quality items sell at the base rate.
    return price


def use_service(state: State, program, service_id: str, hero_id: str | None) -> None:
    service = definition(program, 'services', service_id)
    if service.location != state.location:
        raise ValueError('service_not_here')
    _hero(state, hero_id)
    price_gp = services.vendor_price_gp(
        state,
        service.price_gp,
        faction_id=getattr(service, 'faction_id', None),
    )
    if state.party.currency_gp < price_gp:
        raise ValueError('insufficient_gold')
    if service.item == 'potion_of_healing':
        _give_potion(state, program, hero_id)
    pay(state, price_gp)


def transfer(state: State, program, sender: str, recipient: str, item: str, quality=None) -> None:
    """Quality-preserving personal transfer for v2 districts (legacy transfer keeps
    its existing behavior). Equipped copies stay with their owner."""
    if sender == recipient or sender not in state.party.records or recipient not in state.party.records:
        raise ValueError('invalid_transfer')
    if not services.eligible(state, recipient):
        raise ValueError('ineligible_recipient')
    source = state.party.records[sender]
    if source.light_state.get('fuel', {}).get(item, 0):
        raise ValueError('Use up this loaded light before transferring or dropping it.')
    if saleable(source, item, quality) < 1:
        raise ValueError('item_equipped_or_missing')
    if not _fits(state, program, recipient, unit_weight(item)):
        raise ValueError('The recipient cannot carry that item.')
    removed_charges = remove_units(source, item, 1, quality)
    gear.validate(source)
    add_stack(state.party.records[recipient], item, 1, quality, charges=removed_charges)
    for key in (sender, recipient):
        gear.apply_stats(state.party.records[key], state.party.units[key], state.party.records[key])


__all__ = ['ContainerState', 'TrapState', 'buy', 'carried_weight', 'dax_equipped', 'disarm', 'force',
           'pick_lock', 'search', 'sell', 'shop_offers', 'take_contents', 'transfer', 'trigger',
           'use_service']
