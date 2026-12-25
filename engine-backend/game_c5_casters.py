"""C5 caster continuations, rules/SRD_CC_v5.2.pdf; see NOTICE.

Sear Undead p37; Sorcerous Burst p163; named source-locked v2 replay hooks.
Root explicitly dispatches this mixin before its own generic resolver and calls
Burst's faces hook before damage. It cannot override GameSession methods by MRO.
"""
from feature_choices import choose, use
from models import DecisionOption, Unit
from srd.abilities import spellcasting_modifier
from srd.c5_cleric import sear_dice


_BURST_TYPES = ("acid", "cold", "fire", "lightning", "poison", "psychic", "thunder")


class C5CasterMixin:
    def _resolve_c5_caster_turn_undead(self, caster: Unit, ability, targets):
        if not sear_dice(caster):
            return None
        sear = use(caster, "c5_sear", "Sear Undead",
            "Add one common Radiant damage roll to Undead that fail this Turn? "
            "Skip still completes Turn Undead.")
        return self._resolve_turn_undead(caster, ability, targets, sear=sear)

    def _resolve_c5_caster_sorcerous_burst(self, caster: Unit, ability, targets):
        # Existing AI authored Fire casting remains in the original dispatch;
        # player-only optional choices must not cancel that existing cast.
        if caster.controller != "player":
            return None
        if len(targets) != 1:
            raise ValueError("Sorcerous Burst requires one creature or object.")
        selected, _ = choose(caster, "c5_burst_type", "Sorcerous Burst",
            "Choose the damage type. Skip cancels this cast before any cost.",
            [DecisionOption(id=kind, label=kind.title()) for kind in _BURST_TYPES])
        if selected == "skip":
            self._disarm()
            return self.to_state()
        if selected not in _BURST_TYPES:
            raise ValueError("Choose one of Sorcerous Burst's seven damage types.")
        # Original unscaled count. Root's generic named count hook upgrades once
        # before critical math and retains this explicit type through Shield.
        return self._resolve_spell_attack(caster, ability, targets[0],
            damage_dice=1, damage_die=8, damage_type=selected, damage_modifier=0)

    def _resolve_c5_caster_ability(self, caster: Unit, ability, targets):
        """Only the released trigger paths; None preserves unrelated dispatch."""
        from game_ability_dispatch import dispatch_c5_caster_ability

        return dispatch_c5_caster_ability(self, caster, ability, targets)

    def _c5_burst_damage_faces(self, caster: Unit, ability, *, faces, die, dice, hit):
        """Optional extras from every kept eight, without recounting base dice.

        Sorcerous Burst p163; v2 reviewed kept-Empowered ordering. Critical
        original faces already exist here; added dice are not doubled again.
        Replay restores the original baseline/RNG and validates every answer.
        """
        result = list(faces)
        if ability.id != "sorcerous_burst" or not hit:
            return result
        if type(hit) is not bool or die != 8 or any(
                type(face) is not int or not 1 <= face <= 8 for face in result):
            raise ValueError("Sorcerous Burst requires actual kept d8 hit faces.")
        cap = max(0, spellcasting_modifier(caster))
        permits = result.count(8)
        added = 0
        while permits and added < cap:
            if not use(caster, "c5_burst_extra", "Sorcerous Burst",
                    f"Damage dice: {result}. Roll another d8? "
                    f"{cap - added} optional additions remain. Skip keeps these dice."):
                break
            permits -= 1
            face = dice.roll(1, 8)
            result.append(face)
            added += 1
            if face == 8:
                permits += 1
        return result
