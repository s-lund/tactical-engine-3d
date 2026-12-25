# BM22 preview storage on a fresh checkout

The first BM22 publication (`d8c9f22`) failed hosted Verify with eight setup
errors: `generate()` passed the ignored repo `tmp/` directory to
`TemporaryDirectory` without creating the parent. Local runs already had that
folder, and the command-line entry point created it; importing and calling the
helper in pytest bypassed that entry point.

Create the scratch parent inside `generate()` before opening disposable campaign
storage. The regression runs the real generator under a fresh temporary root,
checks completed snapshots and verifies that disposable storage is removed.
It failed with the same missing-parent error before the fix. All 12 focused
preview/presentation checks passed after it. Full local and exact-commit hosted
verification are recorded in the publication handoff.

[Initial CI run](https://github.com/s-lund/tactical-engine/actions/runs/36962470700).
The fix was isolated from concurrent BM23 edits in the shared checkout.
