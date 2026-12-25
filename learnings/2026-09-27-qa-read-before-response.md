# Browser QA must wait for the backend to apply a clicked intent

**Context:** hosted Verify for the BM12 commit `768a33e` failed only the
"Adventure lighting browser regression" (`scripts/qa_f4_case.py`); every backend
test, the other browser cases and the same case run locally passed.

**Symptom:** `assert read()['active_unit_id'] == 'f4-0'` failed right after
clicking **Confirm formation**. The CI screenshot still showed the formation
phase with the button disabled; the recorded confirm response (arriving later)
held the normal Alert Initiative Swap decision.

**Root cause:** the case reads backend state immediately after a click. On a slow
runner the confirm request had not been applied yet, so the loop saw no pending
decision, stopped skipping and asserted too early. BM12 did not change Mill,
formation or HUD behavior; the race was latent.

**Fix:** the case now polls backend state until formation ends, until each
skipped decision is replaced, and until the expected hero's turn starts (20 s
limit each).

**Rule:** after a click that sends an intent, wait for an observable backend
consequence before asserting; never assume the response has landed.

**Recurrence (1 October 2026).** Hosted Verify for the BM21 commit `003fc2c`
(documentation only) failed the same case one step later: the read right after
**Extinguish Torch** still saw bright light. The settle fix had covered formation
and decisions only. Extinguish and relight now settle on `dark_without_light`
too. Every click that sends an intent in this case now waits for its
consequence.
