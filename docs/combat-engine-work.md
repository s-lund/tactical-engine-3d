# E — Combat engine delivery ledger

10 September 2026. E1 remains the normal turn lifecycle. This increment supplies
the bounded E2–E7 primitives and their Fog Cloud/Entangle consumers. Full class
progression, arbitrary spells and whole-adventure R3 acceptance remain separate.

## Accepted engine adaptations

The user accepted all five recommendations on 10 September:

- Continue combat when every hero is unconscious while death saves or recovery
  remain possible.
- Backend-owned optional Use/Skip decisions have no timeout, survive browser
  refresh and block continuation. Existing Opportunity Attacks stay automatic.
- Share current visibility among heroes; retain discovered terrain, hide enemies
  outside current visibility and stop movement on discovering a new enemy.
- Implement explicit elevation/water declarations demanded by authored encounters.
- Deliver playable Fog Cloud and Entangle with the general area system. Higher
  character levels and their spells remain deferred.

## E2 zero-HP contract

Source: Playing the Game → Dropping to 0 Hit Points, Healing, Temporary Hit
Points; Rules Glossary → Unconscious, Prone, Dead, Help, in
`rules/SRD_CC_v5.2.pdf` (`pdf`).

| Contract field | Decision | Source |
| --- | --- | --- |
| Identity/access | Death saves are a turn lifecycle rule, not a cast ability; Stabilize is a contextual Help action available to combatants | pdf |
| Machine identity | `stabilize`; persistent per-unit death successes/failures, stable/dead state and recovery time | common-sense |
| Economy | Death saves at start of own turn, no resource; Stabilize costs Action; no slots, Concentration, uses/rest, ritual or components | pdf |
| Targeting | Stabilize a living unstable creature at 0 HP within 5 ft; no healing of dead creatures; no area, friendly fire or target allocation | pdf |
| Resolution | DC 10 Wisdom (Medicine) to stabilize; death d20 10+, three successes stable, three failures dead; natural 1 two failures, natural 20 restores 1 HP | pdf |
| Damage | Monsters die at 0; massive remainder at least HP maximum kills; damage at 0 incurs one failure, critical two; temporary HP do not restore consciousness | pdf |
| Duration | Stable recovery after 1d4 hours; HP recovery/stabilization reset both counters; damage ends stability | pdf |
| Conditions | Zero HP causes Unconscious and Prone; healing ends only the zero-HP-owned unconscious state, does not stand the creature or refund resources | pdf |
| No-op/cancel | Stable/dead/positive-HP targets refused before spend; existing targeting and cancel protocol | common-sense |
| Presentation | Existing downed pose, backend status/logs/counters; no travel or impact because Help and death saves are not projectiles | common-sense |
| AI | Existing attack policy retained; no new automatic stabilization policy | common-sense |
| Initiative/defeat | Unconscious heroes retain turns; continue while recovery remains possible | user |
| Persistence | Unit fields survive arena resource copies/checkpoints; refresh reads live session | common-sense |

## E4 decision and healing allocation contract

| Contract field | Decision | Source |
| --- | --- | --- |
| Identity/access | Existing `lay_on_hands`, Lay On Hands, Paladin L1; existing creator/save access retained | pdf |
| Source | Classes → Paladin → Level 1: Lay On Hands, `rules/SRD_CC_v5.2.pdf` | pdf |
| Economy | Bonus Action, chosen HP from pool of five times Paladin level, Long Rest recovery; no slot/Concentration/ritual/components | pdf |
| Targeting | Touch one living creature including self, no area; existing legal target lists and no-op rejection | pdf |
| Resolution | Player chooses integer HP up to pool and missing HP; no roll/save/critical/forced movement/terrain or damage defenses | pdf |
| Zero HP | Can heal a dying/stable creature; cannot revive a dead creature; retain Prone and unrelated unconscious effects | pdf |
| Interrupt | Stable backend id, complete options/recipients/limits, indefinite pause, refresh recovery, Use/Skip | user |
| Spend/cancel | No resource mutation until a validated Use; Skip cancels without spend; stale choices rejected | user |
| Continuation | Existing playback queue resumes after choice; settlement never repeats trigger resolution | common-sense |
| Presentation | Accessible modal with editable numeric allocation; existing Lay On Hands icon, healing impact and pose retained | common-sense |
| AI | No change to automatic Opportunity Attacks; no new AI healing policy | user |
| Save boundary | Browser refresh resumes live session; exploration checkpoints remain the disk-save boundary | common-sense |

## E5 cover contract

Playing the Game → Cover and Rules Glossary → Cover in
`rules/SRD_CC_v5.2.pdf` (`pdf`): Half gives +2 AC/DEX saves, Three-Quarters +5,
Total prevents direct targeting; only the most protective source applies, and
only when interposed between source and target. Sacred Flame ignores the cover
bonus to its save (`pdf`, Spell Descriptions → Sacred Flame).

Engine geometry (`common-sense`): reuse inset cell rays, sample every footprint
cell, expose an explicit per-obstacle cover degree. Combatants and grain sacks
provide Half Cover, shrubs none, existing solid scenery full-height obstruction.
Partial intersections with solid scenery derive half/three-quarters protection
from the existing sample geometry. Legacy purple overlay coordinates alone do
not silently become full-height walls. No new Action, resource, slot, duration,
Concentration, target selection UI, projectile or persistent VFX is required;
existing backend hit previews and resolver AC must agree.

## E6 area spell contract

| Field | Fog Cloud | Entangle | Source |
| --- | --- | --- | --- |
| Identity/access | `fog_cloud`, level 1 Conjuration; Druid/Ranger/Sorcerer/Wizard | `entangle`, level 1 Conjuration; Druid/Ranger | pdf: Spell Descriptions, `rules/SRD_CC_v5.2.pdf` |
| Economy | Action, L1+ slot, Concentration up to 1 hour | Action, L1+ slot, Concentration up to 1 minute | pdf |
| Preparation | Existing class preparation/spellbook selection, level-up and rest rules | Same existing access system | pdf |
| Components/ritual | V/S covered by existing sandbox component policy; not rituals | Same | user |
| Targeting | Point within 120 ft, sphere radius 20 ft per slot level | Ground square 20 ft across within 90 ft | pdf |
| Grid origin | Point is cell center; existing Chebyshev grid radius | Clicked cell is northwest cell of 4×4 square; preview shows clipped arena cells | common-sense |
| Resolution | Heavily Obscured, no save/attack/damage | Difficult Terrain; initial occupants except caster make STR save or become Restrained; Athletics Action to escape | pdf |
| Occupants | Every creature, allies included; senses handled per observer | All initial occupants except caster, allies included; condition immunity respected | pdf |
| Entry/exit | Fog visibility follows current occupied cells and intervening fog | Entry adds terrain cost but does not make another restraining save | pdf |
| Overlap | Union of obscured cells; independent source lifetimes | Terrain never stacks costs; independent restrained sources | pdf |
| Cancel/spend | Preview/confirm/cancel, slot and Action spent only on legal confirmation; empty area is useful | Same | common-sense |
| Lifetime | Source-owned stable area id; strong wind can disperse | Source-owned stable area id; plants disappear on ending Concentration | pdf |
| Other effects | No healing/temp HP/critical/forced movement/attack cover bonus | No healing/temp HP/critical/forced movement/damage defenses | pdf |
| Art | Dedicated generated HUD icon; drifting procedural mist on backend cells | Dedicated generated HUD icon; branching ground vines/leaves on backend cells | common-sense |
| Playback | Existing caster attack pose and one cast beat; persistent visuals read backend areas | Same | common-sense |
| AI | No new AI spell-selection policy | Same | common-sense |

## E3 mastery contract

Source (`pdf`): Equipment → Mastery Properties / Weapons; Classes → Weapon
Mastery and class tables; `rules/SRD_CC_v5.2.pdf`. Common supported weapon kinds
retain their existing stats, art and equipped profiles. Training selects weapon
kinds; it does not grant weapons, slots or extra class levels.

| Property | Trigger and result | Economy/lifetime |
| --- | --- | --- |
| Cleave | Melee hit; optional second melee attack against another creature within 5 ft of first and weapon reach, omit positive ability damage modifier | Once per turn, no additional Action |
| Graze | Miss; optional ability modifier damage of weapon type, no other damage increases | Immediate |
| Nick | Light extra attack uses the Attack action instead of Bonus Action | Once per turn; still only one Light extra attack |
| Push | Hit; optional up to 10 ft straight away, target Large or smaller | Forced movement, no Opportunity Attacks |
| Sap | Hit; target's next attack roll has Disadvantage | Before start of source's next turn |
| Slow | Hit and damage; optional 10-ft Speed reduction, does not stack | Until start of source's next turn |
| Topple | Hit; optional CON save, DC 8 + attack ability modifier + PB; failed save Prone | Immediate; condition immunity applies |
| Vex | Hit and damage; source's next attack against target has Advantage | Before end of source's next turn |

All rows above are `pdf`. Optional player choices use the accepted E4 flow
(`user`). Sap/Vex apply for trained combatants; the current enemy policy skips
optional mastery choices (`common-sense`). Ordinary monster attacks do not
gain class training. Existing attack poses, hit/miss playback and backend logs
are reused; passives need no cast icons (`common-sense`). No resource is spent on
Skip; legality is checked before applying a follow-up (`user`).

Damage paths now carry their damage type through the shared defense resolver.
Resistance precedes vulnerability; immunity wins; repeated defenses do not stack.
Hunter's Mark's Force component is defended separately from weapon damage,
while Concentration and damage-at-zero use the complete damage event. Temporary
HP absorption does not bypass the Concentration check. Graze cannot exceed its
ability modifier through vulnerability.

Creator training choices are validated and saved for common supported weapons.
This does not complete C1's additional level-four selections, Long Rest mastery
replacement, legacy-choice backfill, or unimplemented equipment kinds. Push has
an engine resolver; the current common starting-weapon catalog contains no Push
weapon. The other seven properties have current equipment consumers.

## Grapples and interrupted movement

Rules Glossary → Grappling, Grappled, Unarmed Strike (`pdf`, pinned PDF) owns
size/free-hand limits, STR-or-DEX saves, source-specific holds, escape checks and
the extra dragging cost. The engine offers Grapple, Athletics/Acrobatics escape,
release and a dragging toggle. Monsters choose their stronger saving throw.
Held footprints retain their relative offset and cannot pass through obstacles;
Tiny/two-size exceptions avoid the dragging surcharge. Two-handed attacks are
blocked while holding a creature. Switching weapon sets requires releasing holds
first, an explicit interface restriction rather than an extra combat resource.

Companion paths animate held creatures. Forced movement does not provoke OAs;
it can break a hold by separation. Queued voluntary movement rechecks its origin,
occupancy, conditions and remaining budget after an interrupt, so Push/Slow cannot
leave a stale path that teleports or overspends movement. Automatic OAs still
resolve at their existing boundary. Use/Skip pauses the remaining queue and
post-combat settlement until the decision is resolved.

## E7 tactical visibility and authored terrain

Normal Initiative/deployment uses shared current hero sight and arena-local
discovered cells. Unseen opponents are omitted from unit/Initiative/target views;
terrain already discovered remains dimly visible. The renderer paints these
lists and acknowledges movement with no visible actor without waiting for a
missing billboard. A path is truncated at the first newly visible enemy, then
normal settlement spends only the distance traveled. Diagnostics retain their
explicit side-turn visibility policy. Adventure location knowledge is unchanged.

The current observer model combines the existing LOS/Hide rules and Fog Cloud;
it does not certify a general lighting, hearing, scent or every monster-sense
simulation. Grid sphere/cone/square adaptations remain as stated above.

Authored terrain consumers:

- Mill water and Hollowbeck flooded drifts/graves use their existing difficult
  terrain declarations. No swimming/drowning rule is inferred from a blue tint.
- Mill B2 explicitly says the ledges stand **three feet above the water**
  (`story/fixture-drowned-mill.md`, source; IR ledge heights). An edge traversal
  adds its vertical climbing leg to the horizontal grid step. Rules Glossary →
  Climbing supplies double cost, triple in difficult terrain. Ordinary handholds
  do not invent an Athletics check. The flat map presentation stays unchanged.
- Hollowbeck M4's unmeasured shaft has a central 2×2 no-floor region in the
  existing arena layout. Ground creatures cannot route/Push into it; its authored
  Specter can hover. No arbitrary fall depth/damage, jumping, general flight or
  multi-storey map is invented. Entangle requires ground; Fog Cloud can cover it.
- Existing deterministic headstone/shelf/crate/spoil layouts now use their
  authored cover degree. Grain sacks remain half cover, not a full LOS wall.

Source-owned fields are removed when leaving their arena. Concentration loss,
duration expiry and independently overlapping sources have regression coverage;
browser refresh reconstructs the same area IDs from session state. Exploration
checkpoint persistence remains the established disk-save boundary.

## Evidence

Final local run: root `scripts/verify.py` **passed**, with **812 backend tests
passed, 1 skipped**, frontend TypeScript, zero-warning lint, all frontend
assertion suites, generated catalogs/skill mirrors, manifest synchronization
and **772/772** image decodes. Log: `tmp/e-verify-delivery.log`. The Windows run
used the bundled Python/Node runtimes, the backend dependency path, and
`PYTEST_ADDOPTS=--basetemp=C:/Users/big10/projects/tactical-engine/tmp/e-verify-delivery -p no:cacheprovider`.

Official Playwright MCP operated isolated `scripts/qa.py --serve` services and
named cases from `scripts/qa_fixtures.py`. Fixture setup established state; the
following acceptance actions used normal buttons, portrait selection and canvas
clicks. Every listed PNG was opened and visually inspected. Images/logs are
local, gitignored evidence under `tmp/visual-checks/`, not hosted CI artifacts.

| Case | Observed acceptance | Inspected evidence |
| --- | --- | --- |
| `combat-engine-healing` | Pending Lay On Hands choice survived refresh; choosing 2 restored HP 5→7, pool 5→3 and spent Bonus Action once | `e-healing-choice.png` |
| `combat-engine-mastery` | Scripted Greataxe critical dealt 9; optional Cleave dealt 3 without the positive modifier. Champion destination selection kept movement at 6 and enemy Reactions available. Pending choice id 2 survived refresh; Skip left position and movement unchanged | `e-cleave-choice.png`, `e-champion-move-choice.png`, `e-champion-choice-720.png` |
| `combat-engine-dying` | Only hero at 0 HP retained an End Turn control and visible death-save counters; next own turn's natural 20 restored 1 HP, retained Prone and restored own-turn resources. Dropped-weapon restriction explains retrieval | `e-dying-before.png`, `e-dying-recovered.png` |
| `combat-engine-visibility` | Enemy initially absent behind two 2×2 boulders. Requested move (3,9)→(8,3) stopped at (7,4), revealed enemy and retained 1/6 movement. Shaft visibly has no floor | `e-discovery-before.png`, `e-discovery-after.png` |
| `combat-engine-areas-8`, `combat-engine-areas-15` | Fog Cloud/Entangle cast through preview and confirmation by separate casters; overlapping mist and vines remained anchored at all four yaws on both sizes. Cancel preserved slots. Refresh preserved both 15×15 area IDs and their 81/16 cells | `e-fog-preview-15.png`, `e-final-areas-8-yaw0.png` through `yaw3.png`, `e-final-areas-15-yaw0.png` through `yaw3.png` |
| Normal creator, Class step | Fighter showed three training selections; replaced Club with Greataxe; unselected weapons disabled at the limit | `e-creator-mastery.png` |

The final 15×15 refresh retained Fog Cloud id
`1cc81cdd-effb-4c13-b22d-748219c8b290` and Entangle id
`28d7832a-20ab-429d-af78-7d102c73ca68`. Concentration interruption, expiration,
overlapping source cleanup, defense combinations, grapples, authored routing
and invalid/stale choices have backend regressions in the corresponding E test
modules. These focused checks do not replace R3's full adventure journeys.

The user subsequently authorized a push and hosted CI. The local evidence above
is independent of hosted Verify; its exact commit and run outcome are reported
with the push rather than treating an earlier green commit as certification.

The first hosted run, [34442730064](https://github.com/s-lund/tactical-engine/actions/runs/34442730064)
for `ceaa72e`, passed all 813 Linux backend tests and frontend/repository checks,
but failed the Initiative browser journey. Follow-up playback completion guards
use event identity instead of passive-effect resets, and the browser driver
handles automatic restoration removing its menu button. The exact Initiative
journey then passed locally (`qa-3054-initiative-ties.json` and inspected PNG),
as did root verification (`tmp/e-ci-fix-verify.log`, 812 passed, 1 skipped).
At that checkpoint the correction required its own hosted run; the failed run
is not green evidence. Subsequent playback and QA cleanup corrections reached
`7eca7e980c9bed84c6c6059a1697026abe4d027f`, whose
[Verify run 34444930977](https://github.com/s-lund/tactical-engine/actions/runs/34444930977)
passed (confirmed during the 10 September R4 audit). Later edits require their
own evidence.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
