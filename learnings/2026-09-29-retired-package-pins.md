# Retired package versions must stay readable to every migration step

Date: 29 September 2026 (BM17).

## Symptom

After registering `blackmarsh_undercastle@3`, resuming a genuine BM15 record with
interrupted combat (pinned to @2) failed with
`campaign_package_mismatch: blackmarsh_undercastle; original save preserved`,
instead of the expected "restore the precombat checkpoint" (409).

## Root cause

The upgrade itself was correctly deferred, but the district join runs next on
Resume. `join_districts` resolved the record's existing pins against the
**registered** packages only (now @3), so the @2 pin looked like a changed
package. `pinned_districts` also keyed packages by ID, so offering both
versions would have silently kept only one.

## Fix

- `pinned_districts` matches the exact pin among every offered version with that ID.
- `join_districts(..., readable=...)` resolves existing pins against registered
  **and** retired packages, but joins only registered ones.
- Resume and manual-save replay use `campaign_packages.readable_districts()`.

## Rule

When a package version is retired, every path that reads an existing record must
still read it: resume, recovery, manual-save replay and each migration's pin
resolution. Only new pins (joins, new expeditions) use the registered version.
The regression test is `test_notice_does_not_reveal_an_unknown_trap` (interrupted
@2 record → 409 → recover at @2 → upgrade on next Resume).
