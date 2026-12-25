"""Hand-authored v3 development adapter, NEVER a source-only import.

SRD 5.2 rules/SRD_CC_v5.2.pdf; see NOTICE. Original fixture remains unchanged.
"""
import random
from adventure import candidate_v3 as c3
from adventure.composition_current import Package
from adventure.district import DistrictSession
from campaign_packages import package, undercastle_development_package
from undercastle_support import quartet


def district():
    old = undercastle_development_package()
    raw = old.ir.model_dump()
    raw.update(schema_version=3, profile='authored-district-v3', package_version=2, entry='loc.bm.harbor')
    raw['accept_defeat']['scope'] = 'campaign'
    for doc in raw['documents']:
        doc.update(portable=True, available_when=dict(op='campaign_fact', fact='fact.bm.temple_recommendation', value=True))
    for source in raw['item_sources']:
        source['visible_when'] = dict(op='carried_light', active=True, minimum_rounds=1)
    for shop in raw['shops']:
        shop['buys_scope'] = 'stock'
    for box in raw['containers']:
        box['contents_policy'] = 'take_action'
    for action in raw['actions']:
        if action['id'] in old.bindings.navigation:
            action['navigation'] = old.bindings.navigation[action['id']].model_dump()
        if action['id'] == 'action.bmu.buy_potion':
            action['resolution']['result']['effects'] = [e for e in action['resolution']['result']['effects'] if e['op'] != 'set_flag']
        if action['id'] == 'action.bmu.disarm_needle':
            action['resolution']['result']['messages'][0]['when'] = dict(op='trap_status', trap='trap.bmu.needle', state='disarmed')
        if action['id'] in {'action.bmu.search_gallery', 'action.bmu.search_box'}:
            action['requires'] = dict(op='carried_light', active=True, minimum_rounds=10)
    raw['scenes'] = [s for s in raw['scenes'] if s['id'] != 'scene.bmu.temple_potions_first']
    for scene in raw['scenes']:
        if scene['id'] == 'scene.bmu.temple_potions':
            scene['greeting'] = dict(seen_flag='flag.bmu.potions_bought', text=dict(text_id='bmu.mara.potions'))
    bindings = old.bindings.model_copy(deep=True)
    bindings.navigation = {}
    return Package.of(c3.Candidate.model_validate(raw), old.catalog, bindings)


def session(seed=7, party=None):
    ir, catalog, bindings, _ = package()
    return DistrictSession(ir, party or quartet(), catalog=catalog, bindings=bindings,
                           districts=[district()], rng=random.Random(seed))
