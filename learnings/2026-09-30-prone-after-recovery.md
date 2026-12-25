# A hero who wakes outside combat stayed Prone forever

Date: 30 September 2026.

## Symptom

In the undercastle study, after "Cure Wounds — Dawn heals Ember", the HUD showed
Ember at 9/9 HP and "prone". She entered the next encounter Prone, so standing
cost half her Speed. Stable natural recovery (death save → 1 HP after
`recovery_rounds`) behaved the same way.

## Root cause

`srd/dying.py` `mark_zero_hp` adds `prone` and `downed`. `recover_consciousness`
removes `downed` and the zero-HP source but deliberately keeps `prone`.
Rules Glossary → Unconscious, `rules/SRD_CC_v5.2.pdf`: "When this condition
ends, you remain Prone." In combat that is correct: the `stand` ability spends
half Speed. Exploration has no movement economy, and no exploration boundary
(district `elapse`, rests, `collect_aftermath`, `durable_copy`/`arena_copy`,
legacy `WorldSession._elapse`/aftermath) ever cleared it. Toppled or Grovelled
heroes who ended a fight Prone had the same problem.

## Fix (player decision, 30 September 2026)

`adventure/resources.py` `stand_outside_combat` removes `prone` from a hero
who is conscious and able to move. It needs HP above 0, not dead, a Speed above
0 and none of the Speed-0 conditions: Grappled, Restrained, Unconscious,
Paralyzed, Stunned or Petrified. That follows Rules Glossary → Prone: "If your
Speed is 0, you can't right yourself". It is called at:

- every committed district exploration state (`DistrictSession._transaction`
  when `mode == 'explore'`), which covers travel, rests, withdrawal, stable
  recovery inside `elapse` and BM18 healing, plus legacy `WorldSession._elapse`.
  `district_services.py`, which holds district `elapse`, is frozen by
  `candidate-contract-v3-freeze.json`. BM17 already released `district.py`,
  so the player chose that commit point instead of a new freeze release;
- district `collect_aftermath` and the legacy combat aftermath;
- `arena_copy`, which lazily repairs older saves; there is no save migration;
- the legacy `_resource_units` consciousness repair, because Ilve's treatment
  doesn't elapse time.

Arena time and in-arena healing keep SRD behaviour; standing costs half Speed there.
A hero who is still unconscious (at 0 HP or under Sleep) stays Prone.

Tests: `engine-backend/tests/test_exploration_prone.py`.

## Rule

An SRD condition whose only ending is a combat-economy cost needs an explicit
exploration-boundary rule. Otherwise it silently persists across arenas.

This work includes material from the System Reference Document 5.2 ("SRD 5.2")
by Wizards of the Coast LLC; see [NOTICE](../NOTICE).
