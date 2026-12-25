# Manual combat saves need replayable decisions and reachable menus

The campaign autosave intentionally stores a precombat checkpoint, not the live
arena. `GameState` alone cannot reconstruct queued effects, pending decision
closures or the RNG stream. Named manual saves now retain a typed baseline and
accepted intents with generated identities. Replay reconstructs in a memory-only
store and verifies state/RNG before publishing a new campaign owner. Engine
fingerprints reject incompatible combat replay instead of guessing a migration.

A fresh-process test exposed lazy host initialization during replay: importing
the default runtime created an unrelated arena and consumed a recorded identity.
Initialize that host outside the identity scope. Canonicalize sets before hashing
so a different Python hash seed does not invalidate an otherwise identical save.

The formation → load → Alert decision → save regression also caught a read side
effect: `GameSession.to_state()` refreshes discovery. Calling it directly while
hashing a save revealed deployment tiles in the live arena, which an action-only
replay had never revealed. Hash through `session.combat_state()` instead: it
projects a copy, keeping save verification read-only.

The browser check found that the native combat decision dialog made the ordinary
Menu button inert. Campaign decisions now expose their own Menu button without
resolving the choice; deployment also exposes Menu. Save/load and subsequent
Alert choice resolution were checked through Playwright MCP and inspected PNGs.
