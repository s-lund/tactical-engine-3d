"""Seal the completed primary review before dispatching the fresh independent reviewer."""
from datetime import datetime, timezone

from evaluate_raw import BASE, ROOT, read, sha, write

HERE = BASE.relative_to(ROOT).as_posix()
PROMPT = f'''Perform the explicitly authorized fresh, independent source-fidelity review of the BM21 revision-2 raw level-two import. Repository root: C:/Users/big10/projects/tactical-engine. Read ONLY these inputs: {HERE}/packet/manifest.json and the sixteen files beneath {HERE}/packet/; docs/adventures/blackmarsh/undercastle-l2-expectations.json (the oracle); and {HERE}/run-01/candidate.yaml and {HERE}/run-01/generation-report.md. Do not follow provenance links outside the packet. Do not read implementation, tests, the development fixture, earlier imports or reviews (including docs/adventures/blackmarsh/imports/undercastle-l2), the primary evaluation, mapping, validation output, route or fight results, or any other file in {HERE}. No repository reconnaissance or search. Do not run validators, tests or CLIs. A read-only helper that only indexes these exact allowed files is permitted.

Compare the raw candidate against the content inputs, the v5 format chain, the schema, the @3 extension surface and every oracle inventory member, the seven edges, the fixed values, the forbidden inferences and all 33 cases. Inspect complete guards, effects, scenes, result messages and conditions; an ID or string match is not proof. Distinguish source violations, schema or format omissions, evaluator or format ambiguity, and guarantees that belong to the engine or to later presentation. Cite the candidate's actual YAML paths and evidence for every material finding, including any unsupported or invented behaviour, prose, price or statistic. Do not repair the candidate. Write only {HERE}/independent-review.md. Record your model identity and settings as far as you know them (do not invent identifiers, and do not claim a different model family), the input scope you actually read, and your limitations. Give a verdict on source fidelity for the bounded authoring/backend gate, without claiming execution or player-journey proof. Include the SRD NOTICE attribution if you discuss SRD-derived values. This review is independent in fresh context, not a separate model-family claim.'''

if __name__ == '__main__':
    evaluation = BASE / 'run-01/evaluation.json'
    assert read(evaluation)['verdict'] in {'accepted', 'not_accepted'}
    target = BASE / 'review-launch.json'
    assert not target.exists()
    write(target, {'task_name': 'bm21_r2_independent_review', 'subagent_type': 'general-purpose',
                   'model_override': None, 'message': PROMPT, 'created_at': datetime.now(timezone.utc).isoformat(),
                   'primary_evaluation': {'path': 'run-01/evaluation.json', 'sha256_lf': sha(evaluation)},
                   'primary_mapping': {'path': 'run-01/mapping.json', 'sha256_lf': sha(BASE / 'run-01/mapping.json')},
                   'report_sha256_lf': None})
    print(PROMPT)
