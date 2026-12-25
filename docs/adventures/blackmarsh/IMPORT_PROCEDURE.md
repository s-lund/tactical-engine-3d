# BM04 generation/evaluation procedure, version 1

This document fixes the procedure enabled by BM05a; no independent import has
run yet. It is part of the candidate-contract freeze. The source input remains
the unchanged three-file BM03 adaptation in `opening-freeze.json`.

## Generator packet

Each of five fresh isolated generation contexts receives only:

1. `OPENING.md`, `CONTRACTS.md` and `content/text/blackmarsh_opening.yaml` at
   the paths/hashes in the BM03 freeze. These contain the reviewed content.
2. `docs/adventure-candidates/v1.schema.json`, `docs/adventure-candidates.md`
   and this procedure at the versions in `candidate-contract-freeze.json`.
3. This instruction: Produce one complete `adventure-candidate` v1 YAML for the
   adapted opening, with no extra fields, inline display prose, guessed powers,
   omitted mechanics or invented runtime support. Declare all three input files
   in `sources` with the supplied digests; use source IDs/section anchors in
   every entity's evidence. Keep source facts, additions and variant adaptations
   distinct. Use typed actions/conditions/effects, exact reviewed text IDs and
   the declared pending art roles. Report any requirement the schema cannot
   express as a separate blocker; do not silently drop it or edit the source.

Generator must not receive `import-expectations.json`, the tests, a handwritten
Blackmarsh package, earlier candidates, evaluations or a golden. Relative links
inside the input are provenance, not instructions to browse to withheld files.
Model contexts must actually be isolated: five reworded requests in the current
oracle-aware conversation do not qualify. Follow the user's agent/model execution
authorization; capability roles in the plan do not launch extra agents.

Creature representation: use `kind: variant, variant: bandit_shortsword_v1` for
the declared existing loadout. Do not falsely request exact `srd_ref: Bandit`.
Encounter resolution owns its declared reward; quest settlement claims its own
event variant and changes its owner quest in one result. Both peaceful and
combat approaches resolve the same encounter identity.

Use scene conditions only for presentation; all executable gates belong in
action/route conditions or intrinsic typed effect preconditions. Include explicit
living-carried-light guards and duration for visual inspection. The lower-room
description, bundle presence and cache messages depend on actual state. Do not
encode behavior in source anchors, voice directions or explanatory notes.

## Retained run record

For every run retain its unedited output, generation prompt, actual model identity
and available settings, input/contract digests, date, context-isolation method,
candidate digest, CLI output/exit status and semantic review. Do not invent
settings that the host does not expose. IDs may differ only if a complete
source/expectation-to-candidate mapping demonstrates the same intended identities.

Keep generator output immutable in a per-run directory. Rejections and manual
corrections are separate artifacts. A corrected copy is not a new independent
generation. Candidate error messages may guide procedure/schema revisions, but
never overwrite the failed evidence or quietly change independent expectations.

## Evaluator packet and acceptance

Only after output is retained does the evaluator receive the frozen oracle.
Run the CLI with both freezes as shown in `docs/adventure-candidates.md`; save
its result. Confirm that source hashes and schema/validator/procedure hashes
still match. Root Verify checks frozen inputs without calling any model.

Map all 22 expectation cases and fixed values to exact candidate paths. Check
graph/gates, observation timing, quest independence/terminal outcomes, once-only
money/XP, physical delivery, lighting/attempts, encounter/stat/gear adaptation,
source boundaries, text context and discovery. A valid YAML shape, matching ID
list, candidate self-diff or agreement among five candidates is insufficient.

The loader's prerequisite relaxation catches some deadlocks only. Independently
trace the declared normal and failure alternatives, including partial-report
settlement followed by supplies delivery. Runtime/persistence/visual assertions
are required later in BM05b–BM08 and are not certified by the schema review.

All five candidates must meet the same frozen expectations. If any run exposes
a schema/procedure defect, retain the run, correct and version the contract,
then generate a new independent five-run set. Do not adapt the oracle to a
candidate just to pass. BM04 certifies importing this authored adaptation only;
it does not close arbitrary raw-source/PDF/map conversion or full playability.
