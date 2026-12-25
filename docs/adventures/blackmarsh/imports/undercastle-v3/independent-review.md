# BM13 revision 3 — independent source-fidelity review

Recorded 27 September 2026, before reading any primary review or execution evidence.

## Scope and conclusion

All five raw candidates preserve the bounded authoring contract in the supplied packet, subject to the explicit representation and consumer limitations below. I found no material invented mechanical outcome, forbidden lore inference, missing oracle entity, altered movement edge, wrong reward amount, or omitted revision-2 policy in the inspected raw declarations. This is a **source-review pass for each of five candidates**, not a validator pass, backend execution pass, complete-solvability claim or player-journey acceptance. The all-five authoring/backend gate cannot be certified by this review alone: its unchanged validation, composition, route, supplemental, revision and mutation evidence must independently pass for all five raw files. A source-review pass must not replace that evidence.

The exposed reviewer identity is Codex based on GPT-6. Exact serving identifier, snapshot, reasoning setting, temperature, seed and service tier are not exposed here. No model override was selected. This is an independent fresh review context with primary findings and execution results withheld; it is not evidence of independence across model families. Shared filesystem access is not OS isolation.

Read scope was limited to:

- `packet/manifest.json` and its eleven packet files listed below;
- `../../undercastle-expectations-v2.json` (repository path `docs/adventures/blackmarsh/undercastle-expectations-v2.json`);
- `run-01/candidate.yaml` and `run-01/generation-report.md`, through the corresponding two files in `run-05`.

All relative candidate paths in this report are beneath `docs/adventures/blackmarsh/imports/undercastle-v3/`. Indexed paths are zero-based paths into the actual raw candidate. References to named source sections mean the packet copy, never an original provenance link.

The packet inputs read were `packet/docs/adventures/blackmarsh/UNDERCASTLE.md`, `packet/docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`, `packet/content/text/blackmarsh_undercastle.yaml`, `packet/docs/adventure-candidates/v3.schema.json`, `packet/docs/adventure-candidates-v3.md`, the four `packet/docs/adventure-candidates/authoring-guide-v2.md` through `authoring-guide-v5.md`, `packet/docs/adventures/blackmarsh/opening-extension-surface.json`, and `packet/docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V3.md`.

No implementation, tests, fixtures, earlier trials, sibling review, primary evaluation, validation output or route output was read. No provenance links were followed. No validator, test suite, game server or browser was invoked. Read-only indexing parsed only allowed YAML/JSON files, printed complete behavior-bearing objects and grouped evidence anchors; it did not execute adventure semantics or a schema validator. Large truncated displays were followed by bounded reads of their missing spans. Runtime assistance: the supplied bundled Python lacked PyYAML; the supplied repository venv launcher could not start its base executable. Bundled Python with `-I` and the explicitly supplied venv `Lib/site-packages` path loaded PyYAML for indexing only. No repository module was imported. Only this report was written; raw candidates were not repaired.

## What the raw representation establishes

Revision-2 contracts override older manuscript/catalog context, and guides 4–5 override older guide patterns. The declarations use schema 3, `authored-district-v3`, campaign `blackmarsh`, package `blackmarsh_undercastle` version 2, imported harbor entry, four-person intended party and advisory entry level 2. All import only published opening attach/read surfaces and declare exactly the three required content source paths and manifest digests. No action writes the imported survey or repins the opening to a new version.

The complete action results, prerequisites, scene prerequisites, talk transitions, message order and callbacks were inspected. In particular, matching IDs alone was not treated as proof:

- Only a full/partial survey plus a false recommendation fact can acquire the recommendation. Acquisition sets that fact at zero time and emits only Mara's recommendation dialogue. `documents[0]` is portable and fact-gated; both local reads use document navigation with empty results. There is no inventory letter or cipher-papers document.
- Admission requires the recommendation and an offered commission. It activates both own quests and sets admission. The novice predicate is solely on the first result message, before accepted copy, not on admission. First-talk transitions create the offer without permanent refusal.
- Each chart action checks its own uncharted observation, required encounter resolution and dark-room light, costs ten rounds and learns exactly its room fact. Neither it nor its scene imposes active-chart status. Pens adds the single cache inspection. Thus partial/abandoned chart settlement does not author a block on later first charting or cache access.
- Attack actions contain only their start effect, a reviewed confirmation, and unresolved guard. Matching engine callbacks have `combat_resolved` ownership and resolve their own encounter with `method: combat`; callbacks are absent from player scene lists. The departure action resolves only the loyalists as `departed`, uses the same encounter reward, and emits only departure dialogue. No separate duplicate encounter XP is authored.
- Searches have light-only timing prerequisites, repeatability, persisted best-discovery policy and ordered discovery messages. They have no armed, undiscovered, closed-box or active-quest requirement. Deface, wedge and needle disarm each require ten rounds of carried light, plus armed/found state; intrinsic method declarations supply item/tool rules. Needle success text tests `trap_status: disarmed`, excluding triggered/inert failure.
- Box open actions have no loot-taking effect or capacity predicate. `take_action` explicitly preserves optional collection under the v3 format's ordinary `collect_container` consumer. Papers' available-source list, found paragraph and pickup require light, while carried visibility belongs to the published native source policy.
- Full, partial and abandoned report guards count the same six facts as 6, 1–5 and 0, respectively, and require active status. Terminal states have no reopening producer. Ordered messages are settlement, conditional chapel breach, ending. Papers consumption, independent transition and reward share one result and have no chart guard.

All identified top-level content entities carry evidence referencing a declared source. Some anchors are broad section descriptions rather than exact quotations; this is less precise provenance, not invented executable content. Nested method/tier/variant IDs have no schema evidence slot. Source and text references were inspected against their declared domains and the supplied catalog kinds/speakers. No unsupported general condition/effect, copied player prose, label-as-scene paragraph, or nested `trap_status` prerequisite was found. Both traps in every raw have their own nonempty, source-consistent adaptation. These are manual schema/guide observations, not certification of hidden semantic validators or registry lookups.

## Per-run differences and unresolved boundaries

| Run | Source-fidelity assessment | Distinctive raw representation |
| --- | --- | --- |
| 01 | Pass within the bounded authoring scope | 38 actions, 30 scenes; separate device scenes and independent papers-delivery scene. Recommendation's fact guard supplies once-only eligibility even without `once: true`. First-offer scene lists Leave only, followed by an offered-state scene with Accept. |
| 02 | Pass within the bounded authoring scope | 38 actions, 23 scenes; undead gates use resolved `combat` specifically; device scenes share light eligibility but action guards retain individual requirements. No abandonment reward claim. |
| 03 | Pass within the bounded authoring scope | 41 actions, 23 scenes; additional harmless dismiss controls for stair/gallery/study; stair dismiss is not listed in a scene. First-offer scene lists Leave only. Reward policy uses the schema's once-per-campaign default. |
| 04 | Pass within the bounded authoring scope | 38 actions, 23 scenes; abandonment claims the chart event's terminal zero-gp/zero-XP variant. Twelve pending art requests, including a site-map request marked `exterior`; map masking is not encoded. Chart scenes are always eligible but contain correctly guarded chart actions. |
| 05 | Pass within the bounded authoring scope | 39 actions, 25 scenes; explicit player/default flags, independent papers-delivery scene and a free temple dismiss scene. No abandonment payout or reward claim. |

The following are material limits on a broader claim, not concealed source violations:

1. **Physical withdrawal is not the dismiss action.** Every raw's Withdraw only dismisses a menu with an empty result and zero time. The eight bidirectional routes allow physical retreat with the required minute. Guide 5 and this trial procedure explicitly separate these. Literal single-click retreat is not expressed and remains presentation work. No candidate invents instantaneous movement. The same applies to Leave/Descend menu integration: the gate's descent is a route, not an action effect.
2. **First conversation selection needs a consumer.** Runs 01 and 03's first-offer scenes contain only Leave; their `on_talk` makes the quest offered, and separate offered scenes contain Accept. Whether Accept appears immediately on that conversation depends on post-transition scene recomputation. Runs 02/04/05 also list Accept in the first scene, but its action guard still requires offered. The packet does not completely specify scene rendering order. This is not evidence that admission is mechanically impossible; it is not proof of the intended first-talk UI either.
3. **Living-party eligibility is not an authored general predicate.** The schema's condition union has no such predicate. Timed dark actions explicitly request continuing light; trap searches, disarm methods and cache policies name living eligibility. Stair/chapel charting and generic force/action eligibility still rely on native consumers. No raw independently proves refusal when all heroes are down. Likewise payment, selected-hero capacity, item/tool possession, optional resolver decisions, light consumption and rollback must be enforced by primitives.
4. **Exact monster references do not implement traits or AI.** Each raw requests the five exact SRD blocks and correct gear/placement. None proves Skeleton defenses/Shortbow, Zombie Fortitude, Ghoul multiattack/paralysis, Cultist damage, or the Fanatic's spells, daily limits and Bonus Action spell use. The PDF and registry are outside this review's permitted scope. Recovery tokens and noise declarations request checkpoints, but do not prove clock/RNG/reward-ledger restoration or timing before a force commit.
5. **Generic systems are declared, not demonstrated.** Stock-only resale, Dax quality, container collection, campaign-scoped defeat and the portable document have explicit policies. Backend use of those policies, insufficient-resource rejection, persistence after restart, actor salvage ownership and optional-decision flow remain untested here. No entry refill, no respawn and advancement beyond the intended entry level cannot be inferred from metadata prose alone. The raws add no refill, respawn, countdown, level assignment or campaign cap operation.
6. **Art and player controls remain pending.** No raw supplies an entrance-stair-only public map mask, final dark-room pictures, rendering geometry, registration, normal journey or desktop layout. Run 04's `assets[0].visibility: exterior` is distinct from the other four's `revealed_interior`; neither value specifies the required entrance-only public map. The request's evidence says entrance stair only, but evidence text is not a masking algorithm. Treat that as a visual-integration obligation, not evidence of either a leaked map or a working public map. Generic Buy/Sell, quality label, rest, global document and container/cache loot controls also need consumers; the format has no dedicated authored binding for many such labels.
7. **The force label has a known static-copy mismatch.** All five reference the reviewed `bmu.choice.force_box` with an ellipsis. Its catalog context requests an ellipsis only if noise confirmation follows. The action correctly has no unconditional confirmation; typed noise supplies conditional warning. There is no conditional-label field or reviewed alternate label in the supplied format. The quiet path's label presentation is therefore unresolved, not a reason to invent a confirmation or replacement prose.
8. **Save migration remains wholly external.** Package version 2 plus opening version 1 imports express ownership and joining intent. They do not express a migration from old saves, incompatible replay refusal or untouched-source recovery. BM-U27 is only partially representable here. The supplied v3 format itself disclaims automatic conversion/repinning.
9. **Imported Mara profile equality cannot be independently rechecked.** The packet contains her undercastle speaker profile and the published opening actor attach point, not the original opening catalog. The raws reuse that imported actor without editing either catalog; actual profile identity against the owner remains composition evidence.

No material unsupported or invented *gameplay* behavior was found beyond these incomplete guarantees. In runs 01/03/04/05, generic resolved predicates include `peaceful`/`departed` for undead even though no action produces those outcomes. They add no playable peaceful-undead path; run 02's narrower `combat` predicates express the same reachable source behavior. Similarly, the impossible chapel-breach selector on zero-observation abandonment cannot emit in a source-valid state. Neither is a new reward or lore producer.

## Evaluator and format distinctions

The source requires dark disarming to reject unchanged; it does not require an error string containing `light`. Action-level light rejection before the primitive is a valid expression. Run 04's abandoned variant (`rewards[0].variants[2]`) awards zero gp and XP and closes the same terminal event; the other runs make no claim. Both express “nothing paid” under guide 5. A different reward-ledger shape alone is not a source-fidelity failure.

Guide 5 accidentally names “Fire-Breathing Statue” while the schema enum, manuscript and contracts consistently name **Fire-Casting Statue**. All five use the latter exact allowed name. I do not treat this guide typo as permission for a different trap or as a candidate failure. The `Container` schema description still speaks of a `take_container` effect; the supplied v3 format and guide 4 explicitly provide ordinary `collect_container` for `take_action`. The candidates follow that newer express clarification without inventing an action label.

Source contract broad language that rejected/repeated intents change nothing must be read alongside explicitly repeatable paid searches/pick attempts and zero-effect rereads. Successful repeated searches deliberately consume their normal time/RNG; duplicate once-only facts, settlements and loot remain protected. This review does not substitute a stricter blanket no-RNG-on-repeat interpretation.

## Oracle inventory: actual declaration paths

Each column addresses that run's raw `candidate.yaml`. Entity rows below index declarations, not incidental references. The behavioral review above and case map below supply the guard/effect evidence that an inventory match alone cannot provide.

| Oracle entity | 01 | 02 | 03 | 04 | 05 |
| --- | --- | --- | --- | --- | --- |
| campaign = `blackmarsh` | `campaign` | `campaign` | `campaign` | `campaign` | `campaign` |
| package = `blackmarsh_undercastle` | `id` | `id` | `id` | `id` | `id` |
| entry = `loc.bm.harbor` | `entry` | `entry` | `entry` | `entry` | `entry` |
| `site.bm.castle` | `extends[0].sites[0]` | `extends[0].sites[0]` | `extends[0].sites[0]` | `extends[0].sites[0]` | `extends[0].sites[0]` |
| `site.bm.undercastle` | `sites[0]` | `sites[0]` | `sites[0]` | `sites[0]` | `sites[0]` |
| `loc.bmu.gate` | `locations[0]` | `locations[0]` | `locations[0]` | `locations[0]` | `locations[0]` |
| `loc.bmu.dax` | `locations[1]` | `locations[1]` | `locations[1]` | `locations[1]` | `locations[1]` |
| `loc.bmu.stair` | `locations[2]` | `locations[2]` | `locations[2]` | `locations[2]` | `locations[2]` |
| `loc.bmu.ossuary` | `locations[3]` | `locations[3]` | `locations[3]` | `locations[3]` | `locations[3]` |
| `loc.bmu.gallery` | `locations[4]` | `locations[4]` | `locations[4]` | `locations[4]` | `locations[4]` |
| `loc.bmu.study` | `locations[5]` | `locations[5]` | `locations[5]` | `locations[5]` | `locations[5]` |
| `loc.bmu.pens` | `locations[6]` | `locations[6]` | `locations[6]` | `locations[6]` | `locations[6]` |
| `loc.bmu.chapel` | `locations[7]` | `locations[7]` | `locations[7]` | `locations[7]` | `locations[7]` |
| `loc.bm.harbor` | `extends[0].locations[0]` | `extends[0].locations[0]` | `extends[0].locations[0]` | `extends[0].locations[0]` | `extends[0].locations[0]` |
| `loc.bm.temple` | `extends[0].locations[1]` | `extends[0].locations[1]` | `extends[0].locations[1]` | `extends[0].locations[1]` | `extends[0].locations[1]` |
| `actor.bm.mara` | `extends[0].actors[0]` | `extends[0].actors[0]` | `extends[0].actors[0]` | `extends[0].actors[0]` | `extends[0].actors[0]` |
| `actor.bmu.ilvaren` | `actors[0]` | `actors[0]` | `actors[0]` | `actors[0]` | `actors[0]` |
| `actor.bmu.wenna` | `actors[1]` | `actors[1]` | `actors[1]` | `actors[1]` | `actors[1]` |
| `actor.bmu.sefton` | `actors[2]` | `actors[2]` | `actors[2]` | `actors[2]` | `actors[2]` |
| `actor.bmu.loyalist_1` | `actors[3]` | `actors[3]` | `actors[11]` | `actors[3]` | `actors[3]` |
| `actor.bmu.loyalist_2` | `actors[4]` | `actors[4]` | `actors[12]` | `actors[4]` | `actors[4]` |
| `actor.bmu.skeleton_1` | `actors[5]` | `actors[5]` | `actors[3]` | `actors[5]` | `actors[5]` |
| `actor.bmu.skeleton_2` | `actors[6]` | `actors[6]` | `actors[4]` | `actors[6]` | `actors[6]` |
| `actor.bmu.skeleton_3` | `actors[7]` | `actors[7]` | `actors[5]` | `actors[7]` | `actors[7]` |
| `actor.bmu.skeleton_4` | `actors[8]` | `actors[8]` | `actors[6]` | `actors[8]` | `actors[8]` |
| `actor.bmu.zombie_1` | `actors[9]` | `actors[9]` | `actors[7]` | `actors[9]` | `actors[9]` |
| `actor.bmu.zombie_2` | `actors[10]` | `actors[10]` | `actors[8]` | `actors[10]` | `actors[10]` |
| `actor.bmu.ghoul_1` | `actors[11]` | `actors[11]` | `actors[9]` | `actors[11]` | `actors[11]` |
| `actor.bmu.ghoul_2` | `actors[12]` | `actors[12]` | `actors[10]` | `actors[12]` | `actors[12]` |
| `quest.bmu.chart` | `quests[0]` | `quests[0]` | `quests[0]` | `quests[0]` | `quests[0]` |
| `quest.bmu.papers` | `quests[1]` | `quests[1]` | `quests[1]` | `quests[1]` | `quests[1]` |
| `fact.bm.temple_recommendation` | `campaign_facts[0]` | `campaign_facts[0]` | `campaign_facts[0]` | `campaign_facts[0]` | `campaign_facts[0]` |
| `fact.bmu.admitted` | `campaign_facts[1]` | `campaign_facts[1]` | `campaign_facts[1]` | `campaign_facts[1]` | `campaign_facts[1]` |
| `observation.bmu.stair` | `facts[0]` | `facts[0]` | `facts[0]` | `facts[0]` | `facts[0]` |
| `observation.bmu.ossuary` | `facts[1]` | `facts[1]` | `facts[1]` | `facts[1]` | `facts[1]` |
| `observation.bmu.gallery` | `facts[2]` | `facts[2]` | `facts[2]` | `facts[2]` | `facts[2]` |
| `observation.bmu.study` | `facts[3]` | `facts[3]` | `facts[3]` | `facts[3]` | `facts[3]` |
| `observation.bmu.pens` | `facts[4]` | `facts[4]` | `facts[4]` | `facts[4]` | `facts[4]` |
| `observation.bmu.chapel` | `facts[5]` | `facts[5]` | `facts[5]` | `facts[5]` | `facts[5]` |
| `encounter.bmu.ossuary` | `encounters[0]` | `encounters[0]` | `encounters[0]` | `encounters[0]` | `encounters[0]` |
| `encounter.bmu.pens` | `encounters[1]` | `encounters[1]` | `encounters[1]` | `encounters[1]` | `encounters[1]` |
| `encounter.bmu.loyalists` | `encounters[2]` | `encounters[2]` | `encounters[2]` | `encounters[2]` | `encounters[2]` |
| `trap.bmu.statue` | `traps[0]` | `traps[0]` | `traps[0]` | `traps[0]` | `traps[0]` |
| `trap.bmu.needle` | `traps[1]` | `traps[1]` | `traps[1]` | `traps[1]` | `traps[1]` |
| `container.bmu.strongbox` | `containers[0]` | `containers[0]` | `containers[0]` | `containers[0]` | `containers[0]` |
| `cache.bmu.pens` | `caches[0]` | `caches[0]` | `caches[0]` | `caches[0]` | `caches[0]` |
| `item.bmu.papers` | `items[0]` | `items[0]` | `items[0]` | `items[0]` | `items[0]` |
| `document.bmu.recommendation` | `documents[0]` | `documents[0]` | `documents[0]` | `documents[0]` | `documents[0]` |
| `action.bmu.request_recommendation` | `actions[0]` | `actions[0]` | `actions[8]` | `actions[0]` | `actions[0]` |
| `service.bmu.potions` | `services[0]` | `services[0]` | `services[0]` | `services[0]` | `services[0]` |
| `shop.bmu.dax` | `shops[0]` | `shops[0]` | `shops[0]` | `shops[0]` | `shops[0]` |
| `reward.bmu.chart` | `rewards[0]` | `rewards[0]` | `rewards[0]` | `rewards[0]` | `rewards[0]` |
| `reward.bmu.papers` | `rewards[1]` | `rewards[1]` | `rewards[1]` | `rewards[1]` | `rewards[1]` |
| `reward.bmu.ossuary` | `rewards[2]` | `rewards[2]` | `rewards[2]` | `rewards[2]` | `rewards[2]` |
| `reward.bmu.pens` | `rewards[3]` | `rewards[3]` | `rewards[3]` | `rewards[3]` | `rewards[3]` |
| `reward.bmu.loyalists` | `rewards[4]` | `rewards[4]` | `rewards[4]` | `rewards[4]` | `rewards[4]` |

## Eight edges

All five use the same route order and exactly these eight edges, all `bidirectional: true` and `duration_rounds: 10`. No route targets the sealed stair or crawlway. The gate/stair route alone is a cross-site `passage`; others are `local`.

| Path in every run | Endpoints | Actual gate / trigger evidence |
| --- | --- | --- |
| `routes[0]` | `loc.bm.harbor` ↔ `loc.bmu.gate` | always |
| `routes[1]` | `loc.bm.harbor` ↔ `loc.bmu.dax` | always |
| `routes[2]` | `loc.bmu.gate` ↔ `loc.bmu.stair` | campaign_fact fact.bmu.admitted = true |
| `routes[3]` | `loc.bmu.stair` ↔ `loc.bmu.ossuary` | always |
| `routes[4]` | `loc.bmu.ossuary` ↔ `loc.bmu.gallery` | ossuary resolved |
| `routes[5]` | `loc.bmu.ossuary` ↔ `loc.bmu.pens` | ossuary resolved |
| `routes[6]` | `loc.bmu.ossuary` ↔ `loc.bmu.chapel` | ossuary resolved |
| `routes[7]` | `loc.bmu.gallery` ↔ `loc.bmu.study` | always; traps[0].trigger.kind = route, trigger.route = route.bmu.gallery_study |

For routes[4–6], run 02 uses `requires.state: combat`; the other four use `requires.op: any` with combat/departed/peaceful. Only combat resolution is authored for the ossuary, so the extra unreachable statuses do not open an alternative route. Trap route semantics explicitly cover both directions while armed; the route itself adds no light/disarm gate.


## Fixed values and revision-2 fields

These indices are common to all five raws unless stated otherwise. Fixed values are represented directly or by the specified typed primitive; delegation is called out explicitly.

| Oracle requirement | Actual indexed evidence and assessment |
| --- | --- |
| gp currency; zero entry grant | `rewards[0..4].variants[].gp`, `containers[0].contents.gp`, `services[0].price_gp` express gp amounts. No entry-grant effect exists. Currency ownership and entry resource preservation are native guarantees, not independent fields. |
| Recommendation full/partial only | Request action and scene both require imported survey full/partial and false recommendation fact; exact per-run indices follow below. No other fact producer. |
| Full / partial / abandoned chart | `rewards[0].variants[0]`: 60 gp/1200 XP/full; `[1]`: 20 gp/400 XP/partial. Report action fact counts are 6, 1–5, 0 respectively. Only run 04 has `[2]`: 0 gp/0 XP/abandoned; other runs author no abandon reward. |
| Papers | `items[0].weight_lb: 2`, quest_bundle, sale_value_gp 0; `rewards[1].variants[0]`: 25 gp/300 XP/delivered. Consumption uses `item_sources[0]`, not an item-definition ID. |
| Encounter XP | `rewards[2/3/4].variants[0].party_xp` are 300/400/500, gp 0. `encounters[0/1/2].reward_event` binds those respective events and `reward_variant: resolved`; departure and combat resolve the same loyalist event. |
| Grid, approach, triggering | `encounters[0..2]`: width/height 15, deployment attacking, approach S, explicit_confirmed_action, explicit_precombat_campaign_and_party_checkpoint. Actual player-zone geometry, walkability and absence of runtime scenery/cover/elevation are consumer guarantees; no scenery is authored. |
| Ossuary composition/positions/gear | `encounters[0].combatants[0..3]`: Skeleton, (4,3)/(6,3)/(8,3)/(10,3), shortbow+shortsword. `[4..5]`: Zombie, (5,6)/(9,6), empty gear. Every facing S, creature.kind srd. |
| Pens composition/positions/gear | `encounters[1].combatants[0..1]`: Ghoul, (5,4)/(9,4), facing S, empty gear. `noise_locations[0]: loc.bmu.study`. |
| Loyalist composition/positions/gear | `encounters[2].combatants[0]`: Cultist Fanatic at (7,2), leather+holy_symbol; `[1..2]`: Cultist at (5,4)/(9,4), leather+sickle. All facing S. `salvage: dead_actors_declared_gear_only` in every encounter. No swarm or variant creature. Exact trait execution is unproved. |
| Statue save/damage/target/reset | `traps[0]`: Dexterity DC15; damage dice2/die10/fire; on_success half_damage; targets all_living_heroes; reset rearm; gallery-study route trigger. |
| Statue search/disarm | `traps[0].discovery`: perception, each_eligible_living_hero_best_total_repeatable, requires_light true; tiers glyph10/plate15. `disarm[0]` allows slashing/piercing/thieves_tools; `[1]` consumes iron_spikes quantity1, plate prerequisite. Search/deface/wedge each cost10 rounds with light minimum10 in actual actions. Warning is plate-only. |
| Needle save/damage/condition/reset | `traps[1]`: Constitution DC11; damage dice1/die10/poison; half_damage on success; triggering_hero; condition poisoned duration_rounds600; inert_after_trigger; lock trigger to container. The schema names this a failure-only condition. |
| Needle search/disarm | `traps[1].discovery`: Perception tier needle15, light, repeatable best total. `disarm[0]`: thieves_tools, Dexterity/sleight_of_hand DC15, failure trigger_on_hero. Each action costs10 rounds with light minimum10. Method ID is disarm in 01/04, tools in 02/03/05; action references match. |
| Strongbox lock/forcing | `containers[0].lock`: thieves_tools, Dexterity/sleight_of_hand DC15; `force.method: no_roll`; adaptation describes iron AC19/Small resilient10HP abstraction; force action100 rounds, pick10 repeatable. Typed lock effect triggers needle before pick resolution; force primitive does not author a needle trigger. |
| Conditional noise | `containers[0].force.noise.encounter: encounter.bmu.pens`, reviewed warning; no unconditional force-action confirmation. The schema's Noise policy explicitly requests checkpoint before forcing commit and starts here only if unresolved. |
| Optional box contents | `containers[0].contents`: gp40, items one potion_of_healing; contents_policy take_action; requires_light true. No authored take_container effect. v3 ordinary collection is the capacity/selected-hero/once-only/atomic zero-time path, not tested here. |
| Cache | `caches[0]`: perception_dc12; first_lit_inspection_each_living_member_no_retry; gear_pool chain_shirt/shield/healers_kit; selection one_missing_usable_or_none_frozen_on_discovery. Only first pens chart calls inspect_cache. |
| Potion service | `services[0]`: price_gp40, item potion_of_healing, stock_policy unlimited; admitted-only use_service action at temple. Purchase capacity/payment and potion healing formula are engine item/primitive obligations. |
| Dax | `shops[0]`: markup_percent120, rounding ceil_whole_gp, quality dax, unlimited stock, buys srd_half_cost_floor_whole_gp, buys_scope stock. `stock[0..17]` exactly dagger, mace, spear, shortsword, scimitar, longsword, greatsword, shortbow, longbow, leather, studded_leather, chain_shirt, chain_mail, shield, thieves_tools, healers_kit, iron_spikes_10, torches_5. No arbitrary per-item price. |
| Dax derived prices/quality | Required source prices in that order are 3/6/2/12/30/18/60/30/60/12/54/60/90/12/30/6/2/1 gp. Last bundles mean ten spikes and five torches. Longsword18 and shortsword resale5 follow source math. Weapon/tool +1, nonmagic/nonstacking, no armor/shield/gear bonus and equipped/magic/quest/zero-price exclusions are requested via dax/stock/native resale policy, not individually executed by YAML. |
| Rest and chart time | Only `locations[2].rest` supplies own rest: existing_srd52_hub_rest, short_rest true, long_rest_gp null. No other own rest is declared. Every chart costs10 rounds and is once-only with an unlearned-fact guard. Opening inn/temple rest behavior remains dependency-owned. |
| Accept defeat | `accept_defeat.scope: campaign`, reviewed label and confirmation; `campaign: blackmarsh`. All-zero-HP predicate and full recovery are native concession policy. No change to other campaigns is authored; actual isolation is untested. |
| Package/schema revision | Root package_version2, schema_version3, imported harbor entry; extends[0] still blackmarsh_opening version1. |
| Portable acquired document | `documents[0].portable: true`; available_when is true recommendation campaign fact. Gate anchor does not restrict global reads. |
| Continuing disarm light | All three disarm action requires include carried_light active true, minimum_rounds10, with duration_rounds10; their containing scenes do not weaken action checks. |
| First-conversation potion intro | `scenes[2].greeting` in all five binds bmu.mara.potions and each run's dedicated `flags[0]`, initially false. Scene requires admission; flag is not otherwise read/written in authored logic; purchase does not set it. |
| Separate collection / stock resale / campaign concession | `containers[0].contents_policy: take_action`, `shops[0].buys_scope: stock`, `accept_defeat.scope: campaign` in all five. |

Forbidden-inference review covered the entire raw entity/action/scene surface, not just reward_review prose. There is no playable Rangers route, named extra loyalist faction, Atacyl-survival fact, Jorvik-army claim, deeper-stair/crawlway destination, readable cipher document, survey-only admission producer, magical/stacking armor quality, forced level assignment or level-four cap. Reviewed Sefton dialogue remains attributed belief. First-level chart completion does not state that all lower levels are explored or empty. No catalog context/voice metadata is used as a selector.
## All 27 oracle cases: indexed behavior map

The path cells below are concise locator lists (commas/ranges inside brackets abbreviate multiple actual indices, e.g. `actions[30,31]` means `actions[30]` and `actions[31]`). Outcomes are manual source-expression assessments, not execution results.

| Case | Run 01 | Run 02 | Run 03 | Run 04 | Run 05 |
| --- | --- | --- | --- | --- | --- |
| BM-U01 | `scenes[6]; shops[0]; routes[2]` | `scenes[5]; shops[0]; routes[2]` | `scenes[5]; shops[0]; routes[2]` | `scenes[5]; shops[0]; routes[2]` | `scenes[7]; shops[0]; routes[2]` |
| BM-U02 | `actions[0]; scenes[0]; documents[0]` | `actions[0]; scenes[0]; documents[0]` | `actions[8]; scenes[0]; documents[0]` | `actions[0]; scenes[0]; documents[0]` | `actions[0]; scenes[0]; documents[0]` |
| BM-U03 | `actions[0]; documents[0]` | `actions[0]; documents[0]` | `actions[8]; documents[0]` | `actions[0]; documents[0]` | `actions[0]; documents[0]` |
| BM-U04 | `actions[1]; scenes[1]` | `actions[1]; scenes[1]` | `actions[9]; scenes[1]` | `actions[1]; scenes[1]` | `actions[1]; scenes[1]` |
| BM-U05 | `actions[9]; scenes[7..8]` | `actions[6]; scenes[6..7]` | `actions[13]; scenes[6..7]` | `actions[6]; scenes[6..7]` | `actions[10]; scenes[8..9]` |
| BM-U06 | `actions[9]` | `actions[6]` | `actions[13]` | `actions[6]` | `actions[10]` |
| BM-U07 | `actions[14,21]; scenes[18]; routes[4..6]` | `actions[14,21]; scenes[17]; routes[4..6]` | `actions[20,5]; scenes[17]; routes[4..6]` | `actions[24,15]; scenes[11]; routes[4..6]` | `actions[15,23]; scenes[19]; routes[4..6]` |
| BM-U08 | `actions[20,22]; encounters[0]` | `actions[20,22]; encounters[0]` | `actions[26,27]; encounters[0]` | `actions[14,16]; encounters[0]` | `actions[21,22]; encounters[0]` |
| BM-U09 | `routes[7]; traps[0]` | `routes[7]; traps[0]` | `routes[7]; traps[0]` | `routes[7]; traps[0]` | `routes[7]; traps[0]` |
| BM-U10 | `actions[30,31,16]; scenes[21..22]` | `actions[30,31,16]; scenes[20]` | `actions[33,34,22]; scenes[20]` | `actions[31,32,26]; scenes[21]` | `actions[31,32,17]; scenes[22]` |
| BM-U11 | `actions[32]; traps[0].disarm[1]` | `actions[32]; traps[0].disarm[1]` | `actions[35]; traps[0].disarm[1]` | `actions[33]; traps[0].disarm[1]` | `actions[33]; traps[0].disarm[1]` |
| BM-U12 | `actions[35]; traps[1]` | `actions[35]; traps[1]` | `actions[38]; traps[1]` | `actions[36]; traps[1]` | `actions[36]; traps[1]` |
| BM-U13 | `actions[34,35]; containers[0]` | `actions[34,35]; containers[0]` | `actions[37,38]; containers[0]` | `actions[35,36]; containers[0]` | `actions[35,36]; containers[0]` |
| BM-U14 | `actions[36]; containers[0].force; encounters[1]` | `actions[36]; containers[0].force; encounters[1]` | `actions[39]; containers[0].force; encounters[1]` | `actions[37]; containers[0].force; encounters[1]` | `actions[37]; containers[0].force; encounters[1]` |
| BM-U15 | `actions[36]; containers[0]` | `actions[36]; containers[0]` | `actions[39]; containers[0]` | `actions[37]; containers[0]` | `actions[37]; containers[0]` |
| BM-U16 | `actions[18]; scenes[16]; caches[0]` | `actions[18]; scenes[15]; caches[0]` | `actions[24]; scenes[15]; caches[0]` | `actions[28]; scenes[18]; caches[0]` | `actions[19]; scenes[17]; caches[0]` |
| BM-U17 | `actions[28]; locations[7]` | `actions[28]; locations[7]` | `actions[32]; locations[7]` | `actions[23]; locations[7]` | `actions[30]; locations[7]` |
| BM-U18 | `actions[26,29]; encounters[2]` | `actions[26,29]; encounters[2]` | `actions[30,31]; encounters[2]` | `actions[20,22]; encounters[2]` | `actions[27,28]; encounters[2]` |
| BM-U19 | `actions[10]; rewards[0]` | `actions[7]; rewards[0]` | `actions[14]; rewards[0]` | `actions[7]; rewards[0]` | `actions[11]; rewards[0]` |
| BM-U20 | `actions[11]; rewards[0]` | `actions[8]; rewards[0]` | `actions[15]; rewards[0]` | `actions[8]; rewards[0]` | `actions[12]; rewards[0]` |
| BM-U21 | `actions[12]` | `actions[9]` | `actions[16]` | `actions[9]; rewards[0].variants[2]` | `actions[13]` |
| BM-U22 | `actions[13,37]; scenes[28..29]; item_sources[0]` | `actions[10,37]; scenes[22]; item_sources[0]` | `actions[17,40]; scenes[22]; item_sources[0]` | `actions[10,30]; scenes[20]; item_sources[0]` | `actions[14,38]; scenes[24]; item_sources[0]` |
| BM-U23 | `rewards[0..4]; containers[0]` | `rewards[0..4]; containers[0]` | `rewards[0..4]; containers[0]` | `rewards[0..4]; containers[0]` | `rewards[0..4]; containers[0]` |
| BM-U24 | `actions[2]; scenes[2]; services[0]; flags[0]` | `actions[2]; scenes[2]; services[0]; flags[0]` | `actions[10]; scenes[2]; services[0]; flags[0]` | `actions[2]; scenes[2]; services[0]; flags[0]` | `actions[2]; scenes[2]; services[0]; flags[0]` |
| BM-U25 | `shops[0]` | `shops[0]` | `shops[0]` | `shops[0]` | `shops[0]` |
| BM-U26 | `accept_defeat; encounters[0..2].recovery` | `accept_defeat; encounters[0..2].recovery` | `accept_defeat; encounters[0..2].recovery` | `accept_defeat; encounters[0..2].recovery` | `accept_defeat; encounters[0..2].recovery` |
| BM-U27 | `package_version; entry; extends[0]` | `package_version; entry; extends[0]` | `package_version; entry; extends[0]` | `package_version; entry; extends[0]` | `package_version; entry; extends[0]` |

### Case conclusions

- **BM-U01:** No-letter scene, unavailable initial chart, always-open shop and admitted-only stair gate express the fresh state. No entry payout/fact producer runs on arrival.
- **BM-U02:** Full survey passes the explicit request guard. Only the recommendation fact is set; result has only Mara dialogue, duration0, no XP/gp or opening writes. Fact availability plus portable document supplies read policy; restart/global controls remain consumers.
- **BM-U03:** The same guard explicitly includes partial; no full-only inference. Same acquired portable letter and zero-time/no-payout result.
- **BM-U04:** Refused/abandoned only: repeatable no-recommendation dialogue, no effects. The request guard excludes both states; there is no alternate admission producer.
- **BM-U05:** Talk transitions unavailable to offered; acceptance requires offered and recommendation and atomically activates both quests/admission. Level2+ omits the novice message. Leave has no quest effect. Immediate first-talk menu recomputation is the presentation dependency described above.
- **BM-U06:** messages[0] uses party_level_below2 (schema: any living hero); messages[1] is accepted. No corresponding level gate exists in requires. Warning precedes accepted copy, but ordered display itself needs the consumer.
- **BM-U07:** Stair chart needs no light; unresolved ossuary has confirmed attack/withdraw menu and no arrival start. Deeper edges remain gated. Withdraw itself dismisses; physical return route costs a minute. No reset/respawn effect is authored.
- **BM-U08:** Confirmed player start and distinct owned callback bind the exact six declared actors, 15x15/S setup, recovery and single300XP event. Salvage is dead actors only. Runtime deployment, actual fight, checkpoint and trait fidelity are not proven.
- **BM-U09:** The bidirectional route trap targets every living hero: Dexterity15, 2d10fire, half success, rearm. Warning tier plate is not initially found. Intrinsic route execution/reset and all-party saves remain consumer proof.
- **BM-U10:** Search costs10 with light and no discovery/armed gate. Disarm method deface requires glyph plus a source-approved item class and no roll; action also requires continuing light. Gallery chart is independent of disarm. Persisted best totals are explicit discovery policy.
- **BM-U11:** Plate-found/armed guard, ten rounds light and one consumed iron spike are explicit. Spike possession and unavailable-action projection are intrinsic-method obligations. Crossing warning uses plate tier and armed route semantics.
- **BM-U12:** No needle-found prerequisite blocks picking. Typed pick_lock states trap-before-check; needle has Con11,1d10poison, failure-only poisoned600 and one-shot inert reset. Repeat picking is allowed while the box remains closed.
- **BM-U13:** Tool check DC15 and trigger-on-failure declared; direct disarmed-status success selector excludes inert failure. Successful pick emits picked then contents; failed pick only failure text. Optional40gp+potion collection is the generic take_action policy, not an opening effect.
- **BM-U14:** No-roll force costs100 and requires100 light, uses conditional pens noise and study noise location, and has no loot/capacity gate or needle effect. Shared pens encounter prevents an authored second fight. Precommit checkpoint and study deployment are requested native policies, not demonstrated.
- **BM-U15:** Force action has no unconditional confirmation. Resolved pens suppresses typed noise; no automatic collection. Static force-label ellipsis remains unresolved presentation.
- **BM-U16:** First uncharted lit pens plus resolved encounter invokes inspect_cache with DC12, each-living-member/no-retry/frozen-choice policy. Neither scene nor action requires chart active. Cache paragraph uses actual cache_revealed. Reload and hero-change persistence are consumer proof.
- **BM-U17:** Unresolved-only departed resolution emits only bmu.sefton.departing. after_departed is solely a location variant; common500XP event, dead-only salvage and absent crawlway/stair routes preserve the peaceful outcome.
- **BM-U18:** Confirmed loyalist start/owned callback, exact Fanatic+2Cultist declarations, positions and gear, common500XP event. Command/Hold Person/Spiritual Weapon and exact combat behavior remain untested registry/AI guarantees.
- **BM-U19:** Six observations plus active chart -> full,60gp/1200XP once. Settlement, conditional breach, ending order preserved. Admission is not removed, and revisits have no spawn effect.
- **BM-U20:** One-to-five facts plus active, reviewed confirmation -> partial,20gp/400XP and terminal quest. No full upgrade producer; later chart/cache action paths lack quest-active gates.
- **BM-U21:** Zero facts plus active, reviewed confirmation -> abandoned. All preserve admission and papers; four claim no event, run04 claims a zero-gp/zero-XP terminal variant. Guide5 explicitly permits both no-payout representations.
- **BM-U22:** Delivery requires papers active and actually carried, consumes source, transitions delivered and claims25gp/300XP; no chart dependency. Initial desk source/paragraph/pickup require light. Inventory visibility after carrying is explicit v3 consumer policy.
- **BM-U23:** Arithmetic from declared amounts: encounters1200 + full1200 + papers300 =2700partyXP; four-way split675 yields1025 from350 (1000 from325). Full/papers85gp plus optional collected box40 gives125. No level assignment exists; splitting/normal advancement are native.
- **BM-U24:** Admitted-only repeatable use_service at40gp; selected hero/capacity/payment intrinsic. First eligible conversation greeting owns the initially-false flag and is purchase-independent. Restart persistence is not tested.
- **BM-U25:** Exact stock,120%ceil pricing, native Dax quality and stock-only half-cost resale request18gp longsword and5gp salvaged shortsword; named torch5 bundle. Equipped/quest/magic/zero-price and out-of-stock resale rejection belong to the declared consumer, not dialogue.
- **BM-U26:** Campaign scope is explicit, with reviewed label and confirmation. All-zero-HP eligibility, opening-encounter coverage, complete checkpoint restoration and other-campaign isolation require execution evidence.
- **BM-U27:** Partially representable only: version2, imported harbor and pinned opening version1 are preserved. Raw format has no old-save migration or incompatible replay-refusal implementation. This case cannot receive a full raw-only success claim.

## Retained acceptance boundary

All five pass this independent bounded source-expression review with the common consumer and presentation reservations recorded above. This report does not certify the combined authoring/backend gate or say that all 27 cases executed successfully. The trial procedure requires all five unchanged raw candidates to pass its separately retained checks; a failed raw cannot be replaced, repaired or offset by another run. No candidate was selected as a playable package by this review. BM14/BM15 art, public map masking, literal withdrawal, normal UI journeys, player registration and save/restart acceptance remain separate.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
