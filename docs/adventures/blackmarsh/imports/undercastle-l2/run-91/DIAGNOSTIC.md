# run-91: diagnostic copy, not an import

Created by the evaluator after `run-01` failed CLI validation, to show whether
that failure is the only defect. It is `run-01/candidate.yaml` with exactly one
change: `$.locations[0].initially_known` from `true` to `false` (line 104).
The raw `run-01` output is unchanged. This copy is not a generator output, is
not gate evidence and must never be registered. The same frozen drivers ran on
it (`BM21_RUN=91`): the v5 CLI validates and composes it; 45/45 route checks,
6/6 fight checks and 20/20 isolated negative probes pass.
