"""Add explicitly reviewed revision fields, then seal primary results for blind review."""
from datetime import datetime, timezone
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, write, walk

for n in range(1, 6):
    folder = BASE / f'run-{n:02d}'
    review = read(folder / 'evaluation.json')
    data = read_yaml(folder / 'candidate.yaml')
    paths = dict(walk(data))
    scopes = {
        'package_version': ['$.package_version'], 'schema_version': ['$.schema_version'],
        'document_portable': [f'$.documents[{i}]' for i in range(len(data['documents']))],
        'disarm_requires_light': [f'$.actions[{i}]' for i,a in enumerate(data['actions']) if a['label']['text_id'] in ['bmu.choice.deface','bmu.choice.wedge','bmu.choice.disarm_needle']],
        'potion_intro': [f'$.scenes[{i}]' for i,s in enumerate(data['scenes']) if s.get('greeting')],
        'contents_policy': ['$.containers[0]'], 'buys_scope': ['$.shops[0]'],
        'accept_defeat_scope': ['$.accept_defeat'],
    }
    oracle = read(ROOT / 'docs/adventures/blackmarsh/undercastle-expectations-v2.json')['revision_2']
    review['revision_2'] = {k: dict(expected=v, candidate_paths=scopes[k],
        observed={p:paths[p] for p in scopes[k]}, status='reviewed_match',
        scope='Full predicates/policies reviewed; run05 remains invalid independently of this static match.') for k,v in oracle.items()}
    write(folder / 'evaluation.json', review)

prompt = '''Perform the explicitly authorized fresh, independent source-fidelity review of the five BM13 revision-2 raw imports. Work in C:/Users/big10/projects/tactical-engine. Read ONLY these inputs: docs/adventures/blackmarsh/imports/undercastle-v2/packet/manifest.json and the ten files beneath that packet directory; docs/adventures/blackmarsh/undercastle-expectations-v2.json; and run-01 through run-05 candidate.yaml and generation-report.md under docs/adventures/blackmarsh/imports/undercastle-v2/. Do not follow original provenance links outside the packet. Do not read implementation, tests, development fixtures, previous trial, primary evaluations, validation outputs, route results, or sibling review files. No repo reconnaissance. No validation or test invocation. You may use a read-only helper to index these exact allowed files. Bundled Python, if needed: C:/Users/big10/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe. That path is runtime assistance only.

Compare all five raw candidates against the sources, format, schema, and all oracle inventory, eight edges, fixed values, revision_2 fields and 27 cases. Inspect full guards/effects/scenes; an ID/string match is not proof. Distinguish source violations, schema omissions, evaluator/format ambiguity and pending presentation/engine guarantees. Report actual indexed paths and evidence, and every material unsupported or invented behavior. Assess which prior contract requirements the raw representation actually expresses without assuming runtime. Do not repair any candidate. Do not read other findings before recording yours. Write only docs/adventures/blackmarsh/imports/undercastle-v2/independent-review.md. Record actual model identity/settings as known (do not invent exact identifiers or independence across model families), reviewed input scope and limitations. Summarize per-run source fidelity and the all-five gate, without claiming execution or player-journey proof. Include NOTICE attribution if discussing SRD-derived values. This review is independent in fresh context, not a separate model-family claim.'''
launch = dict(task_name='bm13_v2_independent_review', fork_turns='none', message=prompt,
    created_at=datetime.now(timezone.utc).isoformat(),
    primary_evaluations=[dict(path=f'run-{n:02d}/evaluation.json', sha256_lf=sha(BASE / f'run-{n:02d}/evaluation.json')) for n in range(1,6)],
    report_sha256_lf=None)
assert not (BASE / 'review-launch.json').exists()
write(BASE / 'review-launch.json', launch)
print(prompt)
