"""BM13 revision development checks, not import/player acceptance.

Seeded/synthetic states are labelled. SRD 5.2 rules/SRD_CC_v5.2.pdf; NOTICE.
"""
import random
import pytest
from adventure import candidate_v3 as c3
from adventure.candidate_validation import CandidateError
from adventure.candidate_v3_validation import validate_candidate_v3
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.district import condition
from adventure.district_devices import shop_buys_item
from campaign_packages import package
from undercastle_support import act, admitted, go, light, quartet, talk, win
from undercastle_v3_support import district, session
from test_undercastle_routes import rejected

DOC = 'document.bmu.recommendation'


def test_letter_acquisition_portable_read_and_navigation():
    s = session()
    assert s.view().documents == []
    rejected(s, lambda: s.read_document(DOC, expected_revision=s.state.revision), 'document_unavailable')
    admitted(s)
    assert [d.id for d in s.view().documents] == [DOC]
    assert act(s, 'action.bmu.read_recommendation').document.id == 'bmu.document.recommendation'
    go(s, 'loc.bm.harbor')
    before = s.state
    assert s.read_document(DOC, expected_revision=before.revision).document.id == 'bmu.document.recommendation'
    assert s.state.elapsed_rounds == before.elapsed_rounds and s.state.party == before.party
    rejected(s, lambda: s.read_document(DOC, expected_revision=before.revision))


def test_introduction_is_seen_on_first_conversation_without_buying():
    s = session()
    admitted(s)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    before = s.state.party
    first = talk(s, 'actor.bm.mara')
    assert 'bmu.mara.potions' in [m.id for m in first.messages]
    intro = next(scene.greeting for scene in s.program.scenes if getattr(scene, 'greeting', None))
    assert s.state.flags[intro.seen_flag]
    assert s.state.party == before
    assert 'bmu.mara.potions' not in [m.id for m in talk(s, 'actor.bm.mara').messages]


def test_portable_document_and_greeting_survive_new_session(tmp_path):
    ir, catalog, bindings, _ = package()
    s = CampaignSession.create(CampaignStore(tmp_path), ir, quartet(), catalog=catalog,
                               bindings=bindings, districts=[district()], rng=random.Random(7))
    admitted(s)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    s.read_document(DOC, expected_revision=s.state.revision)
    restored = CampaignSession.resume(CampaignStore(tmp_path), s.instance_id, ir, catalog=catalog,
                                       bindings=bindings, districts=[district()])
    assert restored.state == s.state
    assert restored.view().document.id == 'bmu.document.recommendation'
    assert 'bmu.mara.potions' not in [m.id for m in talk(restored, 'actor.bm.mara').messages]


def study():
    s = session(5)
    admitted(s)
    go(s, 'loc.bmu.stair')
    go(s, 'loc.bmu.ossuary')
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')  # labelled synthetic fight settlement
    light(s)
    go(s, 'loc.bmu.gallery')
    for _ in range(30):
        act(s, 'action.bmu.search_gallery')
        if 'glyph' in s.state.traps['trap.bmu.statue'].found:
            break
    act(s, 'action.bmu.deface')
    # Searching stays legal after disarm, including additional discovery tiers.
    act(s, 'action.bmu.search_gallery')
    go(s, 'loc.bmu.study')
    return s


def test_optional_box_opening_never_requires_potion_capacity(monkeypatch):
    s = study()
    # Synthetic capacity constraint isolates opening from receiving contents.
    from adventure import district_devices as devices
    monkeypatch.setattr(devices, 'receiver', lambda *args: None)
    before = s.state.party.currency_gp
    act(s, 'action.bmu.force_box', confirmed=True)
    assert s.state.containers['container.bmu.strongbox'].status == 'open'
    assert s.state.party.currency_gp == before
    win(s, 'encounter.bmu.pens')
    box = s.view().containers[0]
    assert box.gp == 40 and box.items == ['potion_of_healing']
    s.collect_container(box.id, 'ada', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == before + 40
    assert s.view().containers == []
    rejected(s, lambda: s.collect_container(box.id, 'ada', expected_revision=s.state.revision))


def test_known_disarm_requires_light_and_failure_is_not_success_copy():
    s = study()
    # Synthetic discovered needle; darkness must still prevent disarm.
    s._work.state.traps['trap.bmu.needle'].found = ['needle']
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    rejected(s, lambda: act(s, 'action.bmu.disarm_needle', hero='shade'), 'light')
    pred = c3.TrapStatus(op='trap_status', trap='trap.bmu.needle', state='disarmed')
    for status, expected in [('armed', False), ('inert', False), ('disarmed', True)]:
        s._work.state.traps['trap.bmu.needle'].status = status
        assert condition(pred, s.state) is expected


def test_campaign_concession_covers_opening_encounter():
    s = session()
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act(s, 'action.bm.accept_survey')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.landing')
    act(s, 'action.bm.attack_scavengers', confirmed=True)
    # Synthetic all-zero party tests the concession policy, not fight balance.
    for hero in s.state.party.units:
        s._work.game.units[hero].hp = 0
    assert s.view().accept_defeat is not None
    rejected(s, lambda: s.accept_defeat(expected_revision=s.state.revision), 'confirmation')
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    assert s.state.mode == 'explore' and s.state.active_encounter is None


def test_stock_only_buyback_is_an_explicit_versioned_policy():
    shop = district().ir.shops[0]
    assert shop_buys_item(shop, 'longsword')
    assert not shop_buys_item(shop, 'plate')


@pytest.mark.parametrize('mutation', ['trap_ref', 'document_ref', 'paid_navigation', 'greeting_ref', 'greeting_writer', 'unknown'])
def test_v3_rejects_invalid_new_constructs(mutation):
    p = district()
    raw = p.ir.model_dump()
    read = next(a for a in raw['actions'] if a['id'] == 'action.bmu.read_recommendation')
    intro = next(s for s in raw['scenes'] if s['greeting'])
    if mutation == 'trap_ref':
        a = next(a for a in raw['actions'] if a['id'] == 'action.bmu.disarm_needle')
        a['resolution']['result']['messages'][0]['when']['trap'] = 'trap.missing'
    elif mutation == 'document_ref': read['navigation']['document'] = 'document.missing'
    elif mutation == 'paid_navigation': read['duration_rounds'] = 1
    elif mutation == 'greeting_ref': intro['greeting']['seen_flag'] = 'flag.missing'
    elif mutation == 'greeting_writer':
        raw['actions'][0]['resolution']['result']['effects'].append(dict(op='set_flag', flag='flag.bmu.potions_bought', value=True))
    else: raw['invented_operation'] = True
    with pytest.raises(ValueError):
        validate_candidate_v3(c3.Candidate.model_validate(raw), p.catalog)
