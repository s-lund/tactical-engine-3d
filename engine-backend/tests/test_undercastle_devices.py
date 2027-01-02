"""BM12 traps, strongbox, noise-started fight, Dax Brothers shop and quality.

Development fixture only (not a BM13 import). Rules: SRD 5.2 Gameplay Toolbox →
Traps (Fire-Casting Statue, Poisoned Needle); Equipment → Lock, Iron Spikes,
Torch, Thieves' Tools, Tool Proficiency, Selling Equipment; Playing the Game →
Damage and Healing; rules/SRD_CC_v5.2.pdf; see NOTICE. Items marked SYNTHETIC
change inputs only to reach a branch; every rule consequence comes from the engine.
"""
import random

import pytest

import gear
from adventure import district_devices as devices
from models import ItemStack
from test_undercastle_routes import labels, rejected
from undercastle_support import act, admitted, go, light, session, talk, win

GALLERY, STUDY = 'loc.bmu.gallery', 'loc.bmu.study'


def to_gallery(seed=5):
    s = session(seed=seed)
    admitted(s)
    go(s, 'loc.bmu.stair')
    go(s, 'loc.bmu.ossuary')
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    light(s)
    go(s, GALLERY)
    return s


def exit_to(s, destination):
    return next(e for e in s.view().exits if e.destination == destination)


def hp(s):
    return {k: u.hp for k, u in s.state.party.units.items()}


# -------------------------------------------------------------------- statue

def test_unfound_statue_fires_on_every_crossing_without_a_warning():
    s = to_gallery()
    assert exit_to(s, STUDY).confirmation is None
    before = hp(s)
    rng = random.Random()
    rng.setstate(s.rng_state())
    view = go(s, STUDY)
    assert 'bmu.statue.fires' in [m.id for m in view.messages]
    after = hp(s)
    lost = {k: before[k] - after[k] for k in before}
    assert all(0 <= v <= 20 for v in lost.values()) and any(lost.values())
    # One damage roll for every target: full or half (rounded down) of it.
    full = max(lost.values())
    assert all(v in {full, full // 2} or after[k] == 0 for k, v in lost.items())
    trap = s.state.traps['trap.bmu.statue']
    assert trap.status == 'armed' and trap.triggers == 1  # it rearms (declared adaptation)
    go(s, GALLERY)
    assert s.state.traps['trap.bmu.statue'].triggers == 2


def test_search_keeps_the_best_discovery_and_gates_warning_and_disarms():
    s = to_gallery()
    assert 'bmu.choice.deface' not in labels(s) and 'bmu.choice.wedge' not in labels(s)
    for _ in range(12):
        act(s, 'action.bmu.search_gallery')
        if 'plate' in s.state.traps['trap.bmu.statue'].found:
            break
    trap = s.state.traps['trap.bmu.statue']
    assert trap.found == ['glyph', 'plate'] and trap.best_total >= 15 and trap.searches >= 1
    assert 'bmu.choice.search_gallery' not in labels(s)
    warning = exit_to(s, STUDY).confirmation
    assert warning.id == 'bmu.warning.statue_cross'
    rejected(s, lambda: go(s, STUDY), 'confirmation_required')
    # Wedging needs an iron spike; the quartet carries none yet.
    assert 'bmu.choice.wedge' not in labels(s)
    before = s.state
    act(s, 'action.bmu.deface')
    assert s.state.traps['trap.bmu.statue'].status == 'disarmed'
    assert s.state.elapsed_rounds == before.elapsed_rounds + 10
    before = hp(s)
    go(s, STUDY)
    assert hp(s) == before and exit_to(s, GALLERY).confirmation is None


def test_wedge_uses_exactly_one_spike():
    s = to_gallery()
    while 'plate' not in s.state.traps['trap.bmu.statue'].found:
        act(s, 'action.bmu.search_gallery')
    s._work.state.party.records['ada'].carried.append(
        ItemStack(id='iron_spikes', name='Iron Spikes', qty=10))  # SYNTHETIC: a bought bundle.
    act(s, 'action.bmu.wedge')
    assert s.state.traps['trap.bmu.statue'].status == 'disarmed'
    assert devices.count(s.state.party.records['ada'], 'iron_spikes') == 9
    assert [m.id for m in s.view().messages] == ['bmu.statue.wedged']


def test_deface_needs_a_sharp_tool():
    s = to_gallery()
    while 'glyph' not in s.state.traps['trap.bmu.statue'].found:
        act(s, 'action.bmu.search_gallery')
    for record in s._work.state.party.records.values():  # SYNTHETIC: only blunt gear.
        record.carried = [i for i in record.carried if not (
            i.id == 'thieves_tools' or i.id in devices.WEAPONS
            and devices.WEAPONS[i.id].damage_type in {'slashing', 'piercing'})]
        gear.normalize(record)
        for preset in record.equipped.weapon_sets:
            if preset.main_hand not in {i.id for i in record.carried} | {'torch'}:
                preset.main_hand = None
            if preset.off_hand not in {i.id for i in record.carried}:
                preset.off_hand = None
        gear.validate(record)
    assert 'bmu.choice.deface' not in labels(s)
    rejected(s, lambda: act(s, 'action.bmu.deface'), 'disarm_item_required')


# ------------------------------------------------------------------ strongbox

def to_study():
    s = to_gallery()
    while 'glyph' not in s.state.traps['trap.bmu.statue'].found:
        act(s, 'action.bmu.search_gallery')
    act(s, 'action.bmu.deface')
    go(s, STUDY)
    return s


def test_picking_an_armed_lock_triggers_the_needle_first_then_it_is_inert():
    s = to_study()
    assert {'bmu.choice.pick_lock', 'bmu.choice.force_box', 'bmu.choice.search_box'} <= set(labels(s))
    shade = s.state.party.units['shade']
    view = act(s, 'action.bmu.pick_lock', hero='shade')
    assert view.messages[0].id == 'bmu.box.needle_triggered'
    after = s.state.party.units['shade']
    assert after.hp < shade.hp
    assert s.state.traps['trap.bmu.needle'].status == 'inert'
    if 'poisoned' in after.conditions:
        assert after.timed_conditions['poisoned'] == 600
    box = s.state.containers['container.bmu.strongbox']
    if box.status == 'locked':
        assert [m.id for m in view.messages][1:] == ['bmu.box.pick_failed']
        before = s.state.party.units['shade'].hp
        while s.state.containers['container.bmu.strongbox'].status == 'locked':
            act(s, 'action.bmu.pick_lock', hero='shade')
        assert s.state.party.units['shade'].hp == before  # the inert needle never fires again


def test_found_needle_can_be_disarmed_and_contents_are_granted_once():
    s = to_study()
    for _ in range(20):
        act(s, 'action.bmu.search_box')
        if 'needle' in s.state.traps['trap.bmu.needle'].found:
            break
    assert [m.id for m in s.view().messages] == ['bmu.box.needle_found']
    assert 'bmu.choice.search_box' not in labels(s)
    while s.state.traps['trap.bmu.needle'].status == 'armed':
        act(s, 'action.bmu.disarm_needle', hero='shade')
    gold = s.state.party.currency_gp
    while s.state.containers['container.bmu.strongbox'].status == 'locked':
        act(s, 'action.bmu.pick_lock', hero='shade')
    assert [m.id for m in s.view().messages] == ['bmu.box.picked', 'bmu.box.contents']
    assert s.state.party.currency_gp == gold + 40
    stash = [i.id for r in s.state.party.records.values() for i in r.stash]
    assert stash.count('item.potion_healing') == 1
    assert s.state.containers['container.bmu.strongbox'].taken
    assert not {'bmu.choice.pick_lock', 'bmu.choice.force_box'} & set(labels(s))
    rejected(s, lambda: act(s, 'action.bmu.force_box'))


def test_disarm_failure_triggers_the_needle_on_that_hero():
    s = to_study()
    needle = 'trap.bmu.needle'
    act(s, 'action.bmu.search_box')
    assert s.state.traps[needle].found == ['needle']
    # SYNTHETIC rolls: seed the retained Random for two natural 1s on the tool check.
    s._work.rng.seed(316)
    before = hp(s)
    view = act(s, 'action.bmu.disarm_needle', hero='shade')
    assert view.messages[0].id == 'bmu.box.needle_triggered'
    assert s.state.traps[needle].status == 'inert'
    assert s.state.traps[needle].triggers == 1
    after = hp(s)
    assert after['shade'] < before['shade']
    assert {key for key in before if before[key] != after[key]} == {'shade'}


def test_lock_and_disarm_need_thieves_tools_and_a_selected_hero():
    s = to_study()
    rejected(s, lambda: act(s, 'action.bmu.pick_lock'), 'eligible_selected_hero_required')
    rejected(s, lambda: act(s, 'action.bmu.pick_lock', hero='ada'), 'lock_tool_required')


def test_dax_thieves_tools_add_one_to_the_check():
    s = to_study()
    state = s._work.state
    rng = random.Random(3)
    plain = devices._tool_check(state, random.Random(3), 'shade', 'sleight_of_hand', 'thieves_tools', 15)
    for stack in state.party.records['shade'].carried:
        if stack.id == 'thieves_tools':
            stack.quality = 'dax'  # SYNTHETIC: the same hero with Dax tools
    dax = devices._tool_check(state, rng, 'shade', 'sleight_of_hand', 'thieves_tools', 15)
    assert dax.d20 == plain.d20 and dax.total == plain.total + 1


def test_forcing_previews_noise_and_starts_the_pens_fight_in_the_study():
    s = to_study()
    choice = next(a for a in s.view().actions if a.label.id == 'bmu.choice.force_box')
    assert choice.confirmation.id == 'bmu.warning.force_box'
    rejected(s, lambda: act(s, 'action.bmu.force_box'), 'confirmation_required')
    before, rng = s.state, s.rng_state()
    act(s, 'action.bmu.force_box', confirmed=True)
    state = s.state
    assert state.mode == 'combat' and state.active_encounter == 'encounter.bmu.pens'
    assert state.location == STUDY and state.elapsed_rounds == before.elapsed_rounds + 100
    assert state.containers['container.bmu.strongbox'].opened_by == 'force'
    assert state.traps['trap.bmu.needle'].status == 'armed'  # forcing never triggers it
    game = s._work.game
    assert sorted(u.stat_block for u in game.units.values() if u.controller == 'ai') == ['ghoul', 'ghoul']
    # The precombat checkpoint precedes the forcing commit.
    checkpoint, saved_rng = s._work.checkpoint
    assert checkpoint.model_copy(update={'revision': before.revision}) == before
    assert saved_rng == rng
    win(s, 'encounter.bmu.pens')
    assert s.state.encounters['encounter.bmu.pens'] == 'combat' and s.state.location == STUDY
    assert 'reward.bmu.pens' in s.state.claimed_rewards


def test_forcing_after_the_pens_are_clear_is_quiet():
    s = to_study()
    s._work.state.encounters['encounter.bmu.pens'] = 'combat'  # SYNTHETIC: pens already cleared
    s._work.state.actor_outcomes.update({'actor.bmu.ghoul_1': 'dead', 'actor.bmu.ghoul_2': 'dead'})
    choice = next(a for a in s.view().actions if a.label.id == 'bmu.choice.force_box')
    assert choice.confirmation is None
    gold = s.state.party.currency_gp
    act(s, 'action.bmu.force_box')
    assert s.state.mode == 'explore' and s.state.party.currency_gp == gold + 40


def test_box_needs_light():
    s = to_study()
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    assert not {'bmu.choice.pick_lock', 'bmu.choice.force_box'} & set(labels(s))
    rejected(s, lambda: act(s, 'action.bmu.pick_lock', hero='shade'))


# ------------------------------------------------------------------ Dax shop

CONTRACT_PRICES = {'dagger': 3, 'mace': 6, 'spear': 2, 'shortsword': 12, 'scimitar': 30, 'longsword': 18,
                   'greatsword': 60, 'shortbow': 30, 'longbow': 60, 'leather': 12, 'studded_leather': 54,
                   'chain_shirt': 60, 'chain_mail': 90, 'shield': 12, 'thieves_tools': 30, 'healers_kit': 6,
                   'iron_spikes_10': 2, 'torches_5': 1}


def at_dax(seed=5):
    s = session(seed=seed)
    admitted(s)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.dax')
    return s


def test_shop_offers_the_contract_price_table_and_quality():
    s = at_dax()
    shop = s.view().shop
    offer_prices = {o.id: o.price_gp for o in shop.offers}
    for offer_id, expected_price in CONTRACT_PRICES.items():
        assert offer_prices.get(offer_id) == expected_price, f"{offer_id}: {offer_prices.get(offer_id)} != {expected_price}"
    quality = {o.id: o.quality for o in shop.offers}
    weapons = {'dagger', 'mace', 'spear', 'shortsword', 'scimitar', 'longsword', 'greatsword', 'shortbow', 'longbow'}
    assert {k for k, v in quality.items() if v == 'dax'} == weapons | {'thieves_tools'}
    names = {o.id: o.name for o in shop.offers}
    assert names['iron_spikes_10'] == 'Iron Spikes (bundle of 10)' and names['torches_5'] == 'Torches (pack of 5)'
    talk(s, 'actor.bmu.wenna')
    assert [p.id for p in s.view().paragraphs] == ['bmu.wenna.welcome']


def test_buying_a_dax_weapon_pays_and_adds_one_to_its_attacks():
    s = at_dax()
    gold = s.state.party.currency_gp
    base = s.state.party.units['ada'].attack_bonus
    s.buy('shop.bmu.dax', 'longsword', 'ada', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gold - 18
    stack = next(i for i in s.state.party.records['ada'].carried if i.id == 'longsword')
    assert stack.quality == 'dax'
    s.equip('ada', 'main_hand', 'longsword', expected_revision=s.state.revision)
    unit = s.state.party.units['ada']
    assert unit.attack_name == 'Longsword'
    # Longsword +STR +PB, plus exactly one for Dax quality (greatsword had the same base).
    assert unit.attack_bonus == base + 1


def test_bundles_and_weights():
    s = at_dax()
    record = s.state.party.records['ember']
    initial = devices.carried_weight(record)
    s.buy('shop.bmu.dax', 'iron_spikes_10', 'ember', expected_revision=s.state.revision)
    s.buy('shop.bmu.dax', 'torches_5', 'ember', expected_revision=s.state.revision)
    record = s.state.party.records['ember']
    assert devices.count(record, 'iron_spikes') == 10
    # 10 iron spikes = 5 lb (0.5 lb each) + 5 torches = 5 lb (1.0 lb each), matching SRD 5.2.1
    assert devices.carried_weight(record) == pytest.approx(initial + 10.0)
    assert devices.carried_weight(record) == pytest.approx(gear.weight(record))


def test_selling_pays_half_rounded_down_with_exclusions():
    s = at_dax()
    sales = {(r.hero, r.item): r for r in s.view().shop.sales}
    assert sales[('ada', 'shortbow')].price_gp == 12
    assert ('dawn', 'holy_symbol') not in sales and ('ada', 'spear') not in sales
    assert ('ada', 'greatsword') not in sales  # equipped
    gold = s.state.party.currency_gp
    s.sell('shop.bmu.dax', 'ada', 'shortbow', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gold + 12
    rejected(s, lambda: s.sell('shop.bmu.dax', 'ada', 'spear', expected_revision=s.state.revision), 'not_saleable')
    rejected(s, lambda: s.sell('shop.bmu.dax', 'ada', 'greatsword', expected_revision=s.state.revision),
             'item_equipped_or_missing')
    rejected(s, lambda: s.sell('shop.bmu.dax', 'dawn', 'holy_symbol', expected_revision=s.state.revision),
             'not_saleable')
    s.buy('shop.bmu.dax', 'dagger', 'ada', expected_revision=s.state.revision)
    gold = s.state.party.currency_gp
    s.sell('shop.bmu.dax', 'ada', 'dagger', quality='dax', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gold + 1  # Dax quality sells at the base rate


def test_shop_refusals_change_nothing():
    s = at_dax()
    rejected(s, lambda: s.buy('shop.bmu.dax', 'plate', 'ada', expected_revision=s.state.revision), 'not_in_stock')
    rejected(s, lambda: s.buy('shop.bmu.dax', 'dagger', 'ada', expected_revision=s.state.revision + 1),
             'stale_revision')
    for hero in s._work.state.party.records.values():  # SYNTHETIC: an empty purse
        hero.gold_gp = 0
    s._work.state.party.currency_gp = 0
    rejected(s, lambda: s.buy('shop.bmu.dax', 'dagger', 'ada', expected_revision=s.state.revision),
             'insufficient_gold')
    rejected(s, lambda: s.sell('shop.bmu.dax', 'ada', 'shortbow', expected_revision=s.state.revision,
                               quality='dax'), 'item_equipped_or_missing')
    go(s, 'loc.bm.harbor')
    rejected(s, lambda: s.buy('shop.bmu.dax', 'dagger', 'ada', expected_revision=s.state.revision), 'shop_not_here')


def test_transfer_keeps_dax_quality():
    s = at_dax()
    s.buy('shop.bmu.dax', 'dagger', 'ada', expected_revision=s.state.revision)
    s.transfer_gear('ada', 'shade', 'dagger', quality='dax', expected_revision=s.state.revision)
    assert devices.count(s.state.party.records['shade'], 'dagger', 'dax') == 1
    assert devices.count(s.state.party.records['ada'], 'dagger', 'dax') == 0
