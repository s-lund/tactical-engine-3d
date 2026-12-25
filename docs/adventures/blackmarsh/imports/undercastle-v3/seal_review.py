"""Seal completed primary review before dispatching an independent fresh context."""
from datetime import datetime, timezone
from evaluate_raw import BASE, read, sha, write

prompt = '''Perform the explicitly authorized fresh, independent source-fidelity review of the five BM13 revision-3 raw imports. Work in C:/Users/big10/projects/tactical-engine. Read ONLY these inputs: docs/adventures/blackmarsh/imports/undercastle-v3/packet/manifest.json and the eleven files beneath that packet directory; docs/adventures/blackmarsh/undercastle-expectations-v2.json; and run-01 through run-05 candidate.yaml and generation-report.md under docs/adventures/blackmarsh/imports/undercastle-v3/. Do not follow original provenance links outside the packet. Do not read implementation, tests, development fixtures, previous trials, primary evaluations, validation outputs, route results, or sibling review files. No repo reconnaissance. No validation or test invocation. You may use a read-only helper to index these exact allowed files. Bundled Python, if needed: C:/Users/big10/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe. That path is runtime assistance only.

Compare all five raw candidates against the sources, format, schema, and all oracle inventory, eight edges, fixed values, revision_2 fields and 27 cases. Inspect full guards/effects/scenes; an ID/string match is not proof. Distinguish source violations, schema omissions, evaluator/format ambiguity and pending presentation/engine guarantees. Report actual indexed paths and evidence, and every material unsupported or invented behavior. Assess which source contract requirements the raw representation actually expresses without assuming runtime. Do not repair any candidate. Do not read other findings before recording yours. Write only docs/adventures/blackmarsh/imports/undercastle-v3/independent-review.md. Record actual model identity/settings as known (do not invent exact identifiers or independence across model families), reviewed input scope and limitations. Summarize per-run source fidelity and the all-five bounded authoring/backend gate, without claiming execution or player-journey proof. Include NOTICE attribution if discussing SRD-derived values. This review is independent in fresh context, not a separate model-family claim.'''
for n in range(1,6):
    assert read(BASE / f'run-{n:02d}/evaluation.json')['verdict'] in {'accepted', 'not_accepted'}
launch = dict(task_name='bm13_v3_independent_review', fork_turns='none', message=prompt,
    created_at=datetime.now(timezone.utc).isoformat(),
    primary_evaluations=[dict(path=f'run-{n:02d}/evaluation.json', sha256_lf=sha(BASE / f'run-{n:02d}/evaluation.json')) for n in range(1,6)],
    report_sha256_lf=None)
assert not (BASE / 'review-launch.json').exists()
write(BASE / 'review-launch.json', launch)
print(prompt)
