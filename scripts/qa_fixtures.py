"""Test-only named cases. Expected outcomes are hand-authored assertions."""
import argparse
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))
from demo_catalog import DEMO_METHODS
from game import GameSession
from models import SelectAction, MoveAction, SettleMoveAction, DashAction, Vec2

CAMERA = {"viewport": {"width": 1440, "height": 1000}, "yaw": 0, "zoom": 24}
CASES = {
    'keyboard-parity': {'seed': 123, 'demo': None, 'expected': 'Keyboard-only and mouse runs of one seeded fight emit identical intents and end in identical units, turn, costs and log at yaw 0-3. Diagnostic party, not earned acceptance.'},
    'bm29-cabinet': {'seed': 5, 'demo': None, 'expected': 'Diagnostic actual source-owned AC15/HP10 cabinet with original geometry; held weapon damage opens its container without taking contents. No source scene-frame, quiet-round or earned acceptance.'},
    'bm29-native-web': {'seed': 1, 'demo': None, 'expected': 'Diagnostic actual Giant Spider DEX save creates its source-owned HP5 object and Restrained condition; procedural object rendering is separate from spell Web. No earned or measured acceptance.'},
    'c5-fear': {'seed': 2804, 'demo': None, 'expected': 'Diagnostic real Fear preview/cancel/confirm and source-owned compelled turns; not earned acceptance.'},
    'c5-rogue': {'seed': 2704, 'demo': None, 'expected': 'Diagnostic real Cunning Strike Use/Skip and paid attack settlement; not earned acceptance.'},
    'c5-uncanny': {'seed': 2704, 'demo': None, 'expected': 'Diagnostic real retained incoming hit and optional Uncanny Dodge Reaction; not earned acceptance.'},
    'c5-fly': {'seed': 17, 'demo': None, 'expected': 'Actual L5 Fly cast, backend height choices and height-aware cancellation in a diagnostic authored gallery; no earned-party claim.'},
    'bm29-navigation': {'seed': 2903, 'demo': None, 'expected': 'Actual authored grounded navigation preview and paid gallery climb; diagnostic geometry, not earned acceptance.'},
    **{f'bm29-{kind}-{state}': {'seed': 2903, 'demo': None, 'expected': 'Reviewed native full footprint and combat artwork; diagnostic authored arena, not earned acceptance.'}
       for kind in ('spider', 'tree') for state in ('idle', 'downed')},
    'c5-aid': {'seed':714,'demo':None,'expected':'Diagnostic actual Life5 Aid preview/cancel/confirm, three distinct allies, third-level paid slot, aggregate current/maximum HP increase and retained Bonus Action. No earned or botanical acceptance.'},
    'c5-mass-word': {'seed':1850,'demo':None,'expected':'Diagnostic Life5 multi-recipient healing preview/cancel/confirm; one Bonus Action and third-level slot, retained Action and downed recovery.'},
    'c5-revivify': {'seed':17,'demo':None,'expected':'Diagnostic Life5 actual native death, measured touch and Return to life consent; decline spends nothing, accept spends one Action, third-level slot and personal diamond. No earned or purchased-material claim.'},
    'f4-lighting': {'seed':1644,'demo':None,'expected':'Owned pack supplies, held torch ignition and dark-location descriptions; illumination persists into a normal authored arena.'},
    'f3-spells': {'seed':1617,'demo':None,'expected':'F1 saved quartet selects and cancels Command and Alter Self, then casts with authoritative resources and visible effects.'},
    'f2-rewards': {'seed':1620,'demo':None,'expected':'F1 quartet transfers one carried wand in exploration, enters combat and uses Thief Fast Hands without duplicating charges.'},
    **{f'c1-{kit}': {'seed':1617,'demo':None,'expected':'Sorcerer roll choices, Paladin Channel Divinity and Ranger Hunter controls from saved class sheets.'} for kit in ('sorcerer','paladin','ranger')},
    **{name: {"seed":1616,"demo":None,"expected":"Saved class feature use, allocation, optional roll and explicit interaction costs."} for name in ("c1-life","c1-thief","c1-lore")},
    **{f'c2-{spell}': {'seed':1734,'demo':None,'expected':'Normal HUD spell targeting, backend choice and resource validation.'} for spell in ('orb','breath','protection')},
    **{f'c2-web-{size}': {'seed':1731,'demo':None,'expected':'Web preview/confirm and persistent floor strands on all four camera yaws.'} for size in (8,15)},
    'c2-shield': {'seed':1733,'demo':None,'expected':'End Turn triggers Shield; Use spends a slot and resumes the original attack as a miss.'},
    'c2-access': {'seed':1732,'demo':None,'expected':'Wizard Savant, Druid land spells and chosen Blessed Warrior cantrips persist without slot refunds.'},
    **{f'c2-spells-{size}': {'seed':1731,'demo':None,'expected':'C2 spell icons, friendly-fire area preview/confirmation, Faerie Fire outlines and Beast targeting.'} for size in (8,15)},
    'c1-features': {'seed':1730, 'demo':None, 'expected':'Alert before Initiative; Grappler unarmed hit/choice; Evoker miss damage, Life healing and Draconic armor/HP.'},
    **{f'combat-engine-areas-{size}': {'seed':1724,'demo':None,'expected':f'{size}-tile arena: normal preview/cancel/confirm for Fog Cloud and Entangle, overlapping independent sources and four camera yaws.'} for size in (8,15)},
    'combat-engine-mastery': {'seed':1725,'demo':None,'expected':'Champion critical hit queues Cleave and optional movement without spending another Action.'},
    'combat-engine-dying': {'seed':1726,'demo':None,'expected':'Dying hero retains a turn for death saves; another hero can stabilize or heal.'},
    'combat-engine-visibility': {'seed':1727,'demo':None,'expected':'Shared sight hides the enemy beyond a rock barrier; discovery truncates movement, and a shaft has no walkable floor.'},
    'combat-engine-healing': {'seed': 1723, 'demo': None, 'expected': 'Lay On Hands offers editable allocation; pending choice survives refresh; Use spends the chosen HP once.'},
    "reliability-supplies": {"seed": 1721, "demo": None, "expected": "Two injured saved heroes share one potion in normal Initiative; the first consumption disables it for the second hero."},
    "reliability-capacity": {"seed": 1722, "demo": None, "expected": "A full carrying load leaves cache loot at its source; dropping equipment allows collection without duplication."},
    "reliability-healing": {"seed": 1720, "demo": None, "expected": "Second Wind displays its actual d10 and separates the rolled total from capped HP restoration; Bonus Action and use are spent."},
    "combat-controls": {"seed": 1705, "demo": None, "expected": "Large existing spell catalog at level four stresses bounded caster panels; category/filter navigation preserves targeting and per-hero panel memory. No level-five mechanics are granted."},
    "initiative-ties": {"seed": 2, "demo": None, "expected": "Normal formation confirmation rolls Initiative; Cleric and Mage tie, player chooses order, enemies play individually."},
    **{f'presentation-{name}': {'seed':1710,'demo':None,'expected':expected} for name,expected in {
        'gallery':'Existing identities at four yaws and held combat poses.',
        'downed':'Defeated creatures retain their identities on the map.',
        'water':'Kessel pulls a hero in water; backend displacement and hold-under presentation.',
        'wisp':'Druid casts the dedicated Starry Wisp projectile.',
        'surrender':'Authored bandit surrender in the undercroft.',
        'departure':'Authored peaceful departure from the wheel pit.',
    }.items()},
    "reliability-settlement": {"seed": 1709, "demo": None, "expected": "Hollowbeck payment disappears after settlement; level-two review does not advertise second-rank spells."},
    "short-rest": {"seed": 1708, "demo": None, "expected": "Injured Barbarian and Wizard take a Short Rest, spend Hit Point Dice individually, and choose Arcane Recovery."},
    "level-four-advancement": {"seed": 1707, "demo": None, "expected": "Existing level-three Barbarian reviews and confirms level four; spent Rage uses persist."},
    "barbarian-level-four": {"seed": 1706, "demo": None, "expected": "Level-four Barbarian with unique sprite, portrait, Rage and Reckless Attack controls."},
    "status-spells": {"seed": 1705, "demo": None, "expected": "Status icons and overflow above units; nine live spells, area confirmation, invisible ally and contextual actions."},
    "deployment-south": {"seed": 1701, "demo": None, "expected": "Four heroes; nine south deployment tiles; no enemy/scenery in deployment."},
    "move-and-settle": {"seed": 1702, "demo": None, "expected": "Fighter moves one tile north; spends one MP; playback settles; deployment hides."},
    "dash-resource": {"seed": 1703, "demo": None, "expected": "Dash spends Action, adds Speed movement, and rejects a second Dash."},
    "action-surge-demo": {"seed": 1704, "demo": "action_surge", "expected": "Selected fighter is level 2 with Action spent and Action Surge available."},
}


def make_case(name):
    if name == 'keyboard-parity':
        from qa_keyboard_fixture import make_keyboard_parity
        return make_keyboard_parity()
    if name == 'bm29-cabinet':
        from qa_bm29_object_fixture import make_cabinet
        return make_cabinet()
    if name == 'bm29-native-web':
        from qa_bm29_native_web_fixture import make_native_web
        return make_native_web()
    if name in {'c5-fear', 'c5-rogue', 'c5-uncanny'}:
        from qa_c5_spells_fixture import make_fear, make_rogue
        return make_fear() if name == 'c5-fear' else make_rogue(uncanny=name == 'c5-uncanny')
    if name == 'c5-fly':
        from qa_c5_flight_fixture import make_flight
        return make_flight()
    if name == 'bm29-navigation':
        from qa_bm29_navigation_fixture import make_navigation
        return make_navigation()
    if name.startswith('bm29-'):
        from qa_bm29_navigation_fixture import make_navigation
        _prefix, kind, state = name.split('-')
        return make_navigation(tree=kind == 'tree', down=state == 'downed')
    if name == 'c5-mass-word':
        from qa_c5_spells_fixture import make_mass_word
        return make_mass_word()
    if name == 'c5-aid':
        from qa_c5_spells_fixture import make_aid
        return make_aid()
    if name == 'c5-revivify':
        from qa_c5_spells_fixture import make_revivify
        return make_revivify()
    if name == 'f3-spells':
        from qa_f3_fixtures import make_spells
        return make_spells()
    if name in {'c1-sorcerer', 'c1-paladin', 'c1-ranger'}:
        from qa_c1_fixtures import make_sorcerer_paladin_ranger
        return make_sorcerer_paladin_ranger(name)
    if name in {"c1-life","c1-thief","c1-lore"}:
        from qa_c1_fixtures import make_three_classes
        return make_three_classes(name)
    if name == 'c2-shield':
        from qa_c2_fixtures import make_shield
        return make_shield()
    if name in {'c2-orb','c2-breath','c2-protection'}:
        from qa_c2_fixtures import make_spells
        from srd.dice import ScriptedRng
        game=make_spells(8)
        game.rng=ScriptedRng(([15] if name=='c2-orb' else [])+[1]*10000)
        return game
    if name.startswith(('c2-spells-', 'c2-web-')):
        from qa_c2_fixtures import make_spells
        return make_spells(int(name.rsplit('-', 1)[1]))
    if name == 'combat-controls':
        from srd.abilities import ABILITIES
        session = make_case('status-spells')
        mage = session.units['mage-1']
        mage.class_level = 4
        mage.granted_abilities = [ability.id for ability in ABILITIES.values() if ability.kind in {'spell', 'cantrip'}]
        return session
    if name.startswith('presentation-'):
        from qa_presentation_fixtures import make_presentation
        return make_presentation(name)
    case = CASES[name]
    session = GameSession(random.Random(case["seed"]))
    if name == 'c1-features':
        from qa_c1_fixtures import make_features
        return make_features()
    if name == 'combat-engine-visibility':
        from game import _hero, _scenery_prop
        from models import Vec3
        hero=_hero('fighter-1','Scout','fighter',(3,9),'N')
        enemy=next(u for u in session.units.values() if u.controller=='ai')
        enemy.position=Vec3(x=10,y=7,z=0)
        rocks=[_scenery_prop(f'rock-{y}','Rock barrier','huge_boulder',(7,y),footprint=(2,2)) for y in (6,8)]
        for rock in rocks:
            rock.cover_degree='total'
        session.units={u.id:u for u in (hero,enemy,*rocks)}
        session.void_tiles={(x,y) for x in (4,5) for y in (11,12)}
        session.initiative_order=[hero.id,enemy.id]
        session.initiative_counts={hero.id:20,enemy.id:10}
        session.initiative_rolls={hero.id:[20],enemy.id:[10]}
        session.active_unit_id=hero.id; session.initiative_index=0; session.round_number=1
        session.apply(SelectAction(unit_id=hero.id))
        return session
    if name.startswith('combat-engine-areas-'):
        from game import _hero
        from models import Unit, Vec3
        from combat import apply_kind_stats
        size=int(name.rsplit('-',1)[1])
        session.reset_arena(size,size)
        mage=_hero('mage-1','Wizard','mage',(1,size-2),'N')
        druid=_hero('fighter-1','Druid','cleric',(3,size-2),'N',class_kit='druid')
        for hero in (mage,druid):
            hero.granted_abilities=['fog_cloud','entangle']
            hero.spell_slots_1=hero.spell_slots_2=3
        enemy=apply_kind_stats(Unit(id='enemy',name='Goblin',kind='goblin_spear',controller='ai',position=Vec3(x=size-3,y=2,z=0)))
        enemy.hp=enemy.hp_max=100
        session.units={u.id:u for u in (mage,druid,enemy)}
        session.apply(SelectAction(unit_id=mage.id))
        return session
    if name in {'combat-engine-mastery','combat-engine-dying'}:
        from game import _hero
        from models import Vec3
        from srd.dice import ScriptedRng
        hero=_hero('fighter-1','Champion','fighter',(5,6),'N')
        hero.class_kit='fighter'; hero.class_level=3; hero.subclass='champion'
        hero.origin_feat=''
        hero.attack_name='Greataxe'; hero.damage_dice=1; hero.damage_die=12
        hero.mastery_weapons=['greataxe']; hero.weapon_properties=['two_handed']
        enemy=next(u for u in session.units.values() if u.controller=='ai')
        enemy.position=Vec3(x=5,y=5,z=0); enemy.hp=enemy.hp_max=100
        second=enemy.model_copy(deep=True,update={'id':'second','position':Vec3(x=6,y=6,z=0)})
        session.units={u.id:u for u in (hero,enemy,second)}
        session.rng=ScriptedRng([20,3,3,15,3]*100)
        if name=='combat-engine-dying':
            from srd.dying import mark_zero_hp
            hero.hp=0; mark_zero_hp(hero)
            session.initiative_order=[hero.id,enemy.id,second.id]
            session.initiative_counts={hero.id:20,enemy.id:10,second.id:9}
            session.initiative_rolls={hero.id:[20],enemy.id:[10],second.id:[9]}
            session.active_unit_id=hero.id; session.initiative_index=0; session.round_number=1
            session.selected_unit_id=hero.id
            session.discovered_cells={(x,y) for x in range(session.grid.width) for y in range(session.grid.height)}
        else:
            session.apply(SelectAction(unit_id=hero.id))
        return session
    if name == 'combat-engine-healing':
        session.place_ability_demo('lay_on_hands')
        return session
    if name == 'reliability-healing':
        from srd.dice import ScriptedRng
        session.rng = ScriptedRng([10])
        hero = session.units['fighter-1']
        hero.hp, hero.hp_max = 1, 10
        session.apply(SelectAction(unit_id=hero.id))
    if name == 'initiative-ties':
        # This fixture isolates the tie chooser. Alert has its own C1 fixture.
        for unit in session.units.values():
            if unit.origin_feat == 'alert':
                unit.origin_feat = ''
        session.begin_deployment()
    if name == 'barbarian-level-four':
        from models import CharacterDraft
        from srd.character import finalize_character, unit_from_character
        from adventure.resources import advance_level
        record = finalize_character(CharacterDraft(name='Barbarian', species_id='human',
            background_id='soldier', class_id='barbarian'))
        hero = unit_from_character(record, (7, 9), 'N', unit_id='fighter-1')
        advance_level(hero, 4)
        session.units['fighter-1'] = hero
        session.show_deployment_zone = False
        session.apply(SelectAction(unit_id=hero.id))
    if name == "status-spells":
        from game import _hero
        from combat import apply_kind_stats
        from models import Unit, Vec3
        from srd.status_catalog import STATUS_SPELLS
        from srd.dice import ScriptedRng
        session.rng = ScriptedRng([1] * 1000)
        heroes = [_hero("fighter-1", "Fighter", "fighter", (6, 9), "N"),
                  _hero("mage-1", "Wizard", "mage", (7, 9), "N"),
                  _hero("cleric-1", "Cleric", "cleric", (8, 9), "N"),
                  _hero("rogue-1", "Elf Rogue", "elf_rogue", (9, 9), "N")]
        enemies = [apply_kind_stats(Unit(id=f"bandit-{i}", name=f"Bandit {i}", kind="bandit_short_sword",
            controller="ai", position=Vec3(x=x,y=7,z=0), facing="S")) for i,x in enumerate((6,7,8),1)]
        for unit in heroes:
            unit.granted_abilities = sorted(STATUS_SPELLS) + ["bless", "lesser_restoration"]
            unit.spell_slots_1 = unit.spell_slots_2 = 10
            unit.spell_slots_1_max = unit.spell_slots_2_max = 10
        for unit in enemies:
            unit.hp = unit.hp_max = 100
        heroes[0].conditions = ["poisoned", "blessed", "dodge", "guidance", "restrained"]
        session.units = {u.id: u for u in [*heroes,*enemies]}
        session.show_deployment_zone = False
        session.deployment_zone = frozenset()
        session._add_status(heroes[1],heroes[3],"invisibility",["invisible"],rounds=600)
        session._add_status(heroes[1],heroes[1],"mirror_image",["mirror_image"],duplicates=3)
        session.apply(SelectAction(unit_id="mage-1"))
    if case["demo"]:
        getattr(session, DEMO_METHODS[case["demo"]])()
    return session


def make_reliability_world(name):
    from models import CharacterDraft, ItemStack
    from srd.character import finalize_character
    from adventure.world import WorldSession
    from srd.dice import ScriptedRng
    records = []
    for index in range(2 if name == 'reliability-supplies' else 1):
        record = finalize_character(CharacterDraft(name=f'Supplies {index + 1}',
            species_id='human', background_id='soldier', class_id='fighter'))
        record.id = f'supply-{index + 1}'
        records.append(record)
    if name == 'reliability-capacity':
        # Include the starting pack's weight: four total suits overflow, three
        # fit, and dropping two makes room for exactly the cache's one suit.
        records[0].carried.append(ItemStack(id='chain_mail', name='Chain Mail', qty=3))
    world = WorldSession(party=records, rng=random.Random(CASES[name]['seed']))
    if name == 'reliability-capacity':
        world._source('acceptance-cache', 'Acceptance cache', ['chain_mail'])
        return world
    world.inventory['item.potion_healing'] = 1
    world.item_types['item.potion_healing'] = 'consumable'
    world.item_names['item.potion_healing'] = 'Potion of Healing'
    for record in records:
        unit = world._resource_units()[record.id]
        unit.hp = 1
        world.party_hp[record.id] = (1, unit.hp_max)
    world._start_combat(world.ir.encounter('encounter.dogs'))
    world.game.rng = ScriptedRng([1, 20, 18] + [1] * 100)
    world.game.ai_policy = 'hold_and_shoot'
    return world


def make_advancement_case():
    from models import CharacterDraft, LevelUpAction
    from srd.character import finalize_character
    from adventure.world import WorldSession
    record = finalize_character(CharacterDraft(name='Barbarian', species_id='human',
        background_id='soldier', class_id='barbarian'))
    world = WorldSession(party=[record])
    world._award('qa_level_four', 2700)
    for _ in range(2):
        view = world.to_state().advancement[0]
        world.apply(LevelUpAction(unit_id=view.unit_id, target_level=view.target_level,
            revision=view.revision, choices={g.id: g.recommended for g in view.choices}))
    world._resource_units()[record.id].feature_uses['rage'] = 1
    return world


def make_settlement_case():
    from adventure.loader import load_hollowbeck
    from adventure.world import WorldSession
    world = WorldSession(ir=load_hollowbeck(), rng=random.Random(1709))
    world.quest_accepted = True
    world.flags.add('flag.vale_bargain')
    world.prisoners = {key: 'returned' for key in world.prisoners}
    world._award('qa_settlement_setup', 1200)
    return world


def make_short_rest_case():
    from models import CharacterDraft
    from srd.character import finalize_character
    from adventure.resources import advance_level
    from adventure.world import WorldSession
    party = [finalize_character(CharacterDraft(name=kit.title(), species_id='human',
        background_id='soldier' if kit == 'barbarian' else 'sage', class_id=kit))
        for kit in ('barbarian', 'wizard')]
    world = WorldSession(party=party)
    for unit in world._resource_units().values():
        advance_level(unit, 4)
        unit.hp = 1
        world.party_hp[unit.id] = (1, unit.hp_max)
        unit.spell_slots_1 = unit.spell_slots_2 = 0
        if unit.class_kit == 'barbarian':
            unit.feature_uses['rage'] = 0
    return world


def verify_case(name):
    if name.startswith('bm29-'):
        session = make_case(name)
        native = session.units['enemy']
        tree = name.startswith('bm29-tree-')
        assert session.grid.width == session.grid.height == (21 if tree else 15)
        assert native.kind == ('awakened_tree_natural' if tree else 'giant_spider_natural')
        assert native.footprint_w == native.footprint_h == (3 if tree else 2)
        assert native.dead == name.endswith('-downed')
        if name == 'bm29-navigation':
            assert session._reachable[(3, 2)].cost == 5
        return session.to_state().model_dump(mode='json')
    if name == 'c5-aid':
        session = make_case(name)
        caster = session.units[session.selected_unit_id]
        assert session.grid.width == session.grid.height == 15 and caster.kind == 'cleric'
        assert caster.class_level == 5 and caster.subclass == 'life_domain'
        assert caster.spell_slots_3 == 2 and caster.action_available and caster.bonus_available
        assert any(row.id == 'aid' and row.enabled for row in session.to_state().combat_actions)
        return session.to_state().model_dump(mode='json')
    if name == 'c5-mass-word':
        session = make_case(name)
        caster = session.units['cleric']
        assert caster.subclass == 'life_domain' and caster.class_level == 5
        assert caster.spell_slots_3 == 2 and caster.action_available and caster.bonus_available
        assert session.units['rogue'].hp == 0 and not session.units['rogue'].dead
        assert any(row.id == 'mass_healing_word' and row.enabled
                   for row in session.to_state().combat_actions)
        return session.to_state().model_dump(mode='json')
    if name == 'c5-revivify':
        session = make_case(name)
        caster, target = session.units['cleric'], session.units['fighter']
        assert session.grid.width == session.grid.height == 15
        assert caster.kind == 'cleric' and caster.subclass == 'life_domain' and caster.class_level == 5
        assert caster.spell_slots_3 == 2 and caster.action_available and caster.bonus_available
        assert target.dead and target.hp == 0 and session._body_witness(target)
        assert session._revival_now() == 100
        assert sum(i.qty for i in session.consumable_stock.characters[caster.id].carried if i.id == 'diamond_300gp') == 2
        assert any(row.id == 'revivify' and row.enabled for row in session.to_state().combat_actions)
        return session.to_state().model_dump(mode='json')
    if name == 'f4-lighting':
        from qa_f4_fixtures import make_lighting
        world = make_lighting()
        assert 'quite dark' in world.to_state().world.description
        return world.to_state().model_dump(mode='json')
    if name == 'f3-spells':
        session=make_case(name)
        assert {u.name for u in session.units.values() if u.controller=='player'} == {'Ada','Ember','Dawn','Shade'}
        return session.to_state().model_dump(mode='json')
    if name == 'f2-rewards':
        from qa_f2_fixtures import make_rewards
        world = make_rewards()
        world.do('wand:bearer:f2-hero-3')
        assert world.wand_charges == 4 and world.inventory['item.wand'] == 1
        return world.to_state().model_dump(mode='json')
    if name == 'c2-access':
        from qa_c2_fixtures import make_access
        return make_access().to_state().model_dump(mode='json')
    if name in {'reliability-supplies', 'reliability-capacity'}:
        world = make_reliability_world(name)
        if name == 'reliability-supplies':
            assert world.inventory['item.potion_healing'] == 1
            assert world.game.deployment_pending
        else:
            world.do('gear:loot:acceptance-cache:*')
            assert world.equipment_state['sources']['acceptance-cache']['items']['chain_mail'] == 1
        return world.to_state().model_dump(mode='json')
    if name in {'presentation-surrender','presentation-departure'}:
        from qa_presentation_fixtures import make_presentation_world
        return make_presentation_world(name).to_state().model_dump(mode='json')
    if name == 'reliability-settlement':
        world = make_settlement_case()
        world.do('settle')
        assert not any(a.id == 'settle' for a in world.to_state().world.actions)
        return world.to_state().model_dump(mode='json')
    if name == 'level-four-advancement':
        world = make_advancement_case()
        view = world.to_state().advancement[0]
        assert view.current_level == 3 and view.target_level == 4 and view.can_confirm
        assert world._resource_units()[view.unit_id].feature_uses['rage'] == 1
        return world.to_state().model_dump(mode='json')
    if name == 'short-rest':
        world = make_short_rest_case()
        world.do('short-rest:start')
        assert len(world.short_rest_unit_ids) == 2
        assert any('Arcane Recovery' in a.label for a in world._short_rest_actions())
        return world.to_state().model_dump(mode='json')
    session = make_case(name)
    if name == 'keyboard-parity':
        from models import ConfirmDeploymentAction
        assert session.deployment_pending and session.selected_unit_id is None
        assert session.units['troll'].footprint_w == session.units['troll'].footprint_h == 2
        session.apply(ConfirmDeploymentAction())
        assert session.initiative_order == ['fighter-1', 'rogue-1', 'mage-1', 'cleaver', 'troll']
        assert not session.initiative_ties and session.pending_decision is None
        return session.to_state().model_dump(mode='json')
    if name == 'c5-fly':
        caster = session.units['sorcerer']
        assert caster.class_level == 5 and caster.spell_slots_3 == 2
        assert session.botanical_context.geometry.ceiling_feet == 20
        assert session.units['fighter'].class_level == 5
        assert any(a.id == 'fly' and a.enabled for a in session.to_state().combat_actions)
        return session.to_state().model_dump(mode='json')
    if name in {'c5-fear', 'c5-rogue', 'c5-uncanny'}:
        if name == 'c5-fear':
            assert any(a.id == 'fear' and a.enabled for a in session.to_state().combat_actions)
        elif name == 'c5-uncanny':
            assert session.pending_decision.label == 'Uncanny Dodge'
        else:
            assert session.units['rogue'].class_level == 5
        return session.to_state().model_dump(mode='json')
    if name in {'c1-sorcerer', 'c1-paladin', 'c1-ranger'}:
        assert session.units['sorcerer'].metamagic_choices == ['empowered','distant']
        assert session.units['paladin'].feature_uses['channel_divinity'] == 2
        assert session.units['ranger'].hunters_prey == 'horde_breaker'
        return session.to_state().model_dump(mode='json')
    if name in {'c1-life', 'c1-thief', 'c1-lore'}:
        assert set(session.units) == {'cleric', 'rogue', 'bard', 'enemy'}
        assert session.units['rogue'].rogue_language == 'abyssal'
        assert len(session.units['bard'].lore_skills) == 3
        assert session.units['cleric'].subclass == 'life_domain'
        return session.to_state().model_dump(mode='json')
    if name == 'c1-features':
        assert session.pending_decision.label == 'Alert: Initiative Swap'
        assert session.units['fighter-1'].level_four_feat == 'grappler'
        return session.to_state().model_dump(mode='json')
    hero = session.units["fighter-1"]
    if name == 'reliability-healing':
        from models import CastAction
        before = hero.feature_uses['second_wind']
        session.apply(CastAction(unit_id=hero.id, ability_id='second_wind'))
        assert hero.hp == 10 and not hero.bonus_available
        assert hero.feature_uses['second_wind'] == before - 1
        assert any('1d10+1 = 10+1 = 11 rolled; 9 HP restored' in row.text for row in session.combat_log)
    if name == 'barbarian-level-four':
        assert hero.kind == 'barbarian' and hero.class_level == 4
        assert hero.feature_uses['rage'] == 3
        assert any(a.id == 'reckless_attack' for a in session.to_state().combat_actions)
    if name == 'initiative-ties':
        session.confirm_deployment()
        assert session.initiative_ties == [['cleric-1', 'mage-1']]
    if name == "deployment-south":
        assert set(session.deployment_zone) == {(x, y) for x in range(6, 9) for y in range(12, 15)}
        assert len([u for u in session.units.values() if u.controller == "player"]) == 4
        assert all(not (set(u.occupied_cells()) & set(session.deployment_zone)) for u in session.units.values() if u.controller != "player")
    elif name == "move-and-settle":
        before = hero.movement_remaining
        session.apply(SelectAction(type="select", unit_id=hero.id))
        target = Vec2(x=hero.position.x, y=hero.position.y - 1)
        state = session.apply(MoveAction(type="move", unit_id=hero.id, target=target))
        assert state.playback.kind == "move"
        state = session.apply(SettleMoveAction(type="settle_move"))
        assert (hero.position.x, hero.position.y) == (target.x, target.y)
        assert hero.movement_remaining == before - 1
        assert state.playback is None and not state.show_deployment_zone
    elif name == "dash-resource":
        before = hero.movement_remaining
        session.apply(SelectAction(type="select", unit_id=hero.id))
        session.apply(DashAction(type="dash", unit_id=hero.id))
        assert not hero.action_available and hero.movement_remaining == before + hero.speed_feet // 5
        try:
            session.apply(DashAction(type="dash", unit_id=hero.id))
        except ValueError:
            pass
        else:
            raise AssertionError("Repeated Dash must reject")
    elif name == "action-surge-demo":
        assert session.selected_unit_id == hero.id and hero.class_level == 2 and not hero.action_available
        assert any(a.id == "action_surge" and a.enabled for a in session.to_state().combat_actions)
    elif name == "status-spells":
        assert session.selected_unit_id == "mage-1"
        assert len(session.to_state().units[0].effects) == 5
        assert "invisible" in session.units["rogue-1"].conditions
    return session.to_state().model_dump(mode="json")


def render():
    lines = ["# Deterministic QA fixtures", "", "Generated by `scripts/qa_fixtures.py --write`. Demo membership is not mechanical support.", "", "Named cases are test-only; production exposes no fixture mutation endpoint.", "", "Camera: 1440×1000, yaw 0, zoom 24. Browser assertions wait for canvas data-scene-ready=true and data-playback=idle.", "", "## Named expectations", "", "| Case | Seed | Expected outcome |", "| --- | --- | --- |"]
    for key, case in CASES.items():
        lines.append(f"| {key} | {case['seed']} | {case['expected']} |")
    lines += ["", "## Existing check aliases", "", "| Browser query | Backend placement method |", "| --- | --- |"]
    lines += [f"| `?check={key}` | `{method}` |" for key, method in sorted(DEMO_METHODS.items())]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = ROOT / "docs/qa-fixtures.md"
    if args.write:
        path.write_text(render(), encoding="utf-8")
    if not path.exists() or path.read_text(encoding="utf-8") != render():
        raise SystemExit("Stale fixture catalog; run scripts/qa_fixtures.py --write")
    for name in CASES:
        verify_case(name)
    print(f"PASS: {len(DEMO_METHODS)} demo aliases and {len(CASES)} named cases")
