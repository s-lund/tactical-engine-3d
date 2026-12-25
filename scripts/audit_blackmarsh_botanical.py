"""Check selected public Botanical source obligations before full evaluation.

This supplements Candidate8 static validation and composition. It does not
read the withheld expectations or grant candidate admission.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from pydantic import TypeAdapter
from yaml import safe_load

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend'))

from adventure.candidate_v8 import Condition
from adventure.district import condition


ADMITTED = 'fact.bmb.admitted'
WEST_SPAN = 'span.bmb.west'
BANKS = ('loc.bmb.fork', 'loc.bmb.glasshouse')
REPORT_REWARD = 'reward.bmb.annex_report'
CONDITION = TypeAdapter(Condition)


def scout_matrix(actions):
    scouts = {}
    for action in actions:
        op = action['resolution'].get('operation', {})
        if op.get('op') != 'scout_span' or op.get('span') != WEST_SPAN:
            continue
        pair = (action['location'], op['jump_mode'])
        scouts.setdefault(pair, []).append(action)
    open_repairs = []
    for bank in BANKS:
        for jump in ('running', 'standing'):
            rows = scouts.get((bank, jump), [])
            predicates = [CONDITION.validate_python(row['requires']) for row in rows]
            repaired = {WEST_SPAN: SimpleNamespace(phase='repaired')}
            admitted = SimpleNamespace(campaign_facts={ADMITTED}, authored_spans=repaired)
            unadmitted = SimpleNamespace(campaign_facts=set(), authored_spans=repaired)
            if (any(condition(predicate, admitted) for predicate in predicates)
                    and not any(condition(predicate, unadmitted) for predicate in predicates)):
                open_repairs.append(f'{bank}/{jump}')
    return open_repairs


def contains_text_ref(value, text_id):
    if isinstance(value, dict):
        return value.get('text_id') == text_id or any(contains_text_ref(v, text_id) for v in value.values())
    if isinstance(value, list):
        return any(contains_text_ref(v, text_id) for v in value)
    return False


def audit(path, expected_sources):
    raw = path.read_bytes()
    data = safe_load(raw)
    scout_routes = scout_matrix(data['actions'])
    references = [effect['variant'] for action in data['actions']
                  for effect in action['resolution'].get('result', {}).get('effects', [])
                  if effect.get('op') == 'claim_reward' and effect.get('event') == REPORT_REWARD]
    report_variants = [v for reward in data['rewards'] if reward['id'] == REPORT_REWARD for v in reward['variants']]
    art = [asset for asset in data['assets'] if 'loc.bmb.annex' in asset.get('subjects', [])]
    apron_art = [asset for asset in data['assets'] if 'loc.bmb.apron' in asset.get('subjects', [])]
    checks = {
        'nonempty_quest_success': all(quest.get('required_success') for quest in data['quests']),
        'repair_scout_both_banks_both_modes': len(scout_routes) == 4,
        'repaired_far_bank_narration': any(scene.get('location') == BANKS[1] and
            contains_text_ref(scene, 'bmb.fork.repaired') for scene in data['scenes']),
        'annex_report_variant': references == ['reported'] and len(report_variants) == 1 and
            all((row['id'], row['party_xp'], row['gp'], row['quest_status']) == ('reported', 0, 40, 'resolved')
                for row in report_variants),
        'outdoor_annex_art': len(art) == 1 and art[0].get('visibility') == 'exterior',
        'apron_art_one_room_binding': len(apron_art) == 1 and apron_art[0].get('subjects') == ['loc.bmb.apron'],
    }
    if expected_sources is not None:
        checks['ordered_source_triples'] = data.get('sources') == expected_sources
    return dict(candidate=str(path), sha256=sha256(raw).hexdigest(), checks=checks,
                repaired_scout_routes=scout_routes,
                annex_art=[{'id': row['id'], 'visibility': row.get('visibility')} for row in art])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidates', nargs='+', type=Path)
    parser.add_argument('--input-freeze', type=Path)
    args = parser.parse_args()
    expected_sources = (json.loads(args.input_freeze.read_bytes())['generation_inputs']
                        if args.input_freeze else None)
    results = [audit(path, expected_sources) for path in args.candidates]
    print(json.dumps(results, indent=2))
    return 0 if all(all(row['checks'].values()) for row in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
