# Native v7 tests after integration

The preparation fixture added its operations mixin around the old public
DistrictSession. Once production itself included that mixin, retaining the
fixture caused duplicate-base MRO collection failure. Use the actual public
DistrictSession and CampaignSession and assert native dispatch directly.
Remove the temporary Package adapter; preserve every behavioral assertion.
Fresh-process actual API probes separately verify imports and pending replay.

Full verification also caught a historical direct-trace coordinate moving seven
lines after the new dispatch imports/branch. Keep the original 223-row inventory
unchanged. A separate exact-hash coordinate release relocates only that target;
the test proves its before target, unchanged path/expression and seven-line shift
before applying every original source/trace assertion to current production.
