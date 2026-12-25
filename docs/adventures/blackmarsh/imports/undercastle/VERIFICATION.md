# BM13 verification

The import set is **not accepted**; [RESULTS](RESULTS.md) records the failures.
Evidence-integrity and repository checks passing do not change that verdict.

## Retained checks

- Frozen v2 CLI `validate` with both `--input-freeze` and `--contract-freeze`:
  runs01/02/03/05 pass validation and opening composition; run04 rejects empty
  `scenes[7]`. Exact commands/stdout/stderr/exit codes are in each validation JSON.
- Six negative mutations per candidate: unknown operation, cross-package write,
  nonexistent extension target, wrong in-range SRD trap DC, unpriced shop item
  and unavailable exact creature block. All 30 attempts retained; 24 isolated
  rejections, 6 non-isolated run04 baseline rejections. No raw files changed.
- `route_harness.py`: **182 passed, 18 assertion failures, 50 setup errors** across
  five 50-case runs. Includes BM12 routes, devices, real seeded fights, API and
  legacy migration; three additional papers-order checks and explicit action-map
  completeness. Each `routes.json` has every case, traceback and raw byte hash.
- `supplemental_routes.py`: **28 passed, 4 assertion failures, 8 setup errors**.
  Covers downstream assertions stopped by the original tests, candidate-owned
  reward IDs, full 125-gp route and first charting after terminal settlement.
- Full root `uv run --project engine-backend --locked python scripts/verify.py`:
  **passed**, **1,611 backend tests / 3 skipped**, **842/842 image decodes**, source,
  catalog, schema, freeze and asset checks, strict TypeScript, lint and frontend
  assertions. Retained [log](root-verify.log) and [record](verification-record.json).
  No engine/visualizer edits were made. No new manual browser or BM14/BM15 journey
  acceptance is claimed. Hosted Verify's separate browser jobs are checked after
  this evidence commit is pushed.

Evidence check (after independent review is retained):

```powershell
uv run --project engine-backend --locked python docs/adventures/blackmarsh/imports/undercastle/check_evidence.py
```

The completed check **passed**. It checks raw byte/LF/report hashes, nine packet files, all freezes and oracle,
launch records, 135 mapped cases, actual paths, ID maps, CLI/probe/route outcomes,
independent-review existence and root-log integrity. It preserves failed verdicts.
The route runners refuse to overwrite existing evidence; use a separate output
location/retained attempt before repeating. The preparation/retention/finalization
scripts are one-time provenance helpers, not commands to regenerate candidates.

## Evaluator corrections retained

The first run03 harness attempt mapped a temple reread to a gate-owned document,
which violates the binding location rule; `routes-attempt-01.json` retains
1 pass/49 failures. The corrected harness binds only the gate action and excludes
callbacks from player action lookup. Candidates were not edited.

Early run02/run03 mutation attempts used an invalid transition shape and an
out-of-range DC; those attempt files remain. Final probes use a well-formed
cross-package transition and wrong in-range DC13, isolating semantic rejection.

The first supplemental attempts failed in evaluator code: ScriptedRng lacks
`getstate`, and the ledger helper used a nonexistent Encounter `reward` attribute.
All five attempt records remain. The harness restores the production RNG before
the rejection helper and reads declared reward variants. Corrected results are
separate from the original BM12 failures. See [learning](../../../../../learnings/2026-09-27-bm13-evaluator-harness.md).

## Hosted evidence

The BM12 follow-up **113353c6ce615a3dd2ee799d6b3dd38fb7dd2896** passed
[Verify run 36317085161](https://github.com/s-lund/tactical-engine/actions/runs/36317085161),
confirmed with GitHub CLI in this BM13 task. This result certifies that BM12
follow-up only. BM13's exact pushed SHA and hosted result are reported at delivery;
this pre-push evidence file does not claim a future run has passed.
