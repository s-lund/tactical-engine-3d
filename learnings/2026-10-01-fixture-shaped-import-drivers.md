# Import drivers shaped by the evaluator's fixture (BM21 revision 2)

**Symptom.** The revision-2 level-two import validated, passed every fight and
persistence check and all 20 negative probes, but failed 6 of 45 frozen route
checks. With two driver assumptions corrected in a labelled diagnostic copy,
the same unchanged raw output passed 45/45.

**Root cause.** The drivers were written by adapting BM20's tests for the
hand-authored fixture, and kept two of the fixture's own choices:

- Discovery tier IDs. The drivers looked for `holes` and `plate`; the contract
  only says the search finds "the holes and the plate". The candidate's tiers,
  `darts_holes` and `darts_plate`, are equally valid.
- An exact action set. A dark-room check required no actions at all; the oracle
  forbids only attack, chart and take, and the candidate kept Withdraw, which
  the contract says is always available.

The labels-not-IDs rule had been applied to actions but not to tiers. Preflight
on the evaluator's fixture cannot catch this: the fixture always agrees with
assertions derived from it. Revision 1 failed for the mirror-image reason: a
rule enforced by the validator was missing from the generator's packet.

**Practice.**

- Before freezing drivers, list every candidate-chosen identifier they touch
  (action, scene, source, tier, method, flag, variant, attempt IDs) and resolve
  each semantically: by reviewed label, by owning field (the tier a disarm
  method requires), or by contract-fixed ID only.
- Assert what the oracle states, not the fixture's whole view. "No attack,
  chart or take" is a different check from "no actions".
- Where possible, preflight against a second, deliberately different but valid
  candidate (renamed IDs, an extra permitted action) as well as the fixture.

Evidence: `docs/adventures/blackmarsh/imports/undercastle-l2-v2/RESULTS.md`.
