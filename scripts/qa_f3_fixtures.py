"""F3 saved-build fixture, seeded feature evidence rather than F5 journeys."""
import json
from pathlib import Path
import random


def quartet(level=4):
    from models import CharacterDraft, CharacterRecord, SpellSelection
    from srd.character import finalize_character, unit_from_character
    from srd.spell_access import apply_choices
    from adventure.level_choices import apply_level_choices
    from adventure.resources import advance_level
    contract=json.loads((Path(__file__).resolve().parents[1]/'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    units=[]
    for index, member in enumerate(contract['members']):
        record=finalize_character(CharacterDraft.model_validate(member['draft']))
        record.id=f'f3-{index}'
        record=CharacterRecord.model_validate_json(record.model_dump_json())
        unit=unit_from_character(record,(2+index,5),'N')
        for rank in range(2,level+1):
            step=member['advancement'][str(rank)]
            apply_level_choices(unit,rank,step['choices'])
            advance_level(unit,rank)
            if 'spells' in step:
                apply_choices(unit,SpellSelection.model_validate(step['spells']),unit.spell_choice_revision)
        units.append(unit)
    return units


def make_spells():
    from game import GameSession
    from models import Unit, Vec3
    from combat import apply_kind_stats
    from srd.dice import ScriptedRng
    g=GameSession(rng=random.Random(1617))
    g.reset_arena(8,8)
    units=quartet()
    enemy=apply_kind_stats(Unit(id='f3-enemy',name='Training opponent',kind='goblin_spear',controller='ai',position=Vec3(x=3,y=3,z=0)))
    enemy.hp=enemy.hp_max=100
    g.units={u.id:u for u in [*units,enemy]}
    g.selected_unit_id='f3-1'
    g.deployment_pending=False
    g.rng=ScriptedRng([1]*1000)
    g._recompute_reachable(g.units['f3-1'])
    return g
