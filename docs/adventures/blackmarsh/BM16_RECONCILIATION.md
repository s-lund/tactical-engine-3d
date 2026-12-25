# BM16 — delivery reconciliation and next-increment plan

Status: complete, 28 September 2026. Planning and workflow reconciliation only.
No gameplay, schema, save format, frozen input, import or art changed. Author and
reviewer: Claude (Opus 5.5) primary agent, with a separate same-agent review pass
against the tree; no independent reviewer is claimed. Pattern: [BM09](BM09_RECONCILIATION.md).

## 1. Delivery reconciled against the tree

Checked at `4bcc54f`, clean `master`, after reading [BM15](BM15_PLAYER_JOURNEYS.md)
first, then this campaign's plan, BM09–BM15 records, the root [PLAN.md](../../../PLAN.md),
the BM15 prompt log and learning, and the code named below. Hosted results come
from `gh run list`/`gh run view` for each exact commit.

| Milestone | Commit | Hosted Verify | Reconciliation |
| --- | --- | --- | --- |
| BM10 | `3c55c11` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36299254361) | Already recorded; unchanged. |
| BM11 | `6f2d575` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36304613266) | Already recorded; unchanged. |
| BM12 | `768a33e` → `113353c` | [failed](https://github.com/s-lund/tactical-engine/actions/runs/36315499037) → [passed](https://github.com/s-lund/tactical-engine/actions/runs/36317085161) | Already recorded; unchanged. |
| BM13 handoff prompt | `99cd3ba` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36320267499) | **Newly recorded.** |
| BM13 original trial | `4e7d820` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36323068946) | **Newly recorded.** CI certifies the retained evidence, not the trial; the gate stays failed. |
| BM13 revision 2 | `f67fdb0` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36328960575) | **Newly recorded.** The gate stays unmet. |
| BM13 revision 3 | `4031cfd` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36334421552) | **Newly recorded.** |
| BM14 | `7c46eb7` | [passed](https://github.com/s-lund/tactical-engine/actions/runs/36386910827) | **Newly recorded.** The BM14 record and root plan only said "publication handoff". |
| BM15 | `4bcc54f` | [passed on attempt 2](https://github.com/s-lund/tactical-engine/actions/runs/36466252057) | **Newly recorded.** Attempt 1 failed only "Shared potion browser regression": `Timeout 30000ms exceeded while waiting for event "response"`. It passed locally twice on the same commit. See §5. |

BM15 claims checked:

- **XP arithmetic.** 1,025 XP each = 350 (opening) + 75 (ossuary 300/4) + 100 (pens
  400/4) + 125 (loyalists 500/4) + 300 (chart 1,200/4) + 75 (papers 300/4). This is
  above the level-3 threshold of 900 in SRD 5.2 Character Creation → Character
  Advancement, `rules/SRD_CC_v5.2.pdf`. Level 4 needs 2,700 XP each, so the quartet
  is **6,700 party XP short**. The whole first level paid 2,700 party XP.
- **Statue dead end, confirmed in the registered import.** In run-01
  (`imports/undercastle-v3/run-01/candidate.yaml`), `action.bmu.search_gallery`
  and both statue disarms have `location: loc.bmu.gallery`. The study, a dead end
  reached only across the gallery ↔ study edge, offers no search and no disarm.
  The contract resets the trap after every crossing ([contract v2](UNDERCASTLE_CONTRACTS_V2.md),
  Traps and the strongbox). An unsearched first crossing therefore guarantees a
  second DC 15 Dexterity save against 2d10 Fire on the way back. BM15's record
  describes this correctly.
- **Package upgrades are refused.** [BM11](BM11_OWNERSHIP.md#retained-limits)
  refuses any pinned package whose fingerprint changes, keeping the save.
  `PackagePin` in `engine-backend/adventure/campaign_state.py` is "never rewritten
  once pinned". Only `join-district-v1` exists. **Any corrected undercastle
  package, including the statue fix, needs a new upgrade migration.** This limit
  was recorded in BM11 but not scheduled.
- **Exploration healing is absent.** Healing spells and potions are consumed by
  the tactical grid (`game.py`, `srd/abilities.py`). The district runtime only
  grants potions (`adventure/district_devices.py`). BM15 already recorded this as
  pre-existing.
- **The Specter sheet is simplified.** `srd/sheets.py` `_SPECTER` has Life Drain
  as plain 2d6 Necrotic. Nothing in the engine reduces Hit Point maximums. Any
  district that uses the curated Specter needs the exact block (§4).

The records examined made no overstated gameplay claims. The only corrections
are the missing hosted results above. They are added to this record, the
campaign plan and the root plan. The frozen BM13 and BM14 records keep their
original wording. No code changed. Root Verify without browser cases still
passed before publication: 1,653 backend tests, 3 skipped, and 864/864 image decodes.

## 2. Workflow findings and reusable corrections

| Demonstrated failure | Where it was found | Correction |
| --- | --- | --- |
| A trap on the only edge to a dead-end room had its search and disarm on one side. The frozen contract, five imports, 360 behavior checks and BM14 review all passed it. Only play showed the forced second firing. | BM15 journey; §1 | `story-to-game/SKILL.md`, interaction review: check each hazard edge from both sides, and treat a forced return trigger as an explicit reviewed decision. |
| A correction to an already registered district cannot reach existing expeditions: BM11 refuses package upgrades. | BM16 reconciliation | `story-to-game/settings.md`, second district: plan a package upgrade migration before registration. Correcting content is expected, not exceptional. |
| Registered imports without player bindings, and engine outcomes without reviewed messages | BM15 | Already added to `story-to-game/acceptance.md` by BM15; no change. |
| The shared potion browser case timed out waiting for a response on hosted CI, the second response-wait failure in this case after `learnings/2026-09-14-potion-qa-response-race.md` | BM15 hosted attempt 1 | Not a skill change. Retained as a separate reliability task (§5). |

## 3. Decisions (grill, answered by the user on 28 September 2026)

1. **Statue.** Add a study-side response in a versioned undercastle package: search,
   deface and wedge are also offered from the study side. The SRD numbers and the
   per-crossing reset stay unchanged. Correct run-01 by hand in a recorded
   erratum, not a new import trial. Existing expeditions migrate at a quiet
   checkpoint and keep their trap state.
2. **Next increment: the undercastle's second level**, tuned for levels 3→4.
3. **Import evidence:** one fresh-context reviewed candidate against a frozen
   oracle, with primary review, a separate review, negative probes and route tests.
   The five-run evidence stays with BM04/BM13. Repeat five runs only if the
   contract version changes materially.
4. **Exploration healing:** a bounded slice. Out of combat in campaign exploration,
   allow Healing Word, Cure Wounds and Potion of Healing. Each spends the real slot
   or potion and takes declared time. Mill and Hollowbeck stay unchanged.

## 4. Next increment: Castle Blackmarsh undercastle, second level

Source basis: [L230](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L230) says
"not all of the levels that Atacyl created have been explored".
[L235–237](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L235) says the elves hold the
castle to keep Atacyl's former allies from the lower levels and lack the
manpower to clear them. The level-two interior is a labelled original addition,
as level one was. Atacyl stays historical. The source's vampire reappearance and
destruction forty years ago ([L232](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L232)),
the "strange helmet" rumor ([L228](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L228))
and false rumor 13 keep their knowledge boundaries.
Nothing may establish that he survived.

Why this increment next: it continues the delivered consequence chain
(recommendation → admission → level one) and needs no new travel. It reuses
the gate, Dax, temple, stair rest and the BM12 consumers. A full route reaching
level 4 ends at the current engine ceiling. **After it, C5 (beyond level four)
becomes the hard prerequisite** for any further progression district.

Tasks (A = strong reasoning/writing/review, B = bounded wiring, C = image tool;
roles, not instructions to launch agents):

| ID | Deliverable / role | Depends on | Acceptance / reviewer |
| --- | --- | --- | --- |
| BM17 | **Undercastle revision and district upgrade migration** (K2). Package `blackmarsh_undercastle@3`: run-01 plus a recorded authored erratum that adds study-side search/deface/wedge for `trap.bmu.statue`, reviewed against contract v2. The run-01 import, its BM13 evidence and all freezes stay byte-identical; the new package gets its own freeze and review record. Adds an explicit, append-only `upgrade-district-v1:<id>@<from>-><to>` migration, committed by compare-and-swap at a quiet exploration checkpoint. Trap, container, encounter, discovery and item state carry over by stable ID. The migration refuses when a stored ID is missing from the new package, leaving the source untouched. Combat and pending saves stay refused. A. | BM15 | Backend: study-side search/disarm, then a safe return; a statue already disarmed stays disarmed; BM15-era autosaves and manual saves upgrade; refused, stale, corrupt and faulted upgrades leave the source intact; true restart. Normal UI: the statue from both sides, and a BM15 save upgraded through Load game. Root Verify plus hosted Verify for the exact commit. |
| BM18 | **Exploration healing** (E/W slice, campaign exploration only). Healing Word, Cure Wounds and Potion of Healing out of combat. Each spends the real slot or potion (the Life Domain bonus applies where the SRD says so) and takes declared exploration time. All are atomic, stale-safe and restart-safe. Rules are read from `rules/SRD_CC_v5.2.pdf` Spells and Magic Items before implementation. Uses the ability-creation skill. A. | BM15 (independent of BM17) | Refused without the slot/potion or with the target at full HP; no double spend; persistence through restart; normal-UI use at a rest-less room; Mill/Hollowbeck unchanged. |
| BM19 | **Level-two contract and manuscript.** Ask the grill in §6, then write the scene briefs, the descent from level one (a typed cross-package extension of `@3`), rooms, encounters, traps/devices, knowledge boundaries, and reward/XP pacing toward level 4. Includes a reviewed catalog, a frozen oracle, and exact SRD 5.2 creature provenance and challenge review. Exploration healing is assumed in the balance. Every hazard edge is checked from both sides (§2). A writing plus a separate A review. | BM17, BM18 | The same standard as BM10: facts, additions and adaptations are separate; paper routes cover refusal/descent, combat, trap failure/success, withdrawal, defeat and partial/full; engine gaps are written into ENGINE_GAPS.md. |
| BM20 | **Consumers for BM19's requirements**, behind a new versioned candidate contract if the v3 surface cannot express them. Expected: the exact Specter (Life Drain Hit Point maximum reduction until a Long Rest, persisted as a resource; flight; Incorporeal Movement; Sunlight Sensitivity) and any other creature or device that BM19 selects. Earlier contract versions stay byte-identical. A. | BM19 | Negative validation; seeded routes for every BM19 paper route; exact-trait combat tests; HP maximum reduction survives save/restart and clears on a Long Rest; legacy fights unchanged. |
| BM21 | **Level-two candidate**: one fresh-context import against the frozen packet; primary and separate reviews; negative probes; route tests from the frozen oracle. B authoring, A review. | BM20 | Validator/composition pass against `@3`; frozen behavior checks; retained review notes. A failure is retained and versioned, as in BM13. |
| BM22 | **Presentation**: bindings, a level-two schematic that respects disclosure, and room paintings. Any new combatant goes through the full asset-creation workflow. A + C. | BM19 manifest, BM20 projection | BM07 disclosure rules; desktop sizes; combat at four yaws; both asset indexes in sync. |
| BM23 | **Player integration and journeys.** Register the package; the continuing BM15 level-3 quartet (after a BM17 upgrade) descends and earns level 4 through normal advancement choices; a separate defeat/Accept defeat case; exploration healing under pressure; restart; manual save/load across districts; affected legacy paths. A. | BM17–BM22 | The BM15 standard at 1366×768, 1920×1080 and a wide monitor; root Verify; hosted Verify for the exact commit. |
| BM24 | **Reconcile and select the next increment.** A/B. | BM23 | Truthful roadmap; next task named; C5 scheduling decided. |

Critical path: BM17 → BM19 → BM20 → BM21 → BM22 → BM23 → BM24. BM18 can run
alongside BM17, but must finish before BM19 freezes its balance. Only one worker
edits or screenshots the visualizer at a time.

Retained later-campaign dependencies, not scheduled here: C5 before any content
above level 4; K3 wilderness and water travel (0814 botanical dwellings, 0407
Blackoak/Rangers, 0912 and 1214 were reconsidered and remain deferred); faction
state and clocks; viz; merchant economy beyond Dax; I2/I4 importer certification;
automatic live-combat saving.

## 5. Retained limits and reliability

- **Flaky browser case.** The shared potion regression timed out waiting for a
  response on hosted attempt 1 of the BM15 run. This case already had a
  response-race fix (`learnings/2026-09-14-potion-qa-response-race.md`). It is
  retained as a separate reliability task outside the Blackmarsh path. A rerun
  that passes does not explain the cause.
- BM15's balance evidence stands without retuning: the pens are easy, a level-1
  party loses the ossuary, and Sneak Attack uses the sandbox flank trigger.
  BM17 changes only the statue response.
- The presentation limits from BM15 remain: condition badges stack over downed
  figures, and castle map thumbnails are small at 1366×768.

## 6. Grill questions that open BM19

The source does not settle these adaptation choices. Ask them at the start of
BM19, after BM17/BM18. BM17 and BM18 ask their own edge-case questions when they
start (for example: an upgrade while trap searches are partly found; healing
time costs and targeting a downed hero).

1. **Level target.** Level 4 needs 6,700 more party XP, about 2.5 times level
   one's total. Should the full level-two route reach level 4 by itself, or leave
   part of that XP to later districts?
2. **Descent gate.** What opens the way down: level one's full chart, any chart
   report, or physically reaching a room? May a party below level 3 descend, with
   a warning as at the gate?
3. **Creatures.** Should the level use only the curated set with its existing
   art (Specter, Ghoul, Zombie, Skeleton, Cultist, Fanatic)? Or should it add new
   SRD 5.2 undead suited to levels 3–4? Each new creature needs the full sprite
   workflow and a portrait.
4. **Atacyl's traces.** How much may level two reveal about his experiments, the
   vampire period and the helmet rumor? Is any of it a usable item, or only a
   document?
5. **Rest and pressure.** Keep the stair as the only Short Rest, add a secured
   Short Rest room on level two, or require a trip back to town?

## 7. Image work (C) for later milestones

BM16 needs no images. The requests below are provisional. They become final only
when BM19's reviewed manifest fixes room count, identity and visibility.

| Provisional request | Role / format | Notes |
| --- | --- | --- |
| Level-two rooms (count set by BM19) | One structural image per room, 1536×1024, like `blackmarsh/` undercastle rooms | Empty architecture only: no creatures, loot, traps or state debris. Dark rooms follow the owned-light rule. |
| Level-two public schematic | Map background | Shows only the descent until rooms are visited. |
| New combatants, only if question 3 adds them | Full 8-direction pose set plus a 3:4 portrait | Asset-creation workflow; none otherwise. |

Style references: the BM14 paintings in `map-visualizer/public/assets/blackmarsh/`.

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
