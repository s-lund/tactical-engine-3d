# Leveling journey contract

Status: leveling journey and selected level-2 skill features implemented and
verified. Requested full subclass expansion remains unfinished.

Source: Character Creation → Level Advancement → Gaining a Level and Classes,
rules/SRD_CC_v5.2.pdf, page 23 and each class entry. See NOTICE.

Accepted user decisions: individual ready badge → review gains and choices →
confirm; completion outside combat; include missing class features and subclasses.
Scope follows the existing nine playable classes through character level 3.
Optional Reactions use backend-owned Use/Skip; allocations and subclass defaults
remain editable (accepted in prompts/2026-09-06-l3-player-spell-selection.md).

## Advancement transaction

| Row | Contract | Source |
| --- | --- | --- |
| Identity | level_up; Level up; character advancement, not a cast | common-sense |
| Eligibility | per-character share of party XP; thresholds 300/900 | pdf |
| Class | current class; SRD subclass at level 3; no multiclassing in this slice | common-sense |
| Economy | no Action, slot, use or elapsed time; no rest required | user |
| Timing | earned level remains pending until individual confirmation outside combat | user |
| Target | one owned party member; sequential levels | user |
| Range, area, LOS, attack, save, damage, Concentration | n/a; character management | common-sense |
| HP | existing fixed class increment plus Constitution, minimum 1 | pdf |
| Resources | preserve spending; add only new capacity | common-sense |
| Choices | validate all choices before committing any gains | common-sense |
| Cancel / interruption | no mutation; readiness survives closing, travel, refresh, save/load | user |
| Duplicate/stale | reject outdated level/revision; never apply twice | common-sense |
| Combat | show readiness; completion unavailable until exploration | user |
| Art | existing portraits, readable gain cards and badges; no cast VFX | common-sense |
| Unsupported levels | explicit level-3 ceiling; retain XP | common-sense |
| Legacy | retain already applied levels and pending spell choices | common-sense |
| Verification | mixed party, defer, atomic failure, duplicate, sequential gain, rest, combat, checkpoint; actual UI screenshots | common-sense |

## Findings

Baseline simulation: Fighter 1/12 max HP → 2/20, Wizard 1/8 → 2/14 immediately
after 600 party XP. Only Wizard has pending spell choices. `_resource_units`
also promotes every combatant to `party_level`, so a UI-only confirmation
would not prevent upgrades during reads, rest, or encounter reconstruction.

The subclass batch inventory remains in 2026-09-06-l3-skill-evaluation.md;
each entry needs its source/contract, resolver, access, art and verification.

## Skill feature contract

Identity (pdf): Wizard/Scholar, Bard/Expertise and Jack of All Trades,
Ranger/Deft Explorer; class features, level 2, always-on. Sources: each named
Level 2 entry under Classes in rules/SRD_CC_v5.2.pdf, and Character Creation →
Standard/Rare Languages. IDs match existing catalog (common-sense).

Economy, slot, consumption, Concentration, duration, uses, ritual, components:
n/a, persistent passive features without activation (pdf). Target self;
range/shape/radius/LOS/preview/cancel targeting n/a (pdf). Confirmation follows
the shared transaction, and cancellation spends nothing (user).

Resolution (pdf): Scholar doubles proficiency on one proficient Arcana, History,
Investigation, Medicine, Nature or Religion skill; Bard chooses two proficient
skills for Expertise; Ranger chooses one without existing Expertise and two
languages from either language table. Jack adds half proficiency, rounded down,
to skill checks lacking proficiency; never add again to a proficient skill or tool.
No attack/save/DC/critical/damage/heal/temp HP/movement/terrain effects (n/a).

Interactions: duplicates/ineligible choices rejected atomically; no stacking
Expertise; qualifying and nonqualifying checks tested. Full HP, downed, cure,
immunity/resistance, partial area, empty/scenery targets, footprints, own area,
ranged-in-melee, Concentration and overlapping areas are n/a because these
features modify knowledge and skill checks rather than targeting creatures.
No conflation with adventure condition tags. AI does not acquire player levels.

Wild Shape: the level-up transaction rejects a transformed body rather than
adding permanent character HP to the temporary form. The review explains that
the character must first return to normal form.

Art/observability: existing portrait and readable feature choices, plus permanent
Expertise/language entries in progression view. No active icon or
travel/impact/persist/caster animation, because there is no cast (common-sense).
Remove their disabled cast controls. Verify legal/rejected choices, actual
check bonus, checkpoint/personal-character persistence and Playwright review.

## Verification and outstanding work

- Full backend suite: 569 passed. After final persistence/stale-rest regression
  additions and Wild Shape guard, advancement + spell-access tests: 30 passed.
- TypeScript, changed-file ESLint, and whitespace checks passed.
- Actual Playwright: two saved-character fixtures in a disposable Drowned Mill
  world, 600 party XP; defer/reopen, independent Fighter confirmation, Wizard
  History Expertise selection with spell choices, confirmation notification,
  permanent level/XP/Expertise display. Screenshots read at 1400×900 and 390×844:
  `tmp/visual-checks/leveling-review.png`, `leveling-choices.png`, `leveling-narrow.png`.
- Final visual run used the QA harness frontend on 3049 and disposable leveling
  API on 8047 (8049 requests routed to it); the live player's game was not reset.
  Fixture was deterministic for this noncombat flow; no dice were rolled.
- Earlier browser retries: cold Next font download exceeded navigation timeout;
  fallback fonts rendered. A checkbox locator needed case-insensitive matching.
  These were QA issues, not player-flow failures.

Outstanding scope is substantial: nine level-3 subclass resolvers, choices,
optional Reactions, healing allocation, always-prepared grants and their art;
Tactical Mind and remaining class-feature gaps; complete spell catalog and
post-level-3 progression. No claim that the user's entire requested scope is done.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
