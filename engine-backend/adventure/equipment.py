"""Persistent equipment, grouped salvage and authored cache interactions.

Rules: Equipment / Thieves' Tools / Breaking Objects / Carrying Capacity,
rules/SRD_CC_v5.2.pdf; see NOTICE. Cache pacing and traps are authored adaptations.
"""
from collections import Counter
from copy import deepcopy

import gear
from models import CharacterRecord, EquippedGear, ItemStack, Unit, WorldActionView
from srd.checks import resolve_skill_check
from srd.equipment import WEAPONS


def borrowed_body(host, unit_id) -> bool:
    """Magic Jar p. 146: the worn and held gear belongs to the body, not the soul.

    A function, because district sessions run `_gear_action` on a smaller host object.
    """
    from srd.spells_l4_l6.magic_jar import state
    units = host.game.units if host.mode == 'combat' else host._resource_units()
    unit = units.get(unit_id)
    return unit is not None and state(unit) is not None


class EquipmentWorld:
    def _gear_init(self, saved=None):
        self.equipment_state = deepcopy(saved or {})
        for key in ('sources', 'perception', 'durability', 'traps', 'records', 'alerted'):
            self.equipment_state.setdefault(key, {})
        for slot in self.party_slots:
            if slot.record and slot.id in self.equipment_state['records']:
                row = self.equipment_state['records'][slot.id]
                slot.record.equipped = EquippedGear.model_validate(row['equipped'])
                slot.record.carried = [ItemStack.model_validate(i) for i in row['carried']]
                slot.record.light_state = deepcopy(row.get('light_state', {}))
            if slot.record:
                gear.normalize(slot.record)

    def _gear_snapshot(self):
        result = deepcopy(self.equipment_state)
        result['records'] = {s.id: dict(equipped=s.record.equipped.model_dump(),
            light_state=deepcopy(s.record.light_state),
            carried=[i.model_dump() for i in s.record.carried]) for s in self.party_slots if s.record}
        return result

    def _source(self, key, label, items):
        sources = self.equipment_state['sources']
        if key not in sources:
            sources[key] = dict(label=label, location=self.location_id, items=dict(Counter(items)))

    def _salvage(self, units, encounter_id):
        # Only actual dead combatants; fleeing/surrendering living actors retain their gear.
        items = []
        for unit in units:
            if unit.controller != 'ai' or unit.bystander or unit.hp > 0:
                continue
            items.extend(getattr(unit, 'recoverable_gear', []))
        if items:
            self._source('encounter.' + encounter_id, 'Equipment left after the encounter', items)

    def _gear_views(self):
        from srd import w7_equipment as w7
        rows = []
        loads, cargo = self._cargo_loads()
        for slot in self.party_slots:
            record = slot.record
            if not record:
                continue
            gear.normalize(record)
            unit = (self.game.units if self.mode == 'combat' else self._resource_units()).get(slot.id)
            active_idx = record.equipped.active_set
            other_idx = 1 - active_idx
            cost = w7.switch_interaction_cost(
                record.equipped.weapon_sets[active_idx],
                record.equipped.weapon_sets[other_idx],
                free_available=w7.unit_free_weapon_available(unit),
            )
            base_reason = None if self.mode == 'explore' else self._combat_hand_base_reason(slot.id)
            can_act = bool(unit and (unit.action_available or unit.extra_action))
            rows.append(dict(id=slot.id, name=slot.name, weight=loads[slot.id], cargo=cargo[slot.id],
                armor_class=unit.armor_class if unit else 10, attack_name=unit.attack_name if unit else '',
                capacity=gear.capacity(record), equipped=record.equipped.model_dump(),
                carried=[dict(id=i.id, name=i.name, qty=i.qty, weight=gear.WEIGHTS.get(i.id, 1)) for i in record.carried],
                options={s: w7.slot_option_entries(record, s)
                         for s in (*gear.BODY_SLOTS, 'main_hand', 'off_hand')},
                can_manage=self.mode == 'explore' and not self.quest_failed and not borrowed_body(self, slot.id),
                can_switch=not self.quest_failed and not borrowed_body(self, slot.id) and (self.mode == 'explore' or self._switch_allowed(slot.id)),
                switch_reason=self._failure_reason() if self.quest_failed else
                    'Return to your own body first.' if borrowed_body(self, slot.id) else
                    None if self.mode == 'explore' else self._switch_reason(slot.id),
                switch_cost=cost if self.mode == 'combat' else 'free',
                free_weapon_available=w7.unit_free_weapon_available(unit) if self.mode == 'combat' else True,
                armor_warnings=w7.armor_warnings(record),
                armor_timing_note=w7.armor_timing_note(record.equipped.armor),
                combat_hand_actions=(
                    w7.combat_hand_actions(record, unit, base_reason=base_reason, can_use_action=can_act)
                    if self.mode == 'combat' and not self.quest_failed else []
                ),
                switch_note='1-weapon draw/stow is free once/turn; 2-weapon swaps and Shield don/doff spend an Action.'))
        return rows

    def _loot_views(self):
        return [dict(id=k, label=v['label'], items=[dict(id=i, name=self.item_names.get(i, gear.name(i)), qty=n,
                weight=self._item_weight(i)) for i,n in v['items'].items() if n > 0])
            for k,v in self.equipment_state['sources'].items()
            if v['location'] == self.location_id and any(n > 0 for n in v['items'].values())]

    def _combat_hand_base_reason(self, unit_id):
        unit = self.game.units.get(unit_id)
        if not unit:
            return 'No combatant available.'
        if unit.hp <= 0 or set(unit.conditions) & {'incapacitated', 'paralyzed', 'unconscious'}:
            return 'Incapacitated creatures cannot switch weapons.'
        if self.game._pending or self.game.pending_decision:
            return 'Wait for movement or combat to finish.'
        from srd.grapple import held_by
        if held_by(unit, self.game.units.values()):
            return 'Release held creatures before switching weapon sets.'
        if getattr(self.game, 'deployment_pending', False):
            return 'Confirm formation before switching weapons.'
        from srd.spells_l4_l6.magic_jar import other_body
        if other_body(unit):
            return 'Return to your normal form before switching weapons.'
        if self.game.active_side != 'player' or (self.game.initiative_order and self.game.active_unit_id != unit_id):
            return "Wait for this hero's turn."
        return None

    def _switch_allowed(self, unit_id):
        return self._switch_reason(unit_id) is None

    def _switch_reason(self, unit_id):
        from srd import w7_equipment as w7
        slot = next((s for s in getattr(self, 'party_slots', []) if s.id == unit_id and s.record), None)
        if slot and slot.record.light_state.get('lit'):
            other = slot.record.equipped.weapon_sets[1 - slot.record.equipped.active_set]
            if slot.record.light_state['lit'] not in {other.main_hand, other.off_hand}:
                return 'Extinguish the held light before switching to a set without it.'
        base_reason = self._combat_hand_base_reason(unit_id)
        if base_reason is not None:
            return base_reason
        unit = self.game.units.get(unit_id)
        cost = 'action'
        if slot and slot.record:
            gear.normalize(slot.record)
            cur = slot.record.equipped.weapon_sets[slot.record.equipped.active_set]
            other = slot.record.equipped.weapon_sets[1 - slot.record.equipped.active_set]
            cost = w7.switch_interaction_cost(cur, other, free_available=w7.unit_free_weapon_available(unit))
        if cost != 'free' and not (unit.action_available or unit.extra_action):
            return 'Action already spent.'
        return None

    def _gear_action(self, action):
        from srd import w7_equipment as w7
        parts = action.split(':')
        if len(parts) < 4 or parts[1] not in {'loot', 'switch', 'equip', 'drop', 'transfer', 'stow', 'draw', 'shield'}:
            raise ValueError('Invalid equipment action.')
        if (parts[1] in {'equip', 'transfer', 'draw'} and len(parts) < 5):
            raise ValueError('Incomplete equipment action.')
        op = parts[1]
        if op == 'loot':
            if self.mode != 'explore':
                raise ValueError('Collect loot outside combat.')
            source = self.equipment_state['sources'].get(parts[2])
            if not source or source['location'] != self.location_id:
                raise ValueError('That loot is not here.')
            records = [s.record for s in self.party_slots if s.record and self.party_hp[s.id][0] > 0]
            collected = 0
            wanted = parts[3]
            for item, qty in list(source['items'].items()):
                if wanted != '*' and item != wanted:
                    continue
                for _ in range(qty):
                    loads, _cargo, disk_free = self._cargo_loads_with_disk()
                    item_w = self._item_weight(item)
                    eligible = [r for r in records if loads[r.id] + item_w <= gear.capacity(r) + disk_free]
                    if not eligible:
                        break
                    recipient = max(eligible, key=lambda r: gear.capacity(r) - loads[r.id])
                    if item.startswith('item.'):
                        self._grant_item(item)
                    else:
                        recipient.carried.append(ItemStack(id=item, name=gear.name(item)))
                    source['items'][item] -= 1
                    collected += 1
            self._note_learned(f'Collected {collected} equipment item(s). Anything too heavy remains here.')
            return
        slot = next((s for s in self.party_slots if s.id == parts[2] and s.record), None)
        if slot is None:
            raise ValueError('Choose a saved character in this party.')
        record = slot.record
        if borrowed_body(self, slot.id):
            raise ValueError('Return to your own body first.')
        previous = record.model_copy(deep=True)
        candidate = record.model_copy(deep=True)
        gear.normalize(candidate)
        combat_cost = 'none'
        note_text = f'{record.name}: equipment updated.'
        if op == 'switch':
            index = int(parts[3])
            if index not in (0, 1) or index == candidate.equipped.active_set:
                raise ValueError('Choose the other weapon set.')
            if self.mode == 'combat':
                reason = self._switch_reason(slot.id)
                if reason is not None:
                    if reason == 'Action already spent.' or "turn" in reason:
                        raise ValueError('Wait for your turn and an available Action.')
                    raise ValueError(reason)
                unit_now = self.game.units.get(slot.id)
                combat_cost = w7.switch_interaction_cost(
                    candidate.equipped.weapon_sets[candidate.equipped.active_set],
                    candidate.equipped.weapon_sets[index],
                    free_available=w7.unit_free_weapon_available(unit_now),
                )
            candidate.equipped.active_set = index
            note_text = f'{record.name}: switched to weapon set {index + 1}' + (
                ' (free weapon interaction).' if self.mode == 'combat' and combat_cost == 'free'
                else ' (Action).' if self.mode == 'combat' else '.'
            )
        elif op == 'stow':
            hand = parts[3]
            if hand not in {'main_hand', 'off_hand'}:
                raise ValueError('Choose main_hand or off_hand.')
            active_set = candidate.equipped.weapon_sets[candidate.equipped.active_set]
            held = getattr(active_set, hand)
            if not held:
                raise ValueError('That hand is already empty.')
            if held == 'shield':
                raise ValueError('Doffing a Shield requires the Utilize Action (use shield:doff).')
            if self.mode == 'combat':
                base_reason = self._combat_hand_base_reason(slot.id)
                if base_reason is not None:
                    raise ValueError(base_reason)
                unit_now = self.game.units.get(slot.id)
                if w7.unit_free_weapon_available(unit_now):
                    combat_cost = 'free'
                elif unit_now and (unit_now.action_available or unit_now.extra_action):
                    combat_cost = 'action'
                else:
                    raise ValueError('Wait for your turn and an available Action.')
            setattr(active_set, hand, None)
            note_text = f'{record.name}: stowed {gear.name(held)}' + (
                ' (free weapon interaction).' if self.mode == 'combat' and combat_cost == 'free'
                else ' (Utilize Action).' if self.mode == 'combat' else '.'
            )
        elif op == 'draw':
            hand, weapon_id = parts[3], parts[4]
            if hand not in {'main_hand', 'off_hand'}:
                raise ValueError('Choose main_hand or off_hand.')
            if weapon_id not in WEAPONS:
                raise ValueError('Only carried weapons can be drawn into a hand.')
            active_set = candidate.equipped.weapon_sets[candidate.equipped.active_set]
            if getattr(active_set, hand) is not None:
                raise ValueError('That hand already holds an item; stow it first.')
            if self.mode == 'combat':
                base_reason = self._combat_hand_base_reason(slot.id)
                if base_reason is not None:
                    raise ValueError(base_reason)
                unit_now = self.game.units.get(slot.id)
                if w7.unit_free_weapon_available(unit_now):
                    combat_cost = 'free'
                elif unit_now and (unit_now.action_available or unit_now.extra_action):
                    combat_cost = 'action'
                else:
                    raise ValueError('Wait for your turn and an available Action.')
            setattr(active_set, hand, weapon_id)
            note_text = f'{record.name}: drew {gear.name(weapon_id)}' + (
                ' (free weapon interaction).' if self.mode == 'combat' and combat_cost == 'free'
                else ' (Utilize Action).' if self.mode == 'combat' else '.'
            )
        elif op == 'shield':
            mode = parts[3]
            if mode not in {'don', 'doff'}:
                raise ValueError('Choose don or doff for a Shield.')
            active_set = candidate.equipped.weapon_sets[candidate.equipped.active_set]
            if mode == 'don':
                if active_set.off_hand is not None:
                    raise ValueError('Free your off hand before donning a Shield.')
                active_set.off_hand = 'shield'
            else:
                if active_set.off_hand != 'shield':
                    raise ValueError('No Shield is currently donned.')
                active_set.off_hand = None
            if self.mode == 'combat':
                base_reason = self._combat_hand_base_reason(slot.id)
                if base_reason is not None:
                    raise ValueError(base_reason)
                unit_now = self.game.units.get(slot.id)
                if not (unit_now and (unit_now.action_available or unit_now.extra_action)):
                    raise ValueError('Donning or doffing a Shield requires an available Action (Utilize).')
                combat_cost = 'action'
            verb_word = 'donned' if mode == 'don' else 'doffed'
            note_text = f'{record.name}: {verb_word} Shield' + (' (Utilize Action).' if self.mode == 'combat' else '.')
        else:
            if self.mode != 'explore':
                if op == 'equip' and parts[3] == 'armor':
                    new_armor = None if parts[4] == '-' else parts[4]
                    raise ValueError(w7.armor_don_doff_reason(record.equipped.armor, new_armor))
                raise ValueError('Manage equipment outside combat.')
            if op == 'equip':
                target, item = parts[3], parts[4]
                item = None if item == '-' else item
                if target not in (*gear.BODY_SLOTS, 'main_hand', 'off_hand'):
                    raise ValueError('Unknown equipment slot.')
                if item and item not in w7.slot_option_ids(candidate, target):
                    raise ValueError('That item does not fit this slot.')
                if target in ('main_hand', 'off_hand'):
                    if len(parts) < 6:
                        raise ValueError('Choose a weapon set.')
                    index = int(parts[5])
                    if index not in (0, 1):
                        raise ValueError('Unknown weapon set.')
                    setattr(candidate.equipped.weapon_sets[index], target, item)
                else:
                    setattr(candidate.equipped, target, item)
            elif op in ('drop', 'transfer'):
                item = parts[3]
                if candidate.light_state.get('fuel', {}).get(item, 0):
                    raise ValueError('Use up this loaded light before transferring or dropping it.')
                owned = next((i for i in candidate.carried if i.id == item and i.qty > 0), None)
                if not owned:
                    raise ValueError('That item is not carried.')
                owned.qty -= 1
                candidate.carried = [i for i in candidate.carried if i.qty > 0]
                gear.validate(candidate)
                if op == 'transfer':
                    other = next((s.record for s in self.party_slots if s.id == parts[4] and s.id != slot.id), None)
                    loads, _cargo = self._cargo_loads()
                    if not other or loads[other.id] + gear.WEIGHTS.get(item, 1) > gear.capacity(other):
                        raise ValueError('The recipient cannot carry that item.')
                    other.carried.append(
                        ItemStack(id=item, name=gear.name(item), quality=owned.quality, charges=owned.charges)
                    )
                else:
                    key = 'dropped.' + self.location_id
                    self._source(key, 'Equipment left here', [])
                    stock = self.equipment_state['sources'][key]['items']
                    stock[item] = stock.get(item, 0) + 1
            else:
                raise ValueError('Unknown equipment action.')
        gear.validate(candidate)
        if candidate.light_state.get('lit'):
            from srd.carried_light import held
            if candidate.light_state['lit'] not in held(candidate):
                raise ValueError('Extinguish the held light before stowing it or switching sets.')
        unit = self.game.units.get(slot.id) if self.mode == 'combat' else self._resource_units().get(slot.id)
        record.equipped, record.carried = candidate.equipped, candidate.carried
        if unit:
            gear.apply_stats(record, unit, previous)
            w7.sync_unit_armor_state(record, unit, reset_movement=(self.mode == 'explore'))
            if self.mode == 'combat':
                if combat_cost == 'free':
                    w7.consume_free_weapon_interaction(unit)
                elif combat_cost == 'action':
                    self.game._consume_action(unit, magic=False)
                self.game._disarm()
        self._note_learned(note_text)

    def _item_weight(self, item):
        found = next((i for i in self.ir.items if i.id == item), None)
        if found and found.weight_lb is not None:
            return found.weight_lb
        return {'item.ration': 2, 'item.potion_healing': .5, 'item.wand': 1,
                'item.crowbar': 5, 'item.pry_bar': 5, 'item.lantern': 2,
                'item.ledger': 5, 'item.burial_ledger': 5}.get(item, gear.WEIGHTS.get(item, 1))

    def _cargo_loads_with_disk(self):
        records = [s.record for s in self.party_slots if s.record]
        loads = {r.id: gear.weight(r) for r in records}
        cargo = {r.id: [] for r in records}
        disk_cap = self._w4_floating_disk_capacity_lb() if hasattr(self, '_w4_floating_disk_capacity_lb') else 0.0
        disk_used = 0.0
        if not records:
            return loads, cargo, max(0.0, disk_cap)
        caps = {r.id: gear.capacity(r) for r in records}
        # Shared quest/consumable ownership is assigned deterministically without
        # duplicating the stock that existing consumable resolvers consume.
        # Active Floating Disk (SRD 5.2 p. 133) bears up to 500 lb before burdening heroes.
        disk_items = 0.0
        for item, qty in sorted(self.inventory.items()):
            w = self._item_weight(item)
            for _ in range(max(0, qty)):
                if disk_cap > 0 and disk_used + w <= disk_cap:
                    disk_used += w
                    disk_items += w
                else:
                    r = max(records, key=lambda r: caps[r.id] - loads[r.id])
                    loads[r.id] += w
                    cargo[r.id].append(self.item_names.get(item, item))
        # Coin Values / Coins: fifty coins weigh one pound, pinned SRD Equipment.
        money_cp = max(0, self.currency * (10 if self._is_mill() else 100) + self.currency_remainder_cp)
        gold, rest = divmod(money_cp, 100)
        silver, copper = divmod(rest, 10)
        coin_load = {r.id: 0 for r in records}
        rem_coins = gold + silver + copper
        if disk_cap > 0 and rem_coins > 0 and disk_used + .02 <= disk_cap:
            n_disk = min(rem_coins, int((disk_cap - disk_used) / .02))
            while n_disk > 0 and disk_used + n_disk * .02 > disk_cap:
                n_disk -= 1
            while n_disk < rem_coins and disk_used + (n_disk + 1) * .02 <= disk_cap:
                n_disk += 1
            if n_disk > 0:
                disk_used += n_disk * .02
                disk_items += n_disk * .02
                rem_coins -= n_disk
        if rem_coins > 0:
            k = len(records)
            if k == 1:
                rid = records[0].id
                loads[rid] += rem_coins * .02
                coin_load[rid] += rem_coins
            else:
                slacks = [caps[r.id] - loads[r.id] for r in records]
                added = [0] * k
                while rem_coins > 0:
                    if rem_coins <= 32:
                        for _ in range(rem_coins):
                            best = 0
                            best_s = slacks[0]
                            for idx in range(1, k):
                                if slacks[idx] > best_s:
                                    best_s = slacks[idx]
                                    best = idx
                            slacks[best] -= .02
                            added[best] += 1
                        rem_coins = 0
                        break
                    top = max(slacks)
                    active = [idx for idx in range(k) if top - slacks[idx] < .02 - 1e-12]
                    inactive = [idx for idx in range(k) if idx not in active]
                    if inactive:
                        min_active = min(slacks[idx] for idx in active)
                        max_inactive = max(slacks[idx] for idx in inactive)
                        gap = min_active - max_inactive
                        rounds = int(gap / .02) - 1
                    else:
                        rounds = rem_coins // k
                    if rounds > 0:
                        rounds = min(rounds, rem_coins // len(active))
                    if rounds > 0:
                        delta = rounds * .02
                        for idx in active:
                            slacks[idx] -= delta
                            added[idx] += rounds
                        rem_coins -= rounds * len(active)
                    else:
                        best = 0
                        best_s = slacks[0]
                        for idx in range(1, k):
                            if slacks[idx] > best_s:
                                best_s = slacks[idx]
                                best = idx
                        slacks[best] -= .02
                        added[best] += 1
                        rem_coins -= 1
                for idx, r in enumerate(records):
                    if added[idx]:
                        loads[r.id] += added[idx] * .02
                        coin_load[r.id] += added[idx]
        for r in records:
            if coin_load[r.id]:
                cargo[r.id].append(f'Shared coins ({coin_load[r.id] / 50:g} lb)')
        if disk_cap > 0:
            for r in records:
                over = loads[r.id] - caps[r.id]
                if over > 0 and disk_used < disk_cap:
                    offload = min(over, disk_cap - disk_used)
                    loads[r.id] = round(loads[r.id] - offload, 4)
                    disk_used += offload
                    cargo[r.id].append(f'Floating Disk: bearing {offload:g} lb overflow')
            if disk_items > 0:
                cargo[records[0].id].append(f'Floating Disk: {round(disk_used, 2):g}/{disk_cap:g} lb')
        return loads, cargo, max(0.0, round(disk_cap - disk_used, 4))

    def _cargo_loads(self):
        loads, cargo, _ = self._cargo_loads_with_disk()
        return loads, cargo

    def _can_carry(self, item):
        records = [s.record for s in self.party_slots if s.record]
        if not records:
            return True  # Diagnostic quartet has no owned inventory records.
        loads, _, disk_free = self._cargo_loads_with_disk()
        item_w = self._item_weight(item)
        return any(loads[r.id] + item_w <= gear.capacity(r) + disk_free for r in records)

    def _overloaded(self):
        loads, _ = self._cargo_loads()
        return any(loads[s.id] > gear.capacity(s.record) for s in self.party_slots if s.record)

    def _perceive_caches(self):
        for c in self.ir.containers:
            if c.location != self.location_id or c.perception_dc is None or c.id in self.revealed_containers:
                continue
            revision = str(bool(c.retry_flag and c.retry_flag in self.flags))
            key = c.id + ':' + revision
            if key in self.equipment_state['perception']:
                continue
            rolls = []
            from srd.barbarian import can_use_primal_knowledge
            for actor in self._party_actors():
                if set(getattr(actor, 'conditions', [])) & {'blinded','unconscious','incapacitated'}:
                    continue
                use_pk = isinstance(actor, Unit) and can_use_primal_knowledge(actor, 'perception')
                result = resolve_skill_check(
                    self.dice, actor, 'perception', dc=c.perception_dc,
                    primal_knowledge=use_pk,
                )
                rolls.append(dict(actor=actor.id, total=result.total, success=result.success))
            if not rolls:
                continue
            self.equipment_state['perception'][key] = rolls
            if any(r['success'] for r in rolls):
                self.revealed_containers.add(c.id)
                self._note_learned('A party member spots a concealed cache.')

    def _cache_trap(self, c, disarm=False):
        if not c.trap_damage or c.id in self.equipment_state['traps']:
            return
        if disarm:
            if not self._has_tools():
                raise ValueError("Thieves' Tools are required.")
            if self._roll_party_skill('thieves_tools', c.trap_dc).success:
                self.equipment_state['traps'][c.id] = 'disarmed'
                self._note_learned('The trap is disarmed.')
                return
        actor = self._best_skill_actor('thieves_tools')
        if actor:
            actor.hp = max(0, actor.hp - c.trap_damage)
            self.party_hp[actor.id] = (actor.hp, actor.hp_max)
            self._note_learned(f'The trap triggers: {actor.name} loses {c.trap_damage} HP.')
        self.equipment_state['traps'][c.id] = 'triggered'
        from adventure.world_spells_l4_l6.magic_jar import settle
        settle(self)
        if not self._living_party():
            self.quest_failed = True

    def _has_tools(self):
        if not any(s.record for s in self.party_slots):
            return any('thieves_tools' in a.tools for a in self._party_actors())
        return any(s.record and any(i.id == 'thieves_tools' and i.qty > 0 for i in s.record.carried)
                   for s in self.party_slots)

    def _cache_reward(self, c):
        # A single meaningful cache pick, authored regional pool, deterministic party fit.
        pool = [i for i in c.gear_pool if i in gear.WEIGHTS]
        records = [s.record for s in self.party_slots if s.record]
        if not pool or not records:
            return
        def score(item):
            best = -1
            for r in records:
                owned = {i.id for i in r.carried}
                if item in owned:
                    continue
                current = WEAPONS.get(r.equipped.weapon)
                if item in WEAPONS:
                    weapon = WEAPONS[item]
                    # Prefer a usable second range option; do not invent class-specific magic.
                    martial = r.class_id in {'fighter','barbarian','paladin','ranger'}
                    simple = item in {'dagger','mace','quarterstaff','sickle','spear','handaxe','shortbow','light_crossbow','club','javelin'}
                    if not (martial or simple or (r.class_id in {'rogue','bard'} and weapon.finesse)):
                        continue
                    fit = 10 + (5 if current and current.attack_kind != weapon.attack_kind else 0)
                    if r.fighting_style == 'archery' and weapon.attack_kind == 'ranged_weapon':
                        fit += 10
                    if r.fighting_style == 'great_weapon_fighting' and weapon.two_handed and weapon.attack_kind == 'melee':
                        fit += 10
                    if r.fighting_style == 'two_weapon_fighting' and weapon.light:
                        fit += 10
                    if current and current.finesse and weapon.finesse:
                        fit += 5
                    best = max(best, fit)
                elif item == 'studded_leather' and r.equipped.armor == 'leather':
                    best = max(best, 25)
                elif item == 'thieves_tools':
                    best = max(best, 20 if 'thieves_tools' in r.tools else -1)
            return best
        eligible = [i for i in pool if score(i) >= 0]
        if eligible:
            chosen = max(eligible, key=score)
            self._source('cache.' + c.id, c.reward_note or 'Cache equipment', [chosen])
