"""Verify retained evidence integrity without equating it with acceptance."""
import hashlib
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, walk


def main():
    packet = BASE / 'packet'
    manifest = read(packet / 'manifest.json')
    expected = {r['path'] for r in manifest['files']}
    actual = {p.relative_to(packet).as_posix() for p in packet.rglob('*') if p.is_file()}
    assert len(expected) == 10 and actual == expected | {'manifest.json'}
    for row in manifest['files']:
        assert sha(packet / row['path']) == sha(ROOT / row['path']) == row['sha256_lf']
    procedure = read(BASE / 'procedure-freeze.json')
    for freeze in (BASE / 'procedure-freeze.json', ROOT / procedure['contract_freeze']):
        for row in read(freeze)['files']:
            assert sha(ROOT / row['path']) == row['sha256_lf'], row['path']
    content = read(ROOT / procedure['content_freeze'])
    for row in [*content['generation_inputs'], content['withheld_oracle']]:
        assert sha(ROOT / row['path']) == row['sha256_lf']
    oracle = read(ROOT / content['withheld_oracle']['path'])
    totals = dict(passed=0, failed=0, skipped=0, isolated_rejections=0)
    verdicts = []
    for n in range(1, 6):
        folder = BASE / f'run-{n:02d}'
        record = read(folder / 'record.json')
        assert sha(folder / 'candidate.yaml') == record['candidate_sha256_lf']
        assert hashlib.sha256((folder / 'candidate.yaml').read_bytes()).hexdigest() == record['candidate_sha256_bytes']
        assert sha(folder / 'generation-report.md') == record['generation_report_sha256_lf']
        assert sha(folder / 'prompt.md') == record['prompt_sha256_lf']
        assert sha(packet / 'manifest.json') == record['packet_manifest_sha256_lf']
        assert sha(BASE / 'procedure-freeze.json') == record['procedure_freeze_sha256_lf']
        launch = read(folder / 'launch.json')
        assert launch['fork_turns'] == 'none' and 'model' not in launch
        paths = dict(walk(read_yaml(folder / 'candidate.yaml')))
        review = read(folder / 'evaluation.json')
        assert review['candidate_sha256_lf'] == record['candidate_sha256_lf']
        assert len(review['cases']) == len(oracle['cases']) == 27
        assert len(review['edges']) == len(oracle['edges']) == 8
        groups = review['edges'] + list(review['fixed_values'].values()) + review['cases']
        for group in review['inventory_paths'].values():
            groups.extend(group.get('members', {'scalar': group}).values())
        for group in groups:
            assert all(p in paths for p in group['candidate_paths'])
            assert group.get('status', group.get('authoring_result')) != 'pending'
        for group in review['fixed_values'].values():
            assert group['oracle_leaf_mapping']
            assert all(paths[p] == v for p, v in group['exact_leaf_values'].items())
        assert review['revision_2'].keys() == oracle['revision_2'].keys()
        for key, group in review['revision_2'].items():
            assert group['expected'] == oracle['revision_2'][key]
            assert group['candidate_paths'] and group['status'] == 'reviewed_match'
            assert all(paths[p] == v for p,v in group['observed'].items())
        for file, count in [('routes.json', 50), ('supplemental-routes.json', 8), ('revision-checks.json', 12)]:
            result = read(folder / file)
            assert result['candidate_sha256_bytes'] == record['candidate_sha256_bytes']
            assert len(result['cases']) == count
            for key in ('passed', 'failed', 'skipped'):
                totals[key] += result[key]
        negatives = read(folder / 'negative-validation.json')
        assert negatives['candidate_sha256_bytes'] == record['candidate_sha256_bytes']
        assert len(negatives['probes']) == 9
        totals['isolated_rejections'] += sum(p['isolated_rejection'] for p in negatives['probes'])
        diagnostic = read(folder / 'followup-diagnostics.json')
        assert diagnostic['candidate_sha256_bytes'] == record['candidate_sha256_bytes']
        assert len(diagnostic['cases']) == 4
        assert [c['status'] for c in diagnostic['cases']] == (['pass'] * 4 if n < 5 else ['error'] * 4)
        assert review['verdict'] in {'accepted', 'not_accepted'}
        verdicts.append(review['verdict'])
    launch = read(BASE / 'review-launch.json')
    assert launch['fork_turns'] == 'none'
    assert sha(BASE / 'independent-review.md') == launch['report_sha256_lf']
    for row in launch['primary_evaluations']:
        assert sha(BASE / row['path']) == row['sha256_lf']
    verification = read(BASE / 'verification-record.json')
    assert sha(BASE / verification['log']) == verification['log_sha256_lf']
    print('PASS evidence integrity: ten-file packet, freezes, five raw outputs, 135 mapped cases, 350 route checks.')
    print(totals)
    print('Primary verdicts:', verdicts)
    print('Integrity is not import or player acceptance; see independent review and reconciliation.')


if __name__ == '__main__':
    main()
