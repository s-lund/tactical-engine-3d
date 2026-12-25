"""Emit the hand-authored BM20 level-two DEVELOPMENT fixture (candidate v5).

Run from the repository root: `uv run --project engine-backend python
engine-backend/adventure/fixtures/development/_emit_blackmarsh_undercastle_l2.py`.
It is not one of the BM21 imports, was not produced by an import procedure and
is never registered for player campaigns. Written from UNDERCASTLE_L2.md,
UNDERCASTLE_L2_CONTRACTS.md and content/text/blackmarsh_undercastle_l2.yaml; the
withheld oracle (undercastle-l2-expectations.json) was not read.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).with_name('blackmarsh_undercastle_l2.yaml')
NOTICE = ('This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the '
          'Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative '
          'Commons Attribution 4.0 International License, available at '
          'https://creativecommons.org/licenses/by/4.0/legalcode.')
SOURCES = {'input.manuscript': 'docs/adventures/blackmarsh/UNDERCASTLE_L2.md',
           'input.contracts': 'docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md',
           'input.text': 'content/text/blackmarsh_undercastle_l2.yaml'}
ROOMS = ('descent', 'hall', 'archive', 'ring', 'cistern', 'castellan', 'workroom')
FIGHTS = {'hall': 500, 'cistern': 700, 'ring': 600, 'castellan': 1300}


def sha(path):
    return hashlib.sha256((ROOT / path).read_text(encoding='utf-8').encode('utf-8')).hexdigest()


def ev(anchor):
    return [{'source': 'input.contracts', 'anchor': anchor, 'derivation': 'authored'}]


def t(key):
    return {'text_id': key}


def light(rounds=0):
    return {'op': 'carried_light', 'minimum_rounds': rounds, 'active': True}


def all_(*conditions):
    return {'op': 'all', 'conditions': list(conditions)}


def enc(name, state='combat'):
    return {'op': 'encounter_status', 'encounter': f'encounter.bmu2.{name}', 'state': state}


def quest(name, *states, package='bmu2'):
    return {'op': 'quest_status', 'quest': f'quest.{package}.{name}', 'states': list(states)}


def facts(keys, minimum, maximum):
    return {'op': 'facts', 'facts': list(keys), 'minimum': minimum, 'maximum': maximum}


def obs(room):
    return f'observation.bmu2.{room}'


ALWAYS = {'op': 'always'}
ADMITTED = {'op': 'campaign_fact', 'fact': 'fact.bmu2.admitted', 'value': True}
ALL_OBS = [obs(r) for r in ROOMS]


def msg(text, when=ALWAYS):
    return {'when': when, 'text': t(text)}


def action(key, location, label, requires=ALWAYS, effects=(), messages=(), *, rounds=0, once=False,
           confirmation=None, speaker=None, trigger='player', encounter=None, navigation=None, anchor='Scene and text selection'):
    row = {'id': key, 'evidence': ev(anchor), 'location': location, 'label': t(label), 'requires': requires,
           'duration_rounds': rounds, 'once': once, 'trigger': trigger,
           'resolution': {'kind': 'fixed', 'result': {'effects': list(effects), 'messages': list(messages)}}}
    if speaker:
        row['speaker'] = speaker
    if confirmation:
        row['confirmation'] = t(confirmation)
    if encounter:
        row['encounter'] = encounter
    if navigation:
        row['navigation'] = {'kind': navigation}
    return row


def scene(key, location, requires, actions=(), paragraphs=(), speaker=None, greeting=None):
    row = {'id': key, 'evidence': ev('Scene and text selection'), 'location': location, 'requires': requires,
           'paragraphs': [t(p) for p in paragraphs], 'actions': list(actions)}
    if speaker:
        row['speaker'] = speaker
    if greeting:
        row['greeting'] = greeting
    return row


def build():
    gate, chapel = 'loc.bmu.gate', 'loc.bmu.chapel'
    ilvaren = 'actor.bmu.ilvaren'
    loc = {r: f'loc.bmu2.{r}' for r in ROOMS}
    locations = []
    descriptions = {
        'descent': ([], 'bmu2.descent.description', 'dim'),
        'hall': ([(enc('hall'), 'bmu2.hall.cleared')], 'bmu2.hall.guarded', 'dark'),
        'archive': ([(light(), 'bmu2.archive.lit')], 'bmu2.archive.dark', 'dark'),
        'ring': ([(all_(light(), enc('ring')), 'bmu2.ring.cleared'), (light(), 'bmu2.ring.bound')],
                 'bmu2.ring.dark', 'dark'),
        'cistern': ([(enc('cistern'), 'bmu2.cistern.cleared')], 'bmu2.cistern.guarded', 'dark'),
        'castellan': ([(enc('castellan'), 'bmu2.castellan.cleared')], 'bmu2.castellan.guarded', 'dark'),
        'workroom': ([(light(), 'bmu2.workroom.lit')], 'bmu2.workroom.dark', 'dark'),
    }
    for room in ROOMS:
        variants, fallback, lighting = descriptions[room]
        row = {'id': loc[room], 'evidence': ev('Location graph'), 'site': 'site.bmu2.lower',
               'name': t(f'bmu2.name.{room}'),
               'description': {'variants': [{'when': w, 'text': t(x)} for w, x in variants], 'fallback': t(fallback)},
               'lighting': lighting, 'initially_known': False, 'map_layer': 'interior'}
        if room == 'hall':
            # Short Rest only, and only once the hall's guards are destroyed (v5 rest condition).
            row['rest'] = {'profile': 'existing_srd52_hub_rest', 'short_rest': True, 'long_rest_gp': None,
                           'requires': enc('hall')}
        locations.append(row)

    def route(key, start, end, out_label, back_label, requires=ALWAYS, kind='local'):
        return {'id': key, 'evidence': ev('Location graph'), 'start': start, 'end': end,
                'outbound_label': t(out_label), 'return_label': t(back_label), 'kind': kind,
                'duration_rounds': 10, 'requires': requires}

    routes = [
        route('route.bmu2.chapel_descent', chapel, loc['descent'], 'bmu2.name.descent', 'bmu.name.chapel',
              ADMITTED, kind='passage'),
        route('route.bmu2.descent_hall', loc['descent'], loc['hall'], 'bmu2.name.hall', 'bmu2.name.descent'),
        route('route.bmu2.hall_archive', loc['hall'], loc['archive'], 'bmu2.name.archive', 'bmu2.name.hall', enc('hall')),
        route('route.bmu2.hall_ring', loc['hall'], loc['ring'], 'bmu2.name.ring', 'bmu2.name.hall', enc('hall')),
        route('route.bmu2.hall_cistern', loc['hall'], loc['cistern'], 'bmu2.name.cistern', 'bmu2.name.hall', enc('hall')),
        route('route.bmu2.cistern_castellan', loc['cistern'], loc['castellan'], 'bmu2.name.castellan',
              'bmu2.name.cistern', enc('cistern')),
        route('route.bmu2.castellan_workroom', loc['castellan'], loc['workroom'], 'bmu2.name.workroom',
              'bmu2.name.castellan', enc('castellan')),
    ]

    actors = [{'id': 'actor.bmu2.thale', 'evidence': ev('Identity and ownership'), 'name': t('bmu2.name.thale'),
               'location': loc['castellan']}]
    placement = {
        'hall': [('skeleton', i, (x, y)) for i, (x, y) in enumerate([(3, 3), (5, 3), (7, 3), (9, 3), (11, 3), (7, 1)], 1)]
                + [('zombie', i, (x, 6)) for i, x in enumerate([4, 6, 8, 10], 1)],
        'cistern': [('ghoul', i, xy) for i, xy in enumerate([(4, 4), (7, 3), (10, 4)], 1)]
                   + [('zombie', 5, (5, 6)), ('zombie', 6, (9, 6))],
        'ring': [('specter', i, xy) for i, xy in enumerate([(6, 5), (8, 5), (7, 3)], 1)],
        'castellan': [('thale', 0, (7, 2)), ('ghoul', 4, (5, 4)), ('ghoul', 5, (9, 4))]
                     + [('zombie', i, (x, 6)) for i, x in zip(range(7, 11), [4, 6, 8, 10])],
    }
    creature = {'skeleton': ('Skeleton', ['shortbow', 'shortsword']), 'zombie': ('Zombie', []),
                'ghoul': ('Ghoul', []), 'specter': ('Specter', []), 'thale': ('Wight', ['studded_leather'])}
    encounters, rewards = [], []
    for room, units in placement.items():
        combatants = []
        for kind, index, (x, y) in units:
            actor = 'actor.bmu2.thale' if kind == 'thale' else f'actor.bmu2.{kind}_{index}'
            if kind != 'thale':
                actors.append({'id': actor, 'evidence': ev('Identity and ownership'), 'location': loc[room]})
            ref, gear = creature[kind]
            combatants.append({'actor': actor, 'creature': {'kind': 'srd', 'srd_ref': ref}, 'x': x, 'y': y,
                               'facing': 'S', 'recoverable_gear': gear})
        row = {'id': f'encounter.bmu2.{room}', 'evidence': ev('Encounters and exact rules'), 'location': loc[room],
               'width': 15, 'height': 15, 'deployment': 'attacking', 'approach': 'S', 'combatants': combatants,
               'trigger': 'explicit_confirmed_action', 'salvage': 'dead_actors_declared_gear_only',
               'reward_event': f'reward.bmu2.{room}', 'reward_variant': 'resolved',
               'recovery': 'explicit_precombat_campaign_and_party_checkpoint'}
        if room == 'cistern':
            row['noise_locations'] = [loc['archive']]
        encounters.append(row)
        rewards.append({'id': f'reward.bmu2.{room}', 'evidence': ev('Encounters and exact rules'),
                        'variants': [{'id': 'resolved', 'gp': 0, 'party_xp': FIGHTS[room]}]})
    rewards += [
        {'id': 'reward.bmu2.chart', 'evidence': ev('Quest and fact transitions'), 'quest': 'quest.bmu2.chart',
         'variants': [{'id': 'full', 'quest_status': 'full', 'gp': 120, 'party_xp': 2700},
                      {'id': 'partial', 'quest_status': 'partial', 'gp': 40, 'party_xp': 800}]},
        *({'id': f'reward.bmu2.{doc}', 'evidence': ev('Quest and fact transitions'), 'quest': f'quest.bmu2.{doc}',
           'consumes_source': f'source.bmu2.{doc}',
           'variants': [{'id': 'delivered', 'quest_status': 'delivered', 'gp': 40, 'party_xp': 600}]}
          for doc in ('ledger', 'notes')),
    ]

    quests = [{'id': 'quest.bmu2.chart', 'evidence': ev('Quest and fact transitions'), 'title': t('bmu2.quest.chart'),
               'objective': t('bmu2.objective.chart'), 'giver': ilvaren,
               'states': ['unavailable', 'offered', 'active', 'full', 'partial', 'abandoned'],
               'initial': 'unavailable', 'terminal': ['full', 'partial', 'abandoned'], 'required_success': ['full']}]
    quests += [{'id': f'quest.bmu2.{doc}', 'evidence': ev('Quest and fact transitions'),
                'title': t(f'bmu2.quest.{doc}'), 'objective': t(f'bmu2.objective.{doc}'), 'giver': ilvaren,
                'states': ['unavailable', 'active', 'delivered'], 'initial': 'unavailable',
                'terminal': ['delivered'], 'required_success': ['delivered']} for doc in ('ledger', 'notes')]

    trap = {
        'id': 'trap.bmu2.darts', 'evidence': ev('The dart passage'), 'srd_trap': 'Poisoned Darts',
        'location': loc['hall'], 'name': t('bmu2.name.darts'),
        'trigger': {'kind': 'route', 'route': 'route.bmu2.hall_archive'}, 'targets': 'all_living_heroes',
        'save': {'ability': 'dexterity', 'dc': 13},
        'damage': {'dice': 1, 'die': 6, 'damage_type': 'poison', 'count': {'dice': 1, 'die': 3}},
        'on_success': 'no_damage', 'condition': None, 'reset': 'rearm_until', 'max_triggers': 3,
        'exhausted_message': t('bmu2.darts.empty'),
        'discovery': {'skill': 'perception', 'policy': 'each_eligible_living_hero_best_total_repeatable',
                      'requires_light': True, 'tiers': [{'id': 'holes', 'minimum_total': 15},
                                                        {'id': 'plate', 'minimum_total': 15}]},
        'disarm': [{'id': 'wedge', 'method': 'consume_item', 'requires_tier': 'plate', 'item': 'iron_spikes',
                    'quantity': 1},
                   {'id': 'plug', 'method': 'no_item', 'requires_tier': 'holes'}],
        'warning': {'tier': 'plate', 'text': t('bmu2.warning.darts_cross')},
        'trigger_message': t('bmu2.darts.fire'),
        'adaptation': ('The whole party crosses together in the darts path, in either direction, as one activation; '
                       'the darts and each dart\'s 1d6 are rolled once per firing for every hero who fails. It resets '
                       'after each crossing until it has fired three times. The SRD\'s two DC 15 Search actions (walls, '
                       'floor) are one search with one threshold because the DCs are equal. Plugging takes ten '
                       'authored minutes; wedging uses one iron spike. Search and disarm need carried light.'),
        'access': 'route_ends',
    }

    def box(key, location, name, gp, potions, noise):
        force = {'method': 'no_roll', 'adaptation': ('Ten minutes of forcing abstracts Breaking Objects for a small '
                                                     'iron container; no weapon attacks are simulated.')}
        if noise:
            force['noise'] = {'encounter': 'encounter.bmu2.cistern', 'warning': t('bmu2.warning.force_coffer')}
        return {'id': key, 'evidence': ev('Containers'), 'location': location, 'name': t(name),
                'lock': {'tool': 'thieves_tools', 'ability': 'dexterity', 'skill': 'sleight_of_hand', 'dc': 15},
                'requires_light': True, 'force': force,
                'contents': {'gp': gp, 'items': ['potion_of_healing'] * potions}, 'contents_policy': 'take_action'}

    containers = [box('container.bmu2.coffer', loc['archive'], 'bmu2.name.coffer', 90, 1, True),
                  box('container.bmu2.chest', loc['workroom'], 'bmu2.name.chest', 160, 2, False)]

    actions, scenes = [], []
    # ------------------------------------------------------------- the gate
    offer = all_(quest('chart', 'full', 'partial', package='bmu'), facts(['observation.bmu.chapel'], 1, 1),
                 quest('chart', 'unavailable'))
    actions += [
        action('action.bmu2.ask_seal', gate, 'bmu2.choice.ask_seal', offer,
               [{'op': 'transition_quest', 'quest': 'quest.bmu2.chart', 'from_states': ['unavailable'],
                 'to_state': 'offered'}], [msg('bmu2.ilvaren.offer')], speaker=ilvaren,
               anchor='Quest and fact transitions'),
        action('action.bmu2.accept_commission', gate, 'bmu2.choice.accept_commission', quest('chart', 'offered'),
               [{'op': 'transition_quest', 'quest': 'quest.bmu2.chart', 'from_states': ['offered'], 'to_state': 'active'},
                {'op': 'set_campaign_fact', 'fact': 'fact.bmu2.admitted'}],
               [msg('bmu2.ilvaren.warning_novice', {'op': 'party_level_below', 'level': 3}),
                msg('bmu2.ilvaren.accepted')], speaker=ilvaren, anchor='Quest and fact transitions'),
    ]
    workroom = facts([obs('workroom')], 1, 1)
    for key, label, bounds, status, confirmation in (
            ('report_full', 'bmu2.choice.report_full', (7, 7), 'full', None),
            ('report_partial', 'bmu2.choice.report_partial', (1, 6), 'partial', 'bmu2.warning.partial'),
            ('abandon', 'bmu2.choice.abandon', (0, 0), 'abandoned', 'bmu2.warning.abandon')):
        effects = [{'op': 'transition_quest', 'quest': 'quest.bmu2.chart', 'from_states': ['active'], 'to_state': status}]
        messages = [msg(f'bmu2.ilvaren.{status}')]
        if status != 'abandoned':
            effects.append({'op': 'claim_reward', 'event': 'reward.bmu2.chart', 'variant': status})
            messages.append(msg('bmu2.ilvaren.rubble', workroom))
        messages.append(msg(f'bmu2.ending.{status}'))
        actions.append(action(f'action.bmu2.{key}', gate, label,
                              all_(quest('chart', 'active'), facts(ALL_OBS, *bounds)), effects, messages,
                              confirmation=confirmation, speaker=ilvaren, anchor='Quest and fact transitions'))
    for doc in ('ledger', 'notes'):
        source = f'source.bmu2.{doc}'
        actions.append(action(
            f'action.bmu2.deliver_{doc}', gate, f'bmu2.choice.deliver_{doc}',
            all_(quest(doc, 'active'), {'op': 'source_state', 'source': source, 'state': 'carried'}),
            [{'op': 'consume_source', 'source': source},
             {'op': 'transition_quest', 'quest': f'quest.bmu2.{doc}', 'from_states': ['active'], 'to_state': 'delivered'},
             {'op': 'claim_reward', 'event': f'reward.bmu2.{doc}', 'variant': 'delivered'}],
            [msg(f'bmu2.ilvaren.{doc}')], speaker=ilvaren, anchor='Documents for the warden'))
    actions.append(action('action.bmu2.ask_lower', gate, 'bmu2.choice.ask_lower',
                          quest('chart', 'full', 'partial', 'abandoned'), (), [msg('bmu2.ilvaren.repeat')],
                          speaker=ilvaren))
    scenes += [
        scene('scene.bmu2.gate_offer', gate, quest('chart', 'unavailable'), ['action.bmu2.ask_seal'], speaker=ilvaren),
        scene('scene.bmu2.gate_offered', gate, quest('chart', 'offered'), ['action.bmu2.accept_commission'],
              speaker=ilvaren),
        scene('scene.bmu2.gate_active', gate, quest('chart', 'active'),
              ['action.bmu2.report_full', 'action.bmu2.report_partial', 'action.bmu2.abandon'], speaker=ilvaren),
        scene('scene.bmu2.gate_deliveries', gate, ALWAYS, ['action.bmu2.deliver_ledger', 'action.bmu2.deliver_notes'],
              speaker=ilvaren),
        scene('scene.bmu2.gate_settled', gate, quest('chart', 'full', 'partial', 'abandoned'),
              ['action.bmu2.ask_lower'], speaker=ilvaren),
    ]
    # ------------------------------------------------------------- charting
    chart_rule = {'descent': (), 'hall': (enc('hall'), light(10)), 'archive': (light(10),),
                  'ring': (light(10),), 'cistern': (enc('cistern'), light(10)),
                  'castellan': (enc('castellan'), light(10)), 'workroom': (light(10),)}
    for room in ROOMS:
        requires = all_(facts([obs(room)], 0, 0), *chart_rule[room])
        actions.append(action(f'action.bmu2.chart_{room}', loc[room], 'bmu2.choice.chart', requires,
                              [{'op': 'learn', 'fact': obs(room)}], rounds=10, once=True,
                              anchor='Quest and fact transitions: room chart rules'))
        scenes.append(scene(f'scene.bmu2.chart_{room}', loc[room], requires, [f'action.bmu2.chart_{room}']))
    # ------------------------------------------------------------- fights
    for room in FIGHTS:
        encounter = f'encounter.bmu2.{room}'
        lit = (light(),) if room == 'ring' else ()
        open_ = all_(enc(room, 'unresolved'), *lit)
        actions += [
            action(f'action.bmu2.attack_{room}', loc[room], f'bmu2.choice.attack_{room}', open_,
                   [{'op': 'start_encounter', 'encounter': encounter}], confirmation=f'bmu2.warning.attack_{room}',
                   anchor='Encounters and exact rules'),
            action(f'action.bmu2.withdraw_{room}', loc[room], 'bmu2.choice.withdraw', open_, navigation='dismiss',
                   anchor='Encounters and exact rules'),
            action(f'action.bmu2.resolve_{room}', loc[room], f'bmu2.choice.attack_{room}', enc(room, 'unresolved'),
                   [{'op': 'resolve_encounter', 'encounter': encounter, 'method': 'combat'}],
                   trigger='combat_resolved', encounter=encounter, anchor='Encounters and exact rules'),
        ]
        choices = [f'action.bmu2.attack_{room}', f'action.bmu2.withdraw_{room}']
        if room == 'castellan':
            scenes.append(scene('scene.bmu2.castellan_guarded', loc[room], enc(room, 'unresolved'), choices,
                                speaker='actor.bmu2.thale',
                                greeting={'seen_flag': 'flag.bmu2.thale_greeted', 'text': t('bmu2.thale.challenge')}))
        else:
            scenes.append(scene(f'scene.bmu2.{room}_guarded', loc[room], open_, choices))
    # ------------------------------------------------------------- the darts, from either end
    for side, here in (('hall', loc['hall']), ('archive', loc['archive'])):
        reach = enc('hall') if side == 'hall' else ALWAYS  # the passage lies beyond the hall's guards
        search = all_(reach, light(10))
        wedge = all_(reach, light(10), {'op': 'trap_armed', 'trap': 'trap.bmu2.darts', 'value': True},
                     {'op': 'trap_found', 'trap': 'trap.bmu2.darts', 'tier': 'plate', 'value': True})
        plug = all_(reach, light(100), {'op': 'trap_armed', 'trap': 'trap.bmu2.darts', 'value': True},
                    {'op': 'trap_found', 'trap': 'trap.bmu2.darts', 'tier': 'holes', 'value': True})
        found = {'op': 'trap_found', 'trap': 'trap.bmu2.darts', 'tier': 'plate', 'value': True}
        unfound = {'op': 'trap_found', 'trap': 'trap.bmu2.darts', 'tier': 'plate', 'value': False}
        disarmed = {'op': 'trap_status', 'trap': 'trap.bmu2.darts', 'state': 'disarmed'}
        actions += [
            action(f'action.bmu2.search_darts_{side}', here, f'bmu2.choice.search_passage_{side}', search,
                   [{'op': 'search_trap', 'trap': 'trap.bmu2.darts'}],
                   [msg('bmu2.search.found', found), msg('bmu2.search.nothing', unfound)], rounds=10,
                   anchor='The dart passage'),
            action(f'action.bmu2.wedge_darts_{side}', here, f'bmu2.choice.wedge_darts_{side}', wedge,
                   [{'op': 'disarm_trap', 'trap': 'trap.bmu2.darts', 'method': 'wedge'}],
                   [msg('bmu2.darts.wedged', disarmed)], rounds=10, anchor='The dart passage'),
            action(f'action.bmu2.plug_darts_{side}', here, f'bmu2.choice.plug_darts_{side}', plug,
                   [{'op': 'disarm_trap', 'trap': 'trap.bmu2.darts', 'method': 'plug'}],
                   [msg('bmu2.darts.plugged', disarmed)], rounds=100, anchor='The dart passage'),
        ]
        scenes += [scene(f'scene.bmu2.darts_search_{side}', here, search, [f'action.bmu2.search_darts_{side}']),
                   scene(f'scene.bmu2.darts_wedge_{side}', here, wedge, [f'action.bmu2.wedge_darts_{side}']),
                   scene(f'scene.bmu2.darts_plug_{side}', here, plug, [f'action.bmu2.plug_darts_{side}'])]
    # ------------------------------------------------------------- containers
    for key, room, name in (('coffer', 'archive', 'coffer'), ('chest', 'workroom', 'chest')):
        container = f'container.bmu2.{key}'
        closed = {'op': 'container_open', 'container': container, 'value': False}
        opened = {'op': 'container_open', 'container': container, 'value': True}
        pick, force = all_(light(10), closed), all_(light(100), closed)
        actions += [
            action(f'action.bmu2.pick_{key}', loc[room], f'bmu2.choice.pick_{key}', pick,
                   [{'op': 'pick_lock', 'container': container}],
                   [msg(f'bmu2.{key}.picked', opened), msg(f'bmu2.{key}.pick_failed', closed)], rounds=10,
                   anchor='Containers'),
            action(f'action.bmu2.force_{key}', loc[room], f'bmu2.choice.force_{key}', force,
                   [{'op': 'force_container', 'container': container}], [msg(f'bmu2.{key}.forced')], rounds=100,
                   anchor='Containers'),
        ]
        contents = all_(light(), opened, {'op': 'container_taken', 'container': container, 'value': False})
        scenes += [scene(f'scene.bmu2.{key}_pick', loc[room], pick, [f'action.bmu2.pick_{key}']),
                   scene(f'scene.bmu2.{key}_force', loc[room], force, [f'action.bmu2.force_{key}']),
                   scene(f'scene.bmu2.{key}_contents', loc[room], contents, paragraphs=[f'bmu2.{key}.contents'])]
    # ------------------------------------------------------------- the warden's documents
    items, sources = [], []
    for doc, room, weight, extra in (('ledger', 'archive', 2.0, ()), ('notes', 'ring', 1.0, (enc('ring'),))):
        source = f'source.bmu2.{doc}'
        items.append({'id': f'item.bmu2.{doc}', 'evidence': ev('Documents for the warden'),
                      'name': t(f'bmu2.name.{doc}'), 'weight_lb': weight, 'kind': 'quest_bundle'})
        sources.append({'id': source, 'evidence': ev('Documents for the warden'), 'location': loc[room],
                        'item': f'item.bmu2.{doc}', 'initially_revealed': True, 'visible_when': light()})
        visible = all_(light(), {'op': 'source_state', 'source': source, 'state': 'available'})
        take = all_(visible, ADMITTED, *extra)
        actions += [
            # The request starts on the first pickup only, so the journal never
            # names an undiscovered document (equivalent v4 form, BM20).
            action(f'action.bmu2.take_{doc}_first', loc[room], f'bmu2.choice.take_{doc}',
                   all_(take, quest(doc, 'unavailable')),
                   [{'op': 'take_source', 'source': source},
                    {'op': 'transition_quest', 'quest': f'quest.bmu2.{doc}', 'from_states': ['unavailable'],
                     'to_state': 'active'}], anchor='Documents for the warden'),
            action(f'action.bmu2.take_{doc}_again', loc[room], f'bmu2.choice.take_{doc}',
                   all_(take, quest(doc, 'active')), [{'op': 'take_source', 'source': source}],
                   anchor='Documents for the warden'),
        ]
        scenes += [scene(f'scene.bmu2.{doc}_visible', loc[room], visible, paragraphs=[f'bmu2.{doc}.found']),
                   scene(f'scene.bmu2.take_{doc}', loc[room], take,
                         [f'action.bmu2.take_{doc}_first', f'action.bmu2.take_{doc}_again'])]

    return {
        'format': 'adventure-candidate', 'schema_version': 5, 'profile': 'authored-district-v5',
        'id': 'blackmarsh_undercastle_l2', 'campaign': 'blackmarsh', 'package_version': 1,
        'title': t('bmu2.name.lower_site'), 'text_catalog': 'blackmarsh_undercastle_l2', 'text_supplements': [],
        'rules_pdf': 'rules/SRD_CC_v5.2.pdf',
        'sources': [{'id': key, 'path': path, 'sha256_lf': sha(path)} for key, path in SOURCES.items()],
        'entry': gate, 'party_size': 4, 'entry_level': 3,
        'reward_review': ('Development fixture. Contracts, Reward and progression review: fights 500 + 700 + 600 + '
                          '1,300, full chart 2,700 (partial 800), ledger 600 and notes 600 party XP = 7,000; gp 120 '
                          '(partial 40), 40 per delivery, coffer 90 and one potion, chest 160 and two potions. '
                          'Existing shared-event splitter. Paper review only. ' + NOTICE),
        'extends': [{'package': 'blackmarsh_undercastle', 'package_version': 3, 'sites': ['site.bm.undercastle'],
                     'locations': [{'id': gate, 'site': 'site.bm.castle', 'name': t('bmu.name.gate')},
                                   {'id': chapel, 'site': 'site.bm.undercastle', 'name': t('bmu.name.chapel')}],
                     'actors': [{'id': ilvaren, 'location': gate}],
                     'quests': [{'id': 'quest.bmu.chart', 'states': ['full', 'partial']}],
                     'facts': ['observation.bmu.chapel']}],
        'campaign_facts': [{'id': 'fact.bmu2.admitted', 'evidence': ev('Identity and ownership'), 'type': 'boolean'}],
        'sites': [{'id': 'site.bmu2.lower', 'evidence': ev('Identity and ownership'), 'name': t('bmu2.name.lower_site'),
                   'source_key': 'blackmarsh.town.01', 'map_asset': 'asset.bmu2.lower_map'}],
        'imported_descriptions': [{'id': 'description.bmu2.chapel', 'evidence': ev('Cross-package extensions'),
                                   'location': chapel,
                                   'variants': [{'when': {'op': 'campaign_fact', 'fact': 'fact.bmu2.admitted',
                                                          'value': True}, 'text': t('bmu2.chapel.unsealed')}]}],
        'locations': locations, 'routes': routes, 'actors': actors, 'quests': quests,
        'flags': [{'id': 'flag.bmu2.thale_greeted', 'evidence': ev('Scene and text selection')}],
        'facts': [{'id': obs(room), 'evidence': ev('Quest and fact transitions'), 'text': t(f'bmu2.observation.{room}')}
                  for room in ROOMS],
        'items': items, 'item_sources': sources, 'rewards': rewards, 'encounters': encounters, 'traps': [trap],
        'containers': containers, 'actions': actions, 'scenes': scenes,
        'assets': [{'id': 'asset.bmu2.lower_map', 'evidence': ev('Location graph'), 'role': 'site_map',
                    'status': 'pending_visual_review', 'subjects': ['site.bmu2.lower'],
                    'visibility': 'revealed_interior'}],
    }


HEADER = f"""# HAND-AUTHORED DEVELOPMENT FIXTURE for BM20 engine work (candidate v5). It is NOT
# a BM21 import, was not produced by an import procedure, and is never registered
# for player campaigns. Written from UNDERCASTLE_L2.md, UNDERCASTLE_L2_CONTRACTS.md
# and content/text/blackmarsh_undercastle_l2.yaml only; the withheld oracle
# (undercastle-l2-expectations.json) was not read. Regenerate with
# _emit_blackmarsh_undercastle_l2.py; do not edit by hand.
# {NOTICE}
# Blackmarsh text/cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0. The lower works and all their occupants are original additions.
"""

if __name__ == '__main__':
    OUT.write_text(HEADER + yaml.safe_dump(build(), sort_keys=False, allow_unicode=True, width=110),
                   encoding='utf-8', newline='\n')
    print(OUT)
