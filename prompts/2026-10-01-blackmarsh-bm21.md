# Blackmarsh BM21 — one fresh-context level-two import

## Request

"BM21 next." Scope: the BM21 row in docs/adventures/blackmarsh/PLAN.md and
BM16_RECONCILIATION.md (decision 3: one fresh-context reviewed candidate against
a frozen oracle, primary and separate reviews, negative probes, route tests).

## Approach

1. Read the BM21 scope, the level-two freeze, oracle and contracts, contract v5
   and the BM13 revision-3 procedure and tooling. BM20 had frozen no import
   procedure and the generator had no list of `@3`'s importable IDs.
2. Grill in chat (`tactical_skills` failed to connect). The user chose the
   recommended option each time: a generated `@3` extension surface plus a BM21
   procedure (no new authoring guide); generator and reviewer inherit Claude
   Opus 5.5; on failure retain and stop for a decision; commit and push after
   root Verify.
3. Wrote `scripts/undercastle_extension_surface.py` (checked in root Verify),
   the [procedure](../docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_L2.md)
   and label-based drivers (45 route, 6 fight/persistence, 20 negative probes),
   preflighted them on the BM20 fixture, then froze packet and drivers.
4. Launched one generator subagent (Agent tool, general-purpose, fresh context,
   background) with the frozen launch message; hashed its output before
   validation; ran the frozen evaluation; primary review sealed before a fresh
   independent reviewer subagent with the frozen prompt.

Generator launch: `imports/undercastle-l2/run-01/launch.json`. Reviewer launch:
`imports/undercastle-l2/review-launch.json`. Evidence:
[RESULTS](../docs/adventures/blackmarsh/imports/undercastle-l2/RESULTS.md).

## Revision 2

"go with revision 2". Wrote `docs/adventure-candidates/authoring-guide-v6.md`
from the v2–v5 validators and composition (every enforced rule, including
interior discovery and map prose as presentation), a versioned
[procedure](../docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_L2_V2.md)
that does not describe the first output, byte-identical check drivers in
`imports/undercastle-l2-v2`, preflight, freeze, then one generator and one
independent reviewer subagent with the frozen launches. Result:
[RESULTS](../docs/adventures/blackmarsh/imports/undercastle-l2-v2/RESULTS.md).

## Evaluator erratum

"go with option 1". Audited the drivers for candidate-chosen identifiers;
copied `harness.py`/`routes.py` into `imports/undercastle-l2-v2-erratum` with
only the two approved corrections; preflight on the fixture (45/45); froze;
re-ran the route suite on the unchanged revision-2 raw output (45/45). Root
Verify now validates the accepted import. Result:
[RESULTS](../docs/adventures/blackmarsh/imports/undercastle-l2-v2-erratum/RESULTS.md).

## Verification

Frozen suites via `run_checks.py`, `negative_probes.py`, `map_evaluation.py`;
root Verify (`uv run --project engine-backend --locked --group qa python
scripts/verify.py`); the exact-commit hosted Verify run is reported in the
publication handoff.
