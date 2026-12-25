# BM13 revision-2 independent source-fidelity review

Recorded 27 September 2026, before reading any other review or evaluation.

## Finding and review boundary

**All five raw candidates preserve the reviewable authored mechanics and revision-2 policy selections. I found no definite material source violation in a reachable authored branch. This is a qualified static source-fidelity finding, not an all-five import-acceptance pass.** Literal one-choice room withdrawal, arbitrary fixed-action living-party eligibility, public-map presentation, exact creature execution, persistence and save migration are not established by these files. Those limits apply even where a generation report correctly discloses them.

The procedure requires all five to pass validation, composition and the retained evaluations as well as source review. None of that execution evidence was supplied to or read by this reviewer. The all-five acceptance gate is therefore **not established by this review**. BM14 art and BM15 registration/normal-player journeys remain separate. No candidate was repaired.

Reviewer identity exposed by this session: **Codex, based on GPT-6**. Exact serving variant/build, reasoning-effort setting, temperature and seed are not exposed. No model override or further agent was used. This was a fresh assigned review context with the bounded assignment and repository instructions, not a claim of a different model family or OS isolation. The filesystem is shared. No primary findings, prior trial, implementation, fixtures, tests, validators, route results or sibling reviews were read.

Read scope, exclusively:

- `docs/adventures/blackmarsh/imports/undercastle-v2/packet/manifest.json`.
- All ten packet-local files listed below.
- `docs/adventures/blackmarsh/undercastle-expectations-v2.json`.
- `docs/adventures/blackmarsh/imports/undercastle-v2/run-01/candidate.yaml` and `generation-report.md`.
- The corresponding two files in `run-02`, `run-03`, `run-04`, and `run-05`.

The ten actual content reads used the prefix `docs/adventures/blackmarsh/imports/undercastle-v2/packet/` followed by:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v3.schema.json`
5. `docs/adventure-candidates-v3.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventure-candidates/authoring-guide-v4.md`
9. `docs/adventures/blackmarsh/opening-extension-surface.json`
10. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V2.md`

No original-path provenance link was followed. In particular, the canonical SRD PDF, opening catalog, opening package, freeze implementation files and the run prompts were not read. Rule values below are compared with the supplied contracts/oracle, not independently re-derived from the PDF. The oracle's `input_sections` still names the older contracts filename; the reviewed authority here is the packet's version-2 contract, as required by the procedure.

PowerShell reads and a read-only, in-memory Python indexer were used. The indexer parsed the candidates' simple serialized mappings/sequences (and JSON-style YAML for run 03), printed indexed structures and structural differences, and imported no repository module. An initial attempt to import PyYAML failed because it was unavailable; the subsequent indexer used the standard library. A console encoding failure was resolved by escaped JSON output. Truncated reads were recovered in smaller reads. These are reading aids, not YAML/schema validators or gameplay simulators. **No validation, test, evaluation, combat, browser journey, git operation or runtime invocation was performed.** The sole written artifact is this review.

## Path notation and source precedence

`R01` through `R05` below mean the respective `run-NN/candidate.yaml` files under the reviewed import directory. Indexes are zero-based raw array indexes. `A[n]` means `actions[n]`; `S[n]` means `scenes[n]`. A five-number vector is in R01, R02, R03, R04, R05 order, never a line number or inferred ID. An entity path in an “all runs” row is the same actual array path in all five unless an exception is stated.

Version-2 contracts override the unchanged manuscript/catalog context. Revision-4 guidance overrides the old first-purchase greeting and grant-on-open patterns. Catalog context and evidence strings do not execute guards. A reference to a typed consumer is distinguished below from proof that the consumer fulfills it.

All five use schema 3/profile `authored-district-v3`, package `blackmarsh_undercastle` version 2, campaign `blackmarsh`, and imported `loc.bm.harbor` entry. Each `sources[0..2]` declares exactly the manifest's three content originals and matching supplied LF digest strings. Source IDs differ in R03/R04, but the paths and digests do not. Hash verification was not run. Each owned identified entity inspected has a source evidence array. Broad section anchors are provenance, not substitutes for the explicit behavior reviewed below.

## Inventory and ownership coverage

| Oracle inventory | Actual indexed declarations in all five, with exceptions |
| --- | --- |
| Campaign/package/entry | Root `campaign`, `id`, `package_version`, `entry`; imported harbor at `extends[0].locations[0]` |
| Castle/undercastle sites | `extends[0].sites[0] = site.bm.castle`; owned `sites[0].id = site.bm.undercastle` |
| Extended harbor/temple | `extends[0].locations[0]` harbor, `[1]` temple, using published site/name references |
| Eight own locations | `locations[0..7]`: gate, dax, stair, ossuary, gallery, study, pens, chapel, respectively |
| Mara | `extends[0].actors[0]`, at imported temple; catalog speaker profile is referenced, not reauthored |
| Ilvaren/Wenna/Sefton | `actors[0]`, `[1]`, `[2]`, at gate/dax/chapel |
| Loyalist 1/2 | R01/R02/R04/R05 `actors[3..4]`; R03 `actors[11..12]` |
| Skeleton 1–4 | R01/R02/R04/R05 `actors[5..8]`; R03 `actors[3..6]` |
| Zombie 1/2 | R01/R02/R04/R05 `actors[9..10]`; R03 `actors[7..8]` |
| Ghoul 1/2 | R01/R02/R04/R05 `actors[11..12]`; R03 `actors[9..10]` |
| Chart/papers quests | `quests[0]` chart; `quests[1]` papers |
| Recommendation/admission facts | `campaign_facts[0]`, `[1]`, boolean declarations |
| Six observations | `facts[0..5]`: stair, ossuary, gallery, study, pens, chapel; each references its reviewed `bmu.observation.*` message |
| Three encounters | `encounters[0]` ossuary, `[1]` pens, `[2]` loyalists |
| Two traps | `traps[0]` statue, `[1]` needle |
| Strongbox/cache | `containers[0]`; `caches[0]` |
| Papers item | `items[0]`; physical source is `item_sources[0] = source.bmu.papers`, a distinct correctly used reference domain |
| Recommendation document | `documents[0]`, owned gate anchor; portable acquisition policy is explicit |
| Recommendation action | `A[0/5/10/0/0]` |
| Potion service/shop | `services[0]`; `shops[0]` |
| Chart/papers rewards | R01–R04 `rewards[0]`, `[1]`; R05 `rewards[3]`, `[4]` |
| Ossuary/pens/loyalist rewards | R01–R04 `rewards[2..4]`; R05 `rewards[0..2]` |

The imports are limited to the published castle site, harbor, temple, Mara and the survey statuses full/partial/refused/abandoned. Imported survey state is read, never transitioned. All authored quest transitions target the district's two quests. No opening entity is redeclared as owned; no ownership write is inferred from catalog prose. The three source declarations and `extends[0].package_version: 1` preserve the intended pin convention, but do not prove that a real opening identity or save was preserved.

The diagram inventory includes both sites even though only one is owned; treating `site.bm.castle` or Mara as “missing” because they are absent from owned arrays would be an evaluator error.

## All eight movement edges

The following array order is identical in all five. Every route has `duration_rounds: 10` and `bidirectional: true`. The supplied schema uses rounds; its 600-round/hour convention supports ten rounds/minute.

| Path | Endpoints | Executable condition |
| --- | --- | --- |
| `routes[0]` | harbor ↔ gate | `always` |
| `routes[1]` | harbor ↔ Dax | `always` |
| `routes[2]` | gate ↔ stair | `campaign_fact fact.bmu.admitted = true`; kind `passage` |
| `routes[3]` | stair ↔ ossuary | `always` |
| `routes[4]` | ossuary ↔ gallery | ossuary resolved |
| `routes[5]` | ossuary ↔ pens | ossuary resolved |
| `routes[6]` | ossuary ↔ chapel | ossuary resolved |
| `routes[7]` | gallery ↔ study | `always`; `traps[0].trigger.route` names this exact route |

For routes 4–6, R02/R04/R05 require ossuary `state: combat`, its only authored resolution. R01/R03 accept combat/departed/peaceful. Their only ossuary completion effect still resolves by combat; no departure/peaceful producer is authored for it. Thus the broader predicates do not create a reachable bypass in these candidates. They are unnecessary accepted states, worth noting rather than misreporting as a new peaceful route.

There is no ninth movement edge, sealed-stair destination or crawlway destination. No automatic arrival action starts an encounter. Admission is never unset by report/abandon, so the return and revisit graph is retained.

## Fixed values and semantic bindings

| Oracle group | Indexed evidence and review |
| --- | --- |
| Currency and entry grant | Rewards/contents/services use typed gp; no entry reward or entry action grants currency. Root entry is harbor. No refill or advancement effect is authored. Existing party currency and no-refill runtime behavior cannot be proven from an absent effect alone. |
| Recommendation prerequisites | `A[0/5/10/0/0].requires` requires survey full or partial AND recommendation false; one fact-setting effect, zero duration, no reward. Refused/abandoned have their own effect-free refusal action. |
| Chart amounts/counts | Full `A[9/11/17/7/8]` requires active chart and exactly six named facts, transitions to full and claims the 60 gp/1,200 party XP variant. Partial `A[10/12/18/8/9]` requires 1–5, confirmation, and claims 20 gp/400 XP. Abandon `A[11/13/19/9/10]` requires zero, confirms, transitions to abandoned, and pays zero. |
| Papers reward/weight | `items[0].weight_lb: 2`, `kind: quest_bundle`, sale value 0. Delivery `A[12/14/20/10/11]` requires active papers and carried source, then consumes source, transitions delivered and claims 25 gp/300 XP together. It has no chart-state prerequisite. |
| Encounter dimensions/start/recovery | `encounters[0..2]`: 15×15, attacking, S, explicit confirmed action, declared dead-actor-only salvage, explicit precombat campaign/party checkpoint policy. No separate kill XP or arrival start. No scenery/cover/elevation data are authored; exact arena policy is a consumer obligation. |
| Ossuary roster/gear | `encounters[0].combatants[0..3]`: exact Skeleton references at (4,3),(6,3),(8,3),(10,3), each shortbow + shortsword. `[4..5]`: Zombie at (5,6),(9,6), no gear. All face S. Reward event gives 300 XP once. |
| Pens roster/gear/noise | `encounters[1].combatants[0..1]`: Ghoul at (5,4),(9,4), S, no gear. 400 XP once. `noise_locations[0] = loc.bmu.study` uses the same encounter, not a second spawn. |
| Loyalist roster/gear | `encounters[2].combatants[0]`: Cultist Fanatic at (7,2), leather + holy_symbol. `[1..2]`: Cultist at (5,4),(9,4), leather + sickle. All S; 500 XP event shared with departure. No Swarm of Rats or silent variant declaration. |
| Exact stat blocks | Every combatant requests `creature.kind: srd` and its source-supplied title. This requests exact profiles; it does not demonstrate Skeleton defenses, Zombie Fortitude, Ghoul attacks/paralysis, Cultist damage, or Fanatic spells/AI. Registry resolution and execution remain unverified. |
| Statue save/damage/reset | `traps[0]`: all living heroes, Dexterity DC 15, 2d10 fire, half damage on success, `rearm`; route trigger applies both directions by the supplied type. No warning without plate tier; warning policy supplies plate-found armed-crossing confirmation. |
| Statue search/disarm | `traps[0].discovery`: eligible living heroes' best repeatable Perception total, light, glyph 10/plate 15. `disarm[0]`: glyph plus slashing/piercing weapon or Thieves' Tools; `disarm[1]`: plate plus exactly one iron spike. Search/deface/wedge actions take 10 rounds, light minimum 10. Equipment eligibility is intrinsic to these typed methods, not absent merely because there is no item predicate in `requires`. |
| Needle save/damage/condition | `traps[1]`: triggering hero, Constitution DC 11, 1d10 poison, half on success, failure-only poisoned for 600 rounds, `inert_after_trigger`. The typed condition definition says failure-only; it is not applied on success. |
| Needle search/disarm | Repeatable best Perception search, light, tier DC 15. Thieves' Tools, Dexterity/Sleight of Hand DC 15, failure `trigger_on_hero`. Search/disarm 10 rounds and light minimum 10. Success message uses direct `trap_status: disarmed`, not `trap_armed: false`. |
| Strongbox lock/force | `containers[0].lock`: Thieves' Tools, Dexterity/Sleight of Hand DC 15. Pick action 10 rounds, not once-only. Force action 100 rounds and light minimum 100; `force.method: no_roll`, pens noise target/warning. No static confirmation or needle-trigger effect is attached to forcing. |
| Optional contents | `containers[0].contents = {gp:40, items:[potion_of_healing]}`; `contents_policy: take_action`; `requires_light: true`. Opening effects do not take contents. Generic collection is explicitly supported by the supplied v3 format; lack of an authored collection action is not an omission. Capacity, atomicity and selected-hero behavior still need the consumer. |
| Cache | `caches[0]`: DC 12, first lit inspection each living member/no retry, chain_shirt/shield/healers_kit, one missing usable item or none frozen on discovery. It is inspected only within first pens chart `A[19/21/25/18/18].resolution.result.effects[1]`. |
| Potions | `services[0]`: one potion_of_healing, price 40 gp, unlimited. `A[2/7/12/2/2]` requires admission, costs zero time and invokes the service. Funds/capacity are service-consumer constraints, not independently expressed arithmetic. |
| Dax price/quality/resale | `shops[0]`: markup_percent 120, ceil_whole_gp, unlimited, quality dax, buys srd_half_cost_floor_whole_gp, buys_scope stock. All 18 stock entries match the contract table, including iron_spikes_10 and torches_5 with reviewed labels. The policy selects prices/quality; the candidate cannot itself prove +1 nonmagical nonstacking weapon/tool behavior, excluded armor bonus or sale rejection. |
| Rest | `locations[2].rest`: existing_srd52_hub_rest, short_rest true, long_rest_gp null. Other owned locations have null/absent rest, defaulting to null under the supplied schema. Opening inn/temple rest is inherited, not reproduced. |
| Defeat | Root `accept_defeat.scope: campaign`, reviewed label and confirmation. All-zero eligibility, recovery ledger/clock/RNG and unchanged other campaigns are consumer requirements. |
| First chart minute | Six chart actions per run have duration 10 and once true plus observation-not-known predicates. No active-chart condition is present in any chart action or its scene. |

The fixed Dax examples are correctly selected by the declared price policies and source stock: longsword 18 gp, salvaged shortsword 5 gp, five torches for 1 gp, ten spikes for 2 gp. They are **derived expectations**, not observed transactions. Quest/equipped/magic/zero-return exclusions and restriction to stock are not demonstrated by executing a sale.

The full-route declarations add 300 + 400 + 500 + 1,200 + 300 = 2,700 party XP. For four equal shares that is 675 each, giving 1,025 from 350 or 1,000 from 325. Full report plus papers is 85 gp; 125 gp additionally assumes the optional 40-gp box collection. No reward field silently includes that optional 40 gp.

## Revision-2 fields: declaration plus use

| Required revision | Actual paths | Result of static inspection |
| --- | --- | --- |
| Package/schema version | Root `package_version:2`, `schema_version:3` | All five correct |
| Portable acquired document | `documents[0].portable:true`, `.available_when` recommendation true | Acquisition does not print document text. Local read actions have typed document navigation, fixed empty result, zero time, no once flag/confirmation. Global reading and persistence are consumer guarantees. |
| Disarm requires light | Deface `A[32/32/28/31/31]`, wedge `A[33/33/29/32/32]`, needle `A[35/35/31/34/34]` | All require active carried light with minimum_rounds 10, matching duration 10; discovered state does not bypass light. |
| Potion intro on first conversation | `S[2/2/5/2/2].greeting`, `flags[0].initial:false` | Scene requires admission only; greeting is not purchase-dependent. Dedicated flag is not read/set elsewhere by authored action logic. Purchase does not duplicate the line. |
| Separate optional box collection | `containers[0].contents_policy:take_action`; pick/force results | No `take_container` in opening actions; contents message only when open. |
| Stock-only resale | `shops[0].buys_scope:stock` | Explicit executable policy, not merely Wenna's dialogue |
| Campaign defeat concession | `accept_defeat.scope:campaign` | Explicit opt-in scope includes opening encounters by the format's stated meaning |
| Repeatable searches | Gallery `A[31/31/27/30/30]`; box `A[34/34/30/33/33]` | Only timed-light action guards; no once/armed/found/open/quest restrictions in actions or containing scenes |
| Post-settlement first chart/cache | Chart actions and scenes in the case table below | No active quest restriction; observation and room/light/encounter rules remain |
| Needle-success selector | Needle disarm action `.resolution.result.messages[0].when` | Direct trap_status disarmed excludes inert failure |
| Lit papers source and paragraph | `item_sources[0].visible_when`; `S[23/21/22/22/23]` | Active light for listing/paragraph; available-source state gates paragraph; pickup separately requires light and active papers |
| Departure message | Departure `A[30/29/9/28/28]`; `locations[7].description.variants[0]` | Only Sefton departure dialogue in result; after_departed remains a location variant |

## All 27 oracle cases

“Expressed” below means that the authored branch and policy request agree with the source, not that the case ran. Paths in five-number vectors refer to the five raw candidates in order. Consumer limits in the final column are not silently counted as proven.

| Case | Indexed raw bindings | Independent assessment |
| --- | --- | --- |
| BM-U01 | `routes[0..2]`; no-letter `S[6/5/8/5/5]`; Dax `shops[0]`, `S[11/11/23/10/11]`; `quests[0].initial` | No-letter text, unavailable chart, closed admitted edge and always-open shop expressed. No arrival fact/XP/gp effect. Buy/sell UI remains external. |
| BM-U02 | Request `A[0/5/10/0/0]`, `S[0/0/3/0/0]`; `documents[0]` | Full survey plus absent fact; once, zero time, one fact effect, Mara acquisition line only. Portable typed document and local rereads expressed; restart/global UI unproved. |
| BM-U03 | Same request and document paths | Partial is explicitly in the same OR-state set, not inferred from prose. Same zero-cost/document behavior. |
| BM-U04 | Refusal `A[1/6/11/1/1]`, `S[1/1/4/1/1]` | Refused/abandoned statuses, repeatable dialogue-only result. No alternate admission producer. |
| BM-U05 | First offer `S[7/6/9/6/6].on_talk`; accept `A[8/10/16/6/7]`; `routes[2]` | First talk unavailable→offered; accept requires offered + recommendation, activates both own quests and admission together. Leave dismisses with no refusal transition. |
| BM-U06 | Accept action `.resolution.result.messages[0..1]` | Living-hero-below-2 selector precedes accepted line; no level gate in acceptance. Root entry_level interpretation remains an ambiguity discussed below. |
| BM-U07 | Stair chart `A[15/17/21/14/14]`; ossuary `S[18/18/0/17/18]`; `locations[3]`, `routes[3..6]` | Stair needs no carried light. Guards visible via source-approved guarded description, no automatic combat, unresolved deeper routes closed. Withdraw only dismisses; physical exit uses route 3. |
| BM-U08 | Attack/resolve `A[21/23/0/20/20]`, `A[22/24/1/22/22]`; `encounters[0]`; ossuary reward | Confirmation, separate combat callback, exact roster/coordinates, 300 XP event and dead-only gear expressed. No respawn producer. Real deployment/stat fidelity/checkpoint execution unproved. |
| BM-U09 | `routes[7]`, `traps[0]` | Ungated crossing and bidirectional resetting trap, all-living targets, DC/damage/half, plate-only warning expressed. Actual firing/save ordering and rollback are consumer obligations. |
| BM-U10 | Search `A[31/31/27/30/30]`; deface `A[32/32/28/31/31]`; gallery chart `A[17/19/23/16/16]`; `traps[0].discovery/disarm[0]` | Repeatable minute search even when disarmed, retained tiers, correct no-roll equipment classes; disarm needs minute light; chart independent of trap. Persisted rolls/optional decisions unproved. |
| BM-U11 | Wedge `A[33/33/29/32/32]`; `traps[0].disarm[1]`, `.warning` | Plate plus one spike intrinsic method; minute/light. Warning only plate-found armed crossing by typed policy. No-spike availability requires consumer enforcement. |
| BM-U12 | Pick `A[36/36/32/35/35]`; `containers[0].lock`, `traps[1]` | Armed lock trap requests trigger on picker before repeatable lock check; DC 11, 1d10, failure poison hour, half-only success. Exact sequencing delegated to supplied PickLock/LockTrigger consumer. |
| BM-U13 | Needle disarm `A[35/35/31/34/34]`; pick action; `containers[0].contents_policy` | Success-disarmed-only copy; failed disarm triggers/inerts by method. Opening only; later atomic 40 gp+potion collection policy. Capacity cannot be assumed tested. |
| BM-U14 | Force `A[37/37/33/36/36]`; `containers[0].force.noise`; `encounters[1].noise_locations[0]` | Noisy force has conditional consumer confirmation, 100 rounds, no needle effect, same pens actors at study. Checkpoint-before-force explicitly required by supplied Noise type. Opening/collection independent. |
| BM-U15 | Same force/contents paths | No authored unconditional confirmation or explicit start encounter; typed noise starts only unresolved pens. Quiet force still 100 rounds and optional contents. |
| BM-U16 | Pens chart `A[19/21/25/18/18]`; chart scene `S[16/16/18/15/16]`; `caches[0]` | Once-only observation commit includes cache inspection, resolved pens, minute light, no chart-state gate. DC12 pool/max-one/no-retry policy explicit. Reload/hero-switch persistence unproved. |
| BM-U17 | Departure `A[30/29/9/28/28]`; `S[20/20/2/19/20]`; `encounters[2]`, `locations[7]` | Unresolved→departed, one shared 500-XP event by encounter resolution; no separate reward/salvage grant. Only departing dialogue result. Correct changed variant and inaccessible future exits. |
| BM-U18 | Attack/resolve `A[27/27/6/26/26]`, `A[28/28/7/29/29]`; `encounters[2]` | Confirmed attack, correct fanatic/cultists, coordinates, event/gear. Exact enemy Command/Hold Person/Spiritual Weapon is requested through exact SRD reference, not independently encoded or demonstrated. |
| BM-U19 | Full report `A[9/11/17/7/8]`; chart reward; `quests[0]`; `routes[2]` | Six observations + active state, full transition and 60/1200; message order settlement→conditional chapel breach→ending. Admission persists. Once/reward policy prevents authored repeat payout. |
| BM-U20 | Partial `A[10/12/18/8/9]`; all chart actions/scenes | Confirmed 1–5 report, 20/400, terminal partial. No full upgrade path from partial. No chart/cache lockout after settlement. |
| BM-U21 | Abandon `A[11/13/19/9/10]`; `quests[0]`, `routes[2]` | Confirmed zero observations, terminal abandoned, zero pay, no papers or admission change. R01 additionally claims zero-valued chart variant; other runs only transition. |
| BM-U22 | Pickup `A[38/30/34/37/37]`; delivery `A[12/14/20/10/11]`; `item_sources[0]`; papers `S[23/21/22/22/23]` | Available source + light + papers active for pickup; carried + active for delivery; no chart dependency. Source consumption/reward/transition explicit. Carried-source visibility is specified by v3 consumer, not a new candidate condition. |
| BM-U23 | All five reward declarations, `containers[0].contents`, root `reward_review` | 2700 XP and 85 gp plus optional 40 gp reconcile; source review records normal advancement. Actual XP split, level-3 availability and no refill/cap change remain engine guarantees. |
| BM-U24 | `services[0]`; buy `A[2/7/12/2/2]`; greeting `S[2/2/5/2/2]`, `flags[0]` | Admission gate, 40 gp rate, one potion per purchase, unlimited. First-conversation greeting independent of purchase/funds. Affordability/capacity/persistence delegated. |
| BM-U25 | `shops[0].stock[0..17]`, price/quality/buys fields; Dax scene/actions | Correct 18-item stock, 120% ceiling, half-base floor, stock-only scope, Dax quality; reviewed explanations. Computed example prices agree. Actual modifiers, exclusion checks and menu behavior unproved. |
| BM-U26 | Root `accept_defeat`; `encounters[0..2].recovery` | Campaign concession selected, reviewed confirm copy. All-zero eligibility and full checkpoint restoration including opening combats are external consumer obligations. Mill/Hollowbeck isolation not inspected. |
| BM-U27 | Root version/schema/entry; `extends[0]`; `sources[0..2]` | Version-2 package/imported harbor/version-1 opening attachment expressed. No migration, replay refusal, source-preserving transaction or old-save compatibility is encoded/proven by those fields. This case cannot receive a complete static pass. |

## Material limits, differences and potential misclassification

### 1. Literal withdrawal remains unexpressed as a single action

Every Withdraw action uses `navigation.kind: dismiss`, zero duration and an empty fixed result. Actual movement is available through the one-minute return route. The catalog describes Withdraw as leaving the room; the supplied navigation union has only dismiss/return_root/document, not travel. A single click that both leaves the conversation and moves the party is therefore **not represented**, in any run.

This is a documented format/presentation gap, not a new instant-teleport rule, and it does not remove the declared physical retreat route. A reviewer must not credit `dismiss` alone as proof of room withdrawal. Conversely, the graph and lack of pursuit mean the candidate has not authored a trapped party or compulsory fight. Normal UI acceptance must decide how this source promise is delivered.

Actual withdrawal paths: R01 A23/A26/A29; R02 A2/A3/A4; R03 A2/A5/A8; R04 A21/A24/A27; R05 A21/A24/A27. R02 uses `requires: always` on these actions but presents them in unresolved encounter scenes; their empty dismissal adds no gameplay effect after resolution.

### 2. Living-party and transaction guarantees are not all candidate predicates

The supplied general condition union has no living-party/capacity/currency predicate. Fixed stair/chapel charting and no-roll forcing cannot independently encode all living-party prerequisites. Typed search/disarm/cache methods do state living/selected-hero behavior; service and loot policies state their consumer behavior. Those are stronger than prose notes, but still not execution evidence.

Stale/cancel rejection, optional resolver decisions, no RNG advance on rejection, uninterrupted light consumption, rewards/quest/item atomicity, pre-force recovery, no respawns/refills, save persistence and actor outcomes remain consumer requirements. The review finds no competing authored effect that contradicts them; it does not infer that they work from omission.

### 3. Exact SRD references are requests, not creature certification

All five use the five source-supplied stat-block names and exact-profile discriminant. There are no locally invented creature statistics or silent variant entries. However, `srd_ref` is a nonempty string in the packet schema; the curated registry and resolvers were excluded from this review. The five named profiles' attacks, vulnerabilities, immunities, Fortitude, paralysis and fanatic spells/AI cannot be certified here.

An evaluator that requires a registry spelling not documented in this packet would expose a format/packet ambiguity; this review cannot decide that spelling by consulting excluded implementation. It is equally incorrect to claim that a valid string establishes full SRD mechanics.

### 4. Entry-level metadata is ambiguous, not an authored admission gate

R01–R04 root `entry_level: 2`; R05 uses 1. All reports disclose their interpretation: intended design level versus lowest admitted level. The schema constrains an integer from 1–4 but supplies no semantic description. All five acceptance actions depend only on recommendation and offered chart; all contain the living-below-2 warning and none assigns a level.

Thus I find no static admission violation in R05 or the other runs. Runtime using entry_level as a minimum gate would contradict the source for R01–R04; runtime treating it as recommended difficulty would make R05 misleading metadata. The packet alone does not settle that consumer meaning. It is not evidence of a level-four campaign cap.

### 5. Broader status predicates and the zero-value reward variant

R01/R03 accept departed/peaceful in ossuary/pens cleared and chart predicates and accept peaceful for chapel charting. Only combat resolves ossuary/pens, and only combat/departed resolves loyalists. These additional predicates are dead alternatives under the authored producers, not actual optional ways past the ossuary. They should not be mistaken for source-supported new encounter resolutions.

R01 A11 claims `reward.bmu.chart` variant `abandoned`, declared at `rewards[0].variants[2]` with gp 0 and XP 0. The other runs do not claim a reward on abandon. The source says nothing paid and terminal abandoned, not an explicit rule about whether a zero-value event is recorded. R01 adds an internal ledger claim but no invented payout or repeat opportunity. I classify the ledger detail as representational variation; a stricter claim-ledger expectation would need to be explicit. Its conditional breach message is unreachable with zero observations in all runs and does not emit an invented breach on abandonment.

### 6. Presentation requests are incomplete and differ

R01/R04 have only one pending site-map request. R02 has that plus eight pending backgrounds. R03/R05 also request three portraits. No asset request supplies pixels or establishes darkness masking. The same rooms, actors and reviewed descriptions are used; the additional requests do not add a location, clue or rule.

R01/R03/R04 `assets[0].visibility` is `revealed_interior`; R02/R05 use `exterior` for the public map. All cite the entrance-only public-map contract in evidence; some include the stair among subjects and others only the site. Neither an evidence anchor nor the subjects list encodes a crop that shows only the entrance. The source's public-versus-discovered map promise is therefore not fully determined by these fields; the revealed-interior choice needs particular attention during presentation integration.

The supplied schema also lacks shop Buy/Sell/Dax-quality label slots, a document title/name slot, a conditional force-label variant to suppress the existing ellipsis when there is no warning, and arbitrary rest-control text slots. The candidates do not invent new text to fill those gaps. Reading/loot API support is explicitly documented, but controls are a separate gate. Missing authored collection actions are not a reason to reject `take_action`.

### 7. Save migration and unchanged external packages are outside the raw proof

The candidates select imported harbor entry, package version 2, opening version 1 and campaign-scope defeat. None contains a versioned-save migration or replay-incompatibility handler. No content in `reward_review` or a generation report supplies one. U27's old-save resume, clear replay refusal and untouched source require external implementation evidence. The supplied format explicitly says no automatic conversion or repinning is implied. Mara profile identity with the real opening and the real opening's pinned hashes likewise cannot be independently confirmed from the extension surface alone.

### 8. Format review is not validator execution

The inspected raw structures use the supplied unions, reference domains, slot kinds and reviewed text references. Fixed action results, navigation restrictions, direct trap-status message selectors, encounter callbacks and scene/action ownership are consistent with the packet on inspection. The first-offer scenes contain paragraphs/actions in addition to their on_talk transition. The dedicated greeting flags are used only by the greeting consumer.

No unknown operation, unsupported item price field, cross-package write, invented player prose, unreadable-papers document, extra movement edge or active-chart gate was found. Absence of those findings is not a schema-validation result. The in-memory reading parser is deliberately not a general YAML implementation; official standalone/composition validation must independently establish validity.

## Prior contract requirements that are actually expressed

The raw representation does express, rather than merely mention:

- Separate chart and papers state machines, terminal report choices and admission persistence.
- All eight movement edges and gates, once-only observation learning, explicit fight confirmations and distinct completion callbacks.
- The same pens encounter attracted into the study, declared precombat-recovery policy, and dead-actor-only gear.
- Exact SRD profile selection and complete authored trap numeric fields/methods, including repeated route fire, failure-only timed poison, repeatable discovery and continuing light.
- Optional strongbox collection, not capacity-dependent grant-on-open.
- Fact-acquired portable recommendation with local typed reading; purchase-independent persisted-greeting policy.
- Source-list light eligibility separately from pickup guards and scene text.
- Stock-only resale and campaign-scope concession.
- Reviewed settlement/departure text selection rather than catalog-context branching.
- Declared reward totals and no authored extra trap/kill/entry reward.

It does not, without consumers, express or establish every detailed engine transaction, all-zero recovery predicate, arbitrary fixed-action living-party eligibility, exact combat resolver behavior, UI controls, precise artwork, save conversion or campaign progression beyond this district. Those are not supplied by source-evidence strings or reports.

## Per-run conclusions and all-five gate

| Run | Static source-fidelity conclusion | Distinct notes |
| --- | --- | --- |
| R01 | Core and revision-2 authored behavior preserved; no definite reachable source-violating branch found | 39 actions/24 scenes; added temple dismissal, zero-valued abandonment claim; broad resolved-state predicates; one pending map only |
| R02 | Same qualified finding | 38 actions/24 scenes; separate carried-papers gate scene; combat-only undead predicates; withdraw actions always eligible but effect-free; exterior public-map request plus backgrounds |
| R03 | Same qualified finding | 38 actions/24 scenes; JSON-style YAML; broad resolved-state predicates; reordered actor arrays; one map/eight backgrounds/three portraits; local document scenes explicitly attach speakers |
| R04 | Same qualified finding | 38 actions/23 scenes; papers delivery offered within active/settled gate scenes; nested pickup conjunction is semantically equivalent; one pending map only; departure action ID differs but behavior matches |
| R05 | Same qualified finding | 38 actions/24 scenes; entry_level 1 interpretation; reward events reordered and encounter variant named neutralized with matching references; exterior public-map request plus backgrounds/portraits |

No run is promoted above the others by an ID spelling, array order, presence of a zero-valued variant, extra pending art, or a generator's claim. All five share the substantive representation limits above. No source violation was discovered that would justify rejecting one candidate's reachable authored mechanics while accepting an equivalent other candidate.

**All-five gate: not certified here.** This review supplies independent static source-fidelity evidence for all five, with explicit unresolved guarantees and format ambiguities. It does not replace the procedure's exact raw-candidate validation/composition/evaluation results, negative-mutation evidence, real-versus-synthetic combat distinction, or later BM14/BM15 acceptance. Reconciliation may compare this recorded review with other findings afterward; it must retain this record and the unmodified raw imports.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

