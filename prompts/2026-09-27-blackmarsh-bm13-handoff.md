# Handoff prompt — Blackmarsh BM13 (five independent undercastle imports)

Paste the section below into a new thread. BM11 and BM12 are complete and
certified: BM11 `6f2d575` ([hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36304613266)),
BM12 `768a33e` plus follow-up `113353c` ([hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36317085161)).
The BM12 follow-up CI result is not yet in the plan files; BM13 records it.

---

You are continuing the staged Blackmarsh campaign in this repository. BM12 froze
candidate contract v2 and the BM13 import procedure. Your job is **BM13: five
independent imports** of the frozen undercastle inputs, evaluated against the
withheld oracle, using the BM04 method revised for v2. Work on `master`, as the
earlier Blackmarsh milestones did.

## Read first (in this order)

1. `AGENTS.md` and the applicable `.agents/rules/*.md` (story-to-game above all).
2. `docs/adventures/blackmarsh/PLAN.md` (task table and delivery record) and the
   root `PLAN.md` Blackmarsh paragraphs.
3. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md` — **the binding
   procedure** — and its freeze `imports/undercastle/procedure-freeze.json`.
4. The BM04 precedent you replicate: `imports/v2/README.md`, `RESULTS.md`,
   `REVIEW_METHOD.md`, `VERIFICATION.md`, `independent-review.md`,
   `evaluate_raw.py`, `negative_probes.py`, `check_evidence.py`,
   `evaluation-template.json`, `packet/` and one run directory (`run-01/`).
5. `docs/adventures/blackmarsh/BM12_CONSUMERS.md`, `BM11_OWNERSHIP.md`,
   `docs/adventure-candidates-v2.md` and `scripts/adventure_candidates_v2.py`.

As the **evaluator** you may read the withheld oracle
`docs/adventures/blackmarsh/undercastle-expectations.json`. The five
**generators** must never see it, nor the implementation, tests, the development
fixture (`engine-backend/adventure/fixtures/development/`), other candidates,
evaluations or this conversation.

## Hard constraints

- Every existing freeze stays byte-identical: `opening-freeze.json`,
  `undercastle-freeze.json`, `candidate-contract-freeze.json`,
  `candidate-contract-v2-freeze.json`, `imports/v2/procedure-freeze.json` and
  `imports/undercastle/procedure-freeze.json`. Root Verify checks them. Never
  refresh a hash to make a check pass. If the contract, guide or procedure turns
  out to be wrong, **stop and ask the user**; any substantive revision needs a new
  versioned procedure and a fresh set of five runs, with the failed set retained.
- Generators receive exactly the nine-file packet named in the procedure, in five
  fresh, isolated contexts (use the Agent tool with fresh subagents; record the
  actual model and settings and that shared filesystem access is not OS
  isolation). Each writes only its own run directory. No validator feedback or
  evaluator correction may reach a retained generation.
- Never repair a raw candidate. Hash raw output before evaluation. Retain every
  failure.
- The v1 contract, validator and BM04 results stay unchanged. No engine or
  visualizer changes are expected in BM13; if one is truly needed, stop and ask.
- No player registration of the undercastle (BM15) and no art (BM14).

## Work

1. **Packet and launch.** Create `docs/adventures/blackmarsh/imports/undercastle/`
   mirroring `imports/v2/`: `packet/manifest.json` with hashes of the nine packet
   files (checked against both freezes), a README, and `run-01`…`run-05`. Each run
   retains `prompt.md` (the procedure's generator instruction verbatim), the
   actual launch request (`launch.json`), `candidate.yaml`, `generation-report.md`
   and a provenance `record.json`.
2. **Validation.** For each raw candidate record
   `scripts/adventure_candidates_v2.py validate <run>/candidate.yaml
   --input-freeze docs/adventures/blackmarsh/undercastle-freeze.json
   --contract-freeze docs/adventures/blackmarsh/candidate-contract-v2-freeze.json`
   (`validation.json`), including composition with the registered opening.
3. **Oracle evaluation.** Adapt the BM04 evaluator for v2 (for example
   `evaluate_raw.py`/`evaluation-template.json` copies under the new directory; do
   not edit the v2 originals). Map every one of the 27 oracle cases, each
   inventory item, edge and fixed value to exact candidate paths per run
   (`evaluation.json`), with an `inspection.json` and review notes.
4. **Negative probes.** At least six per run, derived from each raw candidate,
   that the validator must reject: an unknown operation, a cross-package write
   (for example transitioning `quest.bm.survey`), an unknown extension target, a
   wrong SRD trap value, an unpriced shop item and a creature without an exact
   stat block (`negative-validation.json`).
5. **Backend routes.** Run the BM12 route checks for each candidate, driven
   through that candidate's own IDs: register the candidate in place of the
   development fixture *inside tests only* and exercise recommendation and
   refusal, admission and the level-1 warning, charting and reports, papers,
   departure versus combat, statue and needle, forcing and the fight in the
   study, the Dax shop and temple potions, the Short-Rest-only stair and Accept
   defeat. Keep this test harness under the import directory or `engine-backend/tests`.
6. **Independent review.** After the primary evaluation, run one separate
   fresh-context semantic reviewer over the five candidates and the oracle, as in
   BM04 (`independent-review.md`). State honestly who wrote and who reviewed.
7. **Result.** `RESULTS.md` and `VERIFICATION.md`: per-run table (actions/scenes,
   CLI, mapped cases, probes, routes), all five must pass for acceptance. If any
   run fails, retain it, report the failure, and ask the user before revising
   anything.

## Verify, commit, push, CI

1. Targeted checks during development, then the full root check
   `uv run --project engine-backend --locked python scripts/verify.py`
   (add `--group qa ... --browser` if you touch anything browser-visible). Save the
   log under `tmp/` and report pass/skip totals. Fix every failure; never skip or
   weaken tests.
2. Update `docs/adventures/blackmarsh/PLAN.md` (BM13 status and delivery record,
   **including the BM12 follow-up hosted result for `113353c`**), the root
   `PLAN.md` I1/I3 items, a `learnings/` entry for every bug you hit and a
   `prompts/` log. Record the actual writer, generators and reviewers.
3. Commit to `master` with the repository's co-author attribution line, push to
   `origin master`, find the Verify run for the exact commit (`gh run list`, then
   `gh run watch <id> --exit-status`), fix and repeat until it passes, and report
   the commit SHA and run URL (pending, failed or passed).

At the end, report: the five run outcomes, mapped-case and probe totals, route
results, the independent review's findings, test totals, the commit and its CI
run URL, and remaining gaps. The next task after BM13 is **BM14**: presentation
manifest, maps, scenes and portraits for the undercastle.
