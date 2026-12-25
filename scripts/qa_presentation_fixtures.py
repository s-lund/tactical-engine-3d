"""Disposable P acceptance scenes; production never imports these fixtures."""
import random
from combat import apply_kind_stats
from game import GameSession
from game_setup import _hero
from models import Unit, Vec3


def make_presentation(name):
    session = GameSession(random.Random(1710))
    if name == 'presentation-water':
        from adventure.arena import load_encounter
        from adventure.loader import load_drowned_mill
        load_encounter(session, load_drowned_mill().encounter('encounter.kessel'),
                       party_hp={'fighter-1': (200,200)}, water_depth='chest')
        hero=session.units['fighter-1']
        hero.position=Vec3(x=2,y=7,z=0)
        return session
    kinds=['river_bandit','kessel','zombie','ghoul','burial_skeleton','cultist','cultist_fanatic','specter',
           'scavenger_dog','scavenger_dog_lean','scavenger_dog_brindle','goblin_spear','goblin_shaman',
           'goblin_club_shield','rat_swarm','bandit_short_sword','ranger','elf_mage','barbarian']
    hero=_hero('fighter-1','Scale reference','fighter',(7,14),'S')
    if name=='presentation-wisp':
        hero=_hero('fighter-1','Druid','mage',(7,9),'N')
        hero.granted_abilities=['starry_wisp']
        hero.class_kit='druid'
        kinds=['river_bandit']
    units=[hero]
    for i,kind in enumerate(kinds):
        u=apply_kind_stats(Unit(id=f'gallery-{i}',name=kind.replace('_',' ').title(),kind=kind,
              controller='ai',position=Vec3(x=4+(i%4)*2,y=4+(i//4)*2,z=0),facing='S'))
        u.hp=u.hp_max=100
        if name=='presentation-downed':u.hp=0
        units.append(u)
    session.units={u.id:u for u in units}
    session.show_deployment_zone=False
    session.deployment_pending=False
    session.selected_unit_id=None
    session._reachable={}
    return session


def make_presentation_world(name):
    from adventure.world import WorldSession
    w=WorldSession(rng=random.Random(1710))
    if name=='presentation-surrender':
        w.location_id='loc.undercroft'
        w.flags.add('flag.bandits_surrendered')
        w.cleared_encounters.add('encounter.bandits')
    else:
        w.location_id='loc.wheel_pit'
        w.flags.add('flag.kessel_departed')
        w.cleared_encounters.add('encounter.kessel')
    w.visited_locations.add(w.location_id)
    return w
