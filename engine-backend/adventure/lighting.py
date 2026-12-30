"""Authored locations and owned mundane light. Equipment, SRD_CC_v5.2.pdf; NOTICE."""
import gear
from models import ItemStack, WorldActionView
from srd.carried_light import FUEL_ROUNDS, LIGHTS, PACK_LIGHTS, consume, held, projection, quantity, unpack


class LightingWorld:
    def _light_reason(self, slot, op, item):
        record = slot.record
        if self.quest_failed:
            return self._failure_reason()
        if self.mode == 'explore' and self.dialogue_node:
            return 'Finish the conversation first.'
        if not record or self.party_hp[slot.id][0] <= 0:
            return 'A conscious bearer is required.'
        from srd.feature_rules import incapacitated
        from srd.spells_l4_l6.magic_jar import other_body
        actor = (self.game.units if self.mode == 'combat' else self._resource_units()).get(slot.id)
        if actor and (incapacitated(actor) or other_body(actor)):
            return 'This hero cannot use a held light now.'
        if self.mode == 'combat':
            unit = self.game.units.get(slot.id)
            if op in {'unpack', 'claim', 'supply'}:
                return 'Manage supplies outside combat.'
            if self.game.deployment_pending or self.game._pending or self.game.pending_decision:
                return 'Finish formation or playback first.'
            if not unit or not self.game._is_own_turn(unit):
                return "Wait for this hero's turn."
            if incapacitated(unit) or other_body(unit):
                return 'This hero cannot use a held light now.'
            if op == 'snuff':
                if not (unit.action_available or unit.extra_action):
                    return 'An Action is required.'
            elif not unit.bonus_available:
                return 'A Bonus Action is required.'
        if op == 'unpack':
            return None if item in PACK_LIGHTS and quantity(record, item) else 'That pack is not carried.'
        if op == 'supply':
            if record.light_state.get('supplies_checked') or any(quantity(record, i) for i in {*LIGHTS, *PACK_LIGHTS}):
                return 'Starting light supplies have already been provided.'
            return None
        if op == 'claim':
            return None if self.inventory.get('item.lantern', 0) else 'The party has no unassigned lantern.'
        if item not in LIGHTS or not quantity(record, item) or item not in held(record):
            return 'Equip this light in a hand first.'
        lit = record.light_state.get('lit')
        if op in {'snuff', 'hood'}:
            return None if lit == item and (op != 'hood' or item == 'hooded_lantern') else 'That light is not burning.'
        if op != 'ignite':
            return 'Unknown light action.'
        if lit:
            return 'Extinguish the current light first.'
        if not quantity(record, 'tinderbox') and not (self.mode == 'explore' and self._location().kindling_fire):
            return 'A Tinderbox or an authored fire is required.'
        if item != 'torch' and not record.light_state.get('fuel', {}).get(item, 0) and not quantity(record, 'oil'):
            return 'A flask of Oil is required; transfer one from another hero.'
        return None

    def _light_actions(self):
        rows = []
        if self.dialogue_node:
            return rows
        for slot in self.party_slots:
            record = slot.record
            if not record:
                continue
            choices = []
            if self.mode == 'explore':
                if not record.light_state.get('supplies_checked') and not any(quantity(record, i) for i in {*LIGHTS, *PACK_LIGHTS}):
                    choices.append(('supply', 'torch', 'Collect missing light kit: 2 torches, oil, tinderbox (once for older heroes)'))
                choices += [('unpack', p, 'Unpack light supplies: ' + gear.name(p))
                            for p in PACK_LIGHTS if quantity(record, p)]
                if self.inventory.get('item.lantern', 0):
                    choices.append(('claim', 'hooded_lantern', "Carry Hallam's lantern"))
            for item in LIGHTS:
                if not quantity(record, item):
                    continue
                if record.light_state.get('lit') == item:
                    minutes = (record.light_state['fuel'][item] + 9) // 10
                    choices.append(('snuff', item, f'Extinguish {gear.name(item)} ({minutes} min fuel)'))
                    if item == 'hooded_lantern':
                        choices.append(('hood', item, ('Raise' if record.light_state.get('hooded') else 'Lower') + ' lantern hood'))
                else:
                    fire = ' at the fire' if self.mode == 'explore' and self._location().kindling_fire else ''
                    choices.append(('ignite', item, f'Light {gear.name(item)}{fire}'))
            for op, item, label in choices:
                reason = self._light_reason(slot, op, item)
                cost = ' — Action' if op == 'snuff' else ' — Bonus Action' if op in {'ignite', 'hood'} else ''
                rows.append(WorldActionView(id=f'light:{op}:{slot.id}:{item}',
                    label=f'{label} ({slot.name}){cost}', verb='light', enabled=reason is None, reason=reason))
        return rows

    def _light_action(self, action):
        parts = action.split(':')
        if len(parts) != 4:
            raise ValueError('Invalid light action.')
        _, op, uid, item = parts
        slot = next((s for s in self.party_slots if s.id == uid and s.record), None)
        if not slot:
            raise ValueError('Choose a saved hero.')
        reason = self._light_reason(slot, op, item)
        if reason:
            raise ValueError(reason)
        record = slot.record
        if op == 'supply':
            loads, _ = self._cargo_loads()
            if loads[uid] + 4 > gear.capacity(record):
                raise ValueError('Make room for four pounds of light supplies first.')
            record.light_state['supplies_checked'] = True
            for key, count in {'torch': 2, 'oil': 1, 'tinderbox': 1}.items():
                record.carried.append(ItemStack(id=key, name=gear.name(key), qty=count))
        elif op == 'unpack':
            unpack(record, item)
            record.light_state['supplies_checked'] = True
        elif op == 'claim':
            # Same two-pound item, changing ownership, not a second reward.
            loads, _ = self._cargo_loads()
            if loads[uid] + 2 > gear.capacity(record):
                raise ValueError('The bearer needs two pounds of free capacity.')
            self.inventory['item.lantern'] -= 1
            record.carried.append(ItemStack(id='hooded_lantern', name='Hooded Lantern'))
        elif op == 'hood':
            record.light_state['hooded'] = not record.light_state.get('hooded', False)
        elif op == 'snuff':
            record.light_state.pop('lit', None)
        elif op == 'ignite':
            fuel = record.light_state.setdefault('fuel', {})
            if not fuel.get(item, 0):
                if item != 'torch':
                    consume(record, 'oil')
                fuel[item] = FUEL_ROUNDS[item]
            record.light_state['lit'] = item
        if self.mode == 'combat':
            unit = self.game.units[uid]
            if op == 'snuff':
                self.game._consume_action(unit, magic=False)
            else:
                unit.bonus_available = False
            self.game._disarm()
        else:
            self._elapse(1)
        self._sync_lights(refresh_stats=True)
        verb = {'supply': 'collects missing light supplies', 'unpack': 'unpacks',
                'claim': 'takes', 'hood': 'adjusts the hood of', 'snuff': 'extinguishes',
                'ignite': 'lights'}[op]
        self._note_learned(f'{slot.name} {verb} {gear.name(item)}.')

    def _tick_lights(self, rounds):
        for slot in self.party_slots:
            record = slot.record
            if not record or not record.light_state.get('lit'):
                continue
            item = record.light_state['lit']
            fuel = record.light_state['fuel']
            fuel[item] = max(0, fuel[item] - rounds)
            if not fuel[item]:
                record.light_state.pop('lit', None)
                if item == 'torch':
                    consume(record, 'torch')
                    if not quantity(record, 'torch'):
                        for preset in record.equipped.weapon_sets:
                            if preset.main_hand == 'torch':
                                preset.main_hand = None
                            if preset.off_hand == 'torch':
                                preset.off_hand = None
                        gear.validate(record)
                self._note_learned(f'{slot.name}: {gear.name(item)} has run out of fuel.')
                self._sync_lights(refresh_stats=True)

    def _sync_lights(self, refresh_stats=False):
        held_torches: set[str] = set()
        for slot in self.party_slots:
            if not slot.record:
                continue
            if quantity(slot.record, 'torch') > 0 and 'torch' in held(slot.record):
                held_torches.add(slot.id)
            unit = (self.game.units if self.mode == 'combat' else self._resource_units()).get(slot.id)
            if unit:
                if refresh_stats:
                    gear.apply_stats(slot.record, unit, slot.record)
                unit.carried_light = projection(slot.record)
                from srd.species import species_darkvision
                unit.darkvision_feet = species_darkvision(slot.record.species_id, slot.record.lineage)
        # District light hosts (Blackmarsh) have no tactical game; only WorldSession does.
        game = getattr(self, 'game', None)
        if hasattr(game, 'w4_held_torch_ids'):
            game.w4_held_torch_ids = held_torches
        if hasattr(game, 'w4_continual_flame_purse_ok') and hasattr(self, '_w4_continual_flame_afford'):
            game.w4_continual_flame_purse_ok = self._w4_continual_flame_afford()[0]

    def _apply_combat_torch_events(self):
        game = getattr(self, 'game', None)
        cf_casts = int(getattr(game, 'w4_continual_flame_casts', 0) or 0)
        if cf_casts > 0 and hasattr(self, '_w4_spend_continual_flame_cost'):
            game.w4_continual_flame_casts = 0
            for _ in range(cf_casts):
                if self._w4_continual_flame_afford()[0]:
                    self._w4_spend_continual_flame_cost()
        events = list(getattr(game, 'w4_torch_events', []))
        if not events:
            return
        self.game.w4_torch_events.clear()
        changed = False
        for target_id, op in events:
            slot = next((s for s in self.party_slots if s.id == target_id and s.record), None)
            if slot is None:
                continue
            rec = slot.record
            if op == 'ignite':
                fuel = rec.light_state.setdefault('fuel', {})
                if not fuel.get('torch', 0):
                    fuel['torch'] = FUEL_ROUNDS['torch']
                rec.light_state['lit'] = 'torch'
                changed = True
            elif op == 'snuff' and rec.light_state.get('lit') == 'torch':
                rec.light_state.pop('lit', None)
                changed = True
        if changed:
            self._sync_lights(refresh_stats=True)

    def _location_is_dark(self):
        loc = self._location()
        lighting = loc.lighting
        if lighting is None:
            encounter = next((e for e in self.ir.encounters if e.location == loc.id), None)
            lighting = encounter.terrain.lighting if encounter else None
        return self.game.arena_dark if self.mode == 'combat' else lighting in {'dark', 'none_but_carried'}

    def _active_light_bearers(self):
        from srd.w4_utility import unit_magical_light_label
        units = self.game.units if self.mode == 'combat' else self._resource_units()
        bearers = []
        for slot in self.party_slots:
            if slot.record and projection(slot.record):
                bearers.append(slot.name)
                continue
            unit = units.get(slot.id)
            label = unit_magical_light_label(unit) if unit is not None else None
            if label:
                bearers.append(f'{slot.name} ({label})')
        return bearers

    def _dark_without_light(self):
        return self._location_is_dark() and not self._active_light_bearers()

    def _lighting_description(self):
        loc = self._location()
        dark = self._location_is_dark()
        carried = self._active_light_bearers()
        if dark:
            return ('It is quite dark here; without light there is little to see. '
                    'Darkvision can help within its range. Use an equipped light or light spell from the controls below.'
                    if not carried else 'It is dark beyond the carried light. Light bearers: ' + ', '.join(carried) + '.')
        if loc.kindling_fire:
            return 'The peat fire lights the room. You can kindle a held torch, lamp or lantern here.'
        return ''
