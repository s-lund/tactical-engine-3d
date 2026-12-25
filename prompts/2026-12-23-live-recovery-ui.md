# MS-3 · TKT-129

In Load game, add the per-campaign live combat autosave switch and paint the
backend's `recovery_options` (docs/live-combat-checkpoints.md). Keep Continue
(the open session), Resume saved fight and Restore precombat checkpoint distinct,
state what a rewind discards before the player chooses it, and preselect
neither. Show unavailable reasons and refused-resume messages on the expedition
they belong to. Named saves stay reachable.

Visual check: isolated QA pair with disposable saves, 1366×768 and 1920×1080:
legacy, resumable, damaged, failed-replay and autosave-off expeditions; busy and
failed preference change; resume, Continue, rewind and named saves.

Interface copy was written and reviewed against the contract by the same agent
(Claude Sonnet 5.6). These are frontend labels with no catalog consumer.
