# Blackmarsh native CI fixture repair

Reproduce the four BM30a milestone variants and the undercastle failed-disarm
case on `d8d6f4a7be9ce9280479e535b9205633d179f53a`. Use ordinary authored
quest transitions and a genuine campaign save for the milestone setup. Reach
the needle through the existing search action and use a diagnostic seed on the
existing random generator to force the tool-check failure. Preserve payout
amounts, the four status checks, restart, duplicate-claim refusal, and the
needle's one trigger and selected-hero damage. Keep work limited to the two
test files and this slice's evidence.

From `engine-backend` with isolated test data, run:

```powershell
uv run --project . python -m pytest -q `
  tests/test_bm30a_v7_runtime_consumers.py `
  tests/test_undercastle_devices.py::test_disarm_failure_triggers_the_needle_on_that_hero `
  tests/test_undercastle_devices.py::test_found_needle_can_be_disarmed_and_contents_are_granted_once `
  tests/test_undercastle_devices.py::test_picking_an_armed_lock_triggers_the_needle_first_then_it_is_inert
```

For Native scene failures, keep the complete rollback comparison including
the measured cabinet, require measured-entry resume to use the saved graph,
and run an actual formation confirmation before the invalid extra debit.
Use real action observation before the forged-replay refusal.
