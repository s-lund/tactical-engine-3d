"""Life Domain allocation and Rogue actions. SRD_CC_v5.2.pdf; see NOTICE."""
from models import DecisionOption, HealingAllocation, ImpactSpec, Vec2
from srd.abilities import get_ability, enablement
from srd.c1_support import preserve_recipients


class C1SupportMixin:
    def _cut_damage_roll(self, source, dice, amount, label='damage roll'):
        from bard_checks import cut
        return max(0, cut(dice, source, amount, label, 'damage roll', threshold=1))

    def _interaction_options(self, caster):
        from srd.c1_support import thief, jump_distance
        from srd.feature_rules import incapacitated
        from srd.grapple import distance
        from srd.hide import observer_can_see, would_have_los
        from models import Vec3
        if incapacitated(caster):
            return []
        options = []
        for row in self.tactical_interactions:
            if row.completed:
                continue
            target = self.units.get(row.target_unit_id) if row.target_unit_id else caster.model_copy(update={'position': Vec3(x=row.x,y=row.y,z=0)})
            if target is None or row.target_unit_id and (target.dead or target.hp <= 0):
                continue
            same_tile = caster.position == target.position
            if distance(caster, target) > 1 or not observer_can_see(caster, target, self.units.values(), botanical_context=self.botanical_context) or (not same_tile and not would_have_los(caster, target, self.units.values(), botanical_context=self.botanical_context)):
                continue
            if row.kind in {'lock', 'trap'} and not caster.interaction_tools:
                continue
            if row.kind == 'jump':
                # Standing jumps only here; authored run-ups can be added explicitly.
                if (caster.position.x, caster.position.y) != (row.x, row.y):
                    continue
                if row.jump_feet > jump_distance(caster, running=False) or caster.movement_remaining < row.jump_feet / 5 or caster.aim_speed_locked:
                    continue
                from game_playback import PendingMove
                route = PendingMove(unit_id=caster.id, path=[(row.x,row.y), row.destination], facings=[caster.facing])
                if not self._validate_queued_walk(route, caster):
                    continue
                options.append(DecisionOption(id=row.id+':move', label=f'{row.label} — {row.jump_feet} ft movement'))
                continue
            description = f'{row.label} (DC {row.dc}). Failure: {row.failure_text}' if row.kind != 'utilize' else row.label
            if caster.action_available or caster.extra_action:
                options.append(DecisionOption(id=row.id+':action', label=description+' — Action'))
            if thief(caster) and caster.bonus_available:
                options.append(DecisionOption(id=row.id+':bonus', label=description+' — Bonus Action'))
        return options

    def _offer_interactions(self, caster):
        options = self._interaction_options(caster)
        if not options:
            raise ValueError('No authored interaction within reach with the required tools and resources.')
        return self._offer_decision(caster, 'Interact / Fast Hands',
            'Choose an authored opportunity and its action cost. Skip spends nothing.',
            kind='authored_interaction', options=options)

    def _use_interaction(self, caster, action):
        if action.allocations or action.option_id not in {o.id for o in self._interaction_options(caster)}:
            raise ValueError('That interaction or action cost is no longer available.')
        from srd.dice import Dice
        from srd.checks import resolve_skill_check, check_bonus
        from combat import facing_toward
        key, cost = action.option_id.rsplit(':', 1)
        row = next(row for row in self.tactical_interactions if row.id == key)
        if row.kind == 'jump':
            origin = (caster.position.x, caster.position.y)
            self.pending_decision, self._decision_data = None, {}
            self._queue_walk_with_oa(caster, [origin, row.destination],
                [facing_toward(origin,row.destination)], cancellable=False)
            return self.to_state()
        # Equipment → Tool Proficiency, rules/SRD_CC_v5.2.pdf. Apply PB once;
        # using a proficient tool and skill together also grants Advantage.
        using_tools = row.kind in {'lock', 'trap'} and 'thieves_tools' in caster.tools
        extra = max(0, check_bonus(caster, 'thieves_tools') - check_bonus(caster, 'sleight_of_hand')) if using_tools else 0
        success = row.kind == 'utilize' or resolve_skill_check(Dice(self.rng), caster,
            'sleight_of_hand', dc=row.dc, extra_bonus=extra,
            advantage=using_tools and 'sleight_of_hand' in caster.skills,
            roster=list(self.units.values())).success
        if cost == 'bonus':
            caster.bonus_available = False
        else:
            self._consume_action(caster, magic=False)
        row.completed = True
        if success and row.items:
            self.interaction_loot[row.id] = list(row.items)
        if not success and row.failure_damage:
            self._hurt(caster, row.failure_damage, Dice(self.rng), damage_type='piercing')
        self._push_log('check', actor=caster.name,
            text=f'{caster.name}: {row.success_text if success else row.failure_text}')
        self.pending_decision, self._decision_data = None, {}
        self._disarm()
        return self.to_state()

    def _preserve_life(self, caster):
        pool = 5 * caster.class_level
        recipients = preserve_recipients(caster, list(self.units.values()))
        if not recipients:
            raise ValueError('No creature can regain HP below half its maximum within 30 feet.')
        allocations = []
        remaining = pool
        for target in sorted(recipients, key=lambda u: (u.controller != caster.controller, u.hp, u.id)):
            cap = target.hp_max // 2 - target.hp
            recommended = min(cap, remaining) if target.controller == caster.controller else 0
            remaining -= recommended
            allocations.append(HealingAllocation(unit_id=target.id, name=target.name,
                maximum=cap, recommended=recommended))
        return self._offer_decision(caster, 'Preserve Life',
            'Divide healing among creatures within 30 feet. Each is capped at half maximum HP. Unused healing is lost.',
            kind='preserve_life', options=[DecisionOption(id='use', label='Use')],
            allocations=allocations, pool=pool)

    def _use_preserve_life(self, caster, action):
        ability = get_ability('preserve_life')
        enabled, reason, _ = enablement(caster, ability, self.units.values())
        recipients = {u.id: u for u in preserve_recipients(caster, list(self.units.values()))}
        offered = {a.unit_id for a in self.pending_decision.allocations}
        amounts = action.allocations
        if not enabled:
            raise ValueError(reason)
        if (not amounts or not set(amounts) <= offered & recipients.keys()
                or not 1 <= sum(amounts.values()) <= 5 * caster.class_level
                or any(value < 0 or value > recipients[key].hp_max // 2 - recipients[key].hp
                       for key, value in amounts.items())):
            raise ValueError('Choose positive total healing within the pool and each offered recipient limit.')
        self._spend_cast(caster, ability)
        self.pending_decision, self._decision_data = None, {}
        self._disarm()
        for key, amount in amounts.items():
            if not amount:
                continue
            target = recipients[key]
            was_down = target.hp <= 0
            target.hp += amount
            if was_down:
                self._stand_up(target)
            self._push_log('heal', actor=caster.name, target=target.name, heal=amount,
                text=f'{caster.name} restores {amount} HP to {target.name} with Preserve Life.')
            self._queue_ability_playback(caster, target, ability=ability, outcome='hit', heal=amount,
                impact=ImpactSpec(style='heal', asset='preserve_life',
                    origin=Vec2(x=caster.position.x,y=caster.position.y),
                    target=Vec2(x=target.position.x,y=target.position.y)))
        return self.to_state()

    def _steady_aim(self, caster, ability):
        self._spend_cast(caster, ability)
        caster.steady_aim = caster.aim_speed_locked = True
        caster.movement_remaining = 0
        self._disarm()
        self._recompute_reachable(caster)
        self._push_log('check', actor=caster.name,
            text=f'{caster.name} takes Steady Aim: next attack has Advantage; Speed is 0 until turn ends.')
        return self.to_state()
