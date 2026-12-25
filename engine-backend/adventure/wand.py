"""Single adventure wand ownership; SRD-derived mechanics: see NOTICE.

Magic Items → Wand of Magic Missiles; Rogue → Fast Hands,
rules/SRD_CC_v5.2.pdf. Bearer assignment is an accepted exploration adaptation.
"""
from models import WandView, WorldActionView


def is_wand_ability(ability_id: str) -> bool:
    return ability_id.removeprefix('fast_hands_').startswith('wand_magic_missiles')


class WandWorld:
    def _wand_view(self) -> WandView | None:
        if self.inventory.get('item.wand', 0) <= 0:
            return None
        bearer = next((s for s in self.party_slots if s.id == self.wand_bearer_id), None)
        actions = []
        if self.mode == 'explore':
            for slot in self.party_slots:
                reason = (self._failure_reason() if self.quest_failed else
                          'Already carrying the wand.' if bearer and slot.id == bearer.id else None)
                actions.append(WorldActionView(id=f'wand:bearer:{slot.id}',
                    label=f'Give wand to {slot.name}', verb='equip',
                    enabled=reason is None, reason=reason))
        return WandView(charges=self.wand_charges,
                        bearer_id=bearer.id if bearer else None,
                        bearer_name=bearer.name if bearer else None, actions=actions)

    def _assign_wand(self, action_id: str) -> None:
        view = self._wand_view()
        if view is None or not any(a.id == action_id and a.enabled for a in view.actions):
            raise ValueError('Choose a wand bearer during exploration while the party owns the wand.')
        self.wand_bearer_id = action_id.removeprefix('wand:bearer:')
        bearer = next(s for s in self.party_slots if s.id == self.wand_bearer_id)
        self._note_learned(f'{bearer.name} now carries the Wand of Magic Missiles ({self.wand_charges}/7 charges).')

    def _project_wand(self) -> None:
        # Reapplying access to an existing arena must first capture spending.
        if self.mode == 'combat':
            self._sync_combat_items()
        for unit in self.game.units.values():
            if unit.controller != 'player':
                continue
            unit.granted_abilities = [a for a in unit.granted_abilities if not is_wand_ability(a)]
            unit.feature_uses.pop('wand_charges', None)
            unit.feature_uses.pop('wand_destroyed', None)
            if self.inventory.get('item.wand', 0) > 0 and unit.id == self.wand_bearer_id:
                unit.granted_abilities.append('wand_magic_missiles')
                unit.feature_uses['wand_charges'] = self.wand_charges

    def _sync_combat_items(self) -> None:
        # Only the assigned bearer's projection can update the authoritative stock.
        unit = self.game.units.get(self.wand_bearer_id)
        if unit is None or self.inventory.get('item.wand', 0) <= 0:
            return
        if unit.feature_uses.get('wand_destroyed'):
            self.inventory.pop('item.wand', None)
            self.wand_charges = 0
            self.wand_bearer_id = None
        elif 'wand_charges' in unit.feature_uses:
            self.wand_charges = max(0, min(7, int(unit.feature_uses['wand_charges'])))
