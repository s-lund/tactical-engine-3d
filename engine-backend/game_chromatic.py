"""Chromatic Orb, rules/SRD_CC_v5.2.pdf, Spell Descriptions; see NOTICE."""
from dataclasses import replace
from models import DecisionOption
from srd.abilities import legal_targets
from srd.status import damage_after_traits

ORB_TYPES=('acid','cold','fire','lightning','poison','thunder')


class ChromaticMixin:
    def _offer_chromatic_type(self,caster,ability,target):
        types=[kind for kind in ORB_TYPES if damage_after_traits(target,100,kind)]
        if not types:
            raise ValueError('That creature is immune to every Chromatic Orb damage type.')
        return self._offer_decision(caster,'Chromatic Orb','Choose the damage type. No resources are spent until you choose.',
            kind='chromatic_type',options=[DecisionOption(id=kind,label=kind.title()) for kind in types],
            data={'ability':ability,'target_id':target.id})

    def _chromatic_targets(self,caster,ability,previous,visited):
        # The new target need only be within 30 ft of the previous one; the
        # shared spell targeting check still owns the caster's clear path.
        reach=5*max(self.grid.width,self.grid.height)
        return [u for u in legal_targets(caster,replace(ability,range_feet=reach),self.units.values(), botanical_context=self.botanical_context)
            if u.id not in visited and max(abs(u.position.x-previous.position.x),abs(u.position.y-previous.position.y))<=6]

    def _chromatic_leap(self, *, caster, ability, previous, visited, remaining, damage_type, result):
        faces=result.damage_faces
        targets=self._chromatic_targets(caster,ability,previous,visited)
        if result.outcome!='hit' or remaining<=0 or len(set(faces))==len(faces) or not targets:
            return self.to_state()
        return self._offer_decision(caster,'Chromatic Orb leap','Matching damage dice allow the orb to leap. Choose a new target within 30 ft, or Skip.',
            kind='chromatic_leap',options=[DecisionOption(id=u.id,label=u.name,target_id=u.id) for u in targets],
            data={'ability':ability,'previous_id':previous.id,'visited':visited,'remaining':remaining,'damage_type':damage_type})

    def _decide_chromatic(self,caster,option,data,action):
        if action.allocations:
            raise ValueError('Chromatic Orb does not allocate resources.')
        ability=data['ability']
        first=data['kind']=='chromatic_type'
        if first:
            target=self.units.get(data['target_id'])
            ok,reason,_=self._ability_enablement(caster,ability,self.units.values())
            if not ok or target not in legal_targets(caster,ability,self.units.values(), botanical_context=self.botanical_context):
                raise ValueError(reason or 'The target is no longer eligible.')
            damage_type=option.id
            if damage_type not in ORB_TYPES:
                raise ValueError('Choose an offered damage type.')
            visited=[target.id]
            remaining=ability.slot_level
        else:
            previous=self.units.get(data['previous_id'])
            target=self.units.get(option.target_id)
            if previous is None or target not in self._chromatic_targets(caster,ability,previous,data['visited']):
                raise ValueError('The leap target is no longer eligible.')
            damage_type=data['damage_type']
            visited=data['visited']+[target.id]
            remaining=data['remaining']-1
        self.pending_decision=None
        self._decision_data={}
        return self._resolve_spell_attack(caster,ability,target,damage_dice=ability.slot_level+2,
            damage_die=8,damage_type=damage_type,damage_modifier=0,spend=first,
            projectile_origin=None if first else (previous.position.x,previous.position.y),
            after=('_chromatic_leap',dict(caster=caster,ability=ability,previous=target,
                visited=visited,remaining=remaining,damage_type=damage_type)))
