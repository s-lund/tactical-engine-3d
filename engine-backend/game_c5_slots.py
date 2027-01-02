"""One effective definition for C5 preview/admission/resolution; see NOTICE.

Named higher-slot entries and Twinned Spell, rules/SRD_CC_v5.2.pdf.
GameSession keeps the catalog immutable and owns the selected paid rank.
"""
from dataclasses import replace

from srd.c5_cantrips import effective_definition
from srd.c5_slots import available_ranks, paid_definition
from srd.metamagic import effective, source_activation


class C5SlotMixin:
    def _spend_spell_slot(self, caster, rank: int) -> None:
        """Spend one spell slot of rank 1–9 and record paid-slot-per-turn economy.

        Honors Feats → Epic Boon Feats → Boon of Spell Recall (p. 88):
        when casting with a level 1–4 spell slot, roll 1d4; if equal to slot
        level, the slot isn't expended (so SpellSlotTurn is NOT recorded).
        """
        from srd.epic_boons import spend_cast_spell_slot

        recalled = spend_cast_spell_slot(
            caster,
            rank,
            self.rng,
            log_fn=(
                (lambda msg: self._push_log("buff", actor=caster.name, text=msg))
                if hasattr(self, "_push_log")
                else None
            ),
        )
        if not recalled:
            self._spell_slot_turn.record(caster.id, rank)
        caster.leveled_spell_this_turn = True

    @staticmethod
    def _paid_slot_choices(caster, ability):
        return available_ranks(caster, ability.slot_level, ability_id=ability.id)

    @staticmethod
    def _class_free_spell_use(caster, ability):
        key = {'hunters_mark': 'hunters_mark_free',
               'divine_smite': 'divine_smite_free'}.get(ability.id)
        return key is not None and caster.feature_uses.get(key, 0) > 0

    @staticmethod
    def _free_spell_use(caster, ability, *, rank=None):
        if rank is None or rank == ability.slot_level:
            from srd.c5_scrolls import active_scroll_override
            from srd.c5_species import species_free_cast_available
            from srd.c5_warlock import warlock_free_cast_available
            from srd.c5_tier4 import tier4_free_cast_available
            if (
                active_scroll_override(caster, ability.id) is not None
                or species_free_cast_available(caster, ability.id)
                or warlock_free_cast_available(caster, ability.id)
                or tier4_free_cast_available(caster, ability.id, rank=rank)
            ):
                return True
        if rank is not None and rank >= 2:
            return False
        if C5SlotMixin._class_free_spell_use(caster, ability):
            return True
        from srd.magic_initiate import free_cast_available
        return free_cast_available(caster, ability.id)

    @staticmethod
    def _source_activation(caster, ability):
        return source_activation(caster, ability)

    def _effective_ability(self, caster, ability, *, rank=None):
        ability = effective_definition(caster, ability)
        if self._source_activation(caster, ability):
            if ability.id == 'levitate_altitude':
                self_target = caster.id in caster.concentration_target_ids
                return replace(ability, cost='free' if self_target else 'action', metamagic='')
            if ability.id in {'flame_blade_attack', 'hunters_mark', 'move_flaming_sphere', 'redirect_gust_of_wind', 'move_moonbeam', 'expeditious_dash', 'heat_metal_burn', 'jump_leap', 'move_dancing_lights', 'parley_beasts'}:
                return replace(ability, metamagic='')
            # A later Bonus activation uses its retained casting, not a new
            # paid slot or the currently readied Metamagic option.
            source = caster.spell_modifiers.get('spiritual_weapon', {})
            retained = source.get('effective_rank', 2)
            return replace(ability, slot_level=retained, metamagic='',
                           paid_slot_level=source.get('paid_rank', min(retained, 9)))
        if ability.slot_level and not ability.metamagic:
            selected_rank = rank
            if selected_rank is None:
                selected_rank = (getattr(self, 'cast_slot_level', None)
                                 if self.armed_action_id == ability.id else None)
            if self._free_spell_use(caster, ability, rank=selected_rank):
                # Retain the existing free level-1 casting. A free use has no
                # paid higher slot; explicit higher ranks spend that slot and
                # preserve the free use (user decision, 25 Nov 2026).
                return effective(caster, ability)
            if selected_rank is None:
                ranks = available_ranks(caster, ability.slot_level, ability_id=ability.id)
                selected_rank = ranks[0] if ranks else ability.slot_level
            ability = paid_definition(ability, selected_rank)
        ability = effective(caster, ability)
        rank = ability.slot_level
        limits = {
            'bless': 3 + rank - 1, 'bane': 2 + rank, 'command': rank, 'heroism': rank,
            'charm_person': rank, 'animal_friendship': rank,
            'hideous_laughter': rank, 'longstrider': rank, 'jump': rank,
            'blindness_deafness': 1 + max(0, rank - 2),
            'enhance_ability': 1 + max(0, rank - 2),
            'hold_person': 1 + max(0, rank - 2),
            'invisibility': 1 + max(0, rank - 2),
            'spider_climb': 1 + max(0, rank - 2),
            'magic_missile': 2 + rank,
            'scorching_ray': 1 + rank,
            'fly': 1 + max(0, rank - 3),
            # Spell Descriptions, Using a Higher-Level Spell Slot,
            # rules/SRD_CC_v5.2.pdf pp. 112, 114, 134 and 141.
            'banishment': 1 + max(0, rank - 4),
            'charm_monster': 1 + max(0, rank - 4),
            'freedom_of_movement': 1 + max(0, rank - 4),
            'hold_monster': 1 + max(0, rank - 5),
        }
        if ability.id in {'power_word_heal', 'power_word_kill'}:
            from srd.c5_tier4 import has_words_of_creation
            if has_words_of_creation(caster):
                ability = replace(ability, max_targets=2, multi_confirm=True)
        if ability.id in limits and ability.kind == 'spell':
            cap = limits[ability.id]
            ability = replace(ability, max_targets=cap,
                              multi_confirm=ability.multi_confirm or cap > 1
                              and ability.id in {'blindness_deafness', 'heroism', 'hold_person', 'invisibility', 'hideous_laughter', 'longstrider', 'jump', 'spider_climb',
                                                'banishment', 'charm_monster', 'freedom_of_movement', 'hold_monster'})
        return ability
