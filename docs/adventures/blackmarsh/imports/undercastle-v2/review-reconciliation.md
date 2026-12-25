# Reconciliation after the independent review

The primary evaluations were completed and LF-hashed in `review-launch.json`
before the fresh reviewer started. The reviewer received only the packet, oracle
and raw candidates/reports. Both reviews remain unchanged. This reconciliation
adds execution and implementation evidence that was deliberately withheld from
the independent reviewer.

| Finding | Primary/execution evidence | Independent finding | Adjudication |
| --- | --- | --- | --- |
| Run05 needle annotation | CLI rejects `$.traps[1].adaptation`; all runtime attempts fail before setup completes | No definite reachable mechanical source violation; no validator executed | Both statements can hold. The missing declaration is a real semantic-validation rejection. The static review did not identify it. Required import validity is unmet even though numeric trap behavior matches. |
| Dark disarming | Runs01–04 explicitly require light and reject atomically; frozen test assumes error contains `light` | All five express continuing carried light for deface/wedge/needle | Agreement on authored behavior. Preserve the frozen error-word failure and separate diagnostic passes; do not attribute a missing light rule to these candidates. |
| Abandonment ledger | Run01 claims a zero-value variant; frozen assertion demands no claimed event; diagnostic shows unchanged party and terminal quest | Zero-valued claim is representational variation, with no invented payout | Agreement. Source says nothing paid, not no bookkeeping. Retained failure is an evaluator assumption, not extra currency/XP. |
| Withdrawal | Primary records free dismissal plus existing graph; did not certify complete UI behavior | Literal one-choice room withdrawal is not represented by dismiss alone | Retain this explicit presentation/format gap. Physical return remains available at the declared travel cost; a dismissal test is not full withdrawal acceptance. BM15 must resolve the normal control behavior. |
| Living-party eligibility | `_exploring` rejects unless exploring with an eligible living party member, and `_guard` invokes it | General candidate condition union has no living-party predicate; consumer evidence excluded | The existing backend supplies this gate. Its absence from authored conditions is not a missing runtime primitive; the independent review correctly withheld execution certification. |
| Entry level | Run05 uses1; others2. Acceptance guards do not use it | Intended-level versus minimum-entry semantics are ambiguous | No additional admission failure found. Preserve the metadata ambiguity for future format clarification; do not invent a new level gate. |
| Art/UI/saves/exact creatures | Backend tests cover selected consumers, API/process restart and separately named real fights; no normal UI certification | Pending map/background/portrait requests do not establish art, public-map crop, exact execution or migration | Agreement on evidence limits. Backend checks supply some withheld evidence, not complete player acceptance or all-branch balance. |

The trap field has a notable contract asymmetry: the exported JSON schema permits
an omitted/null adaptation, while the frozen semantic validator requires a
nonempty declaration for both registered traps. Packet authoring-guide-v3 tells
authors to declare the exploration adaptation, but the independent schema/source
review did not catch run05's omission. A future revision should make that
obligation unmistakable and align authoring diagnostics; this trial's schema,
validator, candidates and results are not changed after generation.

Evidence paths: `run-05/validation.json`; each valid run's `revision-checks.json`
and `followup-diagnostics.json`; run01 `routes.json`; independent report sections
“Literal withdrawal,” “Living-party,” “Entry-level,” and “Format review.” Runtime
eligibility is `engine-backend/adventure/district.py`, `_exploring` and `_guard`.
The annotation check is `engine-backend/adventure/candidate_v2_validation.py`
inside trap validation, inherited unchanged by v3.

The final decision is unchanged: **all-five acceptance failed**. The correction
implementation and local root checks pass; the import gate does not. Primary
`not_accepted` statuses preserve the frozen failures rather than silently waiving
test assumptions. Neither report has been rewritten to manufacture agreement.
