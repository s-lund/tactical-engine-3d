# Verification of revision 3

Local root verification passed with `uv run --project engine-backend --locked
python scripts/verify.py`: **1,624 backend tests passed, three skipped**, all
842 images decoded, generated catalogs/schema/asset copies and old/new freezes
passed, and frontend TypeScript/lint/assertions passed. The first complete run
passed without a retry. See [retained log](root-verify.log) and
[machine-readable record](verification-record.json).

Before sealing, the separate development fixture passed 72 behavior checks and
15 isolated negative probes. It was never a generator input or counted as a raw
import. After sealing, all five raw imports separately passed CLI/composition,
50 route checks, eight supplemental checks, 14 revision checks and 15 isolated
negative probes: **360 behavior passes and 75 isolated rejections**. No raw
candidate was repaired, regenerated or replaced after evaluation.

The sources, oracle, schema, semantic validator and game runtime are unchanged.
This cycle adds guidance and evaluation evidence. No frontend, sprite, map or
player registration changed; no new screenshot or normal-player journey is
claimed. Synthetic settlements and seeded real fights are separately identified
in the retained test results. BM14/BM15 remain pending.

Diff review retains one whitespace-only warning: the already-frozen
`revision_checks.py` ends with an extra blank line. Its hash is preserved rather
than changing a sealed evaluator for formatting. Reporting-document links are
checked separately; copied packet links remain source provenance.

Hosted Verify for this evidence commit must be reported against its exact pushed
SHA. At the time this file is committed, that new run has not started; its final
status, commit and URL are reported in the task completion. The baseline's green
run does not certify this new commit.
