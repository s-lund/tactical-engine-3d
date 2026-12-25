"""Record one mid-fight data folder per combat owner for later engine builds (TKT-130).

    uv run --project engine-backend --locked python engine-backend/tests/fixtures/record_live_combat.py <new-name>

Recorded folders are historical originals: this script refuses to replace one, and
tests only ever open copies. Each holds a fight with one spell slot spent, the live
save of that moment, and the manual save made before the fight. The regional fight
meets the smaller guard that `combat_restart_worker.Worker` installs in every process.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]


def main(name):
    import campaign_manual_saves as manual
    from test_campaign_combat_restart import KINDS, process
    target = HERE / 'live_combat' / name
    target.mkdir(parents=True)  # An existing recording is never replaced.
    bundles = {}
    with tempfile.TemporaryDirectory() as scratch:
        for kind in KINDS:
            root = Path(scratch) / kind / 'live'
            root.parent.mkdir()
            seeded, trace = process(root, ['seed', {'kind': kind}], ['play', {'until': 'spent'}])
            (target / kind).mkdir()
            files = {}
            for source in sorted(root.glob('*.sqlite3')):
                shutil.copy2(source, target / kind / source.name)
                files[f'{kind}/{source.name}'] = hashlib.sha256(source.read_bytes()).hexdigest()
            bundles[kind] = {'cid': seeded['cid'], 'save': seeded['save'], 'before': seeded['before'],
                             'digest': trace[-1]['digest'], 'facts': trace[-1]['facts'], 'files': files}
    manifest = {'format': 'live-combat-bundle-v1', 'engine_fingerprint': manual.engine_fingerprint(),
                'bundles': bundles}
    (target / 'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[1:])
