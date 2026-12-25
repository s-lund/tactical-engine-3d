# Shared-potion acceptance must acknowledge the cast before waiting for idle

Verify run 34869366494 failed the existing shared-potion browser regression on
commit 45b580f. All backend, frontend and other smoke checks passed.

The test clicked a map target without awaiting its response, then called `idle`.
Before the cast reached the server, the previous armed state already satisfied
the idle predicate (no playback, correct actor, rendered revision up to date).
The subsequent HP/Bonus Action assertion could therefore inspect pre-cast state.
The CI artifact recorded a successful potion cast with healing after that check.

The map click now waits for a successful response matching the exact cast, caster,
ability and recipient before waiting for playback. No sleep, forced input or
weakened HP/inventory assertions are used.
