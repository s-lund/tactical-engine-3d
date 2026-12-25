# Encounter resources and scenario rests

## Root cause and ownership

Arena construction reapplied fresh class sheets; the world persisted HP and item
stock but omitted slots, feature uses, and ongoing effects. Disposable units
therefore replenished spells and abilities while discarding buffs. Level
application also assigned full slots. Character HP export read a stale character
record after exploration healing instead of world-owned HP.

`WorldSession.party_combatants` now owns deep character snapshots independently
of `game.units`. `WorldSnapshot` serializes them. Arena entry copies those
characters and resets placement, facing, action/bonus/reaction availability,
movement, and turn-only attack bookkeeping. Inventory projections are excluded:
shared/personal consumables and the wand retain their existing owners. Clearing
an arena cannot recover class resources. Level capacity grows without refunding
previous spending. Character HP export reads `party_hp`.

Legacy snapshots lack the information needed to reconstruct previous spending;
they initialize fresh capacity once. Subsequent checkpoints preserve it. New
adventures and sandbox sessions start with fresh class resources. Loading an
existing adventure restores its checkpoint, not a globally shared spell pool.

## Rest contract

| Decision | Behavior | Source |
| --- | --- | --- |
| Rule | Rules Glossary → Long Rest, rules/SRD_CC_v5.2.pdf, p.185 | pdf |
| Recovery | Living resting heroes regain HP and implemented class slots/uses; no resurrection or inventory refill | pdf: Long Rest and individual Classes entries |
| Eligibility | Exploration at an IR-designated rest location; sufficient coin; ongoing damage blocks the rest | user scope; pdf interruption rules |
| Mill | Dry Mill Floor, free, 8 hours; loft remains empty | common-sense implementation of authorized scenario rest places |
| Hollowbeck | Existing inn, 1 gp, existing half-day duration (12 hours) | existing fixture |
| Repeat rest | Include waiting until 16 hours after the previous rest before starting the next; show total time in button | pdf; common-sense UI |
| Time | Six seconds per round; local travel and physical exploration tasks take one minute; cross-site travel retains fixture half-days | pdf round; common-sense exploration adaptation |
| Deadline | Accumulate sub-half-day time; crossing thresholds runs existing Hollowbeck outcomes; terminal failure prevents recovery | existing fixture + common-sense integration |
| UI/protocol | Backend world action, existing text service buttons, no new spell/VFX/art | common-sense; this is a rest service, not a new combat ability |

Long rests are synchronous deterministic actions at safe designated locations.
No wandering encounters are invented. Short rests, optional Hit Dice spending,
camp supplies, field camping, species-specific sleep exceptions, and playable
rest interruptions are not implemented by this slice. There is no arbitrary
two-short-rests rule imported from BG3. The first adventure day begins at dawn;
the wand regains charges on subsequent dawn crossings, including travel, rather
than on every inn click. Dialogue, document reading and UI inspection do not
advance the exploration clock.

## Effect audit

- Friendly Concentration and target IDs survive combat and saves. Enemy-only
  targets/casters are detached at arena exit. Spiritual Weapon relocates beside
  its caster on the reconstructed grid (original presentation adaptation).
- Timed effects tick through exploration using the existing combat resolver,
  including delayed Acid Arrow damage and Aid's maximum-HP rollback. Ongoing
  damage cannot be erased by clicking Rest. Sleep ends Concentration.
- Wild Shape retains form stats, backup and spent uses; its SRD half-level-hour
  duration now expires in either mode and restores the original form.
- Heroism's temporary HP ends with its Concentration. Dodge/Disengage and Guiding
  Bolt's turn marker are cleared on combat exit. Hide remains existing backend
  state; this does not add exploration perception or fog of war.
- Guidance can now affect exploration checks through the persisted party roster.
- Other unimplemented conditions, rest-specific curses and diseases remain
  outside this reliability slice. No blanket conditions/feature-dictionary reset
  is used as recovery.

## Verification

`tests/test_adventure_resources.py` contains 16 regressions: normal attack and
playback encounter completion, two arenas without recovery, JSON checkpoint and
real save/load API paths, both rests, invalid location/combat/coin guards,
HP persistence, no revival, healing-only behavior, added level capacity,
Concentration/timed effects, damage/Aid expiry, Wild Shape, class-specific
recovery, wand dawns, consumable non-replenishment, and legacy snapshots.

Visual QA uses a copy of the current frontend at `127.0.0.1:3001`, the current
backend at `127.0.0.1:8002`, and disposable `tmp/resources-qa/data`. Playwright MCP
routes only the QA browser's requests with test-origin CORS headers. No requests
mutate the player's live backend or saves. A five-second probe identified a hung
live frontend; QA used webpack in the isolated copy because Turbopack rejected
the dependency junction. Screenshots are overwritten under `tmp/visual-checks/`.

Results: full backend suite **328 passed**. After the currency-label correction,
the 16 resource/rest regressions passed again. Changed frontend files pass ESLint;
full TypeScript still reports the pre-existing `CharacterCreator.tsx:461`
optional `expertise_count` error, the next Priority 1 item. No global lint rule
was disabled.

Playwright semantic clicks and inspected screenshots passed for Mill Floor rest
(`resources-mill.png`, `resources-mill-rested.png`) and Hollowbeck inn rest
(`resources-hollowbeck-rested.png`). Mill showed free 8-hour rest, recovery, and
24-hour wait/rest. Hollowbeck showed 12-hour rest, Gold 5 → 4, recovery, and
28-hour wait/rest. Read-only backend state matched the UI. The old hardcoded
Silver label was corrected to paint backend `currency_label`. Hollowbeck's
existing placeholder room art was observed; replacing it is outside this change.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
