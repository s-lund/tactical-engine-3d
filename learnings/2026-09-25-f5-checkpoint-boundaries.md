# F5: transient arena state leaked through durable party resources

Normal exact-quartet journeys exposed three independent boundary errors:

- Kessel's authored Undertow used legacy condition strings without a durable
  source owner. Completing his fight preserved drowning/restraint across rests
  and departure. End the encounter-owned hold at settlement, retaining other
  source-owned restraint.
- Authored treatment updated the world HP bag but only removed `downed`, leaving
  the `zero_hp` status source unconscious. Reuse `recover_consciousness` so death
  counters and only that source clear. Preserve sleep, Prone and dropped weapons.
- Durable units reset position but retained `dropped_weapon_at` from the previous
  arena. Reset that coordinate at both persistence and placement boundaries;
  keep `dropped_weapon` and its existing Action-cost retrieval control.

Regression coverage: `engine-backend/tests/test_f5_journey_regressions.py`.
Rules: Dropping to 0 Hit Points / Unconscious, `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.
Normal replay and resource comparisons are documented in `docs/f5-journeys.md`.

Also found: two Vex targets from the same source produced duplicate HUD keys;
including the target in the effect ID fixes the collision without changing marks.
The F1 language contract was backend-valid but impossible to choose in the creator;
two standard-language controls close that presentation gap (Character Creation →
Choose Languages, the same canonical PDF).

All-down stable parties can require hundreds of End Turn clicks and cannot load
mid-combat. Do not misdiagnose this as a terminal wipe, grant HP or silently change
death mechanics. Restart recovery was verified; a player-facing abandon/recovery
flow remains a separate explicit limitation.
