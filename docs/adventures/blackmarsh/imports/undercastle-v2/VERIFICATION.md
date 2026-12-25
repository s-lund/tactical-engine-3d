# Verification of the correction-and-retest cycle

Local root verification passed with `uv run --project engine-backend --locked
python scripts/verify.py`: **1,624 backend tests passed, three skipped**, all
842 images decoded, generated catalogs/schema/asset copies and old/new freezes
passed, and frontend TypeScript/assertions passed. See [retained log](root-verify.log)
and [machine-readable record](verification-record.json).

The first full attempt had 1,623 passes, three skips and one existing persistence
test setup error: Windows socket allocation failed with `WinError 10055`. That
attempt remains in [its own log](root-verify-attempt-01.log). The exact affected
test passed alone; a second complete root run passed without code changes.

Before freezing, 72 targeted tests passed. The 70-check development route harness
had one set-order JSON comparison failure; typed state equality fixed that driver
before seal and its targeted rerun passed. Fresh-import results are separate:
275/350 frozen checks pass, 75 fail/error; 36/45 negative attempts are isolated.
Four valid imports additionally pass 16 post-freeze diagnostic checks. The fifth
is rejected before execution. See [results](RESULTS.md).

No frontend, sprite, map or player registration changed. The new policies are
opt-in backend/API consumers; no browser screenshot or normal-player journey is
claimed by this cycle. BM14/BM15 remain pending.

Hosted Verify for this correction commit must be reported against its exact
pushed SHA after commit. The earlier baseline's successful run does not certify
these changes. At the time this file is committed, the new hosted run has not
started; its final status, commit and URL are reported in the task completion.
