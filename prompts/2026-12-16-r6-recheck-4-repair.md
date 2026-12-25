# R6 follow-up repair

Fix the three blockers in `tmp/r6-recheck-4/REVIEW.md`. Reproduce the nullable witness, contradictory active Legacy clock and combined ledger losses on a disposable copy. Check both versions, all four store operations, live sessions, parked arcs, quiet saves, branch loading and reverse exports. Preserve standalone and sparse snapshots, healthy siblings and valid parked clock differences.

Keep all data and temporary directories isolated. Leave player saves, immutable fixtures, prior evidence and the coordinator queue untouched. Verify locally with the regression tests, independent scratch probes, integrated verifier and browser journeys. Keep the gate false and Wave 5 paused for independent review.
