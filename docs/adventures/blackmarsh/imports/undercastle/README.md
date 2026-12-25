# BM13: five independent undercastle imports

The binding [procedure](../../IMPORT_PROCEDURE_UNDERCASTLE.md) and its unchanged
[freeze](procedure-freeze.json) govern this retained trial. The [nine-file
packet](packet/manifest.json) was checked against the BM10 content freeze and
BM12 candidate v2 contract/procedure freezes before launch.

Each generator uses `collaboration.spawn_agent` with `fork_turns=none`, no model
or reasoning override, and its own output directory. The exposed identity is
Codex, described as based on GPT-6; the exact serving model and effective
reasoning/sampling settings are not exposed. Isolation means fresh contexts and
explicit read/write scope on a shared filesystem, not operating-system isolation.
No oracle, implementation, tests, development fixture, other candidate,
evaluation or parent conversation is authorized generation input.

Each `prompt.md` contains the procedure's generator instruction verbatim;
`launch.json` records the actual tool arguments, including operational read/write
scope. Each completed raw candidate and report is hashed before validation and
is never repaired. Failures remain retained. Evaluator tooling lives here and
does not modify BM04 evidence or any frozen file. No undercastle package is
registered for players; BM14 presentation and BM15 player journeys remain separate.

The retained trial is **not accepted**. Four raw candidates pass the frozen CLI;
one fails before composition/runtime. All five retain semantic gaps and the
entry/oracle mismatch. See [results](RESULTS.md), [verification](VERIFICATION.md),
[method](REVIEW_METHOD.md) and the [separate review](independent-review.md).
No candidate, procedure or contract was repaired. A revised procedure/contract
and another five-run set require the user's decision before BM14 proceeds.

Each run retains `record.json`, raw `candidate.yaml`, `generation-report.md`,
`validation.json`, `inspection.json`, `evaluation.json`, `negative-validation.json`,
`action-map.json`, `routes.json` and `supplemental-routes.json`. Evaluator mistakes
remain in numbered attempt records, with explanations in the linked verification.
