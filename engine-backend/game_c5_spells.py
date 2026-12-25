"""Ordinary C5 casts, rules/SRD_CC_v5.2.pdf; see NOTICE.

Mass Healing Word p148 / Life Domain: Disciple of Life p40. Selection is a real
backend cast transaction; a single common roll is capped for each recipient.
"""
from models import GameState, ImpactSpec, Unit, Vec2
from srd.c5_life_spells import mass_word_healing
from srd.dice import Dice
from srd.dying import recover_consciousness


class C5SpellMixin:
    def _resolve_mass_word(self, caster: Unit, ability,
                           targets: list[Unit]) -> GameState:
        if (not targets or len(targets) > 6
                or len({target.id for target in targets}) != len(targets)
                or any(self.units.get(target.id) is not target or target.dead
                       or target.controller == 'scenery' for target in targets)):
            raise ValueError('Choose up to six different living creatures.')
        if not any(target.hp < target.hp_max
                   and 'healing_blocked' not in target.conditions for target in targets):
            raise ValueError('No selected creature can regain Hit Points.')
        from srd.metamagic import begin
        begin(self, caster, ability, targets=targets)
        # One cast roll, including Disciple once. No recipient-specific reroll.
        amount = mass_word_healing(caster, effective_rank=ability.slot_level,
                                   dice=Dice(self.rng))
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log('spell', actor=caster.name, attack_name=ability.label,
                       text=f'{caster.name} casts {ability.label}.')
        from srd.abilities import spellcasting_modifier
        from srd.feature_rules import is_subclass
        dice_count = 2 + max(0, ability.slot_level - 3)
        max_bonus = spellcasting_modifier(caster) + (2 + ability.slot_level if is_subclass(caster, 'cleric', 'life_domain') else 0)
        max_amount = dice_count * 4 + max_bonus
        healed_ids: list[str] = []
        for target in targets:
            effective_amount = max_amount if 'beacon_of_hope' in target.conditions else amount
            healed = (0 if 'healing_blocked' in target.conditions else
                      min(effective_amount, max(0, target.hp_max - max(0, target.hp))))
            was_down = target.hp <= 0
            target.hp = min(target.hp_max, max(0, target.hp) + healed)
            if was_down and target.hp > 0:
                # Healing does not stand a creature or refresh its turn economy.
                recover_consciousness(target)
            if healed > 0:
                healed_ids.append(target.id)
                if hasattr(self, '_trigger_steed_life_bond'):
                    self._trigger_steed_life_bond(target, healed)
            self._push_log('heal', actor=caster.name, target=target.name,
                           attack_name=ability.label, heal=healed,
                           text=f'{target.name} regains {healed} Hit Points.')
            self._queue_ability_playback(caster, target, ability=ability,
                outcome='hit', heal=healed, impact=ImpactSpec(style='heal',
                    asset=ability.icon, origin=Vec2(x=caster.position.x,
                    y=caster.position.y), target=Vec2(x=target.position.x,
                    y=target.position.y)))
        if healed_ids and hasattr(self, '_l6_12_on_slotted_heal'):
            self._l6_12_on_slotted_heal(caster, slot_level=ability.slot_level, healed_recipient_ids=healed_ids)
        return self.to_state()
