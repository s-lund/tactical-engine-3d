# BM09 — delivery reconciliation and next-district plan

Status: complete, 27 September 2026. Planning and workflow reconciliation only:
no gameplay, schema, save format, frozen opening input or art changed. Author and
reviewer: Claude (Opus 5.5) primary agent, with a separate same-agent review pass
against the current tree; no independent reviewer is claimed.

## 1. Delivery reconciled against the tree

Checked at `bbde172`, clean `master`, after reading this plan, BM01–BM08 records,
root [PLAN.md](../../../PLAN.md), the post-BM08 prompts and learnings, and the
current code named below.

| Milestone | Recorded claim | Reconciliation |
| --- | --- | --- |
| BM01–BM03 | Source intake, 143 anchors, reviewed opening and frozen oracle | Unchanged. Hosted [Verify](https://github.com/s-lund/tactical-engine/actions/runs/36232968507) for `a5d1e32`. |
| BM04/BM05a/BM05b | Five v2 imports, strict v1 contract, backend consumers | Unchanged. Five imports prove adapted-manuscript authoring only; I1–I4 stay open. |
| BM06 | Campaign owner, disk persistence and recovery | Unchanged. **Newly surfaced limit:** a campaign record pins exactly one `package_id` and one package fingerprint (`engine-backend/adventure/campaign.py`). A second district cannot join an existing expedition without new K2 work (see BM11). |
| BM07 | Maps, discovery and 12 paintings | Unchanged. Hosted [Verify](https://github.com/s-lund/tactical-engine/actions/runs/36251369247) for `d7e317e`. |
| BM08 | Normal-player opening journeys | Unchanged. `51c864e` failed hosted W7; the fix `f748e1b` [passed](https://github.com/s-lund/tactical-engine/actions/runs/36259691542). |
| Desktop follow-up `1f66252` | Viewport layout; not covered by the earlier green run | **Now certified:** its own hosted [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36265443174). |
| Manual saves `bbde172` | Named saves and combat replay; "no push or hosted CI claimed" | **Now published and certified:** hosted [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36268823670) for the exact commit. |

The records and code paths checked above contained no overstated claims. Two statements were out of date: the root plan still called the desktop follow-up uncertified, and the
manual-save record said it had not been pushed. Both are corrected in this
change. No test totals were re-run for BM09 because no code changed.

## 2. Workflow findings and reusable corrections

Each finding comes from a real failure. The skill changes below are the only
workflow edits in BM09.

| Demonstrated failure | Where it was found | Correction |
| --- | --- | --- |
| A 390px overflow check passed while the game was unusable on a PC monitor | Player screenshot after BM08 ([learning](../../../learnings/2026-09-26-blackmarsh-desktop-layout.md)) | `visualizer-playwright` now requires composition checks at 1280×720/1366×768, then 1920×1080 and a wide monitor. Narrow widths are only a fallback. |
| Backend route tests for all five imports missed player projection, stale responses, action placement, combat log and a menu refresh race | BM08 integration and hosted W7 ([learning](../../../learnings/2026-09-26-blackmarsh-player-integration.md)) | `story-to-game/acceptance.md` now says a new campaign district needs a normal-UI, restart and manual save/load gate before acceptance. Backend route tests do not substitute for it. |
| One `package_id` per campaign record was never listed as a staged-campaign gap | BM09 reconciliation | `story-to-game/settings.md` now asks for the campaign's package set, cross-district facts and save migration to be planned before the second district is authored. |
| BM04's five fresh imports proved the procedure but took a full milestone; repeating them for authored additions does not advance I2 (an unseen source) | BM04/BM08 | Not changed in the skill yet. This is a user decision for BM10 (question 5 below). |

Retained, not fixed here: the F5 stable-survivor recovery limit, gp-only
currency on party entry, the lack of automatic live-combat autosave, the lack of
a shop or economy for the earned gold, and replay of combat saves that is tied
to one engine version. Each is listed below as a dependency or question for the
district that reaches it.

## 3. Next district: Castle Blackmarsh undercastle, first level

**Selected:** the unexplored levels beneath Blackmarsh Castle (establishment 1,
`blackmarsh.town.01`, within locale `blackmarsh.hex.0913`). The bounded first
increment is **one authored upper level of the undercastle**. It does not cover
every level Atacyl built.

Source basis (RTF extraction):
- [L235–237](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L235): the Greywood elves
  hold the castle and bar the lower levels. They lack the numbers to clear them
  and admit parties recommended by the Rangers or the Temple of Thor.
- [L220–233](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L220): the castle hosted
  many of Atacyl's experiments, and not all of his levels have been explored.
- [L241–243](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L241): the Temple of Thor
  sends new parties to the elves to explore the castle. The temple and the
  Rangers once cleared the town of "magical traps, devices, and creatures".
- [OPENING.md](OPENING.md) line 27 already locks the rule that finishing the
  survey does not open the dungeon on its own.

Why this district is next:

1. **Consequence from the opening (K4).** The Temple of Thor commission is the
   source's own route to a recommendation. This tests the first real
   cross-district consequence in the campaign.
2. **No new travel system.** The castle is in the hub town. Travel is a declared
   local route, as for the temple and inn today. No wilderness, water or hex
   movement is needed.
3. **Fits the party's level.** After the full survey the quartet is level 2. A
   first level targeting levels 2→3 stays inside the current L1–L4 engine
   support. C5 (beyond level four) is not needed yet.
4. **Creatures and art are largely ready.** All seven curated SRD names in
   `adventure/srd_ref.py` fit Atacyl's legacy: Skeleton, Zombie, Ghoul,
   Specter, Swarm of Rats, Cultist and Cultist Fanatic. Each has an indexed
   billboard pose set and a portrait. Challenge and stat checks against
   `rules/SRD_CC_v5.2.pdf` are part of BM10; none are asserted here.
5. **Exercises the engine gaps the campaign needs next:** locks, traps and
   devices in the district runtime; several encounters and levels in one site;
   and one campaign owning more than one package.

Alternatives considered and deferred:
- **0814 botanical dwellings:** needs a bog route, plant creatures with no
  curated SRD resolution, and all-new art.
- **1214 warlock coven:** needs island or water travel and faction state. It
  also touches Atacyl's resurrection history and the knowledge boundaries of
  false rumor 13.
- **0912 signal island:** needs faction clocks and a water crossing.
- **0309 wizard's keep:** its source threats (ochre jellies, black pudding) are
  well above a level-2 party.

The town map is not a dungeon plan ([SOURCE_REVIEW.md](SOURCE_REVIEW.md)). The
undercastle interior will be a labelled original addition. Atacyl stays
historical: nothing in this district may establish that he survived or has
returned.

## 4. Decomposed tasks (BM10–BM16)

A = strong reasoning/writing/review; B = bounded extraction/wiring; C = image
tool. These roles describe capability; they are not instructions to launch
agents.

| ID | Deliverable / role | Depends on | Acceptance / reviewer |
| --- | --- | --- | --- |
| BM10 | **Undercastle contract and manuscript.** Ask the grill questions below, then write the scene briefs, access-gate contract, room and encounter contracts, and trap/device definitions. Includes SRD 5.2 creature provenance, reward/XP pacing to level 3, knowledge boundaries (Atacyl, rumor 13), reviewed catalog `content/text/blackmarsh_undercastle.yaml`, frozen inputs and independent expectations. A writing plus a separate A review. | BM09; user answers | The same evidence standard as BM03: facts, additions and adaptations kept separate; paper routes (refused access, peaceful/partial, combat, trap failure, withdrawal, defeat); reviewed catalog fingerprints; runtime gaps written into ENGINE_GAPS.md. |
| BM11 | **Campaign ownership across districts (K2 slice).** One campaign owns an ordered set of pinned package identities. Existing BM06/BM08 expeditions and manual saves accept a newly registered district through an explicit, versioned migration without rewriting the opening's pin. Adds typed cross-package campaign facts (the recommendation). A. | BM10 fact identities | Old opening-only autosaves and manual saves still resume; the new district joins an existing expedition; true restart; a rejected or corrupt migration leaves the source untouched; combat saves pinned to an old engine version are refused with a clear message. |
| BM12 | **District runtime consumers** (W1/W3/W6 slice) for what BM10 requires, likely locks, traps and devices, several encounters and levels in one site, and stairs. Reuse the W6 primitives (tool/quiet vs noisy/destructive, trap consequence previews, persistent object damage) behind a new versioned candidate contract. Frozen v1 evidence stays unchanged. A. | BM10, BM11 | Negative validation; seeded backend routes for every BM10 paper route; no duplicate loot from trap, interaction or salvage; existing opening/Mill/Hollowbeck regressions. |
| BM13 | **Undercastle candidate package.** Author and validate it against the new contract, following the BM10 import decision (question 5). B authoring, A review. | BM12 | Validator passes; backend route tests run from the frozen expectations; retained review notes. |
| BM14 | **Presentation.** Asset manifest and bindings, castle-gate marker on the town map, and an undercastle schematic with separate concealed room images. Scene backgrounds and a portrait for the gate warden. Existing undead/cultist sprites are reused. A plus C. | BM10 manifest; BM12 projection | The BM07 disclosure rules hold (no hidden rooms in public art); actual scenes and maps inspected at desktop sizes; combat at four yaws; both asset indexes and public copies in sync. |
| BM15 | **Player integration and journeys.** A. | BM11–BM14 | Continuing earned level-2 quartet from a BM08-style expedition plus a fresh party. Covers: access refused/granted, trap success and failure, combat with real resource pressure, rest, earned level 3, restart, manual save/load across districts, and defeat/recovery. Desktop checks at 1366×768, 1920×1080 and wide. Affected legacy regressions, root Verify and hosted Verify for the exact commit. |
| BM16 | **Reconcile and select the next increment**, as in BM09. A/B. | BM15 | Truthful roadmap; next task named. |

Critical path: BM10 → BM11 → BM12 → BM13 → BM14 → BM15 → BM16. BM11 can start
its storage design once BM10 fixes the cross-district fact identities. BM14's
C commissions wait for BM10's reviewed manifest. Only one worker edits or
screenshots the visualizer at a time.

Retained later-campaign dependencies (not scheduled here): C5 before any
district needing level 5 or higher; K3 wilderness and water travel; faction
state and clocks; viz rules; merchant economy; and I2/I4 importer certification.

## 5. Grill questions that open BM10

These are adaptation choices the source does not settle. **Answered on 27
September 2026; see [BM10 evidence](BM10_VERIFICATION.md#decisions-bm10-grill-answered-by-the-user-27-september-2026).**
The user chose the recommended option for questions 1–3. For question 4 they
chose both the healing service and the shop, the shop with a real +1 quality
bonus. For question 5 they chose five independent imports.

1. **Recommendation gate.** Which opening outcomes earn the Temple of Thor's
   recommendation: the full report only, any filed report, or also a later
   service? Does refusing the commission close this route, or leave a slower
   one (for example via the Rangers)?
2. **Entry party.** Is the district tuned for the earned level-2 quartet only,
   or must it also admit a fresh level-1 party or a level-1 party that filed a
   partial report? The district also needs a level ceiling that ends at level 3.
3. **Defeat in a multi-fight dungeon.** The F5 stable-survivor limit (a downed
   party waiting through many End Turns) will come up more often here. Should
   BM12 add an explicit "withdraw/accept defeat" control that uses the existing
   precombat recovery, with no change to the death rules? Or should the limit
   stay deferred?
4. **Economy.** The party arrives with about 95 gp and nowhere to spend it.
   Should this increment add a bounded Dax Brothers Outfitters service, or keep
   loot gp-only with no shop (silver and copper stay unsupported)?
5. **Import evidence.** Should the undercastle repeat five independent imports,
   as BM04 did? The recommendation is no: author one reviewed candidate against
   the frozen oracle plus negative probes. The five-run evidence stays with BM04
   and I2. Five runs are worth repeating only if this manuscript's contract
   version changes materially.

## 6. Image work (C) for later milestones

BM09 needs no images. The BM14 commissions below are provisional. The list is
final only once BM10's reviewed manifest fixes room count, identities and
visibility. Until then, no image should be generated.

| Provisional request | Role / format | Notes |
| --- | --- | --- |
| Blackmarsh Castle gate / outer ward | Scene background, 1536×1024 like `blackmarsh/harbor.png` and `temple.png` | Public exterior. Greywood elf sentries allowed; no dungeon interior shown. Keep the source town map's geography: keep at the northern tip, walls, bay. |
| Gate warden (Greywood elf) | 3:4 dialogue portrait, 1086×1448 like `blackmarsh/mara.png` and `oren.png` | New speaking NPC. BM10 decides name and look. No grid sprite unless the warden fights. |
| Undercastle public map | Map background | Shows only the entrance stair. Concealed rooms stay off it. |
| Undercastle rooms (count set by BM10; expect about 4–6) | One structural image per room, 1536×1024 like `blackmarsh/store.png` and `lower.png` | Empty architecture only: no creatures, loot, people, traps or state-dependent debris. Dark rooms follow the owned-light rule. |
| Dax Brothers Outfitters interior | Scene, 1536×1024 | Added by the BM10 shop decision. Shelves, racks and counter; no readable signage text. |
| Wenna Dax (shopkeeper) | 3:4 portrait, 1086×1448 | Added by the BM10 shop decision. |
| Combatants | None expected | Reuse the indexed skeleton/zombie/ghoul/specter/rat-swarm/cultist sheets and portraits. A new combatant would need the full asset-creation pose set and portrait. |

Style references: the existing paintings in `map-visualizer/public/assets/blackmarsh/`
(the town map is `castle.png`).
Geography reference: `story/Blackmarsh/Castle Blackmarsh Blank.jpg` only. Do not
use the booklet illustrations or the separately licensed Southland map.

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution:
[NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
