# BM04 v1 import trials

Prepared 26 September 2026 against published BM05a commit
`dd15c96cf10db775b79b7a8c5057ee85dcf085c7`.

The [six-file generator packet](packet/manifest.json) copies the exact frozen
BM03 content and BM05a format/procedure. Hashes were checked before copying;
the oracle, validator implementation, tests and earlier candidates are excluded.
Each run has its own retained prompt and provenance record. The user authorized
sub-agent delegation. All five runs completed in fresh contexts with inherited
parent model/reasoning settings. The set failed acceptance: four loader rejections
and one valid authoring candidate. See [findings and next iteration](RESULTS.md).
Luna ultra was requested for optional weaker-model tasks, but this host exposes
Luna only through max. No different weaker setting was silently substituted.
These complete imports retain the parent's settings because of their scope.

Isolation is `fork_turns=none`, with no parent conversation, a six-file read scope
and separate output directories. Agents share the filesystem; this is context
isolation and an explicit access instruction, not an OS isolation claim.

BM05a hosted [Verify](https://github.com/s-lund/tactical-engine/actions/runs/36236205303)
passed for the exact commit above. Its result belongs to BM05a; it does not
certify these later import artifacts or candidate gameplay.

## Evaluation order

1. Retain each raw output and report before the evaluator inspects it. Record
   the actual agent/model identity if exposed, inherited settings otherwise
   marked unavailable, context isolation, input/prompt hashes and output hash.
2. Run the candidate CLI against both frozen manifests. Preserve stdout,
   stderr and exit status. Never overwrite the raw candidate with a repair.
3. Map every frozen inventory/edge/fixed value and all 22 oracle cases to exact
   candidate paths. Trace success, partial/abandoned/refused routes and independent
   supplies completion. Record semantic failures even if the CLI accepts it.
4. Mark state/ownership/rest/recovery policies as authored declarations only.
   Runtime, save compatibility, visual and player-journey claims remain BM05b–BM08.
5. All five must satisfy the same frozen expectations. Retain failed trials;
   procedure/schema changes require a new version and a new five-run set.

The evaluator is the current primary Codex agent, already familiar with the
oracle. It must not generate a blind candidate or feed evaluation results back
into a run and call the corrected output independent.

## Run status

| Run | Prompt | Status | Validation / semantic review |
| --- | --- | --- | --- |
| 01 | [prompt](run-01/prompt.md) | rejected | [CLI](run-01/validation.json), [22 cases](run-01/evaluation.json) |
| 02 | [prompt](run-02/prompt.md) | individual authoring pass; batch failed | [CLI](run-02/validation.json), [22 cases](run-02/evaluation.json) |
| 03 | [prompt](run-03/prompt.md) | rejected | [CLI](run-03/validation.json), [22 cases](run-03/evaluation.json) |
| 04 | [prompt](run-04/prompt.md) | rejected | [CLI](run-04/validation.json), [22 cases](run-04/evaluation.json) |
| 05 | [prompt](run-05/prompt.md) | rejected | [CLI](run-05/validation.json), [22 cases](run-05/evaluation.json) |

No candidate was repaired or executed. Revision 2 of the authoring guidance and
procedure is prepared; freezing and running its new five-candidate set is next.
