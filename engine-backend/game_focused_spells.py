"""F3 spell consumers. Command / Alter Self, rules/SRD_CC_v5.2.pdf; NOTICE."""
from dataclasses import replace

from models import DecisionOption, ImpactSpec, Vec2
from feature_choices import choose
from srd.focused_spells import APPEARANCES, NATURAL_TYPES, mode, natural_profile, aquatic
from srd.abilities import unit_spell_save_dc
from srd.status import remove_status
from srd.metamagic import begin
from pathfinding import dijkstra_reachable
from combat import chebyshev_distance


class FocusedSpellMixin:
    def _resolve_focused_spell(self, caster, ability, targets, word=None):
        if ability.id == 'command':
            if word is not None:
                command = word  # A monster caster's policy chooses the word (BM12).
            else:
                command, _ = choose(caster, 'command', 'Command',
                    'Next turn: Approach moves toward you; Drop drops the held weapon; Flee moves away; Grovel falls Prone; Halt prevents movement, Action and Bonus Action. Skip cancels without spending.',
                    [DecisionOption(id=key, label=key.title()) for key in ('approach', 'drop', 'flee', 'grovel', 'halt')])
            if command == 'skip':
                self._disarm()
                return self.to_state()
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            for target in targets:
                saved = self._status_save(target, 'WIS', unit_spell_save_dc(caster, ability.id), source=caster)
                if not saved:
                    target.pending_command = dict(command=command, source=caster.id,
                        origin=[caster.position.x, caster.position.y])
                self._push_log('spell', actor=caster.name, target=target.name,
                    text=f'{target.name} resists Command.' if saved else f'{target.name} must {command} on its next turn.')
                self._queue_ability_playback(caster, target, ability=ability, outcome='miss' if saved else 'hit',
                    impact=ImpactSpec(style='sound', asset='command', origin=Vec2(x=caster.position.x,y=caster.position.y),
                        target=Vec2(x=target.position.x,y=target.position.y)))
            self._disarm()
            return self.to_state()
        if ability.id == 'alter_self_strike':
            profile = natural_profile(caster)
            if not profile:
                raise ValueError('Choose Natural Weapons with Alter Self first.')
            old = {key: getattr(caster, key) for key in profile}
            try:
                for key, value in profile.items():
                    setattr(caster, key, value)
                self._attack(caster.id, targets[0].id)
            finally:
                for key, value in old.items():
                    setattr(caster, key, value)
            return self.to_state()
        if ability.id not in {'alter_self', 'alter_self_change'}:
            return None
        if ability.id == 'alter_self_change' and not mode(caster):
            raise ValueError('Cast Alter Self first.')
        option, _ = choose(caster, 'alter_self', 'Alter Self',
            'Choose one form. Switching replaces the old form. Appearance has no automatic NPC reaction.',
            [DecisionOption(id='aquatic', label='Aquatic: breathe underwater; Swim Speed equals Speed'),
             *[DecisionOption(id=key, label=f'{key.title()}: natural weapons, 1d6 {kind.title()}') for key, kind in NATURAL_TYPES.items()],
             *[DecisionOption(id=key, label='Appearance: ' + description) for key, description in APPEARANCES.items()]])
        if option == 'skip':
            self._disarm()
            return self.to_state()
        if ability.id == 'alter_self_change' and mode(caster).get('mode') == option:
            raise ValueError('That form is already active.')
        self._spend_cast(caster, ability)
        if ability.id == 'alter_self':
            self._begin_concentration(caster, ability, [caster])
        remove_status(caster, spell='alter_self')
        self._add_status(caster, caster, 'alter_self', ['alter_self'], concentration=True,
            rounds=caster.concentration_rounds_left, mode=option,
            description=APPEARANCES.get(option, 'Underwater breathing; Swim Speed equals Speed' if option == 'aquatic'
                else f'{option.title()}: Unarmed Strike, 1d6 {NATURAL_TYPES.get(option, "")} using spellcasting ability'))
        self._push_log('spell', actor=caster.name, text=f'{caster.name}: Alter Self — {mode(caster)["description"]}.')
        self._disarm()
        self._queue_ability_playback(caster, caster, ability=ability, outcome='hit',
            impact=ImpactSpec(style='buff', asset='alter_self', origin=Vec2(x=caster.position.x,y=caster.position.y),
                target=Vec2(x=caster.position.x,y=caster.position.y)))
        return self.to_state()

    def _obey_command(self, unit):
        """Consume exactly once at the target's next turn, before ordinary AI."""
        pending = unit.pending_command
        if not pending:
            return False
        unit.pending_command = {}
        word = pending['command']
        if unit.hp <= 0 or set(unit.conditions) & {'incapacitated', 'paralyzed', 'unconscious'}:
            return True
        self._push_log('spell', actor=unit.name, text=f'{unit.name} obeys Command: {word.title()}.')
        unit.command_turn = True
        if word == 'drop' and unit.attack_name and unit.attack_name != 'Unarmed Strike':
            unit.dropped_weapon = True
            unit.dropped_weapon_at = Vec2(x=unit.position.x, y=unit.position.y)
        if word == 'grovel' and 'prone' not in unit.condition_immunities and 'prone' not in unit.conditions:
            unit.conditions.append('prone')
        if word in {'approach', 'flee'} and pending['source'] != unit.id:
            source = self.units.get(pending['source'])
            origin = (source.position.x, source.position.y) if source else tuple(pending['origin'])
            start = (unit.position.x, unit.position.y)
            if word == 'flee':
                self._spend_dash(unit)
                if unit.class_kit == 'rogue' and unit.class_level >= 2 and unit.bonus_available:
                    unit.movement_remaining += unit.movement_max
                    unit.bonus_available = False
            blocked, no_stand, difficult = self._move_layers(unit)
            budget = 0 if set(unit.conditions) & {'grappled', 'restrained'} else unit.movement_remaining
            from srd.grapple import drag_surcharge
            from srd.wave_d import has_climb_speed
            movement_grid = replace(self.grid, swim_speed=aquatic(unit), climb_speed=has_climb_speed(unit),
                movement_surcharge=int('prone' in unit.conditions)+drag_surcharge(unit,self.units.values()))
            paths = dijkstra_reachable(movement_grid,
                start, budget, blocked, no_stand=no_stand, difficult=difficult)
            distance = lambda pos: chebyshev_distance(pos, origin)
            candidates = [(pos, path) for pos, path in paths.items() if pos != start]
            if word == 'approach':
                candidates = [(pos, path) for pos, path in candidates if distance(pos) < distance(start)]
                candidates.sort(key=lambda item: (distance(item[0]), item[1].cost, item[0]))
                # Follow the cheapest complete route, even if its first step goes
                # around a wall instead of reducing straight-line distance.
                routes = dijkstra_reachable(movement_grid, start, self.grid.width*self.grid.height*10,
                    blocked, no_stand=no_stand, difficult=difficult)
                adjacent = [(pos,path) for pos,path in routes.items() if distance(pos)==1]
                if adjacent:
                    _, route = min(adjacent, key=lambda item:(item[1].cost,item[0]))
                    prefixes = [(pos,paths[pos]) for pos in route.path[1:] if pos in paths]
                    if prefixes:
                        endpoint = prefixes[-1][0]
                        stop = route.path.index(endpoint)
                        from pathfinding import PathResult
                        candidates = [(endpoint,PathResult(paths[endpoint].cost,route.path[:stop+1],route.facings[:stop]))]
            else:
                candidates = [(pos, path) for pos, path in candidates if distance(pos) > distance(start)]
                candidates.sort(key=lambda item: (-distance(item[0]), item[1].cost, item[0]))
            if candidates and not (word == 'approach' and distance(start) <= 1):
                path = candidates[0][1]
                # Existing movement queue enforces Opportunity Attacks and interruption.
                self._queue_walk_with_oa(unit, path.path, path.facings, cancellable=False)
        unit.action_available = unit.bonus_available = unit.extra_action = False
        if self._pending is None:
            unit.movement_remaining = 0
        return True
