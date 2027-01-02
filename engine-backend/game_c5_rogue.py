"""Rogue 5 real retained combat consumers; shared dispatch is a reviewed hook packet.

Rogue: Cunning Strike / Uncanny Dodge pp62–63; Damage and Healing pp16–17;
Round Down p5, rules/SRD_CC_v5.2.pdf. See NOTICE. The bounded mixed-type
aggregation is the explicitly reviewed G0-R inference, not an SRD example.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from combat import (facing_toward, has_ranged_disadvantage, is_dodging,
                    is_ranged, overshoot_tile)
from game_playback import PendingCombat
from game_reactions import PROFILE_FIELDS
from game_botanical_scene_elapsed import source_unit
from models import CombatDelivery, DecisionOption, ProjectileSpec, Unit, Vec2
from srd.attack import AttackResult
from srd.c5_rogue import can_dodge, strike_dc, strike_dice, strike_options
from srd.dice import Dice
from srd.feature_rules import incapacitated, is_subclass
from srd.hide import observer_can_see, would_have_los
from srd.sneak import SneakCheck, evaluate_sneak
from srd.status import remove_status, sync_status


class RetainedStrike(BaseModel):
    """One actual hit and original Sneak trigger, not a new durable resource."""
    model_config = ConfigDict(extra='forbid', arbitrary_types_allowed=True)
    actor_id: str
    target_id: str
    context: dict[str, Any]
    sneak: SneakCheck
    profile: dict[str, Any]


class AttackDamageChoice(BaseModel):
    """Completed damage rolls plus one named copyable continuation."""
    model_config = ConfigDict(extra='forbid', arbitrary_types_allowed=True)
    actor_id: str
    target_id: str
    result: AttackResult
    components: list[tuple[int, str]]
    continuation: str
    context: dict[str, Any]
    weapon: bool
    visible: bool
    profile: dict[str, Any]


class CunningPoisonSource(BaseModel):
    """Exact source-owned status shape; the existing Unit status list persists it."""
    model_config = ConfigDict(extra='forbid')
    spell: Literal['cunning_strike_poison'] = 'cunning_strike_poison'
    source: str
    side: Literal['player', 'ai']
    conditions: list[Literal['poisoned']]
    rounds: int = Field(strict=True, ge=1, le=10)
    dc: int = Field(strict=True, ge=1)


def attack_components(components: list[tuple[int, str]], *, half: bool) -> list[tuple[int, str]]:
    """Aggregate this attack's equal types, then halve before traits when used.

    Damage Types / Order of Application pp16–17 and Round Down p5,
    rules/SRD_CC_v5.2.pdf; G0-R's reviewed bounded mixed-type inference.
    No modifier survives into another attack. Non-Dodge callers retain their
    original components, preserving the existing unaffected damage pipeline.
    """
    if not half:
        return components
    amounts: dict[str, int] = {}
    for amount, kind in components:
        if type(amount) is not int or amount < 0:
            raise ValueError('Attack damage must be a nonnegative integer.')
        amounts[kind.lower()] = amounts.get(kind.lower(), 0) + amount
    return [(amount // 2, kind) for kind, amount in amounts.items()]


class C5RogueMixin:
    def _c5_weapon_pause_needed(self, attacker: Unit, defender: Unit) -> bool:
        return any(u.class_level >= 5 and is_subclass(u, 'rogue', 'thief')
                   for u in (attacker, defender))

    def _has_c5_poisoners_kit(self, actor: Unit) -> bool:
        # ConsumableStock already owns the arena's actual CharacterRecord copies
        # for authored arenas and saved characters. Shared stock and stash never
        # count; proficiency is not physical ownership. The kit is not consumed.
        stock = self.consumable_stock
        record = stock.characters.get(actor.id) if stock is not None else None
        return bool(record is not None and record.id == actor.id and any(
            item.id == 'poisoners_kit' and item.qty > 0 for item in record.carried))

    def _start_c5_held_weapon(self, **context):
        attacker, defender, result = context['attacker'], context['defender'], context['result']
        sneak = evaluate_sneak(attacker, defender,
            defender_facing=context['defender_facing_at_strike'],
            already_used=attacker.id in self._sneak_used_this_turn,
            advantage=result.advantage)
        if result.outcome != 'hit':
            sneak = SneakCheck(eligible=False, applied=False, reason='miss', dice_count=0)
        from srd.c5_l6_12_classes import l6_12_cunning_strike_options
        effects = l6_12_cunning_strike_options(attacker, defender,
            sneak_dice=sneak.dice_count if result.outcome == 'hit' and sneak.applied else 0,
            has_personal_kit=self._has_c5_poisoners_kit(attacker),
            was_hidden=bool(context.get('was_hidden', False)))
        retained = RetainedStrike(actor_id=attacker.id, target_id=defender.id,
            context=context, sneak=sneak,
            profile={key: getattr(attacker, key) for key in PROFILE_FIELDS})
        if attacker.controller == 'player' and any(o.id != 'skip' for o in effects):
            prompt = (
                'Choose up to two effects before damage is rolled. Each effect forgoes Sneak Attack dice; Skip keeps all dice.'
                if attacker.class_level >= 11
                else 'Choose one effect before damage is rolled. Each effect forgoes one Sneak Attack die; Skip keeps all dice.'
            )
            self._offer_decision(attacker, 'Cunning Strike', prompt,
                kind='c5_cunning_strike', options=[o for o in effects if o.id != 'skip'],
                data={'strike': retained})
            self.pending_decision.icon = 'cunning_strike_trip'
            return None
        return self._roll_c5_held_weapon(**context, sneak_check=sneak, cunning_choice='skip')

    def _validate_c5_strike(self, strike: RetainedStrike, option_id: str) -> None:
        context = strike.context
        actor, target = self.units.get(strike.actor_id), self.units.get(strike.target_id)
        if (actor is not context['attacker'] or target is not context['defender']
                or incapacitated(actor) or target.dead
                or actor.id in self._sneak_used_this_turn
                or context['opportunity'] and not actor.reaction_available
                or not (context['opportunity'] or context['cleave'] or context['horde']
                        or context['multiattack']) and not self._can_afford_attack(actor)):
            raise ValueError('That retained attack is no longer available.')
        from srd.c5_l6_12_classes import l6_12_cunning_strike_options
        offered = l6_12_cunning_strike_options(actor, target, sneak_dice=strike.sneak.dice_count,
            has_personal_kit=self._has_c5_poisoners_kit(actor),
            was_hidden=bool(context.get('was_hidden', False)))
        if option_id not in {option.id for option in offered}:
            raise ValueError('That Cunning Strike effect is no longer available.')

    def _decide_c5_cunning_strike(self, actor, option, data, action):
        if action.allocations:
            raise ValueError('Cunning Strike does not allocate resources.')
        strike = data['strike']
        self._validate_c5_strike(strike, option.id)
        self.pending_decision, self._decision_data = None, {}
        previous = {key: getattr(actor, key) for key in strike.profile}
        try:
            for key, value in strike.profile.items():
                setattr(actor, key, value)
            beat = self._roll_c5_held_weapon(**strike.context,
                sneak_check=strike.sneak, cunning_choice=option.id)
            if beat is not None:
                self._enqueue(beat)
        finally:
            for key, value in previous.items():
                setattr(actor, key, value)
        return self.to_state()

    def _roll_c5_retained_weapon(self, result: AttackResult, dice: Dice) -> AttackResult:
        profile = result.deferred_damage
        if result.outcome != 'hit' or profile is None:
            return result
        count, die, modifier, gwf = profile
        faces = tuple(dice.roll_faces(count * (2 if result.critical else 1), die))
        if gwf:
            faces = tuple(max(3, face) for face in faces)
        return replace(result, damage=max(0, sum(faces) + modifier),
                       damage_faces=faces, deferred_damage=None)

    def _offer_uncanny_dodge(self, defender, *, attacker, result, components,
                            continuation, context, weapon=False):
        visible = (observer_can_see(defender, attacker, self.units.values())
                   and would_have_los(defender, attacker, self.units.values()))
        if (defender.controller != 'player' or not can_dodge(defender, attacker,
                hit=result.outcome == 'hit', visible=visible, attack_roll=True)):
            return False
        attack = AttackDamageChoice(actor_id=attacker.id, target_id=defender.id,
            result=result, components=components, continuation=continuation,
            context=context, weapon=weapon, visible=visible,
            profile={key: getattr(attacker, key) for key in PROFILE_FIELDS} if weapon else {})
        self._offer_decision(defender, 'Uncanny Dodge',
            f'Attack total {result.d20_total} hits AC {result.target_ac}. Rolled damage: {sum(amount for amount, _ in components)}. Spend your Reaction to halve this attack’s damage before defenses.',
            kind='c5_uncanny_dodge', options=[DecisionOption(id='use', label='Use')],
            data={'attack': attack})
        self.pending_decision.icon = 'uncanny_dodge'
        return True

    def _decide_c5_uncanny_dodge(self, defender, option, data, action):
        attack = data['attack']
        attacker = self.units.get(attack.actor_id)
        if (action.allocations or defender.id != attack.target_id or attacker is None
                or attack.context.get('defender', attack.context.get('target')) is not defender
                or attack.context.get('attacker', attack.context.get('caster')) is not attacker):
            raise ValueError('That retained attack is no longer available.')
        half = option.id == 'use'
        if half and not can_dodge(defender, attacker, hit=attack.result.outcome == 'hit',
                attack_roll=True, visible=attack.visible
                and observer_can_see(defender, attacker, self.units.values())
                and would_have_los(defender, attacker, self.units.values())):
            raise ValueError('Uncanny Dodge or its Reaction is no longer available.')
        if half:
            defender.reaction_available = False
            if hasattr(self, "_end_merge_with_shadows"):
                self._end_merge_with_shadows(defender, "Reaction")
        self.pending_decision, self._decision_data = None, {}
        previous = {key: getattr(attacker, key) for key in attack.profile}
        try:
            for key, value in attack.profile.items():
                setattr(attacker, key, value)
            answer = getattr(self, attack.continuation)(**attack.context, half=half)
            if attack.weapon and answer is not None:
                self._enqueue(answer)
        finally:
            for key, value in previous.items():
                setattr(attacker, key, value)
        return self.to_state() if attack.weapon else answer

    def _apply_c5_strike_rider(self, attacker: Unit, defender: Unit, choice: str) -> None:
        if defender.dead or not choice or choice == 'skip':
            return
        parts = [p for p in choice.split('+') if p and p != 'skip']
        dc = strike_dc(attacker)
        for part in parts:
            if part == 'cunning_strike_poison':
                if 'poisoned' in defender.condition_immunities:
                    continue
                if self._status_save(defender, 'CON', dc, condition='poisoned', source=attacker):
                    continue
                remove_status(defender, spell=part, source=attacker.id)
                defender.status_sources.append(CunningPoisonSource(source=attacker.id,
                    side=attacker.controller, conditions=['poisoned'], rounds=10, dc=dc).model_dump())
                sync_status(defender)
            elif part == 'cunning_strike_trip':
                if 'prone' in defender.condition_immunities or defender.size not in {'tiny', 'small', 'medium', 'large'}:
                    continue
                if self._status_save(defender, 'DEX', dc, condition='prone', source=attacker):
                    continue
                if 'prone' not in defender.conditions:
                    defender.conditions.append('prone')
            elif part == 'cunning_strike_daze':
                # Rogue Level 14: Devious Strikes → Daze (2d6, CON save, p. 63).
                if self._status_save(defender, 'CON', dc, source=attacker):
                    continue
                remove_status(defender, spell=part, source=attacker.id)
                defender.status_sources.append({
                    'spell': part, 'source': attacker.id, 'side': attacker.controller,
                    'conditions': ['dazed'], 'rounds': 1, 'dc': dc,
                })
                sync_status(defender)
            elif part == 'cunning_strike_obscure':
                # Rogue Level 14: Devious Strikes → Obscure (3d6, DEX save Blinded, p. 63).
                if 'blinded' in defender.condition_immunities:
                    continue
                if self._status_save(defender, 'DEX', dc, condition='blinded', source=attacker):
                    continue
                remove_status(defender, spell=part, source=attacker.id)
                defender.status_sources.append({
                    'spell': part, 'source': attacker.id, 'side': attacker.controller,
                    'conditions': ['blinded'], 'rounds': 1, 'dc': dc,
                })
                sync_status(defender)
            elif part == 'cunning_strike_knock_out':
                # Rogue Level 14: Devious Strikes → Knock Out (6d6, CON save Unconscious, p. 63).
                if 'unconscious' in defender.condition_immunities:
                    continue
                if self._status_save(defender, 'CON', dc, condition='unconscious', source=attacker):
                    continue
                remove_status(defender, spell=part, source=attacker.id)
                defender.status_sources.append({
                    'spell': part, 'source': attacker.id, 'side': attacker.controller,
                    'conditions': ['unconscious'], 'rounds': 10, 'dc': dc,
                })
                sync_status(defender)

    def _tick_c5_poison_source(self, unit, effect, side, *, end, unit_id) -> bool:
        if effect.get('spell') != 'cunning_strike_poison':
            return False
        parsed = CunningPoisonSource.model_validate(effect)
        target_end = end and (unit.id == unit_id if unit_id is not None else unit.controller == side)
        if target_end and not unit.dead and self._status_save(unit, 'CON', parsed.dc,
                condition='poisoned', source=source_unit(self,parsed.source)):
            remove_status(unit, spell=parsed.spell, source=parsed.source)
        elif not end and (parsed.source == unit_id if unit_id is not None else parsed.side == side):
            if parsed.rounds == 1:
                remove_status(unit, spell=parsed.spell, source=parsed.source)
            else:
                effect['rounds'] -= 1
        return True

    def _tick_c5_orphan_poison_round(self) -> None:
        """Keep the one-minute duration when its source has no further turns.

        Cunning Strike: Poison, rules/SRD_CC_v5.2.pdf, is not Concentration.
        The existing source-turn clock handles present participants; this
        round boundary handles only departed/dead/skipped sources. Quiet
        elapse uses the existing side clock, and does not invoke this fallback.
        """
        from game_botanical_scene_elapsed import source_units
        for unit in source_units(self):
            for effect in list(unit.status_sources):
                if effect.get('spell') != 'cunning_strike_poison':
                    continue
                parsed = CunningPoisonSource.model_validate(effect)
                source = source_unit(self,parsed.source)
                from game_botanical_scene_elapsed import native_source_clock_membership
                membership = native_source_clock_membership(self, parsed.source)
                if membership == 'unknown' and self.units.get(unit.id) is not unit:
                    continue  # Unknown legacy ownership stays local.
                if membership == 'foreign':
                    continue  # Its actual detached source interval owns duration.
                if source is not None and not (source.dead or source.surrendered or source.bystander):
                    continue
                if parsed.rounds == 1:
                    remove_status(unit, spell=parsed.spell, source=parsed.source)
                else:
                    effect['rounds'] -= 1

    def _roll_c5_held_weapon(self, *, attacker, bless_d4, cleave, horde=False, multiattack=False, dark, defender, defender_facing_at_strike, dice, invis_dis, light_bonus, mockery, opportunity, origin, result, target, sneak_check, cunning_choice, was_hidden=False, saved_stealth_dc=None):
        sneak_faces: list[int] = []
        sneak_extra = 0
        mark_extra = 0
        hunter_extra = 0
        dealt = force_extra = rider = 0
        rider_type = weapon_type = ''
        extra_lines: list[tuple[str, str, int | None]] = []  # Logged with the attack, not before it.
        hit = result.outcome == "hit"
        if hit:
            attacker.last_weapon_hit_id = defender.id
            attacker.last_weapon_hit_critical = bool(result.critical)
            result = self._roll_c5_retained_weapon(result, dice)
            result = self._apply_savage_attacker(attacker, defender, dice, result)
            if sneak_check.applied:
                if attacker.class_level >= 9 and cunning_choice != 'skip':
                    from srd.c5_l6_12_classes import l6_12_cunning_strike_dice
                    remaining_dice = l6_12_cunning_strike_dice(
                        attacker, sneak_check.dice_count, [cunning_choice], was_hidden=was_hidden
                    )
                else:
                    remaining_dice = strike_dice(sneak_check.dice_count, cunning_choice)
                n = remaining_dice * (2 if result.critical else 1)
                sneak_faces = dice.roll_faces(n, 6)
                sneak_extra = sum(sneak_faces)
                self._sneak_used_this_turn.add(attacker.id)
            if (
                attacker.concentrating_ability == "hunters_mark"
                and defender.id in attacker.concentration_target_ids
            ):
                from srd.c5_l6_12_classes import hunters_mark_damage_die
                mark_extra = dice.roll(2 if result.critical else 1, hunters_mark_damage_die(attacker))
            force_extra = mark_extra
            from srd.hunter_devotion import colossus, hit_damage_type
            hunter_extra = colossus(self, attacker, defender, dice, result.critical)
            if hunter_extra:
                extra_lines.append(('damage', f'Colossus Slayer: {hunter_extra} extra damage.', hunter_extra))
            weapon_type = hit_damage_type(attacker)
            if result.d20 == 20:
                from srd.epic_boons import irresistible_offense_nat20_bonus
                io_bonus = irresistible_offense_nat20_bonus(attacker)
                if io_bonus > 0:
                    result = replace(result, damage=result.damage + io_bonus)
                    extra_lines.append((
                        'damage',
                        f'Overwhelming Strike (natural 20): +{io_bonus} extra {weapon_type} damage.',
                        io_bonus,
                    ))
            dealt = result.damage + sneak_extra + hunter_extra
            if attacker.class_kit == 'barbarian':
                from srd.barbarian import frenzy_damage
                frenzy = frenzy_damage(attacker, dice, critical=result.critical,
                    own_turn=self._is_own_turn(attacker))
                mark_extra += frenzy
                dealt += frenzy
                if frenzy:
                    extra_lines.append(('check',
                        f'{attacker.name} deals {frenzy} extra {attacker.damage_type} damage with Frenzy.', None))
            if "enfeebled" in attacker.conditions:
                dealt = max(0, dealt - dice.roll(1, 8))
            if "enlarged" in attacker.conditions:
                dealt += dice.roll(2 if result.critical else 1, 4)
            elif "reduced" in attacker.conditions and dealt > 0:
                dealt = max(1, dealt - dice.roll(1, 4))
            total = dealt + force_extra
            if result.damage_faces or sneak_faces or mark_extra:
                total = self._cut_damage_roll(attacker, dice, total, 'weapon damage')
            reduction = dealt + force_extra - total
            display_reduction = reduction
            reduced = min(result.damage, display_reduction)
            result = replace(result, damage=result.damage-reduced)
            display_reduction -= reduced
            reduced = min(sneak_extra, display_reduction)
            sneak_extra -= reduced
            display_reduction -= reduced
            mark_extra = max(0, mark_extra-display_reduction)
            remaining = max(0, reduction - dealt)
            dealt = max(0, dealt - reduction)
            force_extra = max(0, force_extra - remaining)
            rider, rider_type = self._block_rider(attacker, dice, result.critical)
            if rider:
                mark_extra += rider
                extra_lines.append(('damage',
                                    f'{attacker.attack_name}: {rider} extra {rider_type.title()} damage.', rider))
        if cleave or horde or multiattack:
            pass  # Extra attack, not another Action or Light attack.
        elif opportunity:
            attacker.reaction_available = False
            if hasattr(self, "_end_merge_with_shadows"):
                self._end_merge_with_shadows(attacker, "Reaction")
        elif attacker.action_available or attacker.extra_action or self._remaining_attack_strikes(attacker):
            self._consume_attack_strike(attacker)
            if "light" in attacker.weapon_properties and (not attacker.equipment_managed or attacker.offhand_profile):
                attacker.light_extra_ready = True
        else:
            from srd.mastery import nick_ready
            if nick_ready(attacker):
                attacker.mastery_used.append('nick')
            else:
                attacker.bonus_available = False
                if hasattr(self, "_end_merge_with_shadows"):
                    self._end_merge_with_shadows(attacker, "Bonus Action")
            attacker.light_extra_ready = False
        context = {'attacker': attacker, 'bless_d4': bless_d4, 'cleave': cleave, 'horde': horde, 'multiattack': multiattack, 'dark': dark, 'defender': defender, 'defender_facing_at_strike': defender_facing_at_strike, 'dice': dice, 'invis_dis': invis_dis, 'light_bonus': light_bonus, 'mockery': mockery, 'opportunity': opportunity, 'origin': origin, 'result': result, 'target': target, 'sneak_faces': sneak_faces, 'sneak_extra': sneak_extra, 'sneak_check': sneak_check, 'mark_extra': mark_extra, 'hit': hit, 'hunter_extra': hunter_extra, 'weapon_type': weapon_type, 'dealt': dealt, 'force_extra': force_extra, 'rider': rider, 'rider_type': rider_type, 'cunning_choice': cunning_choice, 'saved_stealth_dc': saved_stealth_dc, 'extra_lines': extra_lines}
        if hit and self._offer_uncanny_dodge(defender, attacker=attacker, result=result,
            components=[(dealt, weapon_type), (force_extra, 'force'), *([(rider, rider_type)] if rider else [])],
            continuation='_complete_c5_held_weapon', context=context, weapon=True):
            return None
        return self._complete_c5_held_weapon(**context)

    def _complete_c5_held_weapon(self, *, attacker, bless_d4, cleave, horde, multiattack, dark, defender, defender_facing_at_strike, dice, invis_dis, light_bonus, mockery, opportunity, origin, result, target, sneak_faces, sneak_extra, sneak_check, mark_extra, hit, hunter_extra, weapon_type, dealt, force_extra, rider, rider_type, cunning_choice, saved_stealth_dc=None, half=False, extra_lines=()):
        extra_lines = list(extra_lines)
        held_lines = []
        choices = [c for c in str(cunning_choice).split('+') if c and c != 'skip']
        if hit:
            from srd.wave_c import choose_preferred_damage_type, shillelagh_active
            if shillelagh_active(attacker):
                weapon_type = choose_preferred_damage_type(defender, "force", weapon_type)
            divine_extra = dice.roll(2 if result.critical else 1, 4) if "divine_favor" in attacker.conditions else 0
            if divine_extra:
                mark_extra += divine_extra
                extra_lines.append(('damage', f'Divine Favor: {divine_extra} extra Radiant damage.', divine_extra))
            taken = self._hurt(defender, dealt, dice, damage_type=weapon_type, source=attacker,
                critical=result.critical, components=attack_components([(dealt, weapon_type), (force_extra, 'force'),
                    *([(divine_extra, 'radiant')] if divine_extra else []),
                    *([(rider, rider_type)] if rider else [])], half=half))
            self._block_on_hit(attacker, defender, dice)
            held_lines = self._prep_damage_on_hit(attacker, defender, dice)
            self._block_drain(attacker, defender, taken)
            if half:
                self._push_log('damage', actor=defender.name, target=attacker.name,
                    text=f'{defender.name} uses Uncanny Dodge; takes {taken} damage from this attack.', damage=taken)
            from srd.c5_l6_12_classes import SUPREME_SNEAK_OPTION_ID
            for choice in choices:
                if choice == SUPREME_SNEAK_OPTION_ID:
                    if 'invisible' not in attacker.conditions:
                        attacker.conditions.append('invisible')
                    if saved_stealth_dc is not None:
                        attacker.stealth_dc = saved_stealth_dc
                    self._l6_12_mark_stealth_attack(attacker)
                    self._push_log('check', actor=attacker.name,
                        text=f'{attacker.name} uses Stealth Attack (Supreme Sneak) and stays hidden.')
                else:
                    self._apply_c5_strike_rider(attacker, defender, choice)
        if "enfeebled_next" in attacker.conditions:
            attacker.conditions = [
                item for item in attacker.conditions if item != "enfeebled_next"
            ]
        attacker_facing = facing_toward(origin, target)
        defender_facing = facing_toward(target, origin)
        attacker.facing = attacker_facing
        defender.facing = defender_facing
        delivery: CombatDelivery = (
            "projectile" if is_ranged(attacker) else "melee"
        )
        projectile: ProjectileSpec | None = None
        if delivery == "projectile":
            miss_x, miss_y = overshoot_tile(origin, target)
            from models import weapon_projectile_asset
            projectile = ProjectileSpec(
                style=attacker.projectile_style or "orb",
                asset=weapon_projectile_asset(attacker),
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=target[0], y=target[1]),
                facing=attacker_facing,
                miss_end=Vec2(x=miss_x, y=miss_y),
            )
        dis_reasons: list[str] = []
        if has_ranged_disadvantage(attacker, self.units.values()):
            dis_reasons.append("enemy within 5 ft")
        if is_dodging(defender) and observer_can_see(
            attacker, defender, self.units.values()
        ):
            dis_reasons.append("target is dodging")
        if invis_dis:
            dis_reasons.append("target is hidden")
        if mockery:
            dis_reasons.append("vicious mockery")
        if dark:
            dis_reasons.append("darkness")
        self._log_resolved_attack(
            attacker,
            defender,
            result_d20=result.d20,
            d20_other=result.d20_other,
            attack_bonus=result.d20_total - result.d20 - bless_d4,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            hit=hit,
            advantage=result.advantage,
            disadvantage=result.disadvantage,
            disadvantage_reason=(
                ", ".join(dis_reasons) if (result.disadvantage and dis_reasons) else None
            ),
            critical=result.critical,
            damage_faces=list(result.damage_faces),
            weapon_damage=result.damage,
            sneak_check=sneak_check,
            sneak_faces=sneak_faces,
            sneak_extra=sneak_extra,
            extra_bonus=bless_d4,
            damage_type=weapon_type if hit else None,
            extra_lines=extra_lines,
        )
        self._release_log(held_lines)
        if hit and 'cunning_strike_withdraw' in choices:
            self._offer_feature_move(attacker, 'cunning_strike_withdraw')
        self._after_weapon_mastery(attacker, defender, result)
        from srd.hunter_devotion import offer_horde
        offer_horde(self, attacker, defender)
        if not opportunity and not cleave and not light_bonus and self._is_own_turn(attacker):
            self._offer_punch_and_grab(attacker, defender, result)
        from models import CombatTargetResult
        total_damage = result.damage + sneak_extra + mark_extra + (hunter_extra if hit else 0)
        resolved_damage_type = weapon_type if hit else (attacker.damage_type or "")
        return PendingCombat(
            id=self._next_playback_id(),
            attacker_id=attacker.id,
            defender_id=defender.id,
            attacker_facing=attacker_facing,
            defender_facing=defender_facing,
            outcome=result.outcome,
            damage=total_damage,
            damage_type=resolved_damage_type,
            resolved=True,
            delivery=delivery,
            projectile=projectile,
            d20=result.d20,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            disadvantage=result.disadvantage,
            advantage=result.advantage,
            critical=result.critical,
            attack_name=attacker.attack_name,
            target_results=[
                CombatTargetResult(
                    unit_id=defender.id,
                    damage=total_damage if hit else 0,
                    damage_type=resolved_damage_type,
                    outcome=result.outcome,
                    critical=result.critical,
                    downed=defender.hp <= 0,
                )
            ],
        )
