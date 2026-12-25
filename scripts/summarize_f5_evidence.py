"""Compact recorded UI evidence; never launches or mutates a game.

Usage: python scripts/summarize_f5_evidence.py EXPORT... --output REPORT
Raw exports come from qa_reliability_journey.js and qa_f5_combat.js.
Hashes identify local evidence; summaries do not substitute for the route audit.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def summarize(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    captures = []
    for capture in data['captures']:
        state = capture.get('state', {})
        world = state.get('world') or capture.get('world') or {}
        resources = capture['resources']
        if capture['label'].endswith(' before'):
            captures.append({'label': capture['label'], 'resources_sha256': digest(resources)})
            continue
        captures.append({
            'label': capture['label'], 'resources_sha256': digest(resources),
            'location': world.get('location_id'), 'day': world.get('clock_day'),
            'currency': world.get('currency'), 'flags': world.get('flags'),
            'quests': world.get('quests'),
            'wand': {k: v for k, v in (world.get('wand') or {}).items() if k != 'actions'},
            'heroes': [{k: u.get(k) for k in (
                'name', 'hp', 'hp_max', 'class_level', 'subclass', 'spell_slots_1',
                'spell_slots_2', 'feature_uses', 'hit_dice_spent', 'dead', 'stable',
                'conditions', 'spell_selection', 'metamagic_choices')}
                for u in resources.values()],
        })
    actions = Counter()
    rejected = []
    for response in data.get('actions', []):
        request = json.loads(response.get('request') or '{}')
        action = request.get('action', {})
        if action:
            actions[action.get('type', '?')] += 1
        if response.get('status', 200) != 200:
            rejected.append(response)
    comparisons = []
    for comparison in data['comparisons']:
        compact = {'label': comparison['label'], 'checks': comparison['checks']}
        if 'save' in comparison:
            compact['save'] = {k: comparison['save'].get(k) for k in ('id', 'title', 'updated_at')}
        comparisons.append(compact)
    return {'source': path.name, 'source_sha256': hashlib.sha256(raw).hexdigest(),
            'comparisons': comparisons, 'captures': captures,
            'ui_action_counts': dict(actions), 'rejected_requests': rejected,
            'world_actions': [step['id'] for step in data['steps']]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exports', nargs='+', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = {'scope': 'Observed F5 UI journeys; exclusions and limitations: docs/f5-journeys.md',
              'runs': [summarize(path) for path in args.exports]}
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
