"""Backend-owned optional decisions. Accepted E4 contract, 10 September 2026.

The stable id and complete legal options survive refresh through live session
state. No wall-clock timeout; unrelated intents cannot run while one is pending.
Lay On Hands: Classes → Paladin, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from models import PendingDecisionView, DecisionOption, HealingAllocation
from srd.abilities import get_ability, enablement, legal_targets


class DecisionMixin:
    def _offer_decision(self, unit, label, detail, *, kind, options=(), allocations=(), pool=0, data=None, trigger_unit_id=None):
        self._decision_seq += 1
        resolved_trigger = trigger_unit_id
        if resolved_trigger is None and isinstance(data, dict):
            attack_obj = data.get('attack')
            if attack_obj is not None and getattr(attack_obj, 'actor_id', None):
                resolved_trigger = str(attack_obj.actor_id)
            elif isinstance(data.get('context'), dict):
                ctx = data['context']
                actor_unit = ctx.get('attacker') or ctx.get('caster')
                if actor_unit is not None and getattr(actor_unit, 'id', None):
                    resolved_trigger = str(actor_unit.id)
            if resolved_trigger is None and data.get('profile_unit') is not None:
                profile_id = getattr(data['profile_unit'], 'id', None)
                if profile_id and str(profile_id) != unit.id:
                    resolved_trigger = str(profile_id)
            if resolved_trigger is None and isinstance(data.get('trigger_unit_id'), str):
                resolved_trigger = data['trigger_unit_id']
            if resolved_trigger is None and isinstance(data.get('target_id'), str):
                resolved_trigger = data['target_id']
        view = PendingDecisionView(id=self._decision_seq,
            unit_id=unit.id, trigger_unit_id=resolved_trigger, label=label, detail=detail,
            options=[*options, DecisionOption(id='skip', label='Skip')],
            allocations=list(allocations), pool=pool)
        view.icon = {
            'preserve_life': 'preserve_life',
            'authored_interaction': 'fast_hands',
            'feather_fall': 'feather_fall',
            'lands_aid_heal': 'lands_aid',
            'wild_companion_cost': 'wild_companion',
            'wild_shape': 'wild_shape',
            'shield': 'shield_of_faith',
            'breath_weapon_shape': 'breath_weapon',
            'giant_ancestry_hit': 'large_form',
            'stones_endurance': 'stones_endurance',
            'storms_thunder': 'storms_thunder',
            'open_hand_technique': 'flurry_of_blows',
            'patient_defense_mode': 'patient_defense',
            'step_of_wind_mode': 'step_of_the_wind',
            'stunning_strike': 'stunning_strike',
            'deflect_attacks': 'deflect_attacks',
            'deflect_redirect': 'deflect_attacks',
            'hex_ability': 'hex',
            'hellish_rebuke': 'hellish_rebuke',
            'pact_blade_type': 'pact_of_the_blade',
            'fiendish_resilience_type': 'fiendish_resilience',
            'eldritch_smite': 'eldritch_smite',
            'cast_scroll_pick': 'spell_scroll',
            'hurl_through_hell': 'hurl_through_hell',
            'quivering_palm_set': 'quivering_palm',
            'superior_hunters_defense': 'superior_defense',
            'blink_steps': 'blink_steps',
            'boon_of_combat_prowess': 'boon_of_combat_prowess',
            'boon_of_fate': 'boon_of_fate',
        }.get(kind, '')
        payload = dict(kind=kind, **(data or {}))
        if self.pending_decision is not None:
            self._decision_queue.append((view, payload))
        else:
            self.pending_decision, self._decision_data = view, payload
        return self.to_state()

    def _offer_healing_allocation(self, caster, target, pool):
        from srd.c5_tier4 import RESTORING_TOUCH_CONDITIONS, has_restoring_touch
        maximum = min(pool, max(0, target.hp_max - max(0, target.hp)))
        options = []
        if maximum > 0 and 'healing_blocked' not in target.conditions:
            options.append(DecisionOption(id='use', label='Use'))
        if has_restoring_touch(caster) and pool >= 5:
            for cond in sorted(RESTORING_TOUCH_CONDITIONS.intersection(target.conditions)):
                options.append(DecisionOption(id=f'cure:{cond}', label=f'Restoring Touch: Cure {cond.title()} (5 HP)'))
        if not options:
            options.append(DecisionOption(id='use', label='Use'))
        allocs = [HealingAllocation(unit_id=target.id, name=target.name, maximum=maximum, recommended=maximum)] if maximum > 0 else []
        return self._offer_decision(caster, 'Lay On Hands', 'Choose how many Hit Points to restore (or Restoring Touch at 5 HP/condition). Nothing is spent until Use.',
            kind='lay_on_hands', options=options,
            allocations=allocs,
            pool=pool, data={'target_id': target.id})

    def _decide(self, action):
        pending = self.pending_decision
        if pending is None or pending.id != action.decision_id:
            raise ValueError('That decision is no longer pending.')
        if self._pending is not None:
            raise ValueError('Wait for the current playback before deciding.')
        option = next((o for o in pending.options if o.id == action.option_id), None)
        if option is None:
            raise ValueError('Choose one of the offered options.')
        caster = self.units[pending.unit_id]
        data = self._decision_data
        if data['kind'] == 'c5_cunning_strike':
            return self._decide_c5_cunning_strike(caster, option, data, action)
        if data['kind'] == 'c5_uncanny_dodge':
            return self._decide_c5_uncanny_dodge(caster, option, data, action)
        if data['kind'] == 'revivify_spirit':
            return self._decide_revivify(caster, option, data, action)
        _c5_ext_handlers = {
            'breath_weapon_shape': '_decide_breath_weapon_shape',
            'giant_ancestry_hit': '_decide_giant_ancestry_hit',
            'stones_endurance': '_decide_stones_endurance',
            'storms_thunder': '_decide_storms_thunder',
            'open_hand_technique': '_decide_open_hand_technique',
            'patient_defense_mode': '_decide_patient_defense_mode',
            'step_of_wind_mode': '_decide_step_of_wind_mode',
            'stunning_strike': '_decide_stunning_strike',
            'deflect_attacks': '_decide_deflect_attacks',
            'deflect_redirect': '_decide_deflect_redirect',
            'hex_ability': '_decide_hex_ability',
            'hellish_rebuke': '_decide_hellish_rebuke',
            'pact_blade_type': '_decide_pact_blade_type',
            'fiendish_resilience_type': '_decide_fiendish_resilience_type',
            'eldritch_smite': '_decide_eldritch_smite',
            'cast_scroll_pick': '_decide_cast_scroll_pick',
            'hurl_through_hell': '_decide_hurl_through_hell',
            'quivering_palm_set': '_decide_quivering_palm_set',
            'superior_hunters_defense': '_decide_superior_hunters_defense',
            'blink_steps': '_decide_blink_steps',
            'improved_blessed_strikes': '_decide_improved_blessed_strikes',
        }
        if data['kind'] in _c5_ext_handlers:
            state = getattr(self, _c5_ext_handlers[data['kind']])(caster, option, data, action)
            if self.pending_decision is None and self._pending is None and (self._decision_queue or self._playback_queue):
                return self._advance_queue()
            return state
        if data['kind'] == 'horde_breaker' and option.id != 'skip':
            from combat import can_attack_target
            from srd.grapple import distance
            target = self.units.get(option.target_id)
            original = self.units.get(data['original'])
            weapon = caster.model_copy(update=data['profile'])
            if (action.allocations or target is None or original is None
                    or caster.hunters_prey != 'horde_breaker' or 'horde_breaker' in caster.mastery_used
                    or target.id in caster.attacked_this_turn
                    or not self._is_own_turn(caster) or distance(original, target) > 1
                    or not can_attack_target(self.grid, weapon, target, self._occupied(except_unit_id=caster.id), self.units.values(), botanical_context=getattr(self, 'botanical_context', None))):
                raise ValueError('Horde Breaker is no longer available.')
            self.pending_decision, self._decision_data = None, {}
            caster.mastery_used.append('horde_breaker')
            previous = {key:getattr(caster,key) for key in data['profile']}
            try:
                for key,value in data['profile'].items():
                    setattr(caster,key,value)
                beat = self._resolve_held_weapon(caster.id, target.id, horde=True)
            finally:
                for key,value in previous.items():
                    setattr(caster,key,value)
            if beat:
                self._enqueue(beat)
            return self.to_state()
        if data['kind'] == 'shield':
            return self._decide_shield(caster, option, data, action)
        if data['kind'] == 'feather_fall':
            return self._decide_feather_fall(caster, option, data, action)
        if data['kind'] == 'feature_move' and option.id != 'skip':
            return self._use_feature_move(caster, option, data, action)
        if data['kind'] == 'alert_swap':
            from srd.feature_rules import incapacitated as is_incapacitated
            if action.allocations:
                raise ValueError('Initiative Swap does not allocate resources.')
            if option.id != 'skip':
                target = self.units.get(option.target_id)
                if (target is None or target.id == caster.id or target.controller != caster.controller
                        or is_incapacitated(caster) or is_incapacitated(target)):
                    raise ValueError('Choose an eligible willing ally.')
                self.initiative_counts[caster.id], self.initiative_counts[target.id] = (
                    self.initiative_counts[target.id], self.initiative_counts[caster.id])
                self._push_log('check', actor=caster.name, target=target.name,
                    text=f'{caster.name} swaps Initiative with {target.name}.')
            self.pending_decision = None
            self._decision_data = {}
            return self._next_alert_swap()
        if option.id == 'skip':
            if action.allocations:
                raise ValueError('Skip cannot allocate resources.')
            self.pending_decision = None
            self._decision_data = {}
            self._disarm()
            return self._advance_queue()
        if data['kind'] == 'authored_interaction':
            return self._use_interaction(caster, action)
        if data['kind'] == 'wild_shape':
            return self._choose_wild_shape(caster, option.id, action.allocations)
        if data['kind'] == 'preserve_life':
            return self._use_preserve_life(caster, action)
        if data['kind'] in {'chromatic_type','chromatic_leap'}:
            return self._decide_chromatic(caster,option,data,action)
        if data['kind']=='dragon_type':
            ability=data['ability']
            target=self.units.get(data['target_id'])
            enabled,reason,_=self._ability_enablement(caster,ability,self.units.values())
            if action.allocations or not enabled or target not in legal_targets(caster,ability,self.units.values(), botanical_context=self.botanical_context):
                raise ValueError(reason or 'That recipient is no longer eligible.')
            self.pending_decision=None
            self._decision_data={}
            from srd.metamagic import begin
            begin(self, caster, ability, targets=[target], damage_type=option.id)
            self._spend_cast(caster,ability)
            self._begin_concentration(caster,ability,[target])
            self._add_status(caster,target,'dragons_breath',['dragons_breath'],concentration=True,
                slot=ability.slot_level,damage_type=caster.metamagic_cast.get('damage_type', option.id))
            self._disarm()
            self._queue_ability_playback(caster,target,ability=ability,outcome='hit')
            return self.to_state()
        if data['kind'] == 'lay_on_hands':
            ability = get_ability('lay_on_hands')
            target = self.units.get(data['target_id'])
            if option.id.startswith('cure:'):
                from srd.c5_tier4 import RESTORING_TOUCH_CONDITIONS, has_restoring_touch
                from srd.status import remove_status
                cond = option.id.split(':', 1)[1]
                pool_left = caster.feature_uses.get('lay_on_hands', 0)
                if not (has_restoring_touch(caster) and cond in RESTORING_TOUCH_CONDITIONS and target is not None and cond in target.conditions and pool_left >= 5):
                    raise ValueError('Restoring Touch cannot cure that condition right now.')
                self._spend_cast(caster, ability)
                caster.feature_uses['lay_on_hands'] = pool_left - 5
                remove_status(target, condition=cond)
                self.pending_decision = None
                self._decision_data = {}
                self._disarm()
                self._push_log('heal', actor=caster.name, target=target.name, attack_name='Restoring Touch',
                    text=f'{caster.name} spends 5 Lay On Hands HP (Restoring Touch) to cure {cond.title()} on {target.name}.')
                return self.to_state()
            enabled, reason, _ = enablement(caster, ability, self.units.values())
            if not enabled or target not in legal_targets(caster, ability, self.units.values(), botanical_context=self.botanical_context):
                raise ValueError(reason or 'That recipient is no longer eligible.')
            if set(action.allocations) != {target.id}:
                raise ValueError('Allocate healing to the offered recipient.')
            amount = action.allocations[target.id]
            if not 1 <= amount <= min(caster.feature_uses.get('lay_on_hands', 0), target.hp_max - target.hp):
                raise ValueError('Choose a positive amount within the available pool and missing HP.')
            self.pending_decision = None
            self._decision_data = {}
            return self._resolve_lay_on_hands(caster, ability, target, amount=amount)
        if data['kind'] in {'mastery', 'champion_move'}:
            return self._use_weapon_decision(caster, option, data, action)
        if data['kind'] == 'punch_and_grab':
            from srd.grapple import can_grapple, apply_grapple
            from srd.feature_rules import incapacitated
            from srd.dice import Dice, ability_modifier
            from srd.saves import resolve_save
            from srd.classes import CLASS_SAVE_PROFICIENCIES, kit_of_kind
            target = self.units.get(data['target_id'])
            if (action.allocations or target is None or incapacitated(caster)
                    or 'punch_and_grab' in caster.mastery_used
                    or not can_grapple(caster, target, self.units.values())):
                raise ValueError('Punch and Grab is no longer available.')
            from srd.c5_monk import is_monk, monk_unarmored
            # Rules Glossary → Unarmed Strike (p. 190); Monk → Martial Arts (p. 50), rules/SRD_CC_v5.2.pdf.
            dc_mod = (
                max(ability_modifier(caster.strength), ability_modifier(caster.dexterity))
                if is_monk(caster) and monk_unarmored(caster)
                else ability_modifier(caster.strength)
            )
            dc = 8 + dc_mod + caster.proficiency_bonus
            profs = CLASS_SAVE_PROFICIENCIES.get(kit_of_kind(target.kind, target.class_kit), ())
            score = max(('STR', 'DEX'), key=lambda key: ability_modifier(
                target.strength if key == 'STR' else target.dexterity) + (target.proficiency_bonus if key in profs else 0))
            result = resolve_save(Dice(self.rng), target=target, dc=dc, ability=score,
                score=target.strength if score == 'STR' else target.dexterity, botanical_context=self.botanical_context)
            if target.controller != caster.controller and target.controller != 'scenery':
                from srd.barbarian import extend_rage
                extend_rage(caster)
            caster.mastery_used.append('punch_and_grab')
            if not result.success:
                apply_grapple(caster, target, self.units.values(), dc=dc, free_hands=caster.free_hands)
            self.pending_decision = None
            self._decision_data = {}
            self._push_log('save', actor=target.name,
                text=f'{target.name}: {score} save — {"resisted Punch and Grab" if result.success else "Grappled by Punch and Grab"}.')
            return self._advance_queue()
        raise ValueError('Unsupported pending decision.')

    def _offer_punch_and_grab(self, attacker, defender, result):
        """Feats → Grappler, rules/SRD_CC_v5.2.pdf: once/turn after unarmed hit."""
        from srd.feature_rules import has_feat, incapacitated
        from srd.grapple import can_grapple
        if (has_feat(attacker, 'grappler') and attacker.attack_name == 'Unarmed Strike'
                and attacker.controller == 'player' and result.outcome == 'hit'
                and not incapacitated(attacker)
                and 'punch_and_grab' not in attacker.mastery_used
                and can_grapple(attacker, defender, self.units.values())):
            self._offer_decision(attacker, 'Grappler: Punch and Grab',
                'Also attempt to grapple the creature you hit. No additional action.',
                kind='punch_and_grab', options=[DecisionOption(id='use', label='Grapple')],
                data={'target_id': defender.id})

    def _after_weapon_mastery(self, attacker, defender, result):
        from srd.mastery import property_for
        from srd.dice import ability_modifier
        from srd.status import damage_after_traits
        prop = property_for(attacker)
        hit = result.outcome == 'hit'
        damage = damage_after_traits(defender, result.damage, attacker.damage_type) if hit else 0
        if prop == 'sap' and hit and not defender.dead:
            defender.mastery_marks = [m for m in defender.mastery_marks if not (m['kind']=='sap' and m['source']==attacker.id)]
            defender.mastery_marks.append(dict(kind='sap',source=attacker.id))
        if prop == 'vex' and hit and damage and not defender.dead:
            attacker.mastery_marks = [m for m in attacker.mastery_marks if not (m['kind']=='vex' and m['target']==defender.id)]
            attacker.mastery_marks.append(dict(kind='vex',source=attacker.id,target=defender.id,ends=2 if self._is_own_turn(attacker) else 1))
        ability_mod = ability_modifier(attacker.dexterity if (attacker.attack_kind=='ranged_weapon' or 'finesse' in attacker.weapon_properties and attacker.dexterity > attacker.strength) else attacker.strength)
        options = []
        if not defender.dead:
            if prop == 'graze' and not hit and ability_mod > 0:
                options = [DecisionOption(id='use',label=f'Use Graze ({ability_mod} damage)')]
            if prop == 'slow' and hit and damage:
                options = [DecisionOption(id='use',label='Use Slow')]
            if prop == 'topple' and hit and 'prone' not in defender.condition_immunities:
                options = [DecisionOption(id='use',label='Use Topple')]
            if prop == 'push' and hit and defender.size not in {'huge','gargantuan'}:
                options = self._push_options(attacker, defender)
        if prop == 'cleave' and hit and 'cleave' not in attacker.mastery_used and attacker.attack_kind == 'melee':
            from combat import can_attack_target
            from srd.grapple import distance
            options = [DecisionOption(id=u.id,label=f'Cleave: {u.name}',target_id=u.id) for u in self.units.values()
                if u.id != defender.id and u.controller != attacker.controller and u.controller != 'scenery'
                and not u.dead and u.hp > 0 and distance(defender,u)<=1
                and can_attack_target(self.grid,attacker,u,self._occupied(except_unit_id=attacker.id),self.units.values(), botanical_context=getattr(self, 'botanical_context', None))]
        if options and attacker.controller == 'player':
            self._offer_decision(attacker, f'Weapon Mastery: {prop.title()}', 'Choose whether to use this weapon benefit.',
                kind='mastery',options=options,data=dict(property=prop,target_id=defender.id,modifier=ability_mod,
                damage_type=attacker.damage_type,profile={key:getattr(attacker,key) for key in (
                    'attack_name','attack_kind','attack_bonus','damage_dice','damage_die','damage_modifier','damage_type','weapon_properties','range_feet')}))
        self._offer_champion_move(attacker, result.critical)

    def _push_options(self, attacker, defender):
        from models import Vec2
        dx,dy=defender.position.x-attacker.position.x,defender.position.y-attacker.position.y
        scale=max(abs(dx),abs(dy))
        if not scale:
            return []
        options=[]
        occupied=self._occupied(except_unit_id=defender.id)
        if defender.kind != 'specter':
            occupied.update(self.void_tiles)
        previous=(defender.position.x,defender.position.y)
        for step in (1,2):
            x,y=defender.position.x+round(dx/scale*step),defender.position.y+round(dy/scale*step)
            if not all(self.grid.is_walkable(x+ox,y+oy,occupied) for ox in range(defender.footprint_w) for oy in range(defender.footprint_h)):
                break
            if not any((nx,ny)==(x,y) for nx,ny,_,_ in self.grid.neighbors(*previous,occupied)):
                break
            options.append(DecisionOption(id=str(step),label=f'Push {step*5} ft',target=Vec2(x=x,y=y)))
            previous=(x,y)
        return options

    def _offer_champion_move(self, actor, critical):
        from srd.champion import is_champion
        if not critical or not is_champion(actor) or actor.controller != 'player' or actor.hp<=0:
            return
        self._offer_feature_move(actor, 'champion_move')

    def _use_weapon_decision(self, caster, option, data, action):
        from srd.dice import Dice
        from game_playback import PendingMove, PendingCombat
        from combat import facing_toward
        if action.allocations or caster.hp <= 0 or 'incapacitated' in caster.conditions:
            raise ValueError('This weapon decision is no longer available.')
        target=self.units.get(option.target_id or data.get('target_id',''))
        if data['kind']=='mastery' and (target is None or target.dead):
            raise ValueError('That target is no longer available.')
        self.pending_decision=None
        self._decision_data={}
        prop=data['property']
        if prop=='cleave':
            caster.mastery_used.append('cleave')
            saved={key:getattr(caster,key) for key in data['profile']}
            try:
                for key,value in data['profile'].items():
                    setattr(caster,key,value)
                beat=self._resolve_held_weapon(caster.id,target.id,cleave=True)
            finally:
                for key,value in saved.items():
                    setattr(caster,key,value)
            if beat:
                self._enqueue(beat)
            return self.to_state()
        damage=0
        if prop=='graze':
            damage=self._hurt(target,data['modifier'],Dice(self.rng),damage_type=data['damage_type'],source=caster,maximum=data['modifier'])
        elif prop=='slow':
            if not any(m['kind']=='slow' for m in target.mastery_marks):
                target.movement_remaining=max(0,target.movement_remaining-2)
            target.mastery_marks=[m for m in target.mastery_marks if not (m['kind']=='slow' and m['source']==caster.id)]
            target.mastery_marks.append(dict(kind='slow',source=caster.id))
        elif prop=='topple':
            if not self._status_save(target,'CON',8+data['modifier']+caster.proficiency_bonus):
                if 'prone' not in target.conditions:
                    target.conditions.append('prone')
        elif prop=='push':
            origin=(target.position.x,target.position.y)
            # Forced movement is not routed through voluntary-movement OA planning.
            path=[origin]
            distance=int(option.id)
            for step in range(1,distance+1):
                path.append((origin[0]+round((option.target.x-origin[0])*step/distance),origin[1]+round((option.target.y-origin[1])*step/distance)))
            facings=[facing_toward(a,b) for a,b in zip(path,path[1:])]
            self._enqueue(PendingMove(id=self._next_playback_id(),unit_id=target.id,path=path,facings=facings,free=True,movement_kind='forced'))
            return self.to_state()
        self._push_log('check',actor=caster.name,target=target.name,text=f'{caster.name} uses {prop.title()} on {target.name}.')
        if damage:
            from models import CombatTargetResult
            graze_type = str(data.get('damage_type') or '')
            self._enqueue(PendingCombat(id=self._next_playback_id(),attacker_id=caster.id,defender_id=target.id,
                resolved=True,outcome='hit',damage=damage,damage_type=graze_type,attack_name='Graze',
                target_results=[CombatTargetResult(unit_id=target.id,damage=damage,damage_type=graze_type,outcome='hit',downed=target.hp<=0)]))
            return self.to_state()
        return self._advance_queue()
