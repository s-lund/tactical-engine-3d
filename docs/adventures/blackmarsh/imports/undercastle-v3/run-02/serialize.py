"""Pure authoring/serialization of the packet-only BM13 run 02 candidate.

No repository imports, validation, or evaluator access.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def text(key):
    return {'text_id': key if key.startswith('bm.') else 'bmu.' + key}

def evidence(anchor, derivation='authored'):
    return [{'source': 'source.bmu.contracts', 'anchor': anchor, 'derivation': derivation}]

def entity(id, anchor, **fields):
    return dict(id=id, evidence=evidence(anchor), **fields)

def loc(key):
    return 'loc.bm.' + key if key in ('harbor', 'temple', 'inn') else 'loc.bmu.' + key

def op(name, **fields):
    return dict(op=name, **fields)

ALWAYS = op('always')
def allof(*conditions):
    return conditions[0] if len(conditions) == 1 else op('all', conditions=list(conditions))
def anyof(*conditions):
    return op('any', conditions=list(conditions))
def light(rounds=0):
    return op('carried_light', minimum_rounds=rounds, active=True)
def quest(key, *states):
    return op('quest_status', quest=('quest.bm.survey' if key == 'survey' else 'quest.bmu.' + key), states=list(states))
def campaign(key, value=True):
    return op('campaign_fact', fact=('fact.bm.temple_recommendation' if key == 'recommendation' else 'fact.bmu.' + key), value=value)
def encounter(key, state='unresolved'):
    return op('encounter_status', encounter='encounter.bmu.' + key, state=state)
def resolved(key):
    return anyof(encounter(key, 'combat'), encounter(key, 'departed')) if key == 'loyalists' else encounter(key, 'combat')
def found(key, tier, value=True):
    return op('trap_found', trap='trap.bmu.' + key, tier=tier, value=value)
def armed(key):
    return op('trap_armed', trap='trap.bmu.' + key, value=True)
def box_open(value=True):
    return op('container_open', container='container.bmu.strongbox', value=value)
def papers(state):
    return op('source_state', source='source.bmu.papers', state=state)
def observations(keys, low, high):
    return op('facts', facts=['observation.bmu.' + key for key in keys], minimum=low, maximum=high)
def transition(key, prior, after):
    return op('transition_quest', quest='quest.bmu.' + key, from_states=[prior], to_state=after)
def message(key, when=ALWAYS):
    return dict(when=when, text=text(key))

rooms = ['stair', 'ossuary', 'gallery', 'study', 'pens', 'chapel']
candidate = {
    'format': 'adventure-candidate', 'schema_version': 3, 'profile': 'authored-district-v3',
    'id': 'blackmarsh_undercastle', 'campaign': 'blackmarsh', 'package_version': 2,
    'title': text('name.undercastle_site'), 'text_catalog': 'blackmarsh_undercastle',
    'rules_pdf': 'rules/SRD_CC_v5.2.pdf',
    'sources': [
        {'id': 'source.bmu.manuscript', 'path': 'docs/adventures/blackmarsh/UNDERCASTLE.md', 'sha256_lf': '6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},
        {'id': 'source.bmu.contracts', 'path': 'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md', 'sha256_lf': '989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},
        {'id': 'source.bmu.text', 'path': 'content/text/blackmarsh_undercastle.yaml', 'sha256_lf': '95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'},
    ],
    'entry': loc('harbor'), 'party_size': 4, 'entry_level': 2,
    'reward_review': (
        'UNDERCASTLE_CONTRACTS_V2.md, Reward and progression review: three encounter events award '
        '300 + 400 + 500 party XP; peaceful loyalist departure earns the same event as combat. '
        'Full chart awards 1200 party XP and 60 gp; partial awards 400 party XP and 20 gp; '
        'abandonment awards nothing. Papers independently award 300 party XP and 25 gp. '
        'Full chart plus all encounters and papers totals 2700 party XP, or 675 each for four heroes; '
        '350 becomes 1025 and 325 becomes 1000, reaching level 3 through ordinary advancement. '
        'A novice quartet at 125 becomes 800. Optional box collection adds 40 gp and one potion '
        'but no XP; full-route 125 gp assumes collection. Traps award no XP. '
        'Dax quality is the authored nonmagical nonstacking +1 on weapon attacks and tool checks, '
        'never damage or resistance bypass; armor, shields and other gear receive none. '
        'Torches are bundled five for the gp-only pricing adaptation. Temple potions cost the '
        'authored 40 gp arranged rate. Combat uses the source-declared lit-arena abstraction '
        'without arena darkness, cover, elevation or scenery. Entry level 2 is intended-party '
        'metadata, not an admission condition; any recommended party may accept, with novice advice. '
        'No travel or entry refill; no quest settlement closes the district or respawns content.'
    ),
    'extends': [{
        'package': 'blackmarsh_opening', 'package_version': 1,
        'sites': ['site.bm.castle'],
        'locations': [
            {'id': loc('harbor'), 'site': 'site.bm.castle', 'name': text('bm.name.harbor')},
            {'id': loc('temple'), 'site': 'site.bm.castle', 'name': text('bm.name.temple')},
        ],
        'actors': [{'id': 'actor.bm.mara', 'location': loc('temple')}],
        'quests': [{'id': 'quest.bm.survey', 'states': ['full', 'partial', 'refused', 'abandoned']}],
        'campaign_facts': [],
    }],
    'accept_defeat': {'label': text('choice.accept_defeat'), 'confirmation': text('warning.accept_defeat'), 'scope': 'campaign'},
    'sites': [entity('site.bm.undercastle', 'Identity and ownership; Location graph', name=text('name.undercastle_site'), source_key='blackmarsh.town.01', map_asset='asset.bmu.undercastle_map')],
    'assets': [entity('asset.bmu.undercastle_map', 'Location graph: public undercastle map shows entrance stair only', role='site_map', status='pending_visual_review', subjects=['site.bm.undercastle'], visibility='revealed_interior')],
    'locations': [], 'routes': [], 'actors': [], 'actions': [], 'scenes': [],
    'flags': [entity('flag.bmu.potions_introduced', 'Revision 2 clarifications: first conversation with Mara after admission', initial=False)],
    'campaign_facts': [entity('fact.bm.temple_recommendation', 'Quest and fact transitions: request recommendation', type='boolean'), entity('fact.bmu.admitted', 'Quest and fact transitions: accept commission', type='boolean')],
    'facts': [entity('observation.bmu.' + room, 'Quest and fact transitions: observations and room chart rules', text=text('observation.' + room)) for room in rooms],
    'quests': [], 'rewards': [], 'encounters': [], 'traps': [], 'containers': [],
    'items': [entity('item.bmu.papers', 'Traps and the strongbox: item.bmu.papers', name=text('name.papers'), weight_lb=2, kind='quest_bundle', sale_value_gp=0)],
    'item_sources': [entity('source.bmu.papers', 'Revision 2 clarifications: working papers; Traps and the strongbox: item.bmu.papers', location=loc('study'), item='item.bmu.papers', initially_revealed=True, visible_when=light(), quantity=1, transferable=True, leave_policy='return_to_source')],
    'documents': [entity('document.bmu.recommendation', 'Revision 2 clarifications: acquired recommendation is portable; Identity and ownership', location=loc('gate'), text=text('document.recommendation'), available_when=campaign('recommendation'), portable=True)],
    'caches': [entity('cache.bmu.pens', 'Traps and the strongbox: cache.bmu.pens', location=loc('pens'), perception_dc=12, policy='first_lit_inspection_each_living_member_no_retry', gear_pool=['chain_shirt', 'shield', 'healers_kit'], selection='one_missing_usable_or_none_frozen_on_discovery', reward_note='One missing useful item or none; first lit charting only, including after partial report or abandonment; no retry and no XP.')],
    'services': [entity('service.bmu.potions', 'Services: Temple potions', location=loc('temple'), item='potion_of_healing', price_gp=40, stock_policy='unlimited')],
    'shops': [], 'obstacles': [],
}

def display(fallback, variants=()):
    return dict(fallback=text(fallback), variants=[dict(when=condition, text=text(key)) for condition, key in variants])

descriptions = {
    'gate': display('gate.description'), 'dax': display('dax.description'), 'stair': display('stair.description'),
    'ossuary': display('ossuary.guarded', [(resolved('ossuary'), 'ossuary.cleared')]),
    'gallery': display('gallery.dark', [(light(), 'gallery.lit')]),
    'study': display('study.dark', [(light(), 'study.lit')]),
    'pens': display('pens.guarded', [(resolved('pens'), 'pens.cleared')]),
    'chapel': display('chapel.occupied', [(encounter('loyalists', 'departed'), 'chapel.after_departed'), (encounter('loyalists', 'combat'), 'chapel.after_combat')]),
}
for room in ['gate', 'dax'] + rooms:
    town = room in ('gate', 'dax')
    fields = dict(site='site.bm.castle' if town else 'site.bm.undercastle', name=text('name.' + room), description=descriptions[room], lighting=('bright' if town else 'dim' if room in ('stair', 'chapel') else 'dark'), map_layer='exterior' if town else 'interior', initially_known=town, map_reveal='on_visit', kindling_fire=False)
    if room == 'stair':
        fields['rest'] = dict(profile='existing_srd52_hub_rest', short_rest=True, long_rest_gp=None)
    candidate['locations'].append(entity(loc(room), 'Location graph; Scene and text selection: ' + room, **fields))

edges = [('harbor', 'gate'), ('harbor', 'dax'), ('gate', 'stair'), ('stair', 'ossuary'), ('ossuary', 'gallery'), ('ossuary', 'pens'), ('ossuary', 'chapel'), ('gallery', 'study')]
for start, end in edges:
    requirement = campaign('admitted') if start == 'gate' else resolved('ossuary') if start == 'ossuary' else ALWAYS
    candidate['routes'].append(entity('route.bmu.' + start + '_' + end, 'Location graph: ' + loc(start) + ' <-> ' + loc(end), start=loc(start), end=loc(end), outbound_label=text('choice.descend' if (start, end) == ('gate', 'stair') else 'name.' + end), return_label=text('bm.name.harbor' if start == 'harbor' else 'name.' + start), kind='passage' if start == 'gate' else 'local', duration_rounds=10, requires=requirement, bidirectional=True))

for actor, room, name in [('ilvaren', 'gate', 'ilvaren'), ('wenna', 'dax', 'wenna'), ('sefton', 'chapel', 'sefton'), ('loyalist_1', 'chapel', 'loyalist'), ('loyalist_2', 'chapel', 'loyalist')]:
    candidate['actors'].append(entity('actor.bmu.' + actor, 'Identity and ownership: actors', location=loc(room), name=text('name.' + name)))
for species, count, room in [('skeleton', 4, 'ossuary'), ('zombie', 2, 'ossuary'), ('ghoul', 2, 'pens')]:
    for number in range(1, count + 1):
        candidate['actors'].append(entity(f'actor.bmu.{species}_{number}', 'Encounters and exact rules: ' + room, location=loc(room)))

for key, states, terminal, success in [
    ('chart', ['unavailable', 'offered', 'active', 'full', 'partial', 'abandoned'], ['full', 'partial', 'abandoned'], ['full']),
    ('papers', ['unavailable', 'active', 'delivered'], ['delivered'], ['delivered']),
]:
    candidate['quests'].append(entity('quest.bmu.' + key, 'Quest and fact transitions: ' + key, title=text('quest.' + key), objective=text('objective.' + key), giver='actor.bmu.ilvaren', states=states, initial='unavailable', terminal=terminal, required_success=success))

candidate['rewards'].append(entity('reward.bmu.chart', 'Quest and fact transitions; Reward and progression review', quest='quest.bmu.chart', policy='once_per_campaign_instance', variants=[{'id': 'full', 'gp': 60, 'party_xp': 1200, 'quest_status': 'full'}, {'id': 'partial', 'gp': 20, 'party_xp': 400, 'quest_status': 'partial'}]))
candidate['rewards'].append(entity('reward.bmu.papers', 'Quest and fact transitions: deliver papers', quest='quest.bmu.papers', consumes_source='source.bmu.papers', policy='once_per_campaign_instance', variants=[{'id': 'delivered', 'gp': 25, 'party_xp': 300, 'quest_status': 'delivered'}]))
for key, xp in [('ossuary', 300), ('pens', 400), ('loyalists', 500)]:
    candidate['rewards'].append(entity('reward.bmu.' + key, 'Encounters and exact rules: XP and once-only reward events', policy='once_per_campaign_instance', variants=[{'id': 'resolved', 'gp': 0, 'party_xp': xp}]))

def combatant(actor, srd, x, y, gear):
    return dict(actor='actor.bmu.' + actor, creature={'kind': 'srd', 'srd_ref': srd}, x=x, y=y, facing='S', recoverable_gear=gear)
combatants = {
    'ossuary': [combatant('skeleton_' + str(i + 1), 'Skeleton', x, 3, ['shortbow', 'shortsword']) for i, x in enumerate([4, 6, 8, 10])] + [combatant('zombie_' + str(i + 1), 'Zombie', x, 6, []) for i, x in enumerate([5, 9])],
    'pens': [combatant('ghoul_' + str(i + 1), 'Ghoul', x, 4, []) for i, x in enumerate([5, 9])],
    'loyalists': [combatant('sefton', 'Cultist Fanatic', 7, 2, ['leather', 'holy_symbol']), combatant('loyalist_1', 'Cultist', 5, 4, ['leather', 'sickle']), combatant('loyalist_2', 'Cultist', 9, 4, ['leather', 'sickle'])],
}
for key in combatants:
    candidate['encounters'].append(entity('encounter.bmu.' + key, 'Encounters and exact rules: ' + key + '; Recovery and acceptance', location=loc('chapel' if key == 'loyalists' else key), width=15, height=15, deployment='attacking', approach='S', combatants=combatants[key], trigger='explicit_confirmed_action', salvage='dead_actors_declared_gear_only', reward_event='reward.bmu.' + key, reward_variant='resolved', recovery='explicit_precombat_campaign_and_party_checkpoint', noise_locations=[loc('study')] if key == 'pens' else []))

candidate['traps'] = [
    entity('trap.bmu.statue', 'Traps and the strongbox: trap.bmu.statue; Revision 2 clarifications: repeatable searches and continuing light',
        srd_trap='Fire-Casting Statue', name=text('name.statue'), location=loc('gallery'),
        adaptation='Exploration mapping: the party crosses the gallery-study edge together inside the 15-foot Cone. Each crossing in either direction while armed affects every living hero; rearm occurs after each crossing instead of each tactical turn. Search and either disarm method take one minute with carried light throughout. Detect Magic and Arcana study are omitted, not required.',
        trigger={'kind': 'route', 'route': 'route.bmu.gallery_study'}, targets='all_living_heroes', save={'ability': 'dexterity', 'dc': 15}, damage={'dice': 2, 'die': 10, 'damage_type': 'fire'}, on_success='half_damage', reset='rearm',
        discovery={'skill': 'perception', 'policy': 'each_eligible_living_hero_best_total_repeatable', 'requires_light': True, 'tiers': [{'id': 'glyph', 'minimum_total': 10}, {'id': 'plate', 'minimum_total': 15}]},
        disarm=[{'id': 'deface', 'method': 'carried_item_class', 'requires_tier': 'glyph', 'classes': ['slashing_weapon', 'piercing_weapon', 'thieves_tools']}, {'id': 'wedge', 'method': 'consume_item', 'requires_tier': 'plate', 'item': 'iron_spikes', 'quantity': 1}],
        trigger_message=text('statue.fires'), warning={'tier': 'plate', 'text': text('warning.statue_cross')}),
    entity('trap.bmu.needle', 'Traps and the strongbox: trap.bmu.needle; Revision 2 clarifications: continuing light and successful disarm copy',
        srd_trap='Poisoned Needle', location=loc('study'),
        adaptation='Exploration mapping: the selected hero at the strongbox lock is the sole target. Picking while armed triggers the needle before the lock check regardless of its outcome; a failed one-minute tool disarm also triggers it on that hero. After one trigger it stays inert. Searching and disarming each take one minute with carried light throughout; failed-save Poisoned lasts 600 rounds of the single campaign clock. No spatial attack or trap XP is added.',
        trigger={'kind': 'lock', 'container': 'container.bmu.strongbox'}, targets='triggering_hero', save={'ability': 'constitution', 'dc': 11}, damage={'dice': 1, 'die': 10, 'damage_type': 'poison'}, condition={'condition': 'poisoned', 'duration_rounds': 600}, on_success='half_damage', reset='inert_after_trigger',
        discovery={'skill': 'perception', 'policy': 'each_eligible_living_hero_best_total_repeatable', 'requires_light': True, 'tiers': [{'id': 'needle', 'minimum_total': 15}]},
        disarm=[{'id': 'tools', 'method': 'tool_check', 'requires_tier': 'needle', 'tool': 'thieves_tools', 'ability': 'dexterity', 'skill': 'sleight_of_hand', 'dc': 15, 'failure': 'trigger_on_hero'}], trigger_message=text('box.needle_triggered')),
]
candidate['containers'] = [entity('container.bmu.strongbox', 'Traps and the strongbox: container.bmu.strongbox; Revision 2 clarifications: optional atomic collection', location=loc('study'), name=text('name.strongbox'), lock={'tool': 'thieves_tools', 'ability': 'dexterity', 'skill': 'sleight_of_hand', 'dc': 15}, requires_light=True, trap='trap.bmu.needle', force={'method': 'no_roll', 'adaptation': 'Ten-minute no-roll exploration abstraction of SRD Breaking Objects, iron AC 19 and Small resilient 10 HP. No weapon attacks are simulated and forcing does not trigger the needle. If pens are unresolved, checkpoint precedes the forcing commit and their encounter starts in the study.', 'noise': {'encounter': 'encounter.bmu.pens', 'warning': text('warning.force_box')}}, contents={'gp': 40, 'items': ['potion_of_healing']}, contents_policy='take_action')]
stock = [{'item': key} for key in ['dagger', 'mace', 'spear', 'shortsword', 'scimitar', 'longsword', 'greatsword', 'shortbow', 'longbow', 'leather', 'studded_leather', 'chain_shirt', 'chain_mail', 'shield', 'thieves_tools', 'healers_kit']]
stock += [{'item': 'iron_spikes_10', 'name': text('name.iron_spikes')}, {'item': 'torches_5', 'name': text('name.torch_pack')}]
candidate['shops'] = [entity('shop.bmu.dax', 'Services: Dax Brothers; Revision 2 clarifications: stock-only resale', location=loc('dax'), keeper='actor.bmu.wenna', markup_percent=120, rounding='ceil_whole_gp', quality='dax', stock=stock, stock_policy='unlimited', buys='srd_half_cost_floor_whole_gp', buys_scope='stock')]

def action(key, location, label, requirement=ALWAYS, duration=0, effects=(), messages=(), anchor='Scene and text selection; Quest and fact transitions', **extra):
    identifier = 'action.bmu.' + key
    candidate['actions'].append(entity(identifier, anchor, location=loc(location), label=text(label), requires=requirement, duration_rounds=duration, resolution={'kind': 'fixed', 'result': {'effects': list(effects), 'messages': list(messages)}}, **extra))
    return identifier

def scene(key, location, requirement=ALWAYS, paragraphs=(), actions=(), anchor='Scene and text selection', **extra):
    candidate['scenes'].append(entity('scene.bmu.' + key, anchor, location=loc(location), requires=requirement, paragraphs=[text(p) for p in paragraphs], actions=list(actions), **extra))

def dismiss(location, label='choice.leave'):
    return action('leave_' + location, location, label, navigation={'kind': 'dismiss'})

# Temple extensions retain the pinned opening's own text and choices.
recommendation_req = allof(quest('survey', 'full', 'partial'), campaign('recommendation', False))
recommendation = action('request_recommendation', 'temple', 'choice.request_recommendation', recommendation_req, effects=[op('set_campaign_fact', fact='fact.bm.temple_recommendation')], messages=[message('mara.recommendation')], speaker='actor.bm.mara', once=True)
scene('temple_recommendation', 'temple', recommendation_req, actions=[recommendation], speaker='actor.bm.mara')
refusal_req = quest('survey', 'refused', 'abandoned')
refusal = action('ask_further_work', 'temple', 'choice.ask_further_work', refusal_req, messages=[message('mara.no_recommendation')], speaker='actor.bm.mara')
scene('temple_no_recommendation', 'temple', refusal_req, actions=[refusal], speaker='actor.bm.mara')
potion = action('buy_potion', 'temple', 'choice.buy_potion', campaign('admitted'), effects=[op('use_service', service='service.bmu.potions')], speaker='actor.bm.mara', anchor='Revision 2 clarifications: first-talk potion greeting; Services: Temple potions')
scene('temple_potions', 'temple', campaign('admitted'), actions=[potion], speaker='actor.bm.mara', greeting={'seen_flag': 'flag.bmu.potions_introduced', 'text': text('mara.potions')}, anchor='Revision 2 clarifications: first conversation with Mara after admission')
for place in ('temple', 'gate'):
    reread = action('read_recommendation_' + place, place, 'choice.read_recommendation', campaign('recommendation'), navigation={'kind': 'document', 'document': 'document.bmu.recommendation'}, anchor='Revision 2 clarifications: portable acquired document and local reread')
    scene('read_recommendation_' + place, place, campaign('recommendation'), actions=[reread])

leave_gate = dismiss('gate')
scene('gate_no_letter', 'gate', campaign('recommendation', False), paragraphs=['ilvaren.no_letter'], actions=[leave_gate], speaker='actor.bmu.ilvaren')
accept_req = allof(campaign('recommendation'), quest('chart', 'offered'))
accept = action('accept_commission', 'gate', 'choice.accept_commission', accept_req, effects=[transition('chart', 'offered', 'active'), transition('papers', 'unavailable', 'active'), op('set_campaign_fact', fact='fact.bmu.admitted')], messages=[message('ilvaren.warning_novice', op('party_level_below', level=2)), message('ilvaren.accepted')], speaker='actor.bmu.ilvaren', once=True)
scene('gate_first_offer', 'gate', allof(campaign('recommendation'), quest('chart', 'unavailable')), paragraphs=['ilvaren.offer'], actions=[accept, leave_gate], speaker='actor.bmu.ilvaren', on_talk=[transition('chart', 'unavailable', 'offered')])
scene('gate_offered', 'gate', allof(campaign('recommendation'), quest('chart', 'offered')), paragraphs=['ilvaren.offer'], actions=[accept, leave_gate], speaker='actor.bmu.ilvaren')

reports = []
for outcome, low, high, label in [('full', 6, 6, 'report_full'), ('partial', 1, 5, 'report_partial'), ('abandoned', 0, 0, 'abandon')]:
    effects = [transition('chart', 'active', outcome)]
    if outcome != 'abandoned':
        effects.append(op('claim_reward', event='reward.bmu.chart', variant=outcome))
    extra = {'speaker': 'actor.bmu.ilvaren', 'once': True}
    if outcome != 'full':
        extra['confirmation'] = text('warning.' + ('abandon' if outcome == 'abandoned' else 'partial'))
    reports.append(action(label, 'gate', 'choice.' + label, allof(quest('chart', 'active'), observations(rooms, low, high)), effects=effects, messages=[message('ilvaren.' + outcome), message('ilvaren.breach', observations(['chapel'], 1, 1)), message('ending.' + outcome)], **extra))
deliver = action('deliver_papers', 'gate', 'choice.deliver_papers', allof(quest('papers', 'active'), papers('carried')), effects=[transition('papers', 'active', 'delivered'), op('consume_source', source='source.bmu.papers'), op('claim_reward', event='reward.bmu.papers', variant='delivered')], messages=[message('ilvaren.papers')], speaker='actor.bmu.ilvaren', once=True)
scene('gate_active', 'gate', quest('chart', 'active'), actions=reports + [deliver, leave_gate], speaker='actor.bmu.ilvaren')
scene('gate_settled', 'gate', quest('chart', 'full', 'partial', 'abandoned'), paragraphs=['ilvaren.repeat'], actions=[deliver, leave_gate], speaker='actor.bmu.ilvaren')

quality = action('ask_quality', 'dax', 'choice.ask_quality', messages=[message('wenna.quality')], speaker='actor.bmu.wenna', anchor='Services: Dax Brothers; Scene and text selection: Dax')
buyback = action('ask_buyback', 'dax', 'choice.ask_buyback', messages=[message('wenna.buyback')], speaker='actor.bmu.wenna', anchor='Services: Dax Brothers; Scene and text selection: Dax')
scene('dax', 'dax', paragraphs=['wenna.welcome'], actions=[quality, buyback, dismiss('dax')], speaker='actor.bmu.wenna')

# First charting remains available after any terminal chart outcome.
for room in rooms:
    conditions = [observations([room], 0, 0)]
    if room in ('ossuary', 'gallery', 'study', 'pens'):
        conditions.append(light(10))
    if room in ('ossuary', 'pens', 'chapel'):
        conditions.append(resolved('loyalists' if room == 'chapel' else room))
    requirement = allof(*conditions)
    effects = [op('learn', fact='observation.bmu.' + room)]
    messages = [message('observation.' + room)]
    if room == 'pens':
        effects.append(op('inspect_cache', cache='cache.bmu.pens'))
        messages.append(message('cache.found', op('cache_revealed', cache='cache.bmu.pens', value=True)))
    chart = action('chart_' + room, room, 'choice.chart', requirement, duration=10, effects=effects, messages=messages, once=True, anchor='Quest and fact transitions: room chart rules; Revision 2 clarifications: charting after settlement; Traps and the strongbox: cache.bmu.pens')
    scene('chart_' + room, room, requirement, actions=[chart], anchor='Quest and fact transitions: room chart rules; Revision 2 clarifications: no active-chart-quest gate')

for key in ('ossuary', 'pens', 'loyalists'):
    room = 'chapel' if key == 'loyalists' else key
    attack = action('attack_' + key, room, 'choice.attack_' + key, encounter(key), effects=[op('start_encounter', encounter='encounter.bmu.' + key)], confirmation=text('warning.attack_' + key), anchor='Encounters and exact rules: confirmed combat; Scene and text selection')
    withdraw = action('withdraw_' + key, room, 'choice.withdraw', encounter(key), navigation={'kind': 'dismiss'}, anchor='Encounters and exact rules: pre-combat withdrawal; Location graph: return travel')
    choices = [attack, withdraw]
    extra = {}
    paragraphs = []
    if key == 'loyalists':
        depart = action('let_leave', room, 'choice.let_leave', encounter(key), effects=[op('resolve_encounter', encounter='encounter.bmu.loyalists', method='departed')], messages=[message('sefton.departing')], speaker='actor.bmu.sefton', once=True, anchor='Encounters and exact rules: loyalist departure; Revision 2 clarifications: departure result copy')
        choices = [depart, attack, withdraw]
        extra['speaker'] = 'actor.bmu.sefton'
        paragraphs = ['sefton.first']
    scene('encounter_' + key, room, encounter(key), paragraphs=paragraphs, actions=choices, **extra)
    action('complete_' + key, room, 'choice.attack_' + key, encounter(key), effects=[op('resolve_encounter', encounter='encounter.bmu.' + key, method='combat')], trigger='combat_resolved', encounter='encounter.bmu.' + key, anchor='Encounters and exact rules: combat completion and once-only XP')

search_gallery = action('search_gallery', 'gallery', 'choice.search_gallery', light(10), duration=10, effects=[op('search_trap', trap='trap.bmu.statue')], messages=[message('search.nothing', found('statue', 'glyph', False)), message('search.glyph', found('statue', 'glyph')), message('search.plate', found('statue', 'plate'))], anchor='Traps and the strongbox: statue search; Revision 2 clarifications: searches remain repeatable')
deface = action('deface', 'gallery', 'choice.deface', allof(light(10), armed('statue'), found('statue', 'glyph')), duration=10, effects=[op('disarm_trap', trap='trap.bmu.statue', method='deface')], messages=[message('statue.defaced', op('trap_status', trap='trap.bmu.statue', state='disarmed'))], anchor='Traps and the strongbox: deface; Revision 2 clarifications: continuing light')
wedge = action('wedge', 'gallery', 'choice.wedge', allof(light(10), armed('statue'), found('statue', 'plate')), duration=10, effects=[op('disarm_trap', trap='trap.bmu.statue', method='wedge')], messages=[message('statue.wedged', op('trap_status', trap='trap.bmu.statue', state='disarmed'))], anchor='Traps and the strongbox: wedge; Revision 2 clarifications: continuing light')
scene('gallery_devices', 'gallery', light(), actions=[search_gallery, deface, wedge], anchor='Traps and the strongbox: statue; Revision 2 clarifications: repeatability')

search_box = action('search_box', 'study', 'choice.search_box', light(10), duration=10, effects=[op('search_trap', trap='trap.bmu.needle')], messages=[message('box.search_nothing', found('needle', 'needle', False)), message('box.needle_found', found('needle', 'needle'))], anchor='Traps and the strongbox: needle search; Revision 2 clarifications: repeatable searches')
disarm_needle = action('disarm_needle', 'study', 'choice.disarm_needle', allof(light(10), armed('needle'), found('needle', 'needle')), duration=10, effects=[op('disarm_trap', trap='trap.bmu.needle', method='tools')], messages=[message('box.needle_disarmed', op('trap_status', trap='trap.bmu.needle', state='disarmed'))], anchor='Traps and the strongbox: needle disarm; Revision 2 clarifications: continuing light and success-only copy')
pick = action('pick_lock', 'study', 'choice.pick_lock', allof(light(10), box_open(False)), duration=10, effects=[op('pick_lock', container='container.bmu.strongbox')], messages=[message('box.picked', box_open()), message('box.pick_failed', box_open(False)), message('box.contents', box_open())], anchor='Traps and the strongbox: pick lock; Revision 2 clarifications: optional contents')
force = action('force_box', 'study', 'choice.force_box', allof(light(100), box_open(False)), duration=100, effects=[op('force_container', container='container.bmu.strongbox')], messages=[message('box.forced', box_open()), message('box.contents', box_open())], anchor='Traps and the strongbox: force open; Recovery and acceptance; Revision 2 clarifications: optional contents')
scene('study_box', 'study', light(), actions=[search_box, disarm_needle, pick, force], anchor='Traps and the strongbox: box actions and repeatable searches')
take_papers = action('take_papers', 'study', 'choice.take_papers', allof(light(), quest('papers', 'active'), papers('available')), effects=[op('take_source', source='source.bmu.papers')], anchor='Traps and the strongbox: papers; Revision 2 clarifications: available-source visibility')
scene('study_papers', 'study', allof(light(), papers('available')), paragraphs=['papers.found'], actions=[take_papers], anchor='Revision 2 clarifications: papers paragraph hidden in darkness')

# Emit ordinary block YAML using JSON scalar syntax (a YAML-compatible subset).
def scalar(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False)

def yaml_lines(value, indent=0):
    pad = ' ' * indent
    if isinstance(value, dict):
        if not value:
            yield pad + '{}'
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                yield pad + key + ':'
                yield from yaml_lines(item, indent + 2)
            else:
                yield pad + key + ': ' + scalar(item)
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, (dict, list)) and item:
                yield pad + '-'
                yield from yaml_lines(item, indent + 2)
            else:
                yield pad + '- ' + scalar(item)
    else:
        yield pad + scalar(value)

notice = 'This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
yaml_text = '# ' + notice + '\n' + '\n'.join(yaml_lines(candidate)) + '\n'

report = '''# BM13 revision 3, fresh generator run 02

Raw packet-only generation of `blackmarsh_undercastle`, package version 2, campaign `blackmarsh`, schema 3 and profile `authored-district-v3`. The candidate extends `blackmarsh_opening` version 1 through the supplied public extension surface and starts at imported `loc.bm.harbor`.

## Context and actual reads

The exposed identity is Codex based on GPT-6. An exact serving model identifier, model snapshot, reasoning-effort setting, temperature, seed and token budget are unavailable in this generator context. No model override or additional agent was used. This is a fresh task context on a shared filesystem, not OS isolation.

Read the run-specific `prompt.md` and packet `manifest.json`, then all eleven files below from `docs/adventures/blackmarsh/imports/undercastle-v3/packet/`. Original paths are shown; they were not opened outside the packet. The schema was read in four sequential chunks and catalog in three; all lines of both were read. The packet file inventory and line counts were also inspected.

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v3.schema.json`
5. `docs/adventure-candidates-v3.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventure-candidates/authoring-guide-v4.md`
9. `docs/adventure-candidates/authoring-guide-v5.md`
10. `docs/adventures/blackmarsh/opening-extension-surface.json`
11. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V3.md`

Only the three content inputs are declared as candidate sources, using their original paths and manifest LF digests verbatim. All evidence-bearing entities cite relevant version2 contract sections; text IDs refer to the supplied unchanged catalog. Nested registry method/tier/variant identifiers inherit their containing entity's evidence because their schema does not allow an evidence member.

No packet links were followed. No implementation, tests, development fixture, oracle, plan, prior/current candidate or evaluation was read. No repository validator, evaluator, game server, browser, commit or push was used. `serialize.py` is a stdlib-only authoring/serialization helper, run with isolated Python (`-I`), without repository imports or input discovery. It writes only this report and the raw candidate, in UTF-8 with LF newlines. No execution or validation success is claimed.

## Authoring choices and assumptions

- Version2 contracts supersede the manuscript/catalog's older behavioral wording. Guides4/5 supersede the earlier first-purchase flag, automatic box loot and missing navigation patterns.
- One minute is ten rounds and one hour 600 rounds, consistent with the schema's explicit timed-condition description. Dark timed actions require enough carried light for the whole action; charting in the dim stair/chapel does not require carried light.
- `entry_level: 2` describes the intended quartet. There is no level restriction in admission actions or routes; living heroes below level 2 receive the reviewed warning before acceptance copy. `party_size: 4` records the intended deployment party, without claiming that metadata implements character-creation policy.
- `srd_ref` values use the exact five stat-block names stated in the packet: Skeleton, Zombie, Ghoul, Cultist, Cultist Fanatic. No statistics were inferred or copied from other sources. Numeric trap values come from the contracts and schema; each trap has its own nonempty source-grounded adaptation.
- The recommendation's own-location provenance anchor is the castle gate because documents must anchor to an owned location. Acquisition is still exclusively Mara's qualified temple action, and portable availability depends only on the campaign recommendation fact. Local reread actions at the temple and gate open that same acquired document with no time, effects or messages.
- The dedicated initially-false potion greeting flag is used only by the greeting consumer. Purchase remains repeatable, independent of greeting and gated by persistent admission.
- Chart observations use ordinary facts. First charting is once-only and has no active-quest guard on its action or scene. The first pens chart also performs the one-shot cache inspection, including after abandonment or partial settlement.
- Search actions are repeatable and remain available after all discoveries, disarm or triggering. Only disarm actions have armed/found guards. Failed needle disarm cannot emit the disarmed-success message.
- Strongbox opening has no take effect. `take_action` delegates later zero-time atomic collection to the standard container consumer. Papers are initially revealed but the available source and its paragraph require carried light. Carried papers use the native inventory rules.
- Departure resolves the loyalists as `departed`, using the same reward as combat and a single departing dialogue message. Chapel descriptions remain location variants. Combat callbacks are declared at each encounter's canonical location; the pens declares the study as a noise location.
- Abandonment transitions the chart quest with no reward claim, currency, XP or items. Full/partial rewards are mutually exclusive variants of one event; papers have an independent source-consuming event. The explicit consume effect and `consumes_source` metadata both identify the delivered bundle under the schema's separate effect/event model.
- Shop prices are not item-authored: the candidate declares the 120% markup, ceiling rule, Dax quality, stock list and stock-only half-price resale policy. The temple's source-prescribed service price is explicitly 40 gp as its schema requires.
- The site map is declared pending visual review. No image, geometry, extra movement edge, sealed-stair destination or crawlway destination is invented.

## Requirements outside this representation and remaining consumer work

- A literal single-click physical withdrawal cannot be expressed by the three permitted navigation variants. Encounter Withdraw dismisses the menu without mutation; physical retreat uses the existing bidirectional route and its one-minute cost. A combined withdraw-and-travel control remains presentation work, not an invented instant-movement effect.
- The candidate cannot supply art, map geometry, a public-map mask limited to the entrance stair, or normal-player UI layout. Interior reveal-on-visit, darkness lighting, pending map art and location variants are declared; visual masking and readable pictures still need a consumer and review. It does not prove dark-room art is hidden.
- Generic shop Buy/Sell and Dax-quality UI labels, Short Rest controls, portable journal access, container-loot controls, capacity selection, conditional noise ellipsis and encounter menus need their native presentation consumers. The schema has no authored label-binding fields for most of those generic controls; no fake player actions or prose were added to simulate them.
- Existing living-party eligibility, selected-hero eligibility, equipment/capacity rules, shared gp, RNG, source transfer/overflow, reward splitting, exact registered monster traits, optional check decisions, checkpoint timing and persistence are interpreter responsibilities. No dedicated living-party condition exists in the condition union; the candidate relies on the native action/effect eligibility policy rather than inventing one. Admission is intentionally not restricted by the intended level metadata.
- No field expresses the combat lighting adaptation as an encounter policy; it is explicitly recorded as source-derived authoring metadata in the reward review. Exact stat-block resolution and the declared checkpoint/accept-defeat policies still require runtime fidelity. The imported inn and temple retain their opening rest behavior unchanged; their implementation was not consulted.
- Normal journeys, save/restart behavior, manual saves across districts, art integration, registration, accessibility and hosted/backend verification are not established by raw generation. These are later acceptance work, not silently certified here.

'''
report += notice + '\n'

with (HERE / 'candidate.yaml').open('w', encoding='utf-8', newline='\n') as stream:
    stream.write(yaml_text)
with (HERE / 'generation-report.md').open('w', encoding='utf-8', newline='\n') as stream:
    stream.write(report)
