# Ranged attacks in close combat

## Core prompt

Implement one `PLAN.md` slice: ranged attacks in close combat use Disadvantage.
Read the SRD 5.2 source and the existing d20, combat, playback, log, and HUD
contracts before changing code. Keep the Python backend authoritative and do
not implement Cover, Opportunity Attacks, or unrelated conditions.

## Grill decisions

- Playback and combat logs retain one d20: the face kept after Disadvantage,
  plus `disadvantage: true`; existing `d20` and `d20_total` fields remain
  compatible.
- The backend hit-chance estimate uses the same Disadvantage math. The
  visualizer continues to paint the backend estimate without its own melee
  check.
- The trigger is a living, non-surrendered hostile player/AI unit within one
  Chebyshev square. Scenery, allies, downed units, and surrendered units do
  not count. With no visibility state, eligible hostiles are treated as able
  to see the attacker.
- Current ranged attack spells, including Fire Bolt and Starry Wisp, trigger
  the rule; melee attacks do not. Future spell exceptions remain a later
  slice.
- Backend attack/spell log lines include the English clause “at
  Disadvantage.”

## Approved implementation

Add generic Advantage/Disadvantage selection to the d20 roller, including
two-roll cancellation, route the close-combat modifier through both targeting
hit chance and player/AI resolution, expose the effective flag in playback and
logs, and cover the behavior with ScriptedRng tests.
