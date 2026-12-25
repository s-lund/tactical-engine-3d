# BM21 review reconciliation

Written after both reviews were recorded. The primary evaluation was sealed
(`review-launch.json`, `primary_evaluation` hash) before the independent reviewer
started; the independent review's hash was added on completion.

| Point | Primary (`run-01/evaluation.json`) | Independent (`independent-review.md`) | Resolution |
| --- | --- | --- | --- |
| Descent `initially_known: true` | Blocking: the unchanged v5 CLI rejects it, so the gate fails. | Not raised. The review read the contract's "public map shows the broken stair only" as satisfied. | **The primary finding stands.** The independent reviewer saw only the packet, which does not state the rule (the v5 schema shows only the default `false`). Its silence confirms the root cause: the rule is enforced but nowhere stated ([learning](../../../../../learnings/2026-10-01-undocumented-validator-rule-in-import-packet.md)). |
| A1: post-fight actions reuse attack labels | Callbacks (`trigger: combat_resolved`) in no scene; correct per guide 2. | Ambiguity: a label fallback could find two actions. | **No defect.** The harness falls back only to player-triggered actions, and the contract check attempts every callback and confirms the engine refuses it unchanged (diagnostic `run-91`: pass). |
| A2: reward events' `quest`/`consumes_source` beside explicit effects | Declarative links; no double application observed. | Possible double application if operational. | **No defect.** In `run-91`, deliveries and reports pay exactly 40/120/40 gp and 150/675/200 XP each and reach `delivered`/`full`/`partial` once (L2-17, L2-22, L2-28/31, L2-29). The validator requires these links to match the effects. |
| A3: greeting on arrival or first conversation | Fires on first conversation (BM20 consumer); arrival timing is a BM22/BM23 presentation check. | Packet wording differs (schema vs v3 document). | **Engine behaviour: first conversation.** L2-25 passed in `run-91` by opening the conversation. Whether the UI opens it on arrival is recorded for BM22/BM23. |
| Wedge without a spike may show then refuse | Not raised. | Possible. | **No defect.** The engine's preflight hides it: L2-15 asserts wedge is not offered without spikes (`run-91`: pass). |
| Contents line twice after opening | Presentation note. | Same. | Agreed; BM22 presentation note. |
| Novice warning after commit | Matches the contract's ordered messages; no refusal. | Same. | Agreed. |
| `map_reveal` omitted (report says on_visit) | Not raised. | Schema default holds it. | Agreed: a report inaccuracy, no behavioural effect. |
| Package title, entry, `required_success`, advisory level | Acceptable assumptions. | Undefined by the packet. | Agreed; recorded as assumptions. |
| Added guards (hall-side darts need the hall resolved; wedge/plug need armed; ring withdraw needs light) | Harmless. | Consistent with the sources. | Agreed. |

**Combined result.** Both reviews agree the authored content is source-faithful.
The raw candidate still fails the gate: the unchanged CLI rejects it, so no
behaviour check passes on the raw output and no negative probe is isolated. The
procedure says a failure stops for the user's decision; nothing was repaired or
rerun as an import.
