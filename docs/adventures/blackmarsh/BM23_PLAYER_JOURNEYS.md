# BM23 — lower-works player integration and journeys

Complete locally, 2 October 2026. Primary: Codex (GPT-6), implementation,
browser operation, writing and separate same-agent continuity/review passes.
No independent reviewer is claimed. Publication was authorized on 2 October
after local acceptance; the publication handoff records the exact pushed commit
and its hosted Verify result separately.

## Scope and provenance

Baseline: `d8c9f22` (BM22). The unchanged accepted
[BM21 revision-2 import](imports/undercastle-l2-v2/run-01/candidate.yaml) is now
registered after undercastle@3, with BM22's bindings and five-map companion.
Frozen manuscripts, catalogs, raw imports and evaluations remain unchanged.
The [BM23 release record](candidate-contract-v3-bm23-release.json) continues
the existing released paths; it releases no additional frozen path.

The BM15 temporary journey database had been cleaned up. The user explicitly
answered **“Replay the earned BM08 quartet.”** The replay started from the genuine
retained `tmp/bm08-accepted-data`: Lanis surveyors, Ada/Ember/Dawn/Shade,
level 2, 350 XP each, 95 gp. It replayed the first undercastle through ordinary
controls and earned level 3 at 1,025 XP. This is a new continuation of BM08,
not a recovered BM15 playthrough or a seeded level-three victory.

Acceptance covers that Champion, Draconic Sorcerer, Life Cleric and Thief
quartet, plus separate manual-save loss/recovery branches. No stats, encounters,
rewards or rules were changed to make the journey succeed. Arbitrary parties,
builds and encounter balance remain outside this acceptance.

## Implementation and checks

- `campaign_packages.py` registers the exact accepted lower-works package after
  undercastle@3. Quiet Resume upgrades the old first-level pin before joining;
  the existing append-only migration owns the join.
- The BM22 companion is selected only for the exact complete district pin set.
  Opening-only, old single-district and mismatched-pin sessions retain their
  appropriate fallback. Admission, quest and map disclosure remain backend-owned.
- Interrupted combat and pending decisions retain their existing recovery
  policy. Six new API/persistence checks include genuine BM15-engine fixture records
  to prove upgrade/join ordering, refusal/deferred recovery, source preservation,
  manual branching and exact presentation pins. Their labelled seeded ossuary
  setup is compatibility evidence, separate from earned UI journeys.
- Historical tests asserting a single registered district or a final upgrade
  marker now account for the subsequent join without weakening prior assertions.
- The API explains a tool refusal as **“Choose an acting hero carrying Thieves'
  Tools.”** The resolver still rejects before spending. The wording received
  [same-agent authoring/review](../../writing/bm23-interface-review.md) and a
  personally inspected normal-UI refusal in the still-closed study strongbox.

Focused verification: **79 passed**. Final
`uv run --project engine-backend --locked --group qa python scripts/verify.py --browser`
passed: **1,827 backend tests, 3 skipped; 894/894 image decodes; all eight isolated
browser cases**, source/schema/freeze, text/assets/inventory, TypeScript and lint.
Logs: `tmp/bm23-focused.log`, `tmp/bm23-verify-final.log`.
Operator helpers subsequently received Node syntax checks and the journey
bootstrap was installed/read back in official Playwright MCP. No runtime
implementation changed after final root Verify.

## Earned journey

QA owned frontend **3046** and backend **8046**, with a copy of the retained data
in `tmp/tactical-qa-z5enyeva/data`; live 3000/8000 were untouched. Official
Playwright MCP supplied ordinary clicks, selections and canvas input. State reads
were GET-only. There were no gameplay HTTP POSTs from the operator, force clicks,
XP/resource grants, deleted enemies or seeded successful outcomes.
[`qa_bm23_journey.js`](../../../scripts/qa_bm23_journey.js) installs the helpers;
[`qa_bm23_combat.js`](../../../scripts/qa_bm23_combat.js) handles an ordinary UI
turn. Encounter-specific Alert, Turn Undead, Dodge, healing and retreat choices
were operated explicitly. The turn driver prioritizes active threats and accepts
Shield with the lowest offered slot. It records 398 UI combat responses across
the first-level replay and lower works, not every manually operated action.
The [compact evidence](evidence/bm23-journey.json) preserves those milestones,
later observations and checkpoint summaries.

First level: recommend/admit, ossuary win (425 XP), statue search/deface and study
papers, pens win (525), Sefton released (650), all six charts and papers delivered
(1,025 XP, 180 gp). Four normal level-three confirmations preceded the lower
commission. This route left the optional study strongbox unopened.

| Lower-works step | Actual result |
| --- | --- |
| Preparation | Town Long Rest, real torch fuel; two temple potions at 40 gp each. |
| Hall: 6 Skeletons + 4 Zombies | Dawn won an Alert swap; Turn Undead stopped 5/10. Won in 8 rounds; 1,150 XP each, level-one slots exhausted. |
| Archive pressure | Unsearched crossing dealt 7 damage each to Ember and Shade. An exploration potion healed Ember 19→26 in one round, spending one vial. Search then plug holes removed the return danger; ledger taken; coffer picked and 90 gp + one potion collected once. |
| Secured hall | Actual Short Rest; Dawn and Shade spent one Hit Die each. Six bows and six swords collected individually. |
| Dax | Sold those six Shortbows at 12 gp and six Shortswords at 5 gp (+102 gp); bought Ada's Dax Greatsword (60), Shade's Dax Longbow (60) and tools (30). 142 gp remained. Physical stash/capacity and personal tool ownership stayed authoritative. |
| Binding: 3 Specters | Turn Undead stopped 1/3, then 0/remaining. Ada was drained by 18; Disengage/retreat prevented another melee hit. Dawn was drained by 7. Ranged attacks finished the fight in 5 rounds; 1,300 XP; notes collected. |
| Drain recovery | A true restart and named-save load preserved the reductions. A town Long Rest restored both maxima and resources, costing 1 gp. |
| Cistern: 3 Ghouls + 2 Zombies | Turn Undead stopped both Zombies, neither Ghoul. Won in 5 rounds; 1,475 XP. Dawn ended at 16/24, casters at one level-one slot each. |
| Castellan: Wight + 2 Ghouls + 4 Zombies | Another town Long Rest cost 1 gp. Thale's first-arrival challenge appeared. Ada opened with Dodge; Ember used Shield. Both Turn Undead uses stopped only Zombies; Thale and Ghouls saved. Dawn fell, passed a death save and Shade revived her with a real potion; Ada used another. Ember created a slot, later suffered 17 drain and used Disengage to retreat. Won in 10 rounds: 1,800 XP, Ada down at 0/19 (9 drain), Ember 7/9 (17 drain), Dawn 23/24, Shade 24/24. |
| Workroom | Seventh chart; chest picked through the existing tool/check consumer. The conscious default loot bearer was Ember. Collected 160 gp + two potions once; Ember administered one to Ada, 0→9 HP in one exploration round. |
| Settlement | Full chart +675 XP each / 120 gp to the purse; ledger +150 XP each / 40 gp and notes +150 XP each / 40 gp: **2,775 XP each, 500 gp**. Writings removed; report choices disappeared. |

The lower route earned exactly **7,000 party XP**. The coffer and chest yielded
250 gp; the three report rewards yielded 200 gp. The final town Long Rest cost
1 gp, leaving **499 gp**, and cleared the Wight drains.

| Hero | Confirmed level-four choices | HP after final rest |
| --- | --- | --- |
| Ada, Champion | Strength 17→19; Defense; additional Flail mastery | 36/36 |
| Ember, Draconic | Charisma 15→17; retain Empowered/Quickened; add Acid Splash and Mirror Image | 34/34 |
| Dawn, Life | Wisdom 15→17; add Thaumaturgy and Spiritual Weapon | 31/31 |
| Shade, Thief | Dexterity 17→19 | 31/31 |

Advancement added capacity while preserving spent resources and reductions:
casters stayed at zero level-one slots before resting; drains remained 9 and 17.
This confirms these choices and panels, not every offered spell/feature's utility.

## Persistence and failure acceptance

- **True restart 1:** stopped the actual QA backend, started a new process on the
  same data, then normal Load game → Resume. Revision 482's full public durable
  projection matched: view, party, equipment, sources, caches, salvage, services,
  rest, advancement, maps and scene.
- **True restart 2:** the same procedure at revision 611 retained Ada 10/10 with
  18 drain and Dawn 17/17 with 7 drain. Early clicks during startup encountered
  connection refusal/session-refresh errors; reloading Credits/menu then Resume
  refreshed the transport. All durable projection fields matched; process/session
  headers correctly changed. Backend tests separately verify persisted RNG.
- **Cross-district named load:** from the level-four castle gate, load “BM23 drained
  binding” → a distinct expedition at revision 611, with all projected durable
  fields equal to the named source. Primary and immutable save stayed available.
- **Terminal loss:** separate “BM23 binding entry” load; only Skip/End Turn. Four
  deaths, including Dawn at maximum 0; no XP/loot. Restore precombat checkpoint
  recovered all four, 142 gp, clock 63,537, resources and unresolved ring.
- **Accept defeat:** another separate “BM23 earned level 3” load; passive hall
  combat left all four at 0 in round 5. Normal Accept defeat → Confirm restored
  HP, slots, inventory, 180 gp, clock 34,939 and the unresolved hall; only revision
  changed. No recovery was used by the successful primary journey.
- **Affected legacy consumers:** genuine BM08 Mill and Hollowbeck saves loaded,
  their scene/map/controls were inspected, and the original level-four expedition
  resumed with its complete projection unchanged. This is affected-path
  acceptance, not a repeat of all F5 journeys.

Retained `tmp/bm23-accepted-data` contains the actual earned data and four named
saves. “BM23 earned level 4” is revision **1044**, clock **106,666**, castle gate,
full HP/resources, 499 gp. The primary is
`fb77b4e6-be75-4ca7-8a5b-96bfec7a8d61`.
A final return trip to inspect the friendly study-tool refusal lit a real torch
and spent 81 travel/light rounds; the primary autosave is **1053**, clock
**106,747**, back at the gate, with HP/XP/gp unchanged. Both points are preserved.
`tmp/bm23-earned-l3-data` and `tmp/bm23-drained-data` retain earlier checkpoints.
These local QA directories are gitignored; they are not shipped fixture saves.

## Visual evidence and remaining boundaries

Screenshots in `tmp/visual-checks/` were personally read: offer/hall and archive
healing at 1366×768; castellan scene and four actual combat yaws at 1920×1080;
expanded seven-room map and level-four party at 3440×1440; advancement, terminal
defeat, Accept defeat, friendly refusal and both legacy scenes at 1366×768.
No obvious clipping, incorrect sprite mapping or misplaced overlays remained.
The widescreen map correctly withheld dark room illustrations while preserving
visited/cleared markers. This milestone changes no frontend layout or assets.

Life Drain is a retained **X2 risk**: the successful quartet required town rests,
real upgrades, potion use, defensive play and retreat. The passive Specter branch
killed all four in 11 rounds. BM19's “Low” label is not an assurance of low risk.
One successful deterministic route is not statistical balance acceptance;
changes to source/stat/reward contracts need separate authorization.
Exploration spell healing remains level-one-only; potions can be administered
from any party stash. Combat potion access remains personal. Unused level-two
slots do not imply upcast Healing Word, Cure Wounds or Magic Missile support.

W2/W3, K2/K3/K4 and the selected C/E/X2 journeys receive this bounded evidence;
I1/I3 still lack general/five-run UI conversion proof, and C5 remains required
before a district needs advancement beyond level four. **Next: BM24 reconciliation
and C5 scheduling**, with the Life Drain finding carried forward.

Rules: SRD 5.2 Monsters → Specter/Wight, Damage and Healing, Equipment → Potion
of Healing and Thieves' Tools, Character Advancement; `rules/SRD_CC_v5.2.pdf`.
Attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
