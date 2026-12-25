# Level 4 spell closeout (TKT-114)

All 34 level 4 spells were compared with the class lists printed in Spell
Descriptions (`rules/SRD_CC_v5.2.pdf` pp. 110–172), chosen in a real level-up,
cast from that selection, and reloaded. The class table had no differences.
Every row had been marked implemented and had its own passing tests, yet several
paths could not be reached or were wrong in ordinary play.

## Root causes

- **Control Water never worked in a real fight.** Its resolver read
  `session.water_geometry`, which only its own tests set. Every live cast was
  refused for lack of water, even in a flooded arena. Geometry now comes from the
  arena's `water_tiles`. The later-turn action and the whirlpool escape were
  registered but never granted, and the flood and trench cells never reached
  movement.
- **Control Water had no exploration entry.** The world module held free
  functions that nothing called. It now offers actions, keeps its state in the
  save, and carries the effect into and out of a fight at that location.
- **Higher slots for Banishment, Charm Monster and Freedom of Movement** reached
  one creature. The resolvers accepted more, but `game_c5_slots.py` never told the
  picker (pp. 112, 114, 134). Exploration Freedom of Movement had the same limit.
- **Compulsion** highlighted its own caster, then refused the choice.
- **Giant Insect could not be confirmed.** `BattleHUD.tsx` kept a list of spells
  allowed on ground without creatures. Giant Insect, Control Water, Faithful Hound
  and Stone Shape were missing, as were six level 5–6 placements, so Confirm stayed
  disabled. The list is now `map-visualizer/lib/empty-area-abilities.ts`, with a
  test. API tests could not see this.
- **Internal ids reached the player** in Hallucinatory Terrain, Private Sanctum
  and Stone Shape text (`loc.mill_floor`, `mill_masonry`).
- **An unvisited room was named by a spell label.** The first version of the
  exploration action offered "Grain Store" while the map still said "Unexplored
  passage". Only a screenshot showed it. Water is offered only where the party is
  or has been.

## Found by independent QA

- **Cutting Words could freeze a fight.** An enemy's attack is rolled while its
  walk settles. `tactical_checks.py` pauses that roll by rewinding the whole
  action, so the finished walk became pending again. `GameSession.to_state` hid
  any prompt behind pending playback, while the server refused everything except
  an answer. Clients and tests both hung. A suspended roll now shows its prompt
  without the old playback, and the walker is drawn where it stopped. The same
  rule covers every optional roll that interrupts a settle.
- **The closeout suite was flaky.** `enter_fight` seeded its dice after the
  enemies' opening moves, so the freeze appeared only in some runs. It now seeds
  before initiative.
- **Seeding was not enough.** Unit ids are random UUIDs that order the roster, so
  the same seed gave different fights in each process, and a test that hoped one
  of 12 seeds would raise the prompt failed in some runs. Repeating it in one
  process, or only a few times, hid this. The closeout characters now have fixed
  ids, and the freeze test forces the situation: enemies act next and always hit.
  A regression test must set up its trigger, not search random fights for it.
- **Phantasmal Killer reported a failed save as a success** when the damage
  killed the target. Vitriolic Sphere promised next-turn damage to a dead one.
- **Confusion and Wall of Fire logged nothing** when no creature was caught. The
  original Confusion screenshot recorded such a miss and was accepted as proof.

## What to keep

A screenshot proves a cast only if its log line names the spell and its result.


Tests that call a resolver with hand-made context prove the rule, not the path to
it. `tests/l4_closeout_support.py` goes through level-up, the picker, prompts,
the end of the fight and the save. TKT-115 and TKT-116 can reuse it. Hold Monster
has the same higher-slot picker gap and belongs to TKT-115.

## Recorded limits

- No authored site has a measured current or 25 feet of water outside a submerged
  arena, so Redirect Flow and Whirlpool are not offered in exploration.
- Exploration casts spend the lowest legal slot. Freedom of Movement shares a
  higher slot with companions in party order when no level 4 slot is left.
- Paladins and Rangers gain level 4 slots at class level 13, above the supported
  cap of 12. Their list entries stay recorded and are not selectable.
