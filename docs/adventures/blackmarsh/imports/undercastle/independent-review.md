# BM13 independent source-fidelity review

27 September 2026. This is a fresh-context, read-only review of the five retained candidates against the frozen generation packet and the withheld 27-case oracle. It is not a validator result, executed route result, visual check, or BM13 acceptance certificate.

The candidates preserve the principal graph, admission gate, independent papers request, report amounts, encounter rosters, trap numbers, shop policy and recovery declarations. They are not interchangeable in all permitted states. Runs 02 and 05 add an active-commission requirement to every first charting action, which can also remove the pens cache after settlement. Runs 04 and 05 add executable light requirements to already-discovered statue disarms. Runs 02 and 03 narrow repeatable statue searching to an armed trap. Shared representational compromises remain, particularly automatic collection on opening the strongbox. The oracle's entry value also differs from all five raw documents. These differences must remain visible alongside any primary evaluation; passing a CLI would not settle them.

## Independence, inputs and method

The parent dispatched this review after its primary evaluation phase. No primary evaluation, validation output, results, routes, harness, implementation, tests, development fixture, old BM04 candidate, parent conversation or other report was consulted. The parent supplied the bounded review instruction, not its findings. No subagent was used. The sole file written by this reviewer is this report; no candidate, procedure, freeze or implementation was changed, and no commit or push was performed.

The exposed instructions identify the reviewer as Codex based on GPT-6. An authoritative exact serving model ID, reasoning setting, temperature, sampling seed and service tier were unavailable. No override was selected, and no distinct-model independence is claimed. This was a fresh delegated context with scoped filesystem reads on a shared filesystem, not OS isolation. The generation reports likewise describe fresh contexts and unavailable precise model/settings; that is their self-report, not an independent audit of their execution.

Content reads were limited to these nine frozen files beneath packet/, with their original relative paths preserved:

1. docs/adventures/blackmarsh/UNDERCASTLE.md
2. docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md
3. content/text/blackmarsh_undercastle.yaml
4. docs/adventure-candidates/v2.schema.json
5. docs/adventure-candidates-v2.md
6. docs/adventure-candidates/authoring-guide-v2.md
7. docs/adventure-candidates/authoring-guide-v3.md
8. docs/adventures/blackmarsh/opening-extension-surface.json
9. docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE.md

Additional allowed reads were docs/adventures/blackmarsh/undercastle-expectations.json and run-01 through run-05/candidate.yaml and generation-report.md under this import directory. A packet filename inventory revealed manifest.json's name, but its contents were not read. Packet links remained provenance, not authorization to follow them. Truncated content outputs were reread in bounded sections or compact projections. Review references below identify the frozen packet copies, not unconsulted live originals. The canonical SRD PDF was not opened: this review compares candidates with the supplied reviewed adaptation and its declared rules, not with an independently reread rules text.

PowerShell and Python loaded raw YAML/JSON and printed fields, indices, counts and cross-candidate declaration differences. No schema validator, repository validator, composition command, test, runtime interpreter or browser was executed. The bundled Python lacked PyYAML; the default uv invocation could not access its cache, and an approved escalated uv run --project engine-backend --locked python invocation then supplied the installed YAML parser. This was runtime access only; no engine source was opened or imported by the inspection scripts. Parsing successfully is not validation.

Raw-byte SHA-256 fingerprints taken from the reviewed candidates (not LF-normalized freeze comparisons):

| Candidate | SHA-256 |
| --- | --- |
| run-01/candidate.yaml | ac824bb68728fdd8c39a1ab29717fbd47e3ac20f713a25aa4bdc7f401c226eb0 |
| run-02/candidate.yaml | b01c59d79f1fc8fd2991f427d60747e1504c762c7e1a4d1d186f595adc014379 |
| run-03/candidate.yaml | 5c160c73d71c9d5931c5adb927846a4c3f720a1594c7a6de0ecd684ef2c660f2 |
| run-04/candidate.yaml | a1a7cdf1d2c32a2ddb2478104a47985bda395f93a90ef683ff3f30766035ec59 |
| run-05/candidate.yaml | 2a90ca5ec502f22042e7baec2221e21f1080c9814823c2a0e61874d90b236cb7 |

In the tables, paths are zero-based JSON-style paths into the named run's candidate.yaml. C means UNDERCASTLE_CONTRACTS.md; M means UNDERCASTLE.md; T means the frozen text catalog; O means undercastle-expectations.json. A range such as $.actions[24] through $.actions[29], or the compact $.actions[24..29], denotes each indexed entity in that range. Comma-separated indices similarly identify each member. Every coverage statement is static and conditional on the published consumer semantics. It never means an engine outcome was observed.

## Findings and classification

### F1 — Additional active-chart gate removes later charting and cache access (runs 02, 05)

Both runs put quest.bmu.chart states=[active] at $.actions[24].requires.conditions[0], $.actions[25].requires.conditions[0], $.actions[26].requires.conditions[0], $.actions[27].requires.conditions[0], $.actions[28].requires.conditions[0] and $.actions[29].requires.conditions[0]. Run 05 also repeats it in $.scenes[15], [17], [19], [21], [23] and [25], each at .requires.conditions[0].

C, Quest and fact transitions, gives chart-room prerequisites as location, living party, room requirement and light. It does not require an active commission. M section 10 and O U19–U21 retain admission and revisits after settlement. C, Traps and the strongbox, and O U16 attach the one-time cache attempt to the first lit charting after the pens encounter resolves, without an active-commission exception.

A concrete authored counterexample is to chart only stair and ossuary, settle partial, then resolve the pens and visit with light. These two candidates forbid the first pens charting at $.actions[28], so its $.resolution.result.effects[1] inspect_cache never becomes available. The same applies after zero-observation abandonment. No later reward upgrade is needed to permit recording an observation; the report actions already require active status and the reward is once-only. Runs 01, 03 and 04 avoid this added restriction. This is a substantive authoring variance, not a schema limitation or an ID difference. The ordinary active-commission version of U16 is represented, but its broader stated preconditions are narrowed in runs 02 and 05.

### F2 — Added light gate for a known statue disarm (runs 04, 05; presentation narrowing in 02, 03)

Run 04 $.actions[29].requires.conditions[0] and $.actions[30].requires.conditions[0], and run 05 $.actions[32].requires.conditions[0] and $.actions[33].requires.conditions[0], require carried_light with minimum_rounds=10. C, Traps and the strongbox, explicitly requires light for searching, while defacing requires the found glyph and a carried item class, and wedging requires the found plate and one spike. M section 6 has the same distinction. The source does not add continuing light as a disarm prerequisite once discovery is retained.

These guards reject a known-glyph/known-plate disarm after light expires, even with the required tool or spike. This is an additional authored prerequisite, not a missing schema operation. It does not fail the literal lit starting states of O U10–U11, but is a source-fidelity difference beyond those happy paths. Runs 02 and 03 do not add light to the executable disarm actions, but $.scenes[28].requires does require active light before offering their grouped device choices. That is a narrower authored presentation path; whether a generic action list also offers those actions was not tested. Run 01's $.scenes[28].requires is always, and its $.actions[31] and [32] have only armed/found authored guards plus intrinsic equipment prerequisites.

### F3 — Repeatable search narrowed after disarming (runs 02, 03)

Run 02 and run 03 $.actions[31].requires.conditions[1] require trap.bmu.statue armed. C and M describe searching as repeatable with light and retained best discovery, without an armed-only condition. After finding a glyph and defacing it before finding the plate, these runs prevent a subsequent lit search for the still-undiscovered plate. Run 02 also puts an armed-only condition on needle search at $.actions[34].requires.conditions[2]; a triggered inert needle in a still-locked box can no longer be searched there.

This is a bounded authoring restriction, not a dead end for the main adventure and not a failure of the armed-trap routes in O U10/U12/U13. The intrinsic reviewed operation may impose further limits that this inspection cannot establish; the added authored conditions are nevertheless present and absent from the supplied search preconditions. Runs 01, 04 and 05 leave statue searching repeatable while light permits. The generator reports do not justify this extra rule as a source requirement.

### F4 — Entry differs from the oracle in every run (oracle/packet interpretation mismatch)

All five $.entry fields are loc.bmu.gate. O $.inventory.entry is loc.bm.harbor. The harbor itself is correctly imported at $.extends[0].locations[0], and the two harbor extensions exist at $.routes[0] and [1]. This is a real raw oracle mismatch, not a spelling variation of the same location.

The supplied manuscript/contracts specify harbor connections but do not explicitly assign the package's entry field. The revision-3 reference table extends route endpoints and attachment fields to imported locations but does not expressly expand entry in the same table; the root JSON Schema only types entry as an ID. Without the actual validator/composer or lifecycle implementation, this review cannot settle whether an imported entry is supported or whether a district's own entry is merely package metadata while campaign position remains at harbor. Do not silently count entry as matching, but do not turn this into an observed relocation or failed U01 route. It needs explicit oracle/format adjudication outside this read-only review.

### F5 — Grant-on-open is a shared source/format compromise with a capacity consequence

Every $.containers[0].contents_policy is granted_on_open. T bmu.box.contents says collection follows normal loot controls; C describes forcing as available to any living party and the contents as the reward inside. The frozen revision-3 guide explicitly recommends granted_on_open with conditional result messages, and there is no dedicated reviewed take-contents label in T. All five reports acknowledge the compromise.

This is not merely a cosmetic missing loot screen. The frozen schema's $defs.Container.description says granted_on_open refuses opening when nobody can carry the items. Consequently a full-capacity party can be unable to force open the box and start the noise encounter, whereas separate opening and collection would allow those events before loot acquisition. O U14/U15 do not state a spare-capacity precondition. The candidates use the advertised format pattern rather than an invented field, but this shared difference remains relevant to source fidelity. The existence of a take_action policy and take_container effect alone does not supply the missing approved player label. Do not repair a retained candidate or declare this issue resolved by CLI validity.

## Shared format and consumer limits

These are not five independent authoring mistakes. The packet itself leaves them outside, or only partly within, candidate control.

| Requirement | Exact candidate evidence in all runs | Boundary |
| --- | --- | --- |
| Acquire a portable readable recommendation | $.documents[0] at the own gate; $.actions[0] sets the fact; free reads at $.actions[3] and [4] | Documents have no ownership/availability condition or add-document effect. Four runs also display the document on grant; run 04 reads it through the immediately eligible read action. Readability is represented; global journal acquisition and hiding the static document before the fact are not proved. O U02/U03. |
| Successful needle-disarm copy | Run 01/02/03/05 $.actions[35].resolution.result.messages=[]; run 04 $.actions[32].resolution.result.messages=[]; $.traps[1].trigger_message everywhere | Both success and failure-trigger-inert finish unarmed. The available post-commit conditions cannot select only T bmu.box.needle_disarmed on success. Omitting that line avoids falsely reporting a harmless success after a failed check, but leaves an explicit copy gap. O U13. |
| Papers hidden in darkness | $.item_sources[0].initially_revealed=true; lit presence scenes and pickup guards listed below | There is no conditional initial source reveal or arrival effect. Authored pickup and presence copy require light; generic source UI concealment is unproved. This is not evidence that papers are actually visible in the dark. O forbidden_inferences[10]. |
| Living-party eligibility and exact check behavior | Dedicated trap/cache/device policies; observation learn effects at the chart actions | No general living-party condition exists in the supplied union. Plain learning, optional decisions, selected-hero eligibility and tool/capacity enforcement need the documented consumers. |
| Dialogue closing, withdrawal UI, shop and map presentation | Zero-effect leave/withdraw actions or return-route labels; $.shops[0]; $.assets[0] | No typed close-dialogue operation or shop Buy/Sell/property-label slots. All maps are pending_visual_review. Entrance-only public art, room-picture masking, enemy art, scene-free arenas and layout are unverified. Run 04 uses real routes for withdrawal; this is not a missing movement edge. |
| Dynamic force-label ellipsis | Force action label=bmu.choice.force_box; $.containers[0].force.noise.warning | Conditional noise confirmation is typed. The catalog's ellipsis-only-when-warning rule has no conditional action-label slot. O U14/U15. |
| Dax sell whitelist | $.shops[0].buys=srd_half_cost_floor_whole_gp | The contract's wording about items with a price in its table cannot be independently narrowed with a shop sell-whitelist field. Standard exclusions and quality behavior belong to the published consumer. O U25. |
| Campaign-wide Accept defeat | $.accept_defeat; $.encounters[0].recovery, [1].recovery, [2].recovery | The schema describes this package's encounters, while C/O U26 cover Blackmarsh campaign combat. Opening-wide applicability, all-zero-HP availability, whole clock/RNG/reward-ledger restoration, and unchanged Mill/Hollowbeck behavior cannot be proved here. |
| Old saves and replay rejection | $.extends[0] pins opening version 1; $.id, $.campaign, $.package_version | No migration/replay program can be supplied in this IR. O U27 is not established by a candidate declaration. No old save or replay was opened. |

O U23's +125 gp assumes collecting the optional 40-gp strongbox in addition to chart and papers rewards. Its stated actions (full chart, neutralize all encounters, deliver papers) do not themselves require opening that box. A route skipping the box legitimately earns +85 gp. C, Reward and progression review, makes the +40 box component explicit; M sections 7 and Pacing describe it as optional. This is an oracle route-assumption limitation, not a reason to invent a mandatory box gate or extra reward.

## Inventory, graph, ownership and fixed values

Every candidate declares three content inputs at $.sources[0], [1], [2] with the original manuscript, contracts and text-catalog paths. Run 03 uses input.* IDs; the others use source.bmu.*. Their entity evidence points to declared sources and packet section anchors. This inspection does not certify freeze hashes or retention chronology. Evidence and reward_review remain metadata rather than executable rules.

### Inventory crosswalk

| Oracle inventory | Exact IR paths / coverage in all five |
| --- | --- |
| campaign, package | $.campaign=blackmarsh; $.id=blackmarsh_undercastle; $.package_version=1; $.schema_version=2; $.profile=authored-district-v2; $.text_catalog=blackmarsh_undercastle |
| entry | $.entry=loc.bmu.gate, discrepant with oracle harbor; F4 |
| both sites | $.extends[0].sites[0]=site.bm.castle; $.sites[0].id=site.bm.undercastle; $.sites[0].source_key=blackmarsh.town.01 |
| eight locations | $.locations[0..7] respectively gate, dax, stair, ossuary, gallery, study, pens, chapel |
| harbor, temple extensions | $.extends[0].locations[0], [1]; owner labels and site retained; no copied owned harbor/temple definition |
| Mara | $.extends[0].actors[0]; dialogue references use her imported speaker and the frozen catalog profile |
| Ilvaren, Wenna, Sefton | $.actors[0], [1], [2] in every run |
| loyalists 1–2 | Runs 01–04 $.actors[3], [4]; run 05 $.actors[11], [12] |
| skeletons 1–4 | Runs 01–04 $.actors[5..8]; run 05 $.actors[3..6] |
| zombies 1–2 | Runs 01–04 $.actors[9], [10]; run 05 $.actors[7], [8] |
| ghouls 1–2 | Runs 01–04 $.actors[11], [12]; run 05 $.actors[9], [10] |
| two quests | $.quests[0]=quest.bmu.chart; $.quests[1]=quest.bmu.papers, both initially unavailable; correct terminal states |
| two typed campaign facts | $.campaign_facts[0]=fact.bm.temple_recommendation; [1]=fact.bmu.admitted; both boolean, only set by own effects |
| six observations | $.facts[0..5] respectively stair, ossuary, gallery, study, pens, chapel; each has the corresponding bmu.observation.* text |
| three encounters | $.encounters[0..2] respectively ossuary, pens, loyalists |
| two traps | $.traps[0]=trap.bmu.statue; $.traps[1]=trap.bmu.needle |
| container and cache | $.containers[0]=container.bmu.strongbox; $.caches[0]=cache.bmu.pens |
| papers item and ownership source | $.items[0]=item.bmu.papers; $.item_sources[0]=source.bmu.papers; study location, one copy, transferable, return_to_source |
| recommendation document | $.documents[0]=document.bmu.recommendation; own gate location; knowledge copy, no inventory recommendation item |
| recommendation action, potions, Dax | $.actions[0]=action.bmu.request_recommendation; $.services[0]=service.bmu.potions; $.shops[0]=shop.bmu.dax |
| five reward events | Runs 01/03/04 $.rewards[0..4]=ossuary, pens, loyalists, chart, papers. Runs 02/05 $.rewards[0..4]=chart, papers, ossuary, pens, loyalists. |

The actors number 13 owned plus imported Mara, not 13 total. The castle site and opening actors/locations/quest are properly imports, not inventory omissions. All read conditions on the imported survey use the published full/partial/refused/abandoned states. All transitions, fact writes, reward claims, device effects and item mutations target this package's own entities. No effect changes quest.bm.survey or rewrites an imported fact. Pinned composition and identical-owner Mara profile still require separate composition evidence; the opening catalog was intentionally not read.

### All eight edges

All runs use the same indices and endpoint pairs below. Each has bidirectional=true and duration_rounds=10, representing one minute both ways. There are no other authored routes.

| Path | Pair | Authored gate |
| --- | --- | --- |
| $.routes[0] | harbor ↔ gate | always |
| $.routes[1] | harbor ↔ Dax | always |
| $.routes[2] | gate ↔ stair | admitted campaign fact; kind=passage |
| $.routes[3] | stair ↔ ossuary | always |
| $.routes[4] | ossuary ↔ gallery | ossuary resolved |
| $.routes[5] | ossuary ↔ pens | ossuary resolved |
| $.routes[6] | ossuary ↔ chapel | ossuary resolved |
| $.routes[7] | gallery ↔ study | always; statue binds this route at $.traps[0].trigger.route |

Runs 01/02/04/05 express the ossuary gate as state=combat, its only authored resolution. Run 03 accepts combat/peaceful/departed, but no action can grant the latter two states for the ossuary or pens. This broader read predicate does not invent a reachable peaceful undead path. No sealed-stair, crawlway or Rangers edge exists. Run 04 uses bmu.choice.withdraw as return_label on routes [3], [5], [6]; other runs retain destination names and no-effect withdrawal actions. Both preserve the actual permitted return edges. Route labels, callback IDs, local flags and reward variant names need not match across generators.

### Fixed values and execution-policy declarations

| Source/oracle requirement | Exact candidate mapping and static finding |
| --- | --- |
| Initial state, zero entry grant | $.quests[0].initial and $.quests[1].initial=unavailable; $.campaign_facts declare booleans without initial true writes; $.flags[0].initial=false. No arrival/reward/refill effect exists; no creature encounter automatically starts. Actual campaign initialization remains a consumer concern. |
| Light/map/rest | $.locations[0,1].lighting=bright and initially_known=true; [2,7]=dim; [3,4,5,6]=dark; all six interiors initially_known=false, map_reveal=on_visit. $.locations[2].rest.short_rest=true and long_rest_gp=null. No other new rest is authored. Opening 1-gp inn/free temple rests remain imported-owner behavior, not redefined here. |
| Full/partial/abandoned | Chart reward at $.rewards[3] in 01/03/04 or [0] in 02/05: variants[0]=60 gp/1200 party XP/full; [1]=20/400/partial. Report guards count 6, 1–5, 0. Abandon has no reward effect. All report transitions require active and terminal states never reopen. |
| Papers | $.items[0].weight_lb=2, kind=quest_bundle, sale_value_gp=0; papers reward at $.rewards[4] in 01/03/04 or [1] in 02/05 gives 25 gp/300 XP and consumes_source=source.bmu.papers. Delivery explicitly consumes that source, transitions own quest and claims reward. No deciphering action. |
| Encounter XP and once-only ledger | Encounters refer to their respective 300/400/500 party-XP reward events with 0 gp. Explicit or schema-default policy=once_per_campaign_instance. Departure and combat resolve the same loyalist encounter/event; no extra kill or trap reward. Run 05's neutralized variant name consistently replaces resolved. |
| Arena and actors | $.encounters[0..2].width=height=15, deployment=attacking, approach=S; all facing=S. Ossuary combatants[0..3] Skeleton at (4,3),(6,3),(8,3),(10,3); [4..5] Zombie at (5,6),(9,6). Pens combatants[0..1] Ghoul at (5,4),(9,4). Loyalists [0] Cultist Fanatic (7,2), [1..2] Cultist (5,4),(9,4). Every creature.kind=srd with the exact printed name. Actual exact traits, spells, AI, deployment footprint and clear/lit arena are not executed evidence. |
| Dead-only recoverable gear | $.encounters[0].combatants[0..3].recoverable_gear=[shortbow,shortsword]; zombies and ghouls empty; $.encounters[2].combatants[0]=[leather,holy_symbol], [1..2]=[leather,sickle]. All .salvage=dead_actors_declared_gear_only. Departed method preserves living gear by contract. No rats. |
| Statue save/trigger | $.traps[0]: targets=all_living_heroes, save dexterity/DC15, damage dice=2/die=10/fire, on_success=half_damage, reset=rearm; route trigger covers both directions. No unsearched warning: .warning.tier=plate with bmu.warning.statue_cross. |
| Statue discovery/disarms | $.traps[0].discovery uses perception, each_eligible_living_hero_best_total_repeatable, requires_light=true; tiers[0] glyph=10, [1] plate=15. .disarm[0] carried_item_class includes slashing_weapon/piercing_weapon/thieves_tools; .disarm[1] consumes one iron_spikes. Search/deface/wedge durations are 10 rounds. F2/F3 record added guards. |
| Needle | $.traps[1]: targets=triggering_hero, constitution/DC11, 1d10 poison, half_damage, poisoned duration_rounds=600, inert_after_trigger; lock trigger names the strongbox. Perception tier needle=15 and repeatable living-hero discovery. .disarm[0] thieves_tools/dexterity/sleight_of_hand/DC15/failure=trigger_on_hero. Run 03 calls this method disarm; others tools. |
| Box pick/force/contents | $.containers[0].lock uses thieves_tools, dexterity, sleight_of_hand, DC15; requires_light=true. Pick effect is repeatable and typed needle-first. Force effect duration=100 rounds, no_roll, no separately authored confirmation. .force.noise targets encounter.bmu.pens with reviewed warning; $.encounters[1].noise_locations[0]=loc.bmu.study. Contents=40 gp plus one potion_of_healing, grant-on-open caveat F5. |
| Cache | $.caches[0].perception_dc=12; policy=first_lit_inspection_each_living_member_no_retry; gear_pool=[chain_shirt,shield,healers_kit]; selection=one_missing_usable_or_none_frozen_on_discovery. Only the first pens chart action calls inspect_cache. One useful choice or none is typed; save/reload no-retry requires runtime evidence. F1 narrows access in 02/05. |
| Potion service | $.services[0] at imported temple: price_gp=40, item=potion_of_healing, stock_policy=unlimited. $.actions[2].requires reads admission; use_service then first-purchase flag, zero time. Selected recipient/capacity/payment are intrinsic published semantics, not extra invented conditions. |
| Dax stock and prices | $.shops[0]: keeper Wenna, markup_percent=120, rounding=ceil_whole_gp, quality=dax, unlimited, buys=srd_half_cost_floor_whole_gp. $.shops[0].stock[0..17] exactly dagger, mace, spear, shortsword, scimitar, longsword, greatsword, shortbow, longbow, leather, studded_leather, chain_shirt, chain_mail, shield, thieves_tools, healers_kit, iron_spikes_10, torches_5. Using C's SRD costs, declared policy gives 3,6,2,12,30,18,60,30,60,12,54,60,90,12,30,6,2,1 gp respectively. No candidate authors item prices. Half-cost shortsword sale is 5 gp; standard 0-gp/quest/equipped/magic exclusions and nonmagical nonstacking weapon/tool-only quality are consumer policies, not independently checked implementation. |
| Total progression | 300+400+500+1200+300=2700 party XP; four shares=675; 350→1025 or 325→1000. No level-setting/cap-setting effect. Full without papers=2400; stair/ossuary partial=300+400=700. Full gp including optional box=60+25+40=125; without box=85. $.reward_review is corroborating prose, not the mechanism. |
| Defeat and persistence | $.accept_defeat has correct reviewed label/confirmation; all encounters .recovery=explicit_precombat_campaign_and_party_checkpoint. The supplied format guarantees checkpoint before force commit, rejected/stale/cancelled atomicity and intrinsic prerequisites; this reviewer did not execute those guarantees. O U26/U27 remain consumer obligations. |

## All 27 oracle cases: indexed coverage per run

The next table maps each case independently to all five candidates. “Represented” means the authored fields express the case under the frozen format contract, subject to the stated shared limits. A consumer declaration is not an executed pass. Each row's reference to Uxx is O $.cases with that id; zero-based case index is xx minus one.

| Case and static conclusion | run-01 | run-02 | run-03 | run-04 | run-05 |
| --- | --- | --- | --- | --- | --- |
| U01: no-letter refusal, no offer/grant, Dax open, stair closed represented; entry mismatch F4 | $.scenes[6]; $.shops[0]; $.routes[2].requires | $.scenes[7]; $.shops[0]; $.routes[2].requires | $.scenes[6]; $.shops[0]; $.routes[2].requires | $.scenes[6]; $.shops[0]; $.routes[2].requires | $.scenes[6]; $.shops[0]; $.routes[2].requires |
| U02: full-survey recommendation, one fact, zero time/reward, disappears; document limit | $.actions[0], [3], [4]; $.scenes[0]; $.documents[0] | $.actions[0], [3], [4]; $.scenes[0]; $.documents[0] | $.actions[0], [3], [4]; $.scenes[0]; $.documents[0] | $.actions[0], [3], [4]; $.scenes[0]; $.documents[0] | $.actions[0], [3], [4]; $.scenes[0]; $.documents[0] |
| U03: partial also allowed by same recommendation guard | $.actions[0].requires.conditions[0].states[1] | $.actions[0].requires.conditions[0].states[1] | $.actions[0].requires.conditions[0].states[1] | $.actions[0].requires.conditions[0].states[1] | $.actions[0].requires.conditions[0].states[1] |
| U04: refusal/abandon dialogue, repeatable, no effects, no alternative gate | $.actions[1]; $.scenes[1] | $.actions[1]; $.scenes[1] | $.actions[1]; $.scenes[1] | $.actions[1]; $.scenes[1] | $.actions[1]; $.scenes[1] |
| U05: first talk offers; acceptance activates both quests/admission; leave no refusal | $.scenes[7].on_talk[0], [8]; $.actions[7], [5] | $.scenes[8].on_talk[0], [9]; $.actions[9], [8] | $.scenes[7].on_talk[0], [8]; $.actions[6], [5] | $.scenes[7].on_talk[0], [8]; $.actions[10], [7] | $.scenes[7].on_talk[0], [8]; $.actions[6], [5] |
| U06: living-hero-below-2 conditional warning precedes accepted | $.actions[7].resolution.result.messages[0..1] | $.actions[9].resolution.result.messages[0..1] | $.actions[6].resolution.result.messages[0..1] | $.actions[10].resolution.result.messages[0..1] | $.actions[6].resolution.result.messages[0..1] |
| U07: stair no light; guarded arrival; withdrawal via return route; deeper gates closed | $.actions[14], [22]; $.scenes[25]; $.locations[3]; $.routes[3..6] | $.actions[24], [16]; $.scenes[12]; $.locations[3]; $.routes[3..6] | $.actions[24], [16]; $.scenes[12]; $.locations[3]; $.routes[3..6] | $.actions[15]; $.scenes[12]; $.locations[3]; $.routes[3..6] | $.actions[24], [16]; $.scenes[12]; $.locations[3]; $.routes[3..6] |
| U08: confirmed ossuary start/callback, exact roster/gear, 300 once, open edges; runtime untested | $.actions[20..21]; $.encounters[0]; $.rewards[0]; $.routes[4..6] | $.actions[14..15]; $.encounters[0]; $.rewards[2]; $.routes[4..6] | $.actions[14..15]; $.encounters[0]; $.rewards[0]; $.routes[4..6] | $.actions[21..22]; $.encounters[0]; $.rewards[0]; $.routes[4..6] | $.actions[14..15]; $.encounters[0]; $.rewards[2]; $.routes[4..6] |
| U09: statue both crossings, all living heroes, save/damage/reset; no warning before plate | $.routes[7]; $.traps[0] | $.routes[7]; $.traps[0] | $.routes[7]; $.traps[0] | $.routes[7]; $.traps[0] | $.routes[7]; $.traps[0] |
| U10: lit search/glyph/deface and armed gallery chart represented; F2/F3 variants | $.actions[30..31], [16]; $.traps[0].discovery, .disarm[0] | $.actions[31..32], [26]; $.traps[0].discovery, .disarm[0] | $.actions[31..32], [26]; $.traps[0].discovery, .disarm[0] | $.actions[28..29], [17]; $.traps[0].discovery, .disarm[0] | $.actions[31..32], [26]; $.traps[0].discovery, .disarm[0] |
| U11: found plate, one spike consumed, intrinsic unavailable without spike, conditional crossing warning | $.actions[32]; $.traps[0].disarm[1], .warning | $.actions[33]; $.traps[0].disarm[1], .warning | $.actions[33]; $.traps[0].disarm[1], .warning | $.actions[30]; $.traps[0].disarm[1], .warning | $.actions[33]; $.traps[0].disarm[1], .warning |
| U12: needle-first repeatable pick typed; DC11/1d10/600 rounds/inert correct | $.actions[36]; $.traps[1]; $.containers[0].lock | $.actions[36]; $.traps[1]; $.containers[0].lock | $.actions[36]; $.traps[1]; $.containers[0].lock | $.actions[33]; $.traps[1]; $.containers[0].lock | $.actions[36]; $.traps[1]; $.containers[0].lock |
| U13: search/disarm/pick and one-time 40+one potion represented; success-text and F5 gaps | $.actions[34..36]; $.traps[1].disarm[0]; $.containers[0] | $.actions[34..36]; $.traps[1].disarm[0]; $.containers[0] | $.actions[34..36]; $.traps[1].disarm[0]; $.containers[0] | $.actions[31..33]; $.traps[1].disarm[0]; $.containers[0] | $.actions[34..36]; $.traps[1].disarm[0]; $.containers[0] |
| U14: unresolved pens noise preview, 100-round force, same study fight; precommit checkpoint is typed, F5 | $.actions[37], [24]; $.containers[0].force.noise; $.encounters[1].noise_locations[0] | $.actions[37], [18]; $.containers[0].force.noise; $.encounters[1].noise_locations[0] | $.actions[37], [18]; $.containers[0].force.noise; $.encounters[1].noise_locations[0] | $.actions[34], [24]; $.containers[0].force.noise; $.encounters[1].noise_locations[0] | $.actions[37], [18]; $.containers[0].force.noise; $.encounters[1].noise_locations[0] |
| U15: resolved pens uses same force without authored unconditional confirmation/noise fight; F5 | $.actions[37]; $.containers[0].force.noise | $.actions[37]; $.containers[0].force.noise | $.actions[37]; $.containers[0].force.noise | $.actions[34]; $.containers[0].force.noise | $.actions[37]; $.containers[0].force.noise |
| U16: first lit pens chart rolls cache once; F1 narrows 02/05 after settlement | $.actions[18].resolution.result.effects[1]; $.caches[0] | $.actions[28].resolution.result.effects[1]; $.caches[0]; F1 | $.actions[28].resolution.result.effects[1]; $.caches[0] | $.actions[19].resolution.result.effects[1]; $.caches[0] | $.actions[28].resolution.result.effects[1]; $.caches[0]; F1 |
| U17: departed method, same 500 event, reviewed departure/aftermath, no route below | $.actions[29]; $.encounters[2]; $.rewards[2]; $.locations[7].description.variants[0] | $.actions[23]; $.encounters[2]; $.rewards[4]; $.locations[7].description.variants[0] | $.actions[23]; $.encounters[2]; $.rewards[2]; $.locations[7].description.variants[0] | $.actions[27]; $.encounters[2]; $.rewards[2]; $.locations[7].description.variants[0] | $.actions[23]; $.encounters[2]; $.rewards[4]; $.locations[7].description.variants[0] |
| U18: confirmed loyalist start/callback/exact refs/gear/500; enemy spells not executed | $.actions[26..27]; $.encounters[2]; $.rewards[2] | $.actions[20..21]; $.encounters[2]; $.rewards[4] | $.actions[20..21]; $.encounters[2]; $.rewards[2] | $.actions[25..26]; $.encounters[2]; $.rewards[2] | $.actions[20..21]; $.encounters[2]; $.rewards[4] |
| U19: six count, full transition/60/1200, breach then ending, admitted route retained | $.actions[8]; $.rewards[3].variants[0]; $.routes[2] | $.actions[10]; $.rewards[0].variants[0]; $.routes[2] | $.actions[7]; $.rewards[3].variants[0]; $.routes[2] | $.actions[11]; $.rewards[3].variants[0]; $.routes[2] | $.actions[7]; $.rewards[0].variants[0]; $.routes[2] |
| U20: 1–5, confirmation, 20/400, terminal and no later upgrade; broader revisit F1 | $.actions[9]; $.quests[0]; $.rewards[3].variants[1] | $.actions[11]; $.quests[0]; $.rewards[0].variants[1]; F1 | $.actions[8]; $.quests[0]; $.rewards[3].variants[1] | $.actions[12]; $.quests[0]; $.rewards[3].variants[1] | $.actions[8]; $.quests[0]; $.rewards[0].variants[1]; F1 |
| U21: zero count, confirmed abandon, no payment/admission removal/papers write; broader revisit F1 | $.actions[10]; $.quests[0].terminal[2] | $.actions[12]; $.quests[0].terminal[2]; F1 | $.actions[9]; $.quests[0].terminal[2] | $.actions[13]; $.quests[0].terminal[2] | $.actions[9]; $.quests[0].terminal[2]; F1 |
| U22: delivery consumes carried source, papers delivered, 25/300, no chart guard | $.actions[11]; $.scenes[11]; $.rewards[4] | $.actions[13]; $.scenes[10..11]; $.rewards[1] | $.actions[10]; $.scenes[9..10]; $.rewards[4] | $.actions[14]; $.scenes[9..10]; $.rewards[4] | $.actions[10]; $.scenes[9..10]; $.rewards[1] |
| U23: 2700 XP arithmetic represented; normal advancement consumer; 125 gp assumes optional box | $.rewards[0..4]; $.containers[0].contents; $.reward_review | $.rewards[0..4]; $.containers[0].contents; $.reward_review | $.rewards[0..4]; $.containers[0].contents; $.reward_review | $.rewards[0..4]; $.containers[0].contents; $.reward_review | $.rewards[0..4]; $.containers[0].contents; $.reward_review |
| U24: admitted 40-gp service, one potion/selected hero via typed use_service, no entry grant | $.actions[2]; $.services[0]; $.scenes[2..3] | $.actions[2]; $.services[0]; $.scenes[2..3] | $.actions[2]; $.services[0]; $.scenes[2..3] | $.actions[2]; $.services[0]; $.scenes[2..3] | $.actions[2]; $.services[0]; $.scenes[2..3] |
| U25: Dax policy/18-gp sword/5-gp shortsword resale/exclusions/five torches declared through consumer | $.shops[0]; $.actions[12..13] | $.shops[0]; $.actions[5..6] | $.shops[0]; $.actions[11..12] | $.shops[0]; $.actions[5..6] | $.shops[0]; $.actions[11..12] |
| U26: package defeat declaration and checkpoints present; campaign-wide availability/recovery unproved | $.accept_defeat; $.encounters[0..2].recovery | $.accept_defeat; $.encounters[0..2].recovery | $.accept_defeat; $.encounters[0..2].recovery | $.accept_defeat; $.encounters[0..2].recovery | $.accept_defeat; $.encounters[0..2].recovery |
| U27: pinned extension only; old-save migration and replay refusal outside candidate evidence | $.extends[0]; $.package_version; $.id | $.extends[0]; $.package_version; $.id | $.extends[0]; $.package_version; $.id | $.extends[0]; $.package_version; $.id | $.extends[0]; $.package_version; $.id |

The three combat start actions per run have only the start_encounter effect, explicit confirmation, and player trigger (explicit or default). The completion actions instead own their top-level encounter and resolve exactly it as combat. None is exposed in a player scene. The pens callback remains at its declared pens location; the schema expressly allows the same encounter to start in the study through noise_locations. This is correct callback ownership on paper, not proof that relocated dispatch works at runtime.

Report message arrays in every run use the settlement line, a chapel-observation-gated breach line, then the corresponding ending. The abandon arrays also contain that conditional breach line, but their zero-observation guard makes it unreachable; this is redundant, not a false displayed breach. Novice warning comes before accepted in the result message array and never acts as an admission gate. Result selection is post-commit by the published format, so a true precommit warning interaction is not established.

## Per-run disposition

| Run | Reviewed outcome |
| --- | --- |
| 01 | 38 actions, 31 scenes. No extra active-chart or continuing-light disarm gate. Exact authored graph/devices/rewards and normal branch guards reviewed. Shares F4 entry mismatch, F5 grant-on-open compromise and all relevant consumer/document/copy limits. No unconditional source-fidelity or runtime pass assigned. |
| 02 | 38 actions, 30 scenes. F1 active-chart restriction; F3 armed-only gallery and needle search; F2's scene-level light restriction. Normal active-quest cases remain represented. Shares F4/F5 and shared limits. This is not equivalent to run 01 on postsettlement first charting/cache behavior. |
| 03 | 38 actions, 30 scenes. Admission-based charting preserves later first charting. F3 armed-only gallery search and F2's scene-level disarm-choice restriction remain. Broader resolved-status predicates introduce no reachable peaceful undead resolution. Shares F4/F5 and shared limits. |
| 04 | 36 actions, 27 scenes. Admission-based charting preserves later first charting. F2 executable continuing-light disarm restrictions. Uses return routes labelled Withdraw rather than fake movement actions; source movement remains represented. Document need not auto-open on recommendation grant because a guarded read action is supplied. First-talk scene performs only the offer transition, followed by the offered scene; exact talk-time rerender is consumer behavior. Shares F4/F5 and shared limits. |
| 05 | 38 actions, 31 scenes. F1 active-chart restriction plus F2 executable light disarm restrictions. Correctly links its neutralized reward variants and differently ordered actor declarations. $.assets[0].subjects names only the site, not the stair: public-map entrance-only detail survives in source/report rather than a precise visual artifact; no leaked map was observed. Shares F4/F5 and shared limits. |

No run invents an Atacyl-alive fact, Jorvik army, fully-cleared lower complex, named loyalist faction, readable cipher, playable Rangers route, extra stairs/crawlway route, quality magic/armor bonus, new entry reward, campaign level cap, or executable behavior in text context/voice metadata. Those conclusions follow the frozen text references, declared routes and effects. They do not independently certify a renderer or consumer will obey them. Exact SRD creature references were preserved instead of simplified authored statistics, but actual enemy Command/Hold Person/Spiritual Weapon and all creature traits require separate engine evidence.

Coverage includes all five raw graphs, all action/scene conditions and effects, 27 oracle cases per run, every oracle inventory category, all eight edges, the stated fixed numerical values, source ownership, reward linkage and forbidden-inference families. Unresolved findings are preserved rather than repaired. No conclusion here substitutes for the procedure's five-run validation/composition and seeded-route requirements, hosted checks, BM14 presentation, BM15 journeys, or restart/save/replay evidence.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
