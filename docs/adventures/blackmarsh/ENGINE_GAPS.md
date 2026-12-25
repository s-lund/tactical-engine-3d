# Gaps exposed by authoring the Lanis survey

BM03 code reconnaissance, 26 September 2026. These are concrete blockers to
the frozen adaptation, not claims that all underlying primitives are absent.
No gameplay code changed in BM03. See [CONTRACTS.md](CONTRACTS.md) for behavior
and [the import expectations](import-expectations.json) for candidate checks.

**BM05b update:** the table below preserves the original audit. The new
[district runtime](BM05B_RUNTIME.md) now consumes independent quests, atomic
rewards, typed actions/checks, light-gated cache discovery, weighted source
ownership, explicit encounter callbacks and backend scene/navigation/document
bindings. It reuses existing resource/equipment/combat primitives without legacy
fixture initialization. All five imports have backend route/combat evidence.
**BM06 update:** the [campaign owner and versioned disk store](BM06_PERSISTENCE.md)
now persist party/state/RNG, both site histories, authored travel, once-only
outcomes and whole precombat recovery. Separate-process restart, stale writers,
storage faults and legacy-save compatibility have backend evidence. Maps and
normal UI/full intended-party journeys remain BM07/BM08; the original acceptance
column is not automatically closed by backend tests.
**BM07 update:** the [separate presentation package](BM07_PRESENTATION.md) now
binds all 19 opening art requests, validates authored anchors/routes/subjects and
projects visited-room/owned-light disclosure without touching saved gameplay.
The shared map consumer accepts explicit images; reviewed maps, scenes and
portraits are inspected through real backend state recordings. Legacy fixed
tables are not reused as Blackmarsh discovery policy. Normal REST/picker controls,
combat presentation and full intended-party journeys remain BM08.

| Requirement and current evidence | Smallest useful next implementation | Owner / acceptance |
| --- | --- | --- |
| Independent survey and supplies settlement. `WorldSession._refresh_quest` in `engine-backend/adventure/world.py` reads `quests[0]` and global quest booleans. | Typed per-quest status and declared terminal transitions. Settlement effects atomically claim stable reward events. Keep supplies active after a partial survey report. | BM05, A; settle in either order, repeat/restart, reject invalid final-state transitions. |
| Correct payout meaning. `_apply_effects` logs all currency as the reeve's silver; initialization supplies non-Mill entry money. `_award`/`EVENT_XP` already offer idempotent awards but have fixture-owned defaults. | Reuse currency/XP ownership and event de-duplication; declare gp, event amount and complete effect transaction in package data. No new money pool or fixed acceptance reward. | BM05/BM06, A; exact route totals and no entry purse, silver text or XP leakage. |
| Importer must reject unsupported operations. `adventure/loader.py:load_ir` resolves text and constructs `AdventureIR`; many executable models use `extra="allow"`. | Define only this slice's typed conditions/effects/checks/outcomes, validate all referenced IDs and semantic prerequisites during package load. Preserve editorial metadata separately. | BM05 before BM04 evaluation, A; malformed actions, deadlocked gates, missing targets and unknown effects fail with paths. |
| Voluntary encounter and lasting peaceful access. `_maybe_start_encounter` uses fixed `_MANUAL_START` IDs; encounter/settlement consumers contain fixture branches. | Declared trigger and noncombat resolution with shared event ID, persistent actor identity and access effect. Reuse normal deployment/combat. | BM05, A; arrival never attacks, agreement keeps gear, victory resolves actual actors, revisit never respawns. |
| Honest creature provenance. `adventure/srd_ref.py` has no Bandit entry. `srd/sheets.py:_BANDIT` is the existing shortsword-only variant; the PDF Bandit carries Scimitar and Light Crossbow. | Validate an explicit variant reference, base SRD provenance and declared equipment differences. Do not add a misleading exact Bandit alias. Existing kind/art may be reused after review. | BM05, A; unresolved base or undeclared mechanical differences fail; gear and rendered weapon agree. |
| Rack shortcut has a specific check, persisted attempt and guaranteed timed alternative. Existing obstacle consumers are partly name-specific; `_travel` already models local time. | Typed actor-selected Intelligence/Investigation check, persisted attempt scope, one/ten-minute costs and clearance effect. Do not implement generic lifting or a new trap system. | BM05, A; failed check/reload/hero switch does not reroll, manual path always works. |
| Store darkness delays visual discovery. `_travel` calls `_perceive_caches()` on room entry; owned lighting and cache persistence already exist. | Gate this authored visual inspection and first cache roll on actual current illumination, not merely arrival. Reuse fuel, eligible-party checks and cache selection. | BM05, A; no light means no hidden-cache roll or supplies reveal; relighting cannot reroll completed attempts. |
| Supplies are carried and delivered; location-owned overflow must persist. Existing equipment mixin includes name-specific quest-item weight fallbacks. | Declare bundle weight/identity and source ownership in typed data; delivery consumes exact carried instance. Reuse pickup/transfer/capacity rather than a quest Boolean pretending to be cargo. | BM05/BM06, A; discovery without pickup cannot pay; overflow/leave/reload cannot erase or duplicate. |
| Return visits share one party and multiple site histories. `_travel_cost` has site edges but `_travel` only switches a location in one world. World snapshots are exploration-only. | Campaign instance owner referencing site states and one portable party; versioned checkpoint/save migration. Reuse shared clock, not parallel per-site elapsed clocks. Audit RNG/checkpoint treatment before claiming reproducible recovery. | BM06, A; travel/return/reload/process restart and defeat restore agree; old saves still load. |
| Dynamic descriptions, confirmations and new maps. Text catalog slots resolve static supported fields; `site_map.py`/`map_discovery.py` use fixed location tables and `SiteMap.tsx` lists four art keys. | Data-owned map references, anchors, reveal rules and explicitly typed text selections. Resolve state in backend. Extend only actual text consumers, never interpret profile/context prose. | BM05/BM07, A/B; rack stays cleared, removed bundle disappears, hidden map remains hidden; HUD and art inspected. |
| BM04 candidates preserve leave/history/read as zero-effect actions and free observation rereads as known-fact scenes; no typed dismissal/root-return/document-view operation exists. Scene composition may repeat the same action/narration reference. | Define explicit presentation consumers for dialogue dismissal, current-root return, document viewing, quest progress and composed-scene deduplication. Preserve backend action eligibility and use stable IDs; do not infer behavior from English labels or mutate quest state to navigate. | BM05b, A; normal UI leave/history/read/revisit behavior, mutually exclusive report options and no duplicate choices. |
| Pending interior maps may group multiple rooms under one `revealed_interior` asset while locations reveal `on_visit`. | Mask individual rooms and respect authored light; the whole image cannot become visible after visiting just one subject. | BM07/BM08, A/B; inspect partially explored lighthouse, including the blocked continuation and dark store. |

## Sequencing refinement

BM05a update, 26 September: [strict authoring candidates](../../adventure-candidates.md)
and semantic loading are delivered with 65 focused tests. Unknown operations,
invalid references, invalid quest transactions, false exact Bandit aliases and
simple prerequisite deadlocks now fail in `load_candidate`; legacy `load_ir`
refuses candidate gameplay. The [frozen procedure](IMPORT_PROCEDURE.md) enables
the subsequent BM04 trials. These declarations do not implement per-quest settlement, lighting,
item ownership, combat callbacks or presentation. Those consumers remain BM05b;
campaign persistence is delivered by BM06 and maps remain BM07. The prerequisite filter is not
a full solvability proof; see [evidence and limits](BM05A_VERIFICATION.md).

BM04 generation needs the BM05 **candidate types and loader validation** first;
it cannot sensibly target a speculative schema. Begin BM05 with that bounded
foundation using the frozen contracts, then run BM04's five independent imports
against it. Complete runtime consumers against the same contract; integration
and persistence follow. This is already allowed by BM04's W1 dependency.

Delivered first implementation packet: typed quest/condition/effect operations,
independent quest statuses, transaction/event identities, and semantic load errors.
Demonstrate the partial-survey/active-supplies case with negative validation tests.
Use an explicitly labelled hand-authored test fixture while building consumers;
do not present it as one of the five independent generated candidates.

The BM03 author and reviewer were the same Codex agent; its frozen expectations
predate candidates. BM04 subsequently completed five fresh-context imports under
[procedure revision 2](imports/v2/RESULTS.md), primary per-case reviews and a
separate fresh-context semantic review. This proves bounded authoring fidelity;
normal UI journeys and runtime behavior remain unproven.

No broader combat engine, merchant simulation, sailing rules, dynamic sun, viz,
faction simulation or higher-level progression is needed for this opening.
Those campaign requirements remain in the plan for their dependent districts;
none is removed or declared solved by this scope choice.

## Undercastle (BM10)

BM10 code reconnaissance, 27 September 2026, for the
[undercastle contracts](UNDERCASTLE_CONTRACTS.md). No code changed. Each row is
a blocker for a required route, with the task that owns it.

| Requirement and current evidence | Smallest useful next implementation | Owner / acceptance |
| --- | --- | --- |
| **BM11 update (delivered):** campaign record schema 2 pins an ordered package set; the explicit `record-v1-to-v2` and `join-district-v1` migrations add a registered district to BM06/BM08 autosaves and manual-save branches without changing the opening's pin; draft contract v2 declares typed extensions and campaign facts, and composition rejects unknown targets and cross-package writes. See [BM11_OWNERSHIP.md](BM11_OWNERSHIP.md). The interpreter consumers for the rows below remain BM12. | — | BM11 complete. |
| **BM12 update (delivered):** every BM12 row below now has a backend consumer behind the frozen candidate contract v2: typed SRD traps with searches/disarms and route/lock triggers, the strongbox with previewed noise and a pre-forcing checkpoint, several encounters with `departed` and noise locations, exact stat blocks and enemy spellcasting (new modules; the frozen sandbox sheets are unchanged), the SRD price table with buy/sell/bundles/Dax quality, temple potions, `party_level_below`, the character-profile check and Accept defeat. See [BM12_CONSUMERS.md](BM12_CONSUMERS.md). UI remains BM14/BM15. | — | BM12 complete. |
| **A second package in one campaign.** `adventure/campaign.py` stores one `package_id` and one package fingerprint per campaign record; resume rejects any mismatch. | An ordered, pinned package set per campaign. Versioned migration adds a newly registered district to existing records and manual saves without rewriting the opening's pin. Refused migrations leave the source untouched. | BM11; old autosaves/manual saves resume, the district joins, restart, corrupt-migration probes. |
| **Cross-package extensions.** A package can only declare its own locations, actions and conditions. | Typed extension of another pinned package's locations: edges from `loc.bm.harbor`, temple actions, and read-only conditions on `quest.bm.survey`. Campaign-owned typed facts (`fact.bm.temple_recommendation`, `fact.bmu.admitted`). | BM11 storage + BM12 interpreter; negative validation for unknown targets and write attempts on another package's state. |
| **Speaker profiles across catalogs.** `text_assets.py` resolves speakers per catalog, so Mara's profile is copied verbatim. | A check that copied profiles with the same ID stay identical across catalogs; alternatively, a shared profile source. | BM12; text check fails on divergence. |
| **Locks and traps in the district runtime.** Only legacy `WorldSession` has W6 locks, flat trap damage and noise (`adventure/equipment.py`, `Container` in `adventure/ir.py`). The candidate schema has none. | Typed traps with SRD save/damage/condition, trigger on an edge or a lock, reset/inert rules, repeatable persisted searches with best-discovery thresholds, and no-roll disarm by carried item class or consumed spike. A lock with Thieves' Tools pick, a forced-open route with previewed noise that can start a declared encounter elsewhere. | BM12, behind a new versioned candidate contract; frozen v1 evidence unchanged. |
| **Several encounters, levels and a noise-started fight.** The opening admits one encounter shape; timed starts are rejected. | Several declared encounters per site; an encounter started from a different location by a declared noise effect, with a precombat checkpoint taken before the triggering commit. | BM12. |
| **Exact creature stat blocks.** `srd/sheets.py` simplifies Skeleton (no shortbow or vulnerability), Zombie (no Undead Fortitude), Ghoul (claw only, no paralysis), Cultist and Cultist Fanatic (no necrotic riders, no spells). Enemy AI does not cast spells. | Complete the five stat blocks from `rules/SRD_CC_v5.2.pdf` Monsters, including damage vulnerability/immunity, Undead Fortitude, Multiattack, the Paralyzed save and enemy use of the existing Command, Hold Person and Spiritual Weapon resolvers. Any gap becomes a declared variant with provenance, never a silent simplification. | BM12 (X1 slice); combat tests per trait; legacy sandbox fights reviewed for changed outcomes. |
| **Shop, prices and Dax quality.** There is no price table; `srd/equipment.py` has names and stats only. There is no buy/sell service or item quality property. | An SRD price table for the stocked and salvage kinds; buy/sell intents with gp rounding, exclusions and capacity; a non-magical `dax` quality property giving +1 to weapon attack rolls and tool checks; bundle items (Iron Spikes ×10, torches ×5). | BM12; purchase/sale atomicity, stale intents, equipped/quest/magic refusals, attack/check bonus tests. |
| **Temple potion service.** There is no paid item service. | A gp-for-item service gated by a campaign fact. | BM12. |
| **Party-level condition.** No condition reads hero level. | A read-only "any living hero below level N" condition for presentation selection. | BM12. |
| **Accept defeat.** The F5 limit: stable heroes at 0 HP wait for natural recovery. | A Blackmarsh campaign combat intent, offered only when no party member has HP above 0, that resolves the fight as a defeat and uses the existing precombat recovery. No death-rule change. | BM12 backend + BM14/BM15 UI; unavailable while any hero has HP above 0; legacy adventures unchanged. |
| **Darkness in arenas.** Arena lighting is not simulated. | None this increment: a declared adaptation, where fights resolve as if lit by carried light. | Retained limit; revisit with W3/W4 lighting. |
| **BM18 update (delivered):** Healing Word, Cure Wounds and Potion of Healing in district exploration, with one round per heal, 1st-level slots, potions from any stash and a sight rule for Healing Word. See [BM18_EXPLORATION_HEALING.md](BM18_EXPLORATION_HEALING.md). | — | BM18 complete. |
| **Prone outside combat (delivered 30 September 2026).** QA: after exploration healing ("Cure Wounds — Dawn heals Ember") or stable recovery, a hero at positive HP stayed Prone and entered the next arena Prone. SRD 5.2 ends Prone only by spending movement (Rules Glossary → Prone, `rules/SRD_CC_v5.2.pdf`). | Declared adaptation chosen by the player: `adventure/resources.py` `stand_outside_combat` stands every conscious hero with Speed above 0 at each committed exploration state (`DistrictSession._transaction`, which covers travel, rests, recovery and BM18 healing; the v3-frozen `district_services.py` is untouched), in `collect_aftermath` and at `arena_copy`. Grappled/Restrained/Unconscious/Paralyzed/Stunned/Petrified heroes stay Prone. No save migration; older saves are normalized lazily. The legacy `WorldSession` uses the same rule. | Delivered; `engine-backend/tests/test_exploration_prone.py`. See [learnings](../../../learnings/2026-09-30-prone-after-recovery.md). |
| **Upcasting (exploration healing delivered — MS-3 SUB-15).** Blackmarsh exploration healing (`Cure Wounds`, `Healing Word`) now exposes explicit paid slot ranks (`1–6`) alongside separate free Magic Initiate casts and potions, with SRD per-level scaling (`2d8`/`2d4` per level) and Disciple of Life (`2 + paid_rank`) in backend (`TKT-61`), API (`TKT-62`), and the `CampaignHUD` healing panel (`TKT-63`, showing free/slot/potion cost badges, remaining slots, disabled reasons, and double-click guard). | None. Combat already accepts a higher slot through its Spell slot picker (`TKT-132` check below). | Exploration healing complete (`TKT-61`..`TKT-63`); verified by unit tests and Playwright. |

### MS-3 update (24 December 2026)

One keyboard-only expedition in the integrated build closes these gaps
([report](../../visual/ms3-integrated/report.json), `scripts/qa_ms3_integrated.py`):

| Gap | State |
| --- | --- |
| Healing from a higher slot outside combat | Closed. A level 2 Cure Wounds spends one level 2 slot and one round. |
| Casting from a higher slot in combat | Closed. A level 2 Magic Missile throws four darts for one level 2 slot. |
| A fight lost to a restart | Closed for parties that switch combat autosaving on. The fight resumes, or rewinds to just before it. Off by default ([contract](../../live-combat-checkpoints.md)). |
| Arena play without a mouse | Closed ([keyboard rules](../../visualizer-invariants.md)). |

**Still open (`TKT-145`):** districts accept only 8 of the 52 level 4–6 exploration spells.
27 of the other 44 cannot be cast in combat either
([list](../../c5-l4-l6-spell-matrix.md#remaining-limitations)).

Arena darkness and the other retained adaptations are unchanged.

## Undercastle level two (BM19)

BM19 code reconnaissance, 30 September 2026, for the
[level-two contracts](UNDERCASTLE_L2_CONTRACTS.md). No code changed. Each row is a
blocker for a required route, owned by BM20 unless stated. Earlier contract
versions and their validators stay byte-identical; BM20 adds a new versioned
candidate contract (v5) where v4 cannot express a row.

| Requirement and current evidence | Smallest useful next implementation | Owner / acceptance |
| --- | --- | --- |
| **Hit Point maximum reduction.** Nothing lowers `hp_max` except advancement (`srd/advancement_stats.py` adds `hp_delta`); a Long Rest sets `hp = hp_max` (`adventure/resources.py`). A drain written straight into `hp_max` would be lost or double-counted at the next level-up or rest. | Store the reduction as its own persistent party resource beside the base maximum. The effective maximum = base − reduction. Healing caps at the effective maximum; a Long Rest clears the reduction (Resting → Long Rest); an effective maximum of 0 kills (Playing the Game → Hit Point Maximum of 0). Advancement raises the base only. | BM20; combat, exploration healing, Short Rest, save/load, restart, Long Rest, level-up while drained, death at 0. |
| **Exact Specter.** `srd/sheets.py` `_SPECTER` is the simplified sandbox sheet (Life Drain as plain 2d6 Necrotic); `srd/monsters.py` `BLOCKS` has Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic only. | Add the exact block (contracts, Encounters): resistances, immunities, Incorporeal Movement through creatures as Difficult Terrain, Life Drain with the maximum reduction, Fly 50 ft. used as ground movement (declared adaptation). The frozen sandbox sheet stays unchanged. | BM20; per-trait combat tests; Hollowbeck's sandbox specter unchanged. |
| **Exact Wight.** Not in `srd/monsters.py`, `adventure/srd_ref.py` or the unit kind unions. Enemy AI has no mixed melee/ranged Multiattack or save-based attack replacement. | Exact block: Multiattack (two of Necrotic Sword/Necrotic Bow, one replaceable by Life Drain, DC 13 Con), Necrotic resistance, Poison/Exhaustion/Poisoned immunity, studded leather gear. Declared adaptation: no zombie rising. Kind `wight` with idle fallback until BM19a art. | BM20 + BM19a art; combat tests; salvage yields only studded leather. |
| **Poisoned Darts.** The v2 trap registry allows only `Fire-Casting Statue` and `Poisoned Needle` (`candidate_v2.Trap.srd_trap`); `on_success` allows only `half_damage`; `reset` is `rearm` or `inert_after_trigger`; `DamageRoll` has a fixed dice count; disarm methods need a carried item class, a consumed item or a tool check. | Registry entry for Poisoned Darts with: `on_success: no_damage`; a rolled attack count (1d3 darts × 1d6 each, rolled once per firing); `reset: rearm_until` with a persistent firing count (3, then inert); a no-item, no-roll disarm with its own duration (plug, 10 minutes). The v3 `trap_status: inert` selector can pick `bmu2.darts.empty`. | BM20, contract v5; route_ends access reused from v4. |
| **Reading another package's observation.** Level-two's offer needs `observation.bmu.chapel`, a flag of `@3`. `candidate_v2.Extension` imports sites, locations, actors, quests and campaign facts, not flags. | A read-only flag import, proved against the pinned package like other imports. | BM20; composition rejects unknown or written imported flags. |
| **Description override on an imported location.** Level one's chapel texts say the ward-stone is unbroken. Extensions may add routes, actions, scenes and services to an imported location, not change its description. | A typed description variant that an extending package attaches to an imported location, selected only by the extender's own state (`fact.bmu2.admitted`) and taking precedence over the owner's variants. Presentation needs the matching scene art variant (BM22). | BM20 backend + BM22 art; composition refuses a variant conditioned on the owner's state. |
| **District extending a district.** `composition._check_extension` accepts any earlier pinned package, and BM17 runs upgrades before joins, but no package has extended a district. | Tests only, unless they fail: composition order, join after an @2 → @3 upgrade, refusal while still on @2, and manual saves across the three packages. | BM20. |
| **Conditional rest.** `candidate.Rest` is unconditional per location (`short_rest`, `long_rest_gp`). | A rest availability condition (here: `encounter.bmu2.hall` resolved). | BM20. |
| **Delivery request started on pickup.** Level one's papers request started at admission. | Either a quest transition in the pickup action's effects (check whether v4 already allows it) or a typed on-pickup activation. The journal must not list the request earlier. | BM20. |
| **Accept defeat scope.** `@3` declares `scope: campaign` (v3). Whether that covers encounters of a package joined after it is untested. | Test it; if not covered, the level-two package declares its own scope. | BM20. |
| **Specter attack needs light.** Level one's attacks are unconditional. | Reuse the `carried_light` condition on the attack action; verify the backend rechecks it. | BM20/BM21. |
| **Upcasting** (exploration healing delivered in MS-3 `TKT-61`..`TKT-63`). | Not required for BM19. Combat upcasting works too (`TKT-132`). | Exploration and combat done. |

Retained adaptations: arena darkness, water and objects are not simulated
(fights resolve as if lit by carried light on a flat, empty 15×15 grid).

### BM20 delivery (1 October 2026)

Every BM19 row above is delivered under candidate contract v5
([format](../../adventure-candidates-v5.md), [delivery](BM20_CONSUMERS.md)),
except combat upcasting, which stayed open then and is now confirmed (see the MS-3 update). Earlier contracts, validators and the
frozen composition file are byte-identical.

| BM19 row | Delivery |
| --- | --- |
| Hit Point maximum reduction | `srd/drain.py`: `hp_max` is the current maximum and `hp_max_reduction` records the difference on units and character records; a Long Rest restores it; a maximum of 0 kills. Record schema 4 (`record-v3-to-v4`) and manual-save digest version 4. |
| Exact Specter | `srd/monsters_v5.py`; Incorporeal Movement in `GameSession._move_layers`; Life Drain lowers the maximum by the damage taken. The sandbox/Hollowbeck specter is unchanged. |
| Exact Wight | Same module: Multiattack (Necrotic Sword then Life Drain in reach, otherwise two Necrotic Bow attacks), DC 13 Constitution Life Drain, printed Initiative +4, studded leather salvage. Kind `wight` (idle fallback until BM19a art). |
| Poisoned Darts | v5 registry entry with a rolled dart count, no damage on a success, `rearm_until` (3) with an exhausted message and a no-item disarm. |
| Reading another package's observation | The observations are **facts**, not flags (the row above says flag): v5 `extends[].facts`, proved at composition; writes refused. |
| Description override | v5 `imported_descriptions`, own-state conditions only; `DistrictSession.description`. Art remains BM22. |
| District extending a district | Proved: composition order, refusal on @2, join after the @2 → @3 upgrade through Resume, manual saves across three pins. |
| Conditional rest | v5 `rest.requires`; `DistrictSession.rest_profile`. |
| Delivery request on pickup | Expressible in v4: two take actions (first pickup transitions the request; a later pickup does not). |
| Accept defeat scope | `@3`'s campaign-scope concession covers level-two encounters; level two declares none (two campaign scopes are refused). |
| Specter attack needs light | The fixture's attack requires carried light; the backend rechecks it. |

Found during BM20 and fixed there:

- **Imported location in a third package's site.** The castle gate is `@3`'s
  location in the opening's site; the frozen per-extension rule could not
  import it. v5 accepts a site the dependency itself imports, proved at
  composition.
- **Ghoul Claw status crashed the combat view** (BM12, latent): a Paralyzed
  hero's `block_claw` status has no spell catalog entry. Fixed in
  `srd/effects.py` ([learning](../../../learnings/2026-10-01-stat-block-status-view.md)).

Balance finding for BM21/BM23 (not a defect): Life Drain is very lethal under
the rules. A hero whose current Hit Points equal their reduced maximum dies,
rather than falls unconscious, when a Life Drain hit drops them (Hit Point
Maximum of 0). With the naive test driver, most won binding-room fights lost one
or two heroes. BM19's "Low" rating for the binding room needs revisiting.

Rules evidence: SRD 5.2 Playing the Game → Ability Checks; Equipment → Weapons;
Monsters → Bandits, `rules/SRD_CC_v5.2.pdf`. Existing bandit loadout differences
are retained as declared adaptations rather than represented as exact conversion.
See [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
