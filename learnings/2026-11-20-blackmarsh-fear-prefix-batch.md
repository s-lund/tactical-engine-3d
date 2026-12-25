# Retained path validation repeated complete spatial proofs per edge

An elapsed-only cProfile pass on published 8015f63 preserved the unchanged
original paid-Fear acceptance assertions and excluded fixture setup. Eighteen
`fear_approach_prefix` calls took 31.836 seconds within a 48.139-second profiled
elapsed transaction, calling the original distance reader 204 times. Queued
walk validation repeatedly checked the retained path, rebuilding complete
actual bodies and Source fingerprints for its edge comparisons. These times
are nested; they must not be added together. State projection was 2.408 seconds
and the five already-batched route searches 4.179 seconds in that profile.
The corresponding earlier unprofiled actual intent was 22.146066 seconds.

The fix wraps one complete measured prefix check in the existing synchronous
ground-forecast search. The same first-closer loop compares mathematical body
distances; full original source/body/state/alias/roster/RNG checks still bound
the entire query. The scope ends before any queue execution or movement.
Detached/no-source/empty/single-point/custom-path inputs keep the old reader;
top and unfamiliar-storage queries retain the existing original fallbacks.

Incremental diagnostics compare exact prefix results for away/closer/returning
and empty/repeated paths, original invalid-path exception types/messages, and
refusal when body/RNG changes occur before the prefix returns. Original Fear
and queue consumer assertions remain unmodified. Mechanical scope is Fear
p130 and Frightened/Movement, `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.

All 66 focused cases passed in 30.09 seconds (13 new exact-prefix/error/boundary
cases and 53 existing Fear/queue cases). The identical elapsed-only profiler
then measured 21.152 seconds, compared with 48.139 seconds before. Eighteen
prefix checks fell from 31.836 to 6.397 seconds; fresh body-frame reconstructions
fell from 745 to 187 and Source fingerprints from 1,024 to 316. The five route
searches remained approximately unchanged at 4.132 versus 4.179 profiled
seconds. Original paid-Fear acceptance assertions passed in both profile runs.

The identical unprofiled acceptance harness separately measured the actual
elapsed transaction at 7.1470715 seconds, versus 22.146066 seconds before. The
38.025-second whole-case time includes setup and must not be presented as the
intent response. Five actual route outputs/budgets remain identical. These
are local measurements, not guarantees for every scene or computer. The tested
intent is below the existing ten-second timeout; integrated/runtime/UI and
earned-player gates still need coordinator verification.

Private evidence: `fear-prefix-batch-focused-20nov-v1`,
`fear-prefix-batch-profile-20nov-v1` and `fear-prefix-batch-timing-20nov-v1`.
The before profile/timing remain in `ground-forecast-paid-fear-profile-20nov-v1`
and `ground-forecast-paid-fear-timing-20nov-v1`. Exact source hashes, routes,
profile data, logs and JUnit are retained there. Actions remain waived; no PR.
