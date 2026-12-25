# BM25q — independent acceptance preparation

Prepared 2 October 2026 on `codex/blackmarsh-bm25q`, from
`810f991f981831af879e77e3f38ea51b57c7561c`. Author: BM25q Codex worker.
Independent reviewer: coordinator `/root`, reviewed 2 October 2026 after the
objective-XP and Sear evidence distinctions below were corrected. This prepares acceptance; it does
not certify new mechanics, a botanical import, visuals or a player journey.
Reviewed G0/G1 releases must supply final interface and route values before
their consumers or withheld botanical oracle are frozen.

The accepted [BM24 decisions](BM24_RECONCILIATION.md#accepted-decisions) remain:
botanical dwellings 0814 next; Champion Fighter, Draconic Sorcerer, Life Cleric
and Thief Rogue level-five support first; the continuing full route earns level
five; connected optional campaign arcs. Other higher-level builds, arbitrary
parties and the whole Blackmarsh setting receive no acceptance from this matrix.

## Retained earned starting points

[Provenance](evidence/bm25q-provenance.json) records all 16 source files, exact
SHA-256 hashes, SQLite row inventory, package pins, hero resources/equipment and
checkpoint differences. The source `tmp/bm23-accepted-data` was read only for
copying and hashing. Its SQLite files were never opened. Both copied databases
passed `PRAGMA integrity_check` using `mode=ro&immutable=1`; the preserved files
are read-only. Inventory did not resume or migrate a game.

| Point | Identity / revision | Durable state | Use |
| --- | --- | --- | --- |
| Immutable named **BM23 earned level 4** | Save `4d542e7b-a5e6-45ae-b5e6-63c97da522e1`; origin expedition `fb77b4e6-be75-4ca7-8a5b-96bfec7a8d61`; revision 1044 | Castle gate; clock 106,666; 499 gp; four L4 heroes at 2,775 XP each; full HP, resources and no drain; Ember's unlit torch has zero fuel | Preferred ordinary earned continuation, loaded normally from a writable disposable copy |
| Later genuine primary autosave | Same expedition; revision 1053 | Castle gate; clock 106,747; same XP/gp/HP/build; Ember's torch lit with 559 rounds left after the recorded refusal-check trip | Separate autosave-resume/migration case; preserve the 81-round clock and fuel difference |

The checkpoint state also differs in Ember's projected carried light and torch
attack damage. Do not replace one checkpoint with the other while asserting
complete equality. Both contain opening@1, undercastle@3 and lower-works@1 with
exact matching fingerprints. The standalone `characters/*.json` files remain
L1/zero-XP creator records; the campaign snapshot owns the earned L4 quartet.
Recreating a party from those files would erase the accepted provenance.

| Hero | Earned build / HP | Resources at revision 1044 |
| --- | --- | --- |
| Ada | Champion Fighter 4; Strength 19; Defense; Greatsword and Flail choices; 36/36 | Second Wind 3, Action Surge 1; no Hit Dice spent |
| Ember | Draconic Sorcerer 4; Charisma 17; retained Empowered/Quickened; 34/34 | Slots 4/3, Sorcery Points 4, Innate Sorcery 2; no Hit Dice spent |
| Dawn | Life Cleric 4; Wisdom 17; 31/31 | Slots 4/3, Channel Divinity 2; no Hit Dice spent |
| Shade | Thief Rogue 4; Dexterity 19; Dax Longbow and personal tools; 31/31 | No Hit Dice spent; personal gear and two weapon presets preserved |

The named saves **BM23 earned level 3**, **BM23 binding entry**, **BM23 drained
binding**, and **BM23 earned level 4** are all version-4 exploration saves with
zero replay events. Their origin revisions are 256, 519, 611 and 1044. The later
loss/recovery branches have different revisions; a branch's current autosave is
not its immutable named source. The drained source must retain Ada's 18 and
Dawn's 7 maximum-HP reductions across permitted migration/load/restart.

## Evidence ownership and isolation

Follow [story acceptance](../../../.agents/skills/story-to-game/acceptance.md),
[R3 methodology](../../r3-acceptance.md), [F5 journeys](../../f5-journeys.md) and
the [parallel ownership plan](PARALLEL_PLAN.md#file-ownership-and-integration).
One appointed worker operates the visualizer/map across all worktrees. BM25q
does not edit `map-visualizer/`, inspect the map, restart live 3000/8000, or
generate assets. Backend regressions may run concurrently with the appointed
UI worker only with isolated data, basetemp and assigned ports.

For each run, retain candidate/integration SHA, reviewed contract revisions,
package/resource/schema versions, source hashes, data-copy provenance, allocated
ports/process identities, actions, checkpoints and actual results. A true
restart stops the owned backend process and starts a new process against that
same disposable data, then uses normal Load/Resume. A refresh or new tab does
not count. Fresh branch copies must have their read-only flags cleared only in
the disposable run directory; never point a server or store at the preserved
copy or root source. Refusal comparisons include raw rows and absence of new
published branches, not only the visible UI.

Ordinary earned acceptance uses visible clicks/selections/canvas input. No
gameplay HTTP POSTs, force-clicks, XP/resource grants, edited saves, deleted
enemies or forced victories certify it. GET-only exports support full durable
comparisons. Alternative/loss journeys may fork an earned named checkpoint;
record their shared origin. Synthetic setup remains explicitly labelled feature
or compatibility evidence.

## Route and outcome matrix

These obligations are independent of a generated candidate. G1 supplies stable
route/action/actor/item/reward IDs, exact values, authored warnings and source
anchors. A missing value remains pending; the evaluator never infers expected
behavior from the candidate being judged.

| ID / gate | Required case | Expected evidence |
| --- | --- | --- |
| Q-R1 / G1, G3, G4 | Ordinary earned entry from revision 1044; separate revision-1053 Resume | Existing spent/owned state survives; prerequisite pins upgrade/join once in declared order; admission/disclosure is backend-owned; source rows remain intact |
| Q-R2 / G1, G3 | Full route through every declared objective, site, essential gate and report | Solvable prerequisites/effects, measured travel and real fights; unique XP/gp/item rewards exactly once; no chart/quest cross-settlement; no essential item behind an unretryable optional check |
| Q-R3 / G1, G4 | Material alternative/partial routes and settlement orders | Exact reviewed different objectives/outcomes/rewards; useful noncombat path if declared; repeated report/re-entry/reload cannot pay again; no automatic full-route XP promise for partial or fresh parties |
| Q-R4 / G1, G3 | Initial refusal, withdrawal, interrupted/retried checks and quiet/noisy/tool alternatives | Previewed consequences, valid return/escape, resources only spent on accepted intents; hazards reviewed from both sides; no unintended one-shot dead end |
| Q-R5 / G1, G4 | Source-required loss/terminal outcomes; earned-checkpoint branch | Correct failure state; no victory XP/salvage/reports for living/fleeing actors; no later controls bypass the ending; actual recovery and Accept defeat preserve checkpoint resources |
| Q-R6 / G1, G3 | Travel/rest/light/terrain clock and supply pressure | Declared rounds/costs, actual light fuel, load/capacity restrictions, rest locations and denial reasons; rendering marsh/height does not create swimming, falling or flight |
| Q-R7 / G1, G3 | Enemy salvage, regional useful cache, loot overflow and transfers | Independently derive recoverable physical gear before cleanup; living actors keep it; optional pickup/ownership/equipment/capacity/once-only persistence; no filler when pool has no useful choice |
| Q-R8 / G1, G4 | Connected optional-arc consequences | Stable facts/identities and explicit disclosure; prior districts keep settled history; no mandatory global ending or speculative later district registration |

The pinned SRD **Character Advancement**, `rules/SRD_CC_v5.2.pdf`, gives L5 at
6,500 XP each and Proficiency Bonus +3. From 2,775 each, the quartet needs 3,725
each, **14,900 new party XP**. Q-R2 must total the independent reward ledger and
prove ordinary earned confirmations. A majority objective-XP budget is a
BM25b design proposal accepted for further contract review in G1; neither
that split nor botanical reward amounts are prescribed by the setting or SRD.
Keep combat/derived reward totals, additions and party-XP division/remainders
explicit. Repeat payouts or manufactured starting XP cannot satisfy the budget.

BM25b proposes a distinct optional post-report annex with two exact tree
creatures, 900 party XP and 40 gp outside its proposed 15,000-party-XP full-route
budget. Actual ordinary L5 confirmations gate that annex; cleared encounters
cannot replay. This would give legitimate earned post-advancement combat
opportunities. The proposal and its exact identities/values remain pending G1.

## C5 mechanics and actual-use matrix

SRD facts below were read from the pinned PDF. G0 must freeze the adaptation,
typed resource/API fields and integration hooks before final fixtures/assertions.
Fireball was explicitly selected for Sorcerers by the user during coordination;
retain existing lower-level selections. Fly's measured/flat-map scope still
awaits the consequential user decision and reviewed G0 release.

| ID / owner | Deterministic cases required | Ordinary post-earning evidence |
| --- | --- | --- |
| Q-C1 / BM26a | XP 6,499/6,500, sequential L4→5 choices, stale/duplicate/unsupported-build refusal, +3 proficiency, HP/Hit Dice, existing ability/spell/gear retention | Four normal confirmations from earned route; no refill of earlier spend or drain; unsupported L5 builds retain XP/L1–4 behavior with truthful reason |
| Q-C2 / BM26a | Cleric/Sorcerer slot capacity 4/3/2, nine ordinary prepared spells, always-prepared subclass grants outside ordinary count; Sorcery Point capacity 5; selection rejects unowned/unimplemented choices | Actual slot-three projection, valid selected use and spending; rest/preparation choices preserve lower-tier selection and equipment |
| Q-F / BM27-F | Extra Attack two attacks per Attack action, first/second hit/miss, stale targets, Action Surge/mastery/other actions; Tactical Shift after Bonus Action Second Wind, bounded half-Speed optional movement and no Opportunity Attacks | Actual two-attack turn and Second Wind movement through real HUD/playback; Skip/cancel/end/interruption preserve the reviewed economy |
| Q-R / BM27-R | Sneak Attack 3d6 using locked facing/flank adaptation; Poison/Trip/Withdraw pre-roll 1d6 cost, post-damage effect, proper saves/size, personal Poisoner's Kit and repeat saves; Uncanny Dodge visible hit, Reaction and rounded half damage | Choose/pay a Cunning Strike and use/skip a genuine Uncanny Dodge opportunity; refused/stale/missed/invalid cases spend nothing contrary to G0 |
| Q-CS / BM27-CS | Sear Undead on failed Turn Undead saves, Wisdom-modifier d8s, damage preserves turn effect; Sorcerous Restoration up to two spent points at L5 once per Long Rest; each owned/selectable cantrip's exact L5 upgrade | Actual spent/recovered points/once-only rest and owned upgraded cantrip use; ordinary-UI Sear evidence needs a separately labelled seeded undead scenario unless G1 adds a reviewed real earned opportunity; botanical annex evidence cannot certify Sear against tree creatures |
| Q-L / BM28-L | Mass Healing Word: Bonus Action, visible chosen targets/range, 2d4 + casting modifier, Disciple interaction/current maxima; Revivify: Action/touch, owned 300+ gp diamond consumed once, persisted death deadline, one HP, zero-maximum/expired/refused cases | Real healing/slot spend and cancellation; actual resurrection/material spend from an earned branch where feasible, with separate deterministic death-boundary evidence; load/restart cannot renew a deadline |
| Q-D / BM28-D | Fear cone/saves, held-item dropping/retrieval, safest forced Dash/no-route/LOS-save behavior and concentration; Fly touch/willing target, 60-ft Fly Speed/hover, expiry/concentration and reviewed measured landing/fall semantics | Real target/concentration/movement, light/route disclosure and expiry; no spell-grant-only or airborne-art substitute; final Fly assertions await G0 |
| Q-S / BM28-S | Selected Fireball sphere/range/DEX saves, 8d6 Fire/half success, typed defenses/flammable unworn objects, owned selection; tier-three Font creation/conversion, supported upcasting and Metamagic interactions | Fireball actually selected/cast using a third-level slot; real points→slot→spend, cancellation, rest and restart; no unsupported broad spell-list claim |

Sources: **Classes → Fighter/Rogue/Cleric/Sorcerer; Life Domain/Draconic Sorcery;
Spells → Cantrip Upgrade, Fear, Fly, Mass Healing Word, Revivify, Fireball**,
`rules/SRD_CC_v5.2.pdf`. Cantrip upgrades are checked per named spell rather than
one assumed universal formula. Feature modules/doubles prove only their named
scope until integrated real-engine tests and ordinary UI consumers pass.

## Persistence and migration matrix

The current [manual-save implementation](../../../engine-backend/campaign_manual_saves.py)
fails closed for replay events when the engine fingerprint changes, verifies a
versioned digest, and publishes a new expedition only after verification.
The four retained BM23 named saves have zero events; they test exploration
compatibility, not old combat replay. Preserve that distinction when adding
death time, slot-three resources, active flight/Fear state or save schema fields.

| ID / retained input | Required acceptance |
| --- | --- |
| Q-P1 / BM23 named 1044 and primary 1053 | Explicit source-version migration/defaults; full state comparisons before/after join and restart, no reconstructed inventory/refill/clock reset; preserve checkpoint differences and RNG |
| Q-P2 / BM23 drained 611 | Preserve current/reduced maximum, HP, conditions, slots/uses, equipment/fuel and RNG; only a permitted actual Long Rest clears reductions |
| Q-P3 / named saves written by new engine | Save/load spent third-level slots, Sorcery Points/rest-use marker, materials/death time, active new effects and dropped-item ownership at the supported phases; true process restart; distinct branch IDs and immutable sources |
| Q-P4 / old combat/pending replay, interrupted autosaves | Explicit compatible migration or truthful version-bound refusal before publication; no silent replay against changed mechanics; explicit recovery does not grant victory/resources; join/upgrade waits for the permitted quiet checkpoint |
| Q-P5 / stale/corrupt/unknown-version/mismatched pin or fingerprint/storage failure | Original raw payload/current expedition remain unchanged, no partial branch/duplicate rewards; readable disabled/unavailable reason; successful retry is atomic and idempotent |
| Q-P6 / cross-district/load/departure | Spent resources, gear, conditions/drains, ownership, gp/XP, choices, facts/quests, source/cache/salvage state, clocks and outcomes survive each allowed direction; no-return rules remain |

Current code's `resources.durable_copy` clears effects and old arena coordinates;
advancement/recovery loops handle only `(1, 2)`. These are audit targets for G0,
not permission to drop persistent new effects/death time or invent migration
defaults. Q-P3 must show actual durable consumers across arena/exploration,
rest and restart, including remaining durations rather than refreshed timers.

## Genuine legacy inventory and affected-path matrix

The preserved copy contains 12 campaign autosaves: primary L4, three schema-4
BM23 manual-load branches, and eight schema-1 opening records. Five of the old
records have `interrupted_combat=true` and a precombat checkpoint. The copied
JSON saves are genuine BM08-era
L1 four-hero **Mill** (`loc.grain_store`, clock 12) and **Hollowbeck** (`loc.street`,
clock 10) saves with their original party snapshots. Preserve their raw inputs
and identify by stable ID/scenario; all JSON inventory reads use explicit UTF-8.

Tracked genuine compatibility payloads are separate from these UI-earned data:
[BM10 legacy](../../../engine-backend/tests/fixtures/bm10_legacy_saves.json),
[BM11](../../../engine-backend/tests/fixtures/bm11_saves.json) and
[BM15](../../../engine-backend/tests/fixtures/bm15_saves.json).
Read their recorded engine commit/setup notes: BM15 explicitly labels seeded
ossuary setup, and BM11's joined package is a development fixture. Do not call
them independent normal journeys.

| Affected path | Minimum evidence on the final integrated revision |
| --- | --- |
| BM08 opening / old schema 1 | Genuine full/partial/refusal/interrupted records retain prior rewards/resources/history; upgrade/join sequence, current projection and quiet recovery policy; no schema-1 refill |
| BM11 / multi-package ownership | Typed origins/manual saves and genuine joined fixture; exact pin/identity/default migration, CAS/storage faults, refusal source preservation, forked load and true restart |
| BM15/BM17 / undercastle@2→3 | Genuine stranded/wedged/interrupted inputs; mirrored statue erratum upgrade before later joins, traps/containers/gear/time/RNG intact; no historical frozen-package mutation |
| BM18/BM20/BM23 / lower works | Owned light/exploration potion vs personal combat potion; real drain/rest/death and once-only quests; exact accepted lower import and old readable pins unchanged |
| Mill / shared resources, casts, reactions and save projection | Normal Load, scene/map/control inspection, durable comparison; targeted affected combat/equipment/rest checks and ordinary affected route if shared hooks change |
| Hollowbeck / same shared surfaces plus clock/failure/wand | Normal Load, scene/map/control inspection, durable comparison; preserve deadlines/failed-state controls, wand ownership/charges and affected combat/rest route when changed |
| L1–4 supported other classes | Focused existing suites for changed shared hooks; preserve existing advancement/spell selection/refusal and resources; no all-ten-class L5 claim |

## UI, visual and earned player gates

The sole visualizer owner must personally read PNGs at 1366×768, 1920×1080 and
3440×1440; inspect new arenas at all four camera yaws, every new creature pose
and portrait, ability target/area/movement previews, deployment/reachable/cover
overlays, new decision and advancement panels, maps/objectives and ending/refusal
controls. Verify dark/undisclosed sites withhold images/URLs and revisits preserve
known markers without revealing unvisited destinations. Match backend `kind`,
poses and portrait identities; preserve the locked billboard feet/nudge and
world-XZ overlays. Accessibility snapshots alone cannot inspect an R3F canvas.

G3 permits development consumer checks; it does not close G4. G4 requires every
required consumer, import/runtime assertion, binding/asset and compatibility
check. G5 then requires the earned BM23→botanical full journey, four L5
confirmations, subsequent actual new-tool use, real spending/rests, alternatives,
loss/recovery, true restart and named load, affected legacy evidence and final
root verification on one recorded revision. If a fix changes that revision,
repeat affected acceptance and record the new SHA. Retain BM23 Life Drain X2
pressure/death/escape/recovery findings without retuning exact frozen encounters.

## Read-only asset reuse inventory

Both rich indexes are semantically identical on the worker base. The provenance
inventory checked metadata/file presence and source/public hashes for 61 relevant
entries; it did not decode pixels or inspect a scene. Existing quartet idle,
attack/defend/hit/downed sheets and 3:4 portraits can support the same backend
kinds. Existing oak/birch/pine layered trees, round shrub/thorny hedge/dead scrub
metadata, scenery and prior Blackmarsh town art are reuse candidates only when
a reviewed G1 scene/identity declares them appropriate.

Existing undercastle undead art is not a botanical creature conversion. No
botanical residence/interior or exact new plant-creature asset is accepted by
this inventory. G1 must release each asset's identity, footprint/blocking,
geography, disclosure and consuming scene. BM31a stages source art/metadata;
only BM31b and the integrator update public assets/both shared indexes and
perform final pixel/map/portrait checks. No images were commissioned here.

## Final expectation release and handoff

After independent G0/G1 review, replace pending values with their exact released
revisions, freeze the reward/source/route oracle under the approved BM25d/G2
procedure and retain its hash/history. Keep it withheld from source-only
generation. An oracle-informed agent must never become the source-only generator,
even under a new task name. BM25q authored no botanical oracle or candidate.

BM26a owns migration/resource fixes; feature/spell/world owners own resolvers;
BM31b owns UI/map checks; coordinator owns shared hooks and final gate release.
Defect handoffs include data/candidate/SHA/contract provenance, reproduction,
observed/expected state and scope. Documentation preparation closes only after
coordinator review, local link/anchor/whitespace checks and the exact pushed
commit's passed hosted Verify; future gameplay gates remain open.

References: [BM25q verification](BM25Q_VERIFICATION.md), [BM23 evidence](BM23_PLAYER_JOURNEYS.md),
[BM24 reconciliation](BM24_RECONCILIATION.md), [reward contract](../../equipment-rewards.md),
[parallel gates](PARALLEL_PLAN.md#start-gates), [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
