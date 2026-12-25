"""Tests for Botanical Dwellings polish: supplemental presentation art & Temple diamond supply.

Revivify p159 / Dead p180, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

import pytest

import campaign_packages
import gear
from adventure import district_devices as devices
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.district_presentation import build_maps, build_scene
from campaign_packages import package
from campaign_player import PlayerCampaignSession
from models import CharacterDraft, ItemStack
from persist import get_store
from srd.character import finalize_character
from test_campaign_api import client, current, intent, party, start  # noqa: F401
from test_session_runtime import Tab
from test_undercastle_api import do, go, talk


FORK_UNREPAIRED = '/assets/scenes/blackmarsh_botanical/path_fork-v1.png'
FORK_REPAIRED = '/assets/scenes/blackmarsh_botanical/path_fork-repaired-v1.png'
EAST_WALK = '/assets/scenes/blackmarsh_botanical/east_walk-v1.png'
ANNEX_ART = '/assets/scenes/blackmarsh_botanical/reserve_annex-v1.png'
APRON_UNREPAIRED = '/assets/scenes/blackmarsh_botanical/apron_fork-v1.png'
APRON_REPAIRED = '/assets/scenes/blackmarsh_botanical/apron_fork-repaired-v1.png'


def _dwellings_map(view):
    return next((row for row in view['maps'] if row['id'] == 'map.bmb.dwellings'), None)


def _node(view, location_id):
    site_map = _dwellings_map(view)
    if site_map is None:
        return None
    return next((node for node in site_map['nodes'] if node['id'] == location_id), None)


def _temple_diamond_services(view):
    return [row for row in view['services'] if row.get('category') == 'temple_supply']


def _tab_session(tab):
    import main
    from session_runtime import SessionMiddleware
    node = main.app.middleware_stack
    while node is not None:
        if isinstance(node, SessionMiddleware):
            return node.sessions[tab.session_id].campaign_session
        node = getattr(node, 'app', None)
    raise AssertionError('SessionMiddleware not found')


def _give_gold(session, amount):
    def mutate(work):
        first = sorted(work.state.party.records)[0]
        devices.receive(work.state, first, amount)
    session._transaction(session.state.revision, mutate)


def _set_level_five_life_cleric(session):
    from adventure.progression import apply_class_level
    from srd.spell_access import grant_selection, recommended

    def mutate(work):
        subclasses = {
            'fighter': 'champion',
            'cleric': 'life_domain',
            'sorcerer': 'draconic_sorcery',
            'rogue': 'thief',
        }
        for key, unit in work.state.party.units.items():
            unit.subclass = subclasses.get(unit.class_kit, unit.subclass)
            apply_class_level(unit, 5)
            rec = work.state.party.records[key]
            rec.class_level, rec.subclass, rec.xp = 5, unit.subclass, 6525
            rec.hp, rec.hp_max = unit.hp, unit.hp_max
            if unit.class_kit == 'cleric':
                unit.spell_selection = recommended('cleric', 5, divine_order=unit.divine_order)
                grant_selection(unit)
                assert 'revivify' in unit.granted_abilities
    session._transaction(session.state.revision, mutate)


def test_botanical_supplemental_art_fork_repaired_east_walk_and_annex_disclosure(client):
    tab = Tab(client)
    start(tab)
    go(tab, 'loc.bmu.gate')
    talk(tab, 'actor.bmu.ilvaren')
    do(tab, 'action.bmb.survey.accept')

    apron = go(tab, 'loc.bmb.apron')
    assert apron['scene']['background_url'] == APRON_UNREPAIRED
    assert _node(apron, 'loc.bmb.apron')['image_url'] == APRON_UNREPAIRED
    assert _node(apron, 'loc.bmb.fork') is None
    assert _node(apron, 'loc.bmb.east_walk') is None
    assert _node(apron, 'loc.bmb.annex') is None

    fork = go(tab, 'loc.bmb.fork')
    assert fork['scene']['background_url'] == FORK_UNREPAIRED
    assert _node(fork, 'loc.bmb.fork')['image_url'] == FORK_UNREPAIRED

    east = go(tab, 'loc.bmb.east_walk')
    assert east['scene']['background_url'] == EAST_WALK
    assert _node(east, 'loc.bmb.east_walk')['image_url'] == EAST_WALK
    assert _node(east, 'loc.bmb.annex') is None

    # Surveying the detour does NOT turn the span repaired in either Apron or Fork art.
    do(tab, 'action.bmb.detour.survey.east_walk.first')
    back_fork = go(tab, 'loc.bmb.fork')
    assert back_fork['scene']['background_url'] == FORK_UNREPAIRED
    assert _node(back_fork, 'loc.bmb.fork')['image_url'] == FORK_UNREPAIRED
    assert _node(back_fork, 'loc.bmb.apron')['image_url'] == APRON_UNREPAIRED

    # Repairing span.bmb.west through the real player actions flips BOTH Fork and Apron
    # to their distinct repaired paintings. Use the Cleric (who holds a blunt mace).
    session = _tab_session(tab)
    cleric_id = next(row['record']['id'] for row in back_fork['party'] if row['record']['class_id'] == 'cleric')

    def stock_engineering_gear(work):
        carried = work.state.party.records[cleric_id].carried
        carried.append(ItemStack(id='rope', name='Rope', qty=1))
        carried.append(ItemStack(id='iron_spikes', name='Iron Spikes', qty=20))

    session._transaction(session.state.revision, stock_engineering_gear)
    repaired_view = current(tab)
    for _ in range(25):
        if repaired_view['scene']['background_url'] == FORK_REPAIRED:
            break
        pending = repaired_view['view'].get('pending_check')
        if pending is not None:
            repaired_view = intent(tab, {'type': 'check_decision', 'decision_id': pending['id'], 'option': 'skip'})
            continue
        action_ids = {row['id'] for row in repaired_view['view']['actions']}
        if 'action.bmb.span.repair.fork.after_access' in action_ids:
            repaired_view = do(tab, 'action.bmb.span.repair.fork.after_access', hero=cleric_id)
        elif 'action.bmb.span.prepare.fork' in action_ids:
            repaired_view = do(tab, 'action.bmb.span.prepare.fork', hero=cleric_id)
        else:
            break
    assert repaired_view['scene']['background_url'] == FORK_REPAIRED
    assert _node(repaired_view, 'loc.bmb.fork')['image_url'] == FORK_REPAIRED
    assert _node(repaired_view, 'loc.bmb.apron')['image_url'] == APRON_REPAIRED
    assert _node(repaired_view, 'loc.bmb.east_walk')['image_url'] == EAST_WALK
    assert _node(repaired_view, 'loc.bmb.annex') is None

    # Revealing loc.bmb.annex binds asset.bmb.background.annex on the map node without premature leak.
    def reveal_annex(work):
        work.state.known_locations.add('loc.bmb.annex')

    session._transaction(session.state.revision, reveal_annex)
    revealed_view = current(tab)
    assert _node(revealed_view, 'loc.bmb.annex')['image_url'] == ANNEX_ART


def test_diamond_weight_display_name_and_non_resale():
    assert gear.WEIGHTS['diamond_300gp'] == 0
    assert devices.unit_weight('diamond_300gp') == 0
    assert gear.name('diamond_300gp') == 'Diamond (300 gp)'
    assert devices.sale_price('diamond_300gp') is None


def test_temple_diamond_supply_location_gating_refusals_cas_and_transfer(client, monkeypatch):
    tab = Tab(client)
    harbor = start(tab)
    assert _temple_diamond_services(harbor) == []
    first_hero = harbor['eligible_heroes'][0]['id']

    # Refused outside Temple of Thor without mutating state.
    intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': first_hero}, status=400)
    assert current(tab)['revision'] == harbor['revision']

    # At Temple of Thor: visible, disabled when gold < 300 gp.
    temple = go(tab, 'loc.bm.temple')
    rows = _temple_diamond_services(temple)
    assert len(rows) == len(temple['eligible_heroes'])
    assert all(not row['enabled'] for row in rows)
    assert all('Requires 300 gp' in (row['reason'] or '') for row in rows)
    intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': first_hero}, status=400)
    assert current(tab)['revision'] == temple['revision']

    # Fund the party and verify CAS failure rolls back cleanly.
    session = _tab_session(tab)
    _give_gold(session, 350)
    funded = current(tab)
    cleric_id = next(row['record']['id'] for row in funded['party'] if row['record']['class_id'] == 'cleric')
    fighter_id = next(row['record']['id'] for row in funded['party'] if row['record']['class_id'] == 'fighter')
    assert all(row['enabled'] for row in _temple_diamond_services(funded))
    gp_before = funded['view']['currency_gp']

    original_put = session._store.put

    def fail_cas(*args, **kwargs):
        raise CampaignConflict('Simulated CAS conflict')

    monkeypatch.setattr(session._store, 'put', fail_cas)
    intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': cleric_id}, status=409)
    monkeypatch.setattr(session._store, 'put', original_put)
    after_cas = current(tab)
    assert after_cas['view']['currency_gp'] == gp_before
    assert not any(i['id'] == 'diamond_300gp' for eq in after_cas['equipment'] for i in eq['carried'])

    # Overencumbered hero is refused cleanly while non-overencumbered hero remains enabled.
    def overload_fighter(work):
        work.state.party.records[fighter_id].carried.append(
            ItemStack(id='chain_mail', name='Chain Mail', qty=10)
        )

    session._transaction(session.state.revision, overload_fighter)
    loaded_view = current(tab)
    fighter_row = next(r for r in _temple_diamond_services(loaded_view) if r['intent']['hero'] == fighter_id)
    cleric_row = next(r for r in _temple_diamond_services(loaded_view) if r['intent']['hero'] == cleric_id)
    assert not fighter_row['enabled'] and 'cannot carry' in (fighter_row['reason'] or '')
    assert cleric_row['enabled']
    intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': fighter_id}, status=400)

    # Valid purchase for Cleric deducts 300 gp, adds personal Diamond (300 gp), and announces confirmation.
    bought = intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': cleric_id})
    assert bought['view']['currency_gp'] == gp_before - 300
    cleric_eq = next(eq for eq in bought['equipment'] if eq['id'] == cleric_id)
    diamond = next(item for item in cleric_eq['carried'] if item['id'] == 'diamond_300gp')
    assert diamond['qty'] == 1 and diamond['weight'] == 0 and diamond['name'] == 'Diamond (300 gp)'
    assert any('300 gp diamond for Revivify' in msg['text'] for msg in bought['view']['messages'])

    # Cannot sell diamond at Wenna Dax.
    go(tab, 'loc.bm.harbor')
    dax = go(tab, 'loc.bmu.dax')
    assert not any(sale['item'] == 'diamond_300gp' for sale in dax['view']['shop']['sales'])
    intent(tab, {'type': 'sell', 'shop': 'shop.bmu.dax', 'hero': cleric_id, 'item': 'diamond_300gp'}, status=400)

    # Can transfer diamond between heroes via Equipment transfer.
    rogue_id = next(row['record']['id'] for row in bought['party'] if row['record']['class_id'] == 'rogue')
    transferred = intent(tab, {'type': 'transfer_gear', 'sender': cleric_id, 'recipient': rogue_id, 'item': 'diamond_300gp'})
    rogue_eq = next(eq for eq in transferred['equipment'] if eq['id'] == rogue_id)
    assert any(item['id'] == 'diamond_300gp' and item['qty'] == 1 for item in rogue_eq['carried'])
    cleric_eq_after = next(eq for eq in transferred['equipment'] if eq['id'] == cleric_id)
    assert not any(item['id'] == 'diamond_300gp' for item in cleric_eq_after['carried'])


def test_buy_diamond_at_temple_carry_into_0814_cast_revivify_and_persist_across_reload(client):
    tab = Tab(client)
    start(tab)
    session = _tab_session(tab)
    _set_level_five_life_cleric(session)
    _give_gold(session, 400)

    # Buy diamond at Temple of Thor for the L5 Life Cleric.
    temple = go(tab, 'loc.bm.temple')
    cleric_id = next(row['record']['id'] for row in temple['party'] if row['record']['class_id'] == 'cleric')
    sorcerer_id = next(row['record']['id'] for row in temple['party'] if row['record']['class_id'] == 'sorcerer')
    bought = intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': cleric_id})
    gp_after_buy = bought['view']['currency_gp']

    # Travel into 0814 Botanical Dwellings (Gate -> Apron -> Herbarium, a measured quiet scene
    # where Sorcerer stands within 5 ft touch reach of the Life Cleric).
    go(tab, 'loc.bm.harbor')
    go(tab, 'loc.bmu.gate')
    talk(tab, 'actor.bmu.ilvaren')
    do(tab, 'action.bmb.survey.accept')
    go(tab, 'loc.bmb.apron')
    go(tab, 'loc.bmb.fork')
    go(tab, 'loc.bmb.herbarium')

    # Record a native death of the adjacent Sorcerer via the Herbarium's quiet geometry owner.
    from game_botanical_quiet import current_quiet_geometry_owner
    from srd.dice import Dice

    def kill_sorcerer(work):
        game = current_quiet_geometry_owner(work, session.program).game
        target = game.units[sorcerer_id]
        game._hurt(target, target.hp + target.hp_max, Dice(work.rng), damage_type='force')
        record = work.state.party.records[sorcerer_id]
        record.hp, record.hp_max = target.hp, target.hp_max
        assert game._body_witness(target) is not None

    session._transaction(session.state.revision, kill_sorcerer)
    fallen = current(tab)
    revive_service = next(
        row for row in fallen['services']
        if row['intent']['type'] == 'revivify'
        and row['intent']['hero'] == cleric_id
        and row['intent']['target'] == sorcerer_id
    )
    assert revive_service['enabled'], revive_service['reason']

    # Offer and Accept Revivify through public HTTP intents.
    offered = intent(tab, revive_service['intent'])
    accept_service = next(row for row in offered['services'] if row['id'] == 'revivify:accept')
    revived = intent(tab, accept_service['intent'])

    sorcerer_after = next(row for row in revived['party'] if row['record']['id'] == sorcerer_id)
    cleric_after = next(row for row in revived['party'] if row['record']['id'] == cleric_id)
    assert sorcerer_after['unit']['hp'] == 1 and not sorcerer_after['unit']['dead']
    assert cleric_after['unit']['spell_slots_3'] == cleric_after['unit']['spell_slots_3_max'] - 1
    assert not any(
        item['id'] == 'diamond_300gp'
        for eq in revived['equipment'] if eq['id'] == cleric_id
        for item in eq['carried']
    )

    # Save manual checkpoint + reload from fresh disk CampaignStore (true restart equivalent).
    saved_manual = tab.post(f"/campaigns/{revived['id']}/saves", {'name': 'Post-Revivify 0814', 'revision': revived['revision']})
    assert saved_manual.status_code == 200, saved_manual.text

    ir, catalog, bindings, _ = package()
    resumed = PlayerCampaignSession.resume(
        CampaignStore(get_store().root),
        revived['id'],
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    assert resumed.state.party.currency_gp == gp_after_buy
    assert resumed.state.party.units[sorcerer_id].hp == 1 and not resumed.state.party.units[sorcerer_id].dead
    assert resumed.state.party.units[cleric_id].spell_slots_3 == cleric_after['unit']['spell_slots_3']
    assert not any(item.id == 'diamond_300gp' for item in resumed.state.party.records[cleric_id].carried)

    # Load manual save into separate branch and verify identical persisted outcome.
    loaded_res = tab.post(f"/campaign-saves/{saved_manual.json()['id']}/load", {})
    assert loaded_res.status_code == 200, loaded_res.text
    loaded = loaded_res.json()
    assert loaded['id'] != revived['id']
    assert loaded['view']['currency_gp'] == gp_after_buy
    assert next(r for r in loaded['party'] if r['record']['id'] == sorcerer_id)['unit']['hp'] == 1
    assert not any(
        item['id'] == 'diamond_300gp'
        for eq in loaded['equipment'] if eq['id'] == cleric_id
        for item in eq['carried']
    )


def test_non_measured_post_combat_same_cell_quiet_revivify(client):
    """Regression: after non-measured combat aftermath (durable_copy resets positions to 0,0,0),
    quiet Revivify at locations without scene_positions must not falsely fail los.has_los(0,0 -> 0,0)."""
    from adventure import district_services as services
    from models import Vec3
    from srd.dice import Dice

    tab = Tab(client)
    start(tab)
    session = _tab_session(tab)
    _set_level_five_life_cleric(session)
    _give_gold(session, 400)

    temple = go(tab, 'loc.bm.temple')
    cleric_id = next(row['record']['id'] for row in temple['party'] if row['record']['class_id'] == 'cleric')
    rogue_id = next(row['record']['id'] for row in temple['party'] if row['record']['class_id'] == 'rogue')
    intent(tab, {'type': 'temple_supply', 'item': 'diamond_300gp', 'hero': cleric_id})

    # Simulate non-measured combat aftermath: all party units rest at Vec3(0, 0, 0) via durable_copy
    # with a fresh native death on the Rogue.
    def kill_rogue_same_cell(work):
        for unit in work.state.party.units.values():
            unit.position = Vec3(x=0, y=0, z=0)
        game = services._simulation(work.state, work.rng)
        target = game.units[rogue_id]
        game._hurt(target, target.hp + target.hp_max, Dice(work.rng), damage_type='force')
        work.state.party.records[rogue_id].hp = target.hp

    session._transaction(session.state.revision, kill_rogue_same_cell)
    fallen = current(tab)
    revive_service = next(
        row for row in fallen['services']
        if row['intent']['type'] == 'revivify'
        and row['intent']['hero'] == cleric_id
        and row['intent']['target'] == rogue_id
    )
    assert revive_service['enabled'], revive_service['reason']

    offered = intent(tab, revive_service['intent'])
    accept_service = next(row for row in offered['services'] if row['id'] == 'revivify:accept')
    revived = intent(tab, accept_service['intent'])

    rogue_after = next(row for row in revived['party'] if row['record']['id'] == rogue_id)
    cleric_after = next(row for row in revived['party'] if row['record']['id'] == cleric_id)
    assert rogue_after['unit']['hp'] == 1 and not rogue_after['unit']['dead']
    assert cleric_after['unit']['spell_slots_3'] == cleric_after['unit']['spell_slots_3_max'] - 1
    assert not any(
        item['id'] == 'diamond_300gp'
        for eq in revived['equipment'] if eq['id'] == cleric_id
        for item in eq['carried']
    )
