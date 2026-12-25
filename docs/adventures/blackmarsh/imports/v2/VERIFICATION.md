# Local verification for BM04 procedure revision 2

26 September 2026. Root `uv run --project engine-backend --locked python
scripts/verify.py` passed after adding discovery of retained
`*/imports/*/procedure-freeze.json` manifests to the standard checks.

- Backend: **1,241 passed, 3 skipped**.
- Reviewed text, schema freshness, assets/copies/818 image decodes, catalogs,
  source extraction/143 coverage entries, old content/contract freezes and the
  new procedure freeze passed.
- Capability/rules inventories, agent configuration, Next route types,
  TypeScript, zero-warning lint and frontend assertions passed.
- The seven packet copies, unchanged oracle and five prompt/launch records
  passed `check_evidence.py --inputs-only` before candidate evaluation.
- The completed `check_evidence.py` check passed afterward: procedure/input
  hashes, five unchanged raw candidates/reports, CLI results, 110 mapped cases,
  all negative-probe evidence and five `authoring_pass` verdicts agree.

No player-facing implementation changed. This run omitted optional browser QA
and does not certify a Blackmarsh journey. Candidate validation, negative probes
and semantic reviews are separate retained evidence, completed after generation.
This work is local/uncommitted; there is no hosted CI result for this revision.
