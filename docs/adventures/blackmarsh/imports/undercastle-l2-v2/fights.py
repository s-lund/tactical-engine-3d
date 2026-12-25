"""BM21 frozen real-fight, persistence and migration checks for one raw import.

Real seeded fights use only backend GameAction intents (BM20's naive driver:
attack the first target, approach, skip optional decisions). Because a raw
candidate may declare its combatants in another order, each fight check scans a
predeclared seed list for the first fight with the property under test and
asserts that one exists; the property is then checked exactly. Labelled
SYNTHETIC edits: entry XP (harness.promote) and the earlier drain in the
concession check. Oracle cases: BM-L2-23, BM-L2-26, BM-L2-32, BM-L2-33.
Rules: Monsters → Specter, Wight; Playing the Game → Hit Point Maximum of 0;
Resting → Short Rest, Long Rest; rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import json
import os
import subprocess
import sys

import pytest

import harness
from harness import (BASE, ROOT, admitted, campaign, castellan_reached, clear_hall, descend, go, light, pick,
                     resume_campaign, session, talk_if)
from adventure.campaign import join_districts
from adventure.campaign_store import CampaignStore
from campaign_manual_saves import ManualStore
from campaign_packages import primary_package, retired_undercastle_package, undercastle_package
import campaign_packages
from persist import get_store
from srd.drain import normal_hp_max, reduce_hp_max
from storage_records import RecordUnavailable
from test_bm17_upgrade import install, stored
from test_campaign_api import client  # noqa: F401 (isolated API fixture)
from test_district_combat_session import combat_action, drive
from test_session_runtime import Tab

SEEDS = (6, 5, 2, 1, 3, 4, 7, 8, 9, 10, 11, 12)
NORMAL = {'ada': 28, 'ember': 26, 'dawn': 24, 'shade': 24}


def reductions(state):
    return {key: (u.hp_max, u.hp_max_reduction) for key, u in state.party.units.items()}


def fight(s, until_down=False):
    """Drive the arena with backend intents; capture the combat log and the AI stat blocks."""
    from adventure import district_combat
    seen = {}
    original = district_combat.collect_aftermath

    class Down(Exception):
        pass

    def capture(ir, state, game):
        seen['log'] = [e.text for e in game.combat_log]
        return original(ir, state, game)

    def apply(action):
        combat_action(s, action)
        game = s._work.game
        if game is not None:
            seen['log'] = [e.text for e in game.combat_log]
            seen['blocks'] = {u.stat_block for u in game.units.values() if u.controller == 'ai'}
            if until_down and all(u.hp <= 0 for u in game.units.values() if u.controller == 'player'):
                raise Down

    district_combat.collect_aftermath = capture
    try:
        drive(s, apply)
    except Down:
        seen['down'] = True
    finally:
        district_combat.collect_aftermath = original
    return seen


def into_ring(s):
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.ring')
    pick(s, 'bmu2.choice.attack_ring', confirmed=True)
    return s


def won_ring_with_drain():
    for seed in SEEDS:
        s = into_ring(session(seed))
        seen = fight(s)
        if s.state.mode == 'explore' and s.state.encounters['encounter.bmu2.ring'] == 'combat' \
                and any(u.hp_max_reduction for u in s.state.party.units.values()):
            return s, seen
    pytest.fail(f'no won ring fight with a drain in seeds {SEEDS}')


def test_L2_22_L2_23_real_ring_fight_uses_exact_specters_and_drains_persist_until_a_long_rest():
    s, seen = won_ring_with_drain()
    assert seen['blocks'] == {'specter'}
    assert any('Life Drain' in t and 'Hit Point maximum drops' in t for t in seen['log'])
    assert not s.state.salvage.get('encounter.bmu2.ring')
    drained = {}
    for key, unit in s.state.party.units.items():
        record = s.state.party.records[key]
        assert (record.hp_max, record.hp_max_reduction) == (unit.hp_max, unit.hp_max_reduction)
        assert normal_hp_max(unit) == NORMAL[key] and unit.hp <= unit.hp_max
        if unit.hp_max_reduction and not unit.dead:
            drained[key] = (unit.hp_max, unit.hp_max_reduction)
    assert drained
    after = reductions(s.state)
    go(s, 'loc.bmu2.hall')  # Short Rest in the cleared hall
    s.rest('short', expected_revision=s.state.revision)
    s.finish_rest(expected_revision=s.state.revision)
    assert reductions(s.state) == after
    hero = next(iter(drained))
    healer = 'dawn' if not s.state.party.units['dawn'].dead else None
    if healer and s.state.party.units['dawn'].spell_slots_1 > 0 and s.state.party.units[hero].hp < s.state.party.units[hero].hp_max:
        s.heal('dawn', 'cure_wounds', hero, expected_revision=s.state.revision)
    assert s.state.party.units[hero].hp <= drained[hero][0]
    assert reductions(s.state) == after
    harness.back_to_gate(s)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    s.rest('long', expected_revision=s.state.revision)
    for key in drained:
        unit = s.state.party.units[key]
        assert unit.hp_max_reduction == 0 and unit.hp_max == NORMAL[key]


def test_L2_23_real_drain_survives_store_resume_and_a_true_restart(tmp_path):
    for seed in SEEDS:
        root = tmp_path / str(seed)
        store = CampaignStore(root)
        s = into_ring(campaign(store, seed=seed))
        drive(s)
        if s.state.mode == 'explore' and any(u.hp_max_reduction for u in s.state.party.units.values()):
            break
    else:
        pytest.fail(f'no stored ring fight with a drain in seeds {SEEDS}')
    after = reductions(s.state)
    record = store.get(s.instance_id)
    assert {k: (r.hp_max, r.hp_max_reduction) for k, r in record.snapshot.state.party.records.items()} == after
    assert reductions(resume_campaign(store, s.instance_id).state) == after
    script = (
        'import json, sys\n'
        'from pathlib import Path\n'
        f'sys.path.insert(0, {str(BASE)!r})\n'
        'import harness\n'
        'from adventure.campaign_store import CampaignStore\n'
        'root, identity = sys.argv[1:]\n'
        's = harness.resume_campaign(CampaignStore(Path(root)), identity)\n'
        'print(json.dumps({k: [u.hp_max, u.hp_max_reduction] for k, u in s.state.party.units.items()}))\n')
    env = dict(os.environ, BM21_RUN=str(harness.RUN))
    result = subprocess.run([sys.executable, '-c', script, str(root), s.instance_id], env=env,
                            cwd=ROOT / 'engine-backend', capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stderr
    assert {k: tuple(v) for k, v in json.loads(result.stdout.strip().splitlines()[-1]).items()} == after


def test_L2_26_L2_32_real_castellan_defeat_uses_the_wight_and_is_conceded_exactly():
    for seed in SEEDS:
        s = session(seed)
        admitted(s)
        descend(s)
        clear_hall(s)
        light(s)
        castellan_reached(s)
        talk_if(s, 'actor.bmu2.thale')
        before, rng = s.state, s.rng_state()
        pick(s, 'bmu2.choice.attack_castellan', confirmed=True)
        seen = fight(s, until_down=True)
        log = seen.get('log', [])
        if seen.get('down') and any('with Necrotic Sword' in t for t in log) \
                and any('Constitution save against Life Drain' in t for t in log):
            break
    else:
        pytest.fail(f'no castellan defeat showing Sword and Life Drain in seeds {SEEDS}')
    assert 'wight' in seen['blocks'] and {'ghoul', 'zombie'} <= seen['blocks']
    offer = s.view().accept_defeat
    assert offer is not None and offer.label.id == 'bmu.choice.accept_defeat'
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    keep = {'revision': 0, 'messages': []}
    assert s.state.model_copy(update=keep) == before.model_copy(update=keep) and s.rng_state() == rng


def test_L2_32_accept_defeat_restores_earlier_drains_with_the_checkpoint():
    """SYNTHETIC earlier drain (labelled), then a real seeded ring defeat."""
    for seed in SEEDS:
        s = session(seed)
        admitted(s)
        descend(s)
        clear_hall(s)
        light(s)
        unit, record = s._work.state.party.units['ada'], s._work.state.party.records['ada']
        reduce_hp_max(unit, 6)
        record.hp, record.hp_max, record.hp_max_reduction = unit.hp, unit.hp_max, unit.hp_max_reduction
        go(s, 'loc.bmu2.ring')
        before = s.state
        pick(s, 'bmu2.choice.attack_ring', confirmed=True)
        if fight(s, until_down=True).get('down'):
            break
    else:
        pytest.fail(f'no ring defeat in seeds {SEEDS}')
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    ada = s.state.party.units['ada']
    assert (ada.hp_max, ada.hp_max_reduction) == (22, 6)
    assert s.state.party.units == before.party.units


L2_MARKER = 'join-district-v1:blackmarsh_undercastle_l2@1'


def test_L2_33_level_two_cannot_join_a_campaign_still_on_undercastle_two(tmp_path):
    record_id = install(tmp_path, 'study_stranded')  # genuine BM15 row pinned to @2
    before = stored(tmp_path, record_id)
    with pytest.raises(RecordUnavailable, match='district_join_refused'):
        join_districts(CampaignStore(tmp_path), record_id, primary_package(), [harness.candidate()],
                       readable=[retired_undercastle_package()])
    assert stored(tmp_path, record_id) == before


def test_L2_33_resume_upgrades_to_three_then_joins_the_import_and_manual_saves_keep_all_pins(client, monkeypatch):
    monkeypatch.setattr(campaign_packages, 'registered_districts',
                        lambda: [undercastle_package(), harness.candidate()])
    root = get_store().root
    record_id = install(root, 'study_stranded')
    tab = Tab(client)
    response = tab.post(f'/campaigns/{record_id}/resume', {})
    assert response.status_code == 200, response.text
    view = response.json()
    record = CampaignStore(root).get(view['id'])
    assert [(p.id, p.version) for p in record.packages] == [
        ('blackmarsh_opening', 1), ('blackmarsh_undercastle', 3), ('blackmarsh_undercastle_l2', 1)]
    upgrade = record.migrations.index('upgrade-district-v1:blackmarsh_undercastle@2->3')
    assert record.migrations.index(L2_MARKER) > upgrade
    state = record.snapshot.state
    assert state.quests['quest.bmu2.chart'] == 'unavailable' and state.traps['trap.bmu2.darts'].status == 'armed'
    response = tab.post(f"/campaigns/{view['id']}/saves", {'name': 'Three packages', 'revision': view['revision']})
    assert response.status_code == 200, response.text
    save = ManualStore(root).get(response.json()['id'])
    assert [p.id for p in save.origin.packages] == [
        'blackmarsh_opening', 'blackmarsh_undercastle', 'blackmarsh_undercastle_l2']
    loaded = tab.post(f"/campaign-saves/{save.summary.id}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch = CampaignStore(root).get(loaded.json()['id'])
    assert branch.id != record.id and branch.packages == record.packages
