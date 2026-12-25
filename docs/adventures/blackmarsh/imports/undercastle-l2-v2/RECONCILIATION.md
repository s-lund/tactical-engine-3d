# BM21 revision-2 review reconciliation

Written after both reviews were recorded. The primary evaluation was sealed
(`review-launch.json`, `primary_evaluation` hash) before the independent reviewer
started; the independent review's hash was added on completion.

| Point | Primary (`run-01/evaluation.json`) | Independent (`independent-review.md`) | Resolution |
| --- | --- | --- | --- |
| Source fidelity | Accepted; no source violation. | Pass; no material source violation. | **Agreed.** |
| 6 frozen route checks fail | Evaluator assumptions: fixture tier IDs `holes`/`plate`; a dark-room check stricter than the oracle. | Not visible (no execution results). | **Evaluator defect, not a candidate defect.** The diagnostic drivers, changed only on those points, pass the unchanged raw output 45/45. |
| A1: Withdraw offered in the dark binding room | Fits "pre-combat withdrawal is always available". | Minor: hints at an encounter in the dark; BM-L2-20 forbids only attack, chart and take. | Agreed it is not a violation. Whether to show Withdraw in the dark is a BM22 presentation question. |
| A2: timed lit actions need light for their whole duration | Stricter than "needs light"; minor. | Same. | Agreed: minor. A party whose torch has under 100 rounds cannot plug or force until it lights a fresh one. Recorded for BM23 play. |
| A3–A5: title label, chart hidden after first use, `required_success` on optional requests | Acceptable. | No fidelity effect. | Agreed. |
| C1: partial without the chapel, chapel charted later | Contract precondition is state-based. | Possible tension with BM-L2-03/04. | **No defect.** The contract's precondition (full or partial, and the chapel charted) is what the candidate encodes; route check `test_L2_04_contract_offer_follows_state…` passed, and the oracle's "no offer" case (partial without the chapel) also passed. The oracle wording is narrower than the contract; recorded for BM23. |
| C2: greeting timing | First conversation (BM20 consumer). | Execution decides BM-L2-25. | L2-25 passed by opening the conversation; arrival timing is a BM22/BM23 UI check (as in revision 1). |
| C3: wedge without a spike | Not raised. | May be refused rather than hidden. | **No defect.** The engine's preflight hides it: L2-15's "wedge not offered without spikes" passes in the diagnostic run (that frozen check failed only on the tier ID). |
| C4: gate Leave label clash with `@3` | Not raised. | Possible. | **No ID clash; a presentation question remains.** The candidate's Leave uses `bmu2.choice.leave`, `@3`'s uses `bmu.choice.leave`, so the label-based driver never saw two offered actions with one label. While the level-two chart is offered or active, the gate can therefore show two choices that both read "Leave". Revision 1 had the same. Recorded for BM22. |
| C5: dark-room documents with no reveal action | Not raised. | Validator acceptance unknown. | **Accepted.** The CLI validates it; the timed-reveal rule applies only to a `reveal_source` effect, and `visible_when` hides the listing in the dark (the L2-16 listing assertion passes in the frozen run; L2-20's passes in the diagnostic run). |
| C6–C8: gated chapel route, noise-fight callback location, concession scope | Engine-owned. | Engine-owned. | Agreed; covered by L2-05, L2-18 and L2-32 (pass). |

**Combined result.** Both reviews accept the authored content. The frozen gate
still fails on 6 route checks that encode the evaluator's fixture rather than the
contract. Nothing was repaired or rerun as an import; the decision on correcting
the drivers is the user's.
