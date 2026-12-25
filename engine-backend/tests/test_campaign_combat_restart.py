"""TKT-130: interrupted combat compared with a control fight that was never interrupted.

For each combat owner (district and regional) one process launches a fight with a fixed
seed and plays on to a real victory, copying its data folder on the way: the control.
Separate processes then continue the copies, dying at the moments that matter: an animation
waiting to finish, a slot just spent, a commit that never landed, a commit nobody heard
about, and the settlement that pays the reward. Contract: docs/live-combat-checkpoints.md.

Everything lives under pytest's temporary folders. Recorded bundles are copied, never opened.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
from itertools import count
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import pytest

import campaign_manual_saves as manual
from campaign_live_checkpoint import LIVE_RECOVERY_UNAVAILABLE, REASONS
from combat_restart_worker import DIED

TESTS = Path(__file__).resolve().parent
BUNDLES = TESTS / 'fixtures' / 'live_combat'
HISTORICAL = TESTS / 'fixtures' / 'restructuring'
KINDS = ('district', 'regional')
FALLBACKS = ('off', 'damaged', 'other_build')
_serial = count()


def process(root, *commands, code=0):
    """Run one worker process to its end (or its scheduled death) and return what it saw."""
    scratch = Path(root).parent
    name = f'{Path(root).name}-{next(_serial)}'
    script, result = scratch / f'{name}.commands.json', scratch / f'{name}.result.json'
    script.write_text(json.dumps(commands), encoding='utf-8')
    done = subprocess.run(
        [sys.executable, str(TESTS / 'combat_restart_worker.py'), str(root), str(script), str(result)],
        cwd=TESTS.parent, capture_output=True, text=True, timeout=300,
        env={**os.environ, 'ENGINE_DATA_DIR': str(root), 'PYTHONHASHSEED': '714'})
    assert done.returncode == code, done.stderr[-4000:]
    return json.loads(result.read_text(encoding='utf-8'))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def slot_total(state):
    return sum(sum(row) for row in state['facts']['slots'].values())


def control(root, kind):
    """Launch and play to the end in one process, copying the folder at three moments."""
    mid_save = [['save', {'name': 'Mid-fight'}]] if kind == 'district' else []
    seen = process(
        root / 'control', ['seed', {'kind': kind}], ['copy', {'to': str(root / 'launch')}],
        ['play', {'until': 'spent'}], *mid_save, ['copy', {'to': str(root / 'spent')}],
        ['play', {'until': 'won'}], ['copy', {'to': str(root / 'won')}], ['play', {}])
    seeded, opening = seen[0], seen[2]
    states = [seeded['state'], *opening, *seen[-3], *seen[-1]]  # states[n]: after n accepted actions.
    for case in FALLBACKS:
        shutil.copytree(root / 'spent', root / case)
    return {'kind': kind, 'root': root, 'cid': seeded['cid'], 'before': seeded['before'], 'states': states,
            'save': seeded['save'], 'mid_save': seen[3] if mid_save else None,
            'moving': next(i for i, row in enumerate(states) if row['facts']['playback'] == 'move'),
            'cast': len(opening), 'end': len(states) - 1}


def from_launch(run):
    """Die with an animation waiting, then again after switching autosave off and on."""
    root, cid, moving = run['root'] / 'launch', run['cid'], run['moving']
    opening = process(root, ['resume', {'cid': cid}], ['play', {'steps': moving}])
    left = opening[1][-1]
    animation = process(
        root, ['resume', {'cid': cid}], ['resume', {'cid': cid}],
        ['stale_ack', {'epoch': left['epoch'], 'playback_id': left['playback_id']}],
        ['repeat_ack', {}], ['toggle', {'enabled': False}], ['rows', {'cid': cid}],
        ['toggle', {'enabled': True}], ['play', {'until': 'spent'}])
    return {'opening': opening, 'animation': animation,
            'reopened': process(root, ['resume', {'cid': cid}], ['play', {'steps': 2}])}


def from_spent(run):
    """Die inside the commit that follows the first spent slot, on either side of it."""
    root, cid = run['root'] / 'spent', run['cid']
    return {
        'spent': process(root, ['resume', {'cid': cid}], ['fail_write', {}], ['die', {'when': 'before'}], code=DIED),
        'unwritten': process(root, ['resume', {'cid': cid}], ['die', {'when': 'after'}], code=DIED),
        'unheard': process(root, ['resume', {'cid': cid}], ['play', {'steps': 2}])}


def from_won(run):
    """Die inside the settlement that pays the reward, on either side of its commit."""
    root, cid = run['root'] / 'won', run['cid']
    ask, resume = ['rows', {'cid': cid}], ['resume', {'cid': cid}]
    reopen = ['resume', {'cid': cid, 'how': 'default'}]
    won = process(root, ask, resume, ['die', {'when': 'before'}], code=DIED)
    unsettled = process(root, ask, resume, ['die', {'when': 'after'}], code=DIED)
    # The choice the player was offered before the fight ended.
    option = unsettled[0]['options']['live_checkpoint']
    return {'won': won, 'unsettled': unsettled, 'settled': process(
        root, ask, ['resume', {'cid': cid, 'option': option, 'status': 409}], reopen, reopen)}


def fallback(run, case):
    """Restart with autosave off, a damaged live save, or another engine build.

    Refuse the live save, load the manual saves beside it, then use the fallback.
    """
    root, cid = run['root'] / case, run['cid']
    with closing(sqlite3.connect(root / 'campaigns.sqlite3')) as connection:
        revision, checkpoint = connection.execute(
            'SELECT revision, checkpoint_id FROM campaign_live_checkpoints').fetchone()
        if case == 'damaged':
            connection.execute('UPDATE campaign_live_checkpoints SET payload=substr(payload, 1, 40)')
            connection.commit()
    if case == 'off':
        process(root, ['toggle', {'enabled': False, 'cid': cid}])
    loads = [['load', {'save_id': run['save']}]]
    if run['mid_save'] and case == 'other_build':
        loads += [['load', {'save_id': run['mid_save'], 'status': 400}]]
    elif run['mid_save']:
        loads += [['load', {'save_id': run['mid_save']}], ['play', {'steps': 2}]]
    how = 'default' if case == 'off' and run['kind'] == 'regional' else 'precombat'
    build = [['other_build', {}]] if case == 'other_build' else []
    return {case: process(
        root, *build, ['rows', {'cid': cid}], ['source', {'cid': cid}],
        ['resume', {'cid': cid, 'option': {'revision': revision, 'checkpoint_id': checkpoint}, 'status': 409}],
        *loads, ['source', {'cid': cid}], ['resume', {'cid': cid, 'how': how}])[len(build):]}


@pytest.fixture(scope='module')
def runs(tmp_path_factory):
    """Both controls, then their independent branches.

    A new process needs many seconds to load the adventure before it can replay anything,
    so branches run side by side; one branch is always a strict sequence of processes.
    Folders are made before any thread starts: `tmp_path_factory` is not thread-safe.
    """
    roots = [tmp_path_factory.mktemp(kind) for kind in KINDS]
    with ThreadPoolExecutor(8) as pool:
        ready = list(pool.map(control, roots, KINDS))
        jobs = [(run, pool.submit(branch, run)) for run in ready for branch in (from_launch, from_spent, from_won)]
        jobs += [(run, pool.submit(fallback, run, case)) for case in FALLBACKS for run in ready]
        for run in ready:
            run['chain'] = {}
        for run, job in jobs:
            run['chain'].update(job.result())
    return dict(zip(KINDS, ready))


@pytest.fixture(params=KINDS)
def run(runs, request):
    return runs[request.param]


def same(actual, expected):
    """Compare with the readable numbers first, then every observable field."""
    assert actual['facts'] == expected['facts']
    assert actual['full'] == expected['full']


def follows(trace, states):
    assert [row['action'] for row in trace] == [row['action'] for row in states]
    for actual, expected in zip(trace, states):
        same(actual, expected)


def test_control_fight_spends_a_slot_deals_damage_and_is_rewarded(run):
    states = run['states']
    assert slot_total(states[run['cast']]) == slot_total(states[0]) - 1
    hurt = [row for row in states[:-1] if row['facts']['hp'] != states[0]['facts']['hp']]
    assert hurt and states[-1]['full']['combat'] is None
    assert all(after > before for after, before in zip(states[-1]['facts']['xp'], states[0]['facts']['xp']))
    # The restart points below really are distinct moments of the fight.
    assert 0 < run['moving'] < run['cast'] - 1 and run['cast'] + 2 < run['end']


def test_a_new_process_resumes_the_same_fight_and_plays_the_same_turns(run):
    states, seen = run['states'], run['chain']
    same(seen['opening'][0], states[0])
    follows(seen['opening'][1], states[1:run['moving'] + 1])
    follows(seen['animation'][7], states[run['moving'] + 2:run['cast'] + 1])
    same(seen['reopened'][0], states[run['cast']])  # A fight resumed three times over.
    follows(seen['reopened'][1], states[run['cast'] + 1:run['cast'] + 3])


def test_a_waiting_animation_is_acknowledged_once(run):
    states, seen = run['states'], run['chain']['animation']
    waiting = states[run['moving']]
    assert waiting['facts']['playback'] == 'move'
    same(seen[0], waiting)
    same(seen[1], waiting)  # Recovering again changes nothing.
    assert len({run['chain']['opening'][1][-1]['epoch'], seen[0]['epoch'], seen[1]['epoch']}) == 3
    assert seen[2] == 409  # The page from before the restart cannot finish it.
    assert seen[3]['status'] == 409  # Nor can the same acknowledgment count twice.
    same(seen[3], states[run['moving'] + 1])


def test_switching_autosave_off_and_on_mid_fight_leaves_the_fight_alone(run):
    seen = run['chain']['animation']
    # A regional fight without a live save reopens at its launch, so it offers no choice.
    fallback = {'precombat'} if run['kind'] == 'district' else set()
    assert seen[4] is False and seen[5]['autosave'] is False and set(seen[5]['options']) == fallback
    # Once back on, the next accepted action published a complete save for the next process.
    assert seen[6] is True
    same(run['chain']['reopened'][0], run['states'][run['cast']])


def test_failed_and_lost_writes_never_repeat_a_slot_or_a_hit(run):
    states, seen, cast = run['states'], run['chain'], run['cast']
    same(seen['spent'][0], states[cast])
    assert seen['spent'][1]['status'] >= 500 and seen['spent'][1]['unchanged']
    same(seen['unwritten'][0], states[cast])  # Died before the commit: the action never happened.
    same(seen['unheard'][0], states[cast + 1])  # Died after it: it happened exactly once.
    follows(seen['unheard'][1], states[cast + 2:cast + 4])


def test_the_reward_is_paid_once_however_the_settlement_is_interrupted(run):
    states, seen, end = run['states'], run['chain'], run['end']
    same(seen['won'][1], states[end - 1])
    assert seen['unsettled'][0] == seen['won'][0]  # The unwritten settlement paid and saved nothing.
    same(seen['unsettled'][1], states[end - 1])
    rows, refused, first, second = seen['settled']
    assert rows['options'] == {} and 'expedition changed' in refused['detail']
    for reopened in (first, second):
        assert reopened['facts'] == states[end]['facts']
        for part in ('combat', 'party', 'arcs', 'revision'):
            assert reopened['full'][part] == states[end]['full'][part]


@pytest.mark.parametrize('case', FALLBACKS)
def test_unusable_live_data_falls_back_and_preserves_every_save(run, case):
    seen = run['chain'][case]
    rows, untouched, refused = seen[:3]
    reopened, after = seen[-1], seen[-2]
    status = {'damaged': 'damaged', 'other_build': 'incompatible_build'}.get(case)
    assert rows['autosave'] is (case != 'off')
    if status:
        assert rows['options']['live_checkpoint']['status'] == status
        assert not rows['options']['live_checkpoint']['available'] and rows['options']['precombat']['available']
        assert refused['detail'] == REASONS[status]
    else:
        assert 'live_checkpoint' not in rows['options'] and refused['detail'] == LIVE_RECOVERY_UNAVAILABLE

    # A manual load is a separate expedition; the source and the save file keep their exact bytes.
    quiet = seen[3]
    assert quiet['id'] != run['cid'] and quiet['full']['party'] == run['before']['party']
    assert after == untouched
    if run['mid_save']:
        middle = seen[4]
        if case == 'other_build':
            assert set(middle) == {'detail'} and 'engine' in middle['detail'].lower()
        else:
            assert middle['id'] not in (run['cid'], quiet['id'])
            assert middle['facts'] == run['states'][run['cast']]['facts']
            for played, expected in zip(seen[5], run['states'][run['cast'] + 1:], strict=False):
                assert played['action'] == expected['action'] and played['facts'] == expected['facts']

    # Falling back rewinds to before the fight: no slot, hit or reward of the lost fight remains.
    assert reopened['full']['combat'] is None and reopened['full']['party'] == run['before']['party']
    assert reopened['full']['view']['location'] == run['before']['view']['location']


@pytest.fixture(scope='module')
def recorded(tmp_path_factory):
    """Open copies of every recorded data folder, one process per folder.

    Folders are made before any thread starts: `tmp_path_factory` is not thread-safe.
    """
    def live(recording, kind, folder):
        manifest = json.loads((recording / 'manifest.json').read_text(encoding='utf-8'))
        bundle = manifest['bundles'][kind]
        root = folder / 'data'
        shutil.copytree(recording / kind, root)
        usable = manifest['engine_fingerprint'] == manual.engine_fingerprint()
        cid = bundle['cid']
        seen = process(
            root, ['rows', {'cid': cid}], ['source', {'cid': cid}],
            ['resume', {'cid': cid, 'status': 200 if usable else 409}],
            ['load', {'save_id': bundle['save']}], ['source', {'cid': cid}],
            ['resume', {'cid': cid, 'how': 'precombat'}])
        return recording, bundle, usable, seen

    def old(folder):
        manifest = json.loads((HISTORICAL / 'manifest.json').read_text(encoding='utf-8'))
        commands, first = [], None
        for name, entry in manifest['fixtures'].items():
            if 'campaign_id' not in entry['ids']:
                continue  # A lone manual save; test_campaign_replay_compat.py covers its refusal.
            root = folder / name / 'data'
            root.mkdir(parents=True)
            for file in entry['files']:
                shutil.copy2(HISTORICAL / file, root / Path(file).name)
            cid = entry['ids']['campaign_id']
            first = first or root
            commands += [['open', {'root': str(root)}], ['rows', {'cid': cid}],
                         ['toggle', {'enabled': True, 'cid': cid}], ['rows', {'cid': cid}],
                         ['toggle', {'enabled': False, 'cid': cid}], ['rows', {'cid': cid}]]
        seen = process(first, *commands)
        return manifest, [seen[i + 1:i + 6:2] for i in range(0, len(seen), 6)]

    folders = [(path.parent, kind, tmp_path_factory.mktemp(f'recorded-{path.parent.name}-{kind}'))
               for path in sorted(BUNDLES.glob('*/manifest.json')) for kind in KINDS]
    historical = tmp_path_factory.mktemp('historical')
    assert folders
    with ThreadPoolExecutor(4) as pool:
        history = pool.submit(old, historical)
        return [job.result() for job in [pool.submit(live, *folder) for folder in folders]], history.result()


def test_recorded_live_fights_resume_on_their_own_build_and_fall_back_on_any_other(recorded):
    for recording, bundle, usable, seen in recorded[0]:
        rows, untouched, resumed, loaded, after, rewound = seen
        live = rows['options']['live_checkpoint']
        assert live['available'] is usable
        if usable:
            assert resumed['digest'] == bundle['digest'] and resumed['facts'] == bundle['facts']
        else:
            assert live['status'] == 'incompatible_build' and resumed['detail'] == REASONS['incompatible_build']
        assert loaded['id'] != bundle['cid'] and after == untouched
        for reopened in (loaded, rewound):
            assert reopened['full']['combat'] is None
            assert reopened['facts']['xp'] == [row['record']['xp'] for row in bundle['before']['party']]
        for name, expected in bundle['files'].items():
            assert sha256(recording / name) == expected, name


def test_saves_from_before_autosaving_open_with_it_off_and_keep_their_choices(recorded):
    manifest, seen = recorded[1]
    assert len(seen) == sum('campaign_id' in entry['ids'] for entry in manifest['fixtures'].values()) == 9
    for untouched, on, off in seen:
        assert not untouched['autosave'] and 'live_checkpoint' not in untouched['options']
        assert on['autosave'] and on['options'] == untouched['options']  # Nothing is invented for a past fight.
        assert off == untouched
    for entry in manifest['fixtures'].values():
        for name, meta in entry['files'].items():
            assert sha256(HISTORICAL / name) == meta['sha256'], name
