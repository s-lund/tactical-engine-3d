# Existing-game reliability

Implementation and historical acceptance ledger, updated 2026-09-10. R3's consolidated supported-behavior acceptance is in [the final matrix](r3-acceptance.md). Older entries retain their original verification limits; hosted results certify their named revisions only. Current status reconciliation and working-tree checks are in [the R4 audit](r4-status-audit.md).

## Implementation

| Plan item | Delivered | Remaining |
| --- | --- | --- |
| R1 | Per-tab runtimes; shared persistent library; revision/incarnation guards on mutations; replay-safe request IDs; playback IDs plus epochs; rollback on failed mutations; queued browser transport; stale-response protection; refresh resume and duplicate-tab separation; coalesced initialization; read-only previews | Complete for the accepted contract; see [protocol](session-protocol.md) |
| R2 | Version-one records with non-rewriting legacy reads; unknown/damaged record preservation; safe record paths; fsync/atomic replacement; validated journal participants; HTTP storage errors; restart/checkpoint regression; saved-party snapshots survive library edits/deletions; unavailable save cards and mixed healthy/damaged lists (9 September) | Accepted bounded contract complete; no live-combat durability or automatic damaged-record repair |
| R3 | Saved routes and all roster sizes; full checkpoint comparisons/restart; final Druid mix, crypt trap, prisoner/clock endings and listed combat UI interactions; shared-supply/capacity browser regressions | Accepted for current supported behavior; [complete matrix and evidence boundaries](r3-acceptance.md) |
| R4 | 10 September reconciliation aligns both generated inventories, passive context review, Champion/mastery status and historical R3 notes; [audit and exact-revision evidence](r4-status-audit.md) | Each future change still requires relevant local checks and its own hosted result after push |
| R5 | Extracted session lifecycle/HTTP replay into `session_runtime.py`, browser transport into `sessionTransport.ts`, record parsing into `storage_records.py` | Further ability/story extraction should follow actual E/W consumers, not a broad rewrite |

## Normal UI routes

Official Playwright MCP against disposable ports 3031/8031 and isolated data. Gameplay used clicks, keyboard input and pointer targeting; state reads were read-only. No enemies were removed or HP/resources granted through an API.

**Mill, saved-character journey:** Rook and Bran (Fighters), Mira (Cleric), Lyra (Wizard), saved as “Reliability explorers”. Promise Wren an escort → grain store/dogs → pry bar → sluice lever → search miller's room/corpse → unlock strongbox → undercroft/bandit surrender → recite ledger to Kessel → seat wheel-key. All quest objectives completed and the reeve paid 80 silver. Combat included movement through water, enemy turns, hits/misses, Sacred Flame and Magic Missile. Refresh resumed the live dogs fight.

At the miller's-room checkpoint, UI Save → Menu → Load preserved the party/HP and advancement projections, inventory, flags, currency, XP and party level. The slot-spending behavior was observed through subsequent combat; an exhaustive serialized resource comparison is still required.

**Hollowbeck, demo roster:** accept Bettan's work → Kellow/Wat → Ilve's name option correctly blocked → cemetery skeletons and tailings → Ilve's name → mine entrance fight → level-two reviews/confirmation → shore timber → flooded-drift rats → pen guard → free four prisoners → dig-floor fight → return to village → Ilve treats wounds → return prisoners → Vale dialogue/bargain → Bettan settlement. Payment was 125 gp, all quest objectives completed, each hero had 993 XP and level three became available. The Rogue was downed during combat and remained downed in exploration until Ilve's service. This route does not certify the saved-character Hollowbeck import path or the Vale combat ending.

**Session checks:** independent new tab and opener-created tab received different session IDs; the original Mill remained intact. Backend regressions cover refresh with pending movement, repeated/late acknowledgments, changed retry bodies, old process identities, failed initialization rollback, storage failure rollback and fresh-process checkpoint recovery.

## Visual and fault evidence

Inspected PNGs under `tmp/visual-checks/`: `reliability-creator.png`, `reliability-combat.png`, `reliability-mill-complete.png`, `reliability-hollowbeck-complete.png`, `reliability-yaw-0.png` through `reliability-yaw-3.png`, and `reliability-save-failure.png`.

- Creator text/portrait and combat HUD were readable at 1400×900. Dogs used dog sprites. Four adit yaws retained ground-aligned overlays and upright billboards. These stills do not certify every pose.
- At 1100×720 an injected HTTP 503 produced a readable storage error. Removing the injection and pressing Save succeeded and cleared the error. This was a transport fault injection; actual disk failure is separately covered by a backend regression.
- Early runs exposed the native-fetch receiver bug, an Escape-during-playback rejection, a development Fast Refresh dependency warning and duplicate initialization conflict. Fixes are recorded above. Do not describe the entire exploratory run as console-error-free.
- The final settlement screenshot exposed the repeated payment action. A resolver/listing fix and snapshot regression were added afterward; that PNG is discovery evidence, not visual proof of the corrected action list.
- A fresh official Playwright MCP run of `reliability-settlement` verified that payment disappears after use and the Wizard level-two review lists HP, first-rank slot capacity and Scholar without future spells. Inspected `reliability-review-fixed.png`; clean layout and zero console errors. This is fixture setup plus UI regression evidence, separate from the full route above.
- Inspected the final level-four, Short Rest and Barbarian Rage fixture PNGs. The rest log shows individual Hit Point Die spending and Arcane Recovery; progression and Rage controls remain readable.

## Verification

Final root verification passed with **670 backend tests**, TypeScript, zero-warning lint, frontend assertions, 722 image decodes, asset/index checks, 85 demo aliases, nine named cases and generated inventories. The exploration smoke and all nine named browser fixtures passed: movement/settlement, deployment, Dash, Action Surge, status spells, Barbarian Rage, level-four advancement, Short Rest and settlement/review. Reports are `tmp/visual-checks/qa-3031-*.json`; the manual route report is `qa-3031-reliability-ui.json`. No hosted CI run is claimed.

The browser suite needed repairs for duplicate location text, discovered-location labels, preselected portraits, separate extra-action state, sequential Wizard backfill, and previously unsupported exploration fixtures. These fixes exercise the current contract rather than weakening gameplay assertions.

Additional acceptance still needed: remaining R3 alternatives/failures, clock/prisoner permutations, every roster size and creator branch, and the full combat-feature matrix. The 9 September increment below adds bribe payment and Vale combat evidence. Existing unit tests and named smoke fixtures are useful coverage but are not substitutes for those UI journeys.

## 9 September: saved-party routes and reproduced faults

Official Playwright MCP on isolated 3031/8031 services and disposable data. Created R2 Bran and R2 Rook (Fighters), R2 Lyra (Wizard) and R2 Mira (Cleric), then the named party **Reliability September 9** through the normal creator/party UI. Combat used HUD actions, pointer targeting, deployment and ordinary enemy turns. No enemy removal, HP grants or forced outcomes were used.

**Mill combat route:** offer Wren food (ration consumed) → dogs → pry bar → force sluice → miller's room/corpse/key → concealed equipment cache → strongbox → undercroft combat/surrender → Kessel combat/Undertow escape → wheel restored and 80 silver awarded. Collected the cache longbow, transferred it from Mira to Rook, configured/switched weapon sets, used it in combat and collected bandit salvage. Checkpoint load after dogs preserved party, full resource records and serialized world checkpoint. A real backend process restart then restored the completed Mill checkpoint with the same comparisons. Bran had 1 HP and Lyra had no first-rank slots; departure to Hollowbeck preserved all four complete resource records, character records, equipment, inventory and money. Equality alone did not prove internal consistency: the later replay exposed the stale downed marker described below.

**Hollowbeck saved-party combat route:** unsuccessful request for more coin → accept → paid Long Rest/preparation → Wat/key → cemetery skeletons/tailings → downed Rook and clue checkpoint reload → Ilve treatment/name → adit combat with alarm → four level-two reviews/choices → shore timbers → rats → 30 gp pen bribe → free all four prisoners → dig-floor combat → Vale combat → Ilve treatment → return prisoners → settlement. The first completion exposed an unpaid-ending defect. After the fix, replay from an exact earlier checkpoint captured during read-only inspection (restored only into disposable storage; normal load created a separate branch) completed dig-floor/Vale combat again. Bettan remained available after prisoner return, paid **150 gp**, then disappeared. Final purse 188 gp, each hero 968 XP with level three available. Completed checkpoint and full resources matched after Save → Menu → Load; payment remained unavailable.

**Failure slice:** a separate solo Wizard party entered Mill's dogs encounter and ended its turn without attacking. Ordinary enemy attacks downed the hero. The failed quest and 0 HP survived save/load. This certifies the existing failure report/persistence, not a terminal game-over flow: exploration controls remain visible after a wipe.

**Fixes and checks:**

- Malformed, unsupported-version and invalid-encoding save records produce unavailable entries with recovery guidance; healthy saves remain loadable and invalid bytes stay unchanged. Filesystem/journal errors still surface. Inspected mixed save list at 1280×720.
- Save followed immediately by travel captured a stale queued revision. Dispatch now binds the current revision within the original incarnation; retries retain exact headers. A save response delayed 800 ms followed by a UI travel click returned 200 after the fix.
- Completing Hollowbeck objectives must not set the paid marker before Bettan's explicit settlement. Regression covers return, reload, 150 gp payment and duplicate rejection. Prior saves already marked rewarded are ambiguous and are preserved; recover from an earlier checkpoint rather than guessing whether money was paid.
- Ilve treatment changed HP without clearing the durable `downed` marker. Positive-HP resource reconciliation clears that marker only, including older checkpoints. Other conditions and spent slots remain. Regression covers treatment, reload and next arena; replay confirmed the recovered hero is selectable. Divine Spark also revived a downed ally through normal combat UI.
- Level-up notices are cleared on menu/load transitions so they do not refer to a previous party. The combat QA helper now considers downed healing targets using backend eligibility and allows longer portrait transition waits.

Root verification passed with **717 backend tests**, TypeScript, zero-warning lint, frontend assertions, 768 image decodes, manifests/mappings and generated inventories. Hosted CI is not claimed. The manual run retained expected restart conflicts, the discovered stale Save/travel rejection, invalid fault-injection/development hot-reload effects and helper timing/stale-selection failures; do not call the entire run console-clean. The corrected delayed-save attempt and final state comparisons passed.

Artifacts under `tmp/visual-checks/`: `reliability-september-9.json` (read-only snapshots, comparisons and action requests), `reliability-unavailable-saves.png`, `reliability-mill-combat-ending.png`, `reliability-hollowbeck-combat-ending.png`, `reliability-solo-failure.png`. PNGs were inspected. Root cause notes: `learnings/2026-09-09-reliability-journey-faults.md`; reproduction brief: `prompts/2026-09-09-reliability-next-slice.md`.

At that checkpoint, two/three-hero journeys, additional creator branches, clock/prisoner/failure permutations, traps/capacity overflow and the full combat-feature matrix remained. The increment below closes the spent wheel-key defect and adds post-Initiative routes. E1 shipped at the user's explicit priority; it is no longer awaiting implementation.

## 9 September: post-Initiative two/three-hero acceptance

Official Playwright MCP on isolated **3037/8037**, disposable library and normal
UI inputs. No enemies were removed, resources granted or dice outcomes forced in
these journeys. The recorded requests include creation, named-party starts,
deployment, attacks, spell use, enemy settlement, saving and loading.

**Two saved heroes, complete Mill:** created R3 Rook (Fighter) and R3 Mira
(Cleric), then the named party R3 Duo. Fighter → Wizard → Fighter creator
backtracking retained valid recommendations. Promise Wren an escort → dogs →
pry bar → counterweight chain → corpse/key/strongbox → undercroft normal combat
and surrender → ledger recitation → wheel restoration. The Cleric was downed in
the dogs fight; the Fighter continued, used Second Wind and finished the
undercroft with 3 HP. The reeve paid 80 silver. This is a successful two-hero
journey with actual resource pressure, not a balance guarantee for every party.

UI Save → Menu → Load comparisons passed after dogs, after obtaining the key,
and after completion. Each compared **all serialized resource fields**, party,
advancement, inventory, equipment, flags, money, quests, party conditions, XP and
party level. A real backend process restart followed by normal UI load preserved
the completed party's full resources. The updated backend removed the spent
wheel-key action; the corrected screen was inspected.

**Three saved heroes, Hollowbeck failure:** created R3 Shade (Rogue), editing
point-buy Strength/Wisdom and confirming unspent points disable Next. Backtracked
Rogue → Wizard → Rogue and checked that edited scores survived. Explicitly chose
four class skills and Sleight of Hand/Stealth Expertise. Created R3 Trio from the
Fighter, Cleric and Rogue library templates. Declined Bettan, returned and accepted,
took Wat's key, verified the mine's disabled reason, and fought the cemetery's
skeletons through nine Initiative rounds. Ordinary attacks defeated all heroes.
Full resource/world/advancement comparisons passed after saving and loading the
failed quest. This certifies the existing failure report and persistence; it does
not introduce a terminal game-over UI or certify three-hero success.

**Corrected failure screen:** after restarting the disposable backend with the
log fix, a separate solo Rogue party entered Hollowbeck's cemetery and ended
turns without attacking. Ordinary enemy attacks defeated the hero. The UI showed
"The party is wiped" and "Every hero is down", with no clock-expiry claim or
`flag.too_late`. Full save/load comparisons passed again. The corrected PNG was
inspected. This adds post-Initiative one-hero failure evidence.

**Repairs exposed by acceptance:**

- Permanent Mill restoration no longer appears as a repeatable action, including
  after recovery. Repeated requests are rejected without changing the checkpoint.
- Healing logs use the resolver's actual die (including d4 and d10), and separate
  rolled healing from the amount restored when capped by maximum HP.
- Hollowbeck no longer describes a party wipe as the clock expiring. It reports
  the matching failure flag; save/load preserves that report.
- The reliability combat helper now follows the active Initiative actor and the
  expandable action panels. The shared journey helper records read-only state
  comparisons and exports evidence. Helper failures while adapting locators,
  refresh navigation and canvas layout were retained; they are not engine
  failures and the entire exploratory session is not claimed error-free.
- The automated `initiative-ties` case now exercises formation, tie ordering,
  normal refresh/resume and ending a turn rather than falling through to Action
  Surge. Root `--browser` runs it. Unsupported presentation cases fail explicitly.
- Deployment's obsolete pending claim was removed in the capability generator
  and the inventory regenerated.

Evidence: `tmp/visual-checks/r3-journeys.json`, `r3-duo-undercroft.png`,
`r3-duo-mill-fixed.png`, `r3-trio-defeat.png`, `r3-defeat-fixed.png`,
`r3-healing-fixed.png`. The named healing/Initiative checks
are fixture regressions, separate from those normal journeys. The initial
completed-Mill PNG still showed the old action because that QA process predated
the fix; `r3-duo-mill-fixed.png` is the corrected evidence.

Final local root verification passed with **745 backend tests**, TypeScript,
zero-warning lint, frontend assertions, 768 image decodes, synchronized assets,
85 demo aliases, 18 named fixtures and generated inventories. Exploration,
movement, Initiative resume and healing browser checks passed. The Initiative
case needed corrections to its diagnostic-to-normal-resume setup and handling
of both startup-read timings. Official Playwright also verified the named
healing case's d10, capped HP, spent Bonus Action and disabled repeat control;
its PNG was inspected. Root log: `tmp/r3-final-root.log`; browser logs/reports:
`tmp/reliability-final-verify.log`, `tmp/r3-initiative-check.log`,
`tmp/r3-healing-check.log` and `tmp/visual-checks/qa-3031-*.json`. Earlier failed
harness runs remain failures, not a claim that the whole exploration was clean.

**R3 remained open at that checkpoint:** remaining clock/prisoner/ending permutations, additional
class mixes and creator branches, traps/capacity overflow, and the full listed
combat-feature UI matrix are not certified by these routes.

**Hosted verification, 9 September:** origin now points to
`https://github.com/s-lund/tactical-engine.git`.
[Verify passed for `5b548ea`](https://github.com/s-lund/tactical-engine/actions/runs/34393958149),
including the backend suite, repository/frontend checks and all three sequential
browser smoke cases. The first hosted runs exposed a POSIX TIME_WAIT port-probe
failure and random combat preconditions in equipment/stash tests; fixes are in
`af00455`, `fa5aeb0` and `5b548ea`. See
`learnings/2026-09-09-hosted-qa-port-reuse.md`. This result certifies that revision's
automated checks, not later commits or the remaining R3 matrix. AGENTS.md and
README.md now make exact-commit hosted verification part of future development.

## 9 September: R3 completion

The [consolidated matrix](r3-acceptance.md) closes the remaining supported-behavior
acceptance with an ordinarily created Fighter/Wizard/Cleric/Druid party, earned
level-two Wild Shape, crypt trap and optional Specter route, partial/full prisoner
settlements, day-four starvation/day-six timeout, and the listed focused combat
interactions. Thirteen additional complete checkpoint comparisons passed.
The failed-quest affordance/reason defect is fixed with restore/atomicity
regressions. Supply competition and carrying overflow are now automated browser
checks in root verification and the existing hosted workflow. Historical routes
above remain labeled by their actual setup and version; this is not a promise of
all future mechanics or every possible party/outcome permutation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
