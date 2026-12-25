# W7 acceptance must fail on broken controls and incomplete salvage

The combat timeout workaround caught normal click failures, forced a click, then
dispatched another JavaScript click. It also substituted another decision option
when Skip was absent. This could conceal inaccessible controls or submit twice.
An arbitrary backend revision change did not prove the requested decision resolved.

The runner now clicks exactly once with normal Playwright actionability checks,
matches the submitted Skip decision ID or disarm intent, checks the successful
response and resulting decision/targeting state, and waits for the control to
disappear when no next decision is queued. Missing and obscured Skip regressions
use real Chromium and assert that no alternative button was clicked.

The salvage check formerly used generated loot as its own expected inventory.
Conservation during collection could pass even if the handoff omitted equipment.
The independent oracle records initial enemy recoverable gear and observes HP in
combat action responses before playback settlement clears the arena. It requires
the exact encounter source and quantities for defeated enemies; living enemies
contribute nothing. UI assertions then check displayed reward quantities before
collection. Negative checks cover missing/extra items, under-counts and wrong or
additional sources. These checks exercise the existing equipment contract in
`docs/equipment-rewards.md`; they introduce no mechanical rules.
