# BM26b: Candidate8 source and minimum-consumer admission audit

4 October 2026. Independent reviewer: Codex worker
`/root/botanical_v4_readiness`. Documentation base:
`3d1cc43f6f3b4178a322b8b0c2a0127a4ab49708`, branch
`codex/blackmarsh-candidate-v8`. Root owns source promotion, shared runtime,
transport, frontend and final verification. **G2 is not accepted.** This review
does not authorize a generator run or certify a botanical candidate.

The read-only Main snapshot is commit
`79ff299aa81d679333fc1fd8fa1c511953b766b7` plus Root's uncommitted integration,
observed at **2026-10-04 13:30 UTC**. Root continued integrating during review;
the fingerprints below describe the inspected bytes, not a published runtime.
No private expectations/oracles, old raw candidates/evaluations or golden
botanical candidate were consulted. No source YAML or candidate was authored.
This reviewer remains permanently ineligible for fresh generation.

## Authority and inspected interfaces

The approved source consists of [v4 authoring authority](BOTANICAL_AUTHORING_V4.md),
[public accepted-dependency surface](botanical-dependency-surface-v4.json),
[one-label supplement](../../../content/text/supplements/blackmarsh_botanical_authoring_v4.yaml),
[writing review](../../writing/blackmarsh-botanical-authoring-v4.md),
[source prompt](../../../prompts/2026-10-04-blackmarsh-botanical-authoring-v4.md)
and [source learning](../../../learnings/2026-10-04-blackmarsh-botanical-source-authority-v4.md).
Original [G1 contracts](BOTANICAL_CONTRACTS.md), [manuscript](BOTANICAL.md),
[design](BOTANICAL_DESIGN.md) and [v3 mapping](BOTANICAL_AUTHORING_V3.md) retain
their authority except where v4 explicitly corrects or extends them.

Readiness was checked against actual Main
[Candidate8 types](../../../engine-backend/adventure/candidate_v8.py),
[native validation](../../../engine-backend/adventure/candidate_v8_validation.py),
[composition dispatch](../../../engine-backend/adventure/composition_current.py),
[DistrictSession](../../../engine-backend/adventure/district.py),
[v8 consumers](../../../engine-backend/adventure/district_v8_operations.py),
[document study](../../../engine-backend/adventure/district_document_study.py),
[object rounds](../../../engine-backend/adventure/district_object_round.py),
[object targeting](../../../engine-backend/game_authored_object_attack.py),
[native Web binding](../../../engine-backend/game_monster_web.py),
[botanical operations](../../../engine-backend/adventure/botanical_operations.py),
[API](../../../engine-backend/campaign_api.py) and
[player adapter](../../../engine-backend/campaign_player.py).

The separately published preparations are
[Candidate8](BM26B_CANDIDATE_V8_PREPARATION.md) at `0478cd86e62a8cda39ba2d1f35a48a8567178b91`
and [timed study](BM29_DOCUMENT_STUDY_PREPARATION.md) at the documentation base
above. Their focused/full results are their own evidence; they do not certify
Root's changing integration. Historical Candidate1–7 checkers remain frozen.

## Source-to-interface and actual-handler matrix

Line anchors refer to the inspected source files. “Present” means an actual
typed consumer was found; it does not mean a complete botanical input passed
admission or a player journey passed.

| Source obligation and exact anchor | Typed interface and actual consumer | Admission result / required boundary |
| --- | --- | --- |
| Opening@1 → undercastle@3 → lower-works@1; v4:98–126 | `Extends` read/attach declarations; actual `compose`, `v5_import_issues`, `Program.owner` | Present. `site.bm.castle` belongs to opening@1; gate and Ilvaren belong to undercastle@3. Imports never acquire ownership. The full lower-works extension has `sites: [site.bm.undercastle]`; castle is supplied transitively. A gate-only empty site list needs actual composition proof. |
| Eight locations, unique actors, exact eight flags, independent quests/facts; G1:68–103 | Native owned tables, closed condition/effect IDs and composed owner map | Present. Read-only actor conditions may name exact declared imported Ilvaren at his real gate; own completion, learning and reveal writes remain owned. No inspection flags may be added merely because v7 lacked completion. |
| Container noun, physical association; v4:44–75 | Required `Container.name` TextRef `bmb.name.cabinet`; optional `Cache.container`; own same-location container validation | Present for identity/open-state association. The new approved noun is valid locked/open/damaged/destroyed/emptied and grants no hidden contents. Equipment and atomic two-potion contents remain independent. |
| First eligible lit optional cache inspection10r, DC14, persistent no retry; v4:77–96, G1:348–357 | Strict integer `Action.duration_rounds`; `InspectCache`; real cache attempted/roll/revealed/item storage | Present. District checks full-duration fuel before the real party Perception rolls; inspection requires actual open container, light and eligible visual inspectors. Repeat/stale refusal must spend no clock/RNG. No extra `SkillCheck` duplicate inspection is needed. |
| Optional equipment collection also needs actual light; v4:55–64 | Actual `District.collect_cache` → `services.collect_cache`, capacity/once/open-state guards; player cache projection | **Gap found:** inspected collection checks opened cabinet, revelation, untaken state, location and capacity, but never light. Player cache projection likewise only checks container open. Reuse the associated actual container's `requires_light` for bounded v8 collection and backend control visibility; preserve existing unbound-cache policy and zero collection time. |
| Required structural fields and source clocks; v4:129–158 | Strict model, explicit required non-null `Message.when`, `Container.name/lock/force`, `Force.method/adaptation`; native schema | Present. An unconditional message needs `Always`; omitted and `null` are both rejected. Source clocks are integer values, including explicit outer hero-operation0. The inherited `Force.method: no_roll` is structural; it does not authorize a cabinet HP bypass or invented lockpick action. |
| Offer/accept/refuse, full/partial/abandon, independent post-terminal work; G1:261–269 | `Transition`, own quest conditions, reward variants and committed observations | Representable. Disjoint `from_states`/`to_state`; first pickup unavailable→active separately from later pickups. Charts and independent delivery/safety/access work cannot require active survey after a terminal report. Chosen zero reward variants remain durable. |
| Four paid charts10r, actual visual witness, light, guarded scene resolved; G1:266–269; v3:69–76 | `VisualWitness`, recursive `All/AnyOf`, `EncounterStatus`, `Light.minimum_rounds`, ordinary fixed action and `Learn` | Present. Author each exact source prerequisite and whole-duration minimum10 light; no implicit chart reward, new flag or outdoor-only replacement of residence/cottage observations. |
| Reliable ledger1lb, sample record1lb, key0.1lb; first/later pickup/delivery; G1:270–278,299–301 | Actual `ItemSource`, source status/carrier, transfer/capacity, `TakeSource`/`ConsumeSource`, own quest/reward transaction | Present. First pickup does not learn; delivery consumes the exact actually carried source atomically. Returned/re-picked source cannot reopen a delivered quest or pay twice. |
| Original unrecovered Herbarium method read10r; G1:275–278; v4:162–185 | Ordinary own timed room-read action, `Learn`, source-available/location/light/visual predicates | Representable separately from portable study. Guard the actual original source at Herbarium, learned fact absence, visual eligibility and full10 light. Once the source is taken/consumed, no fabricated second room copy remains. |
| First learning while actual ledger carried at any quiet location10r; v4:171–185 | Reciprocal `Item.document` / `Document.source`; portable `Document.study`, strict10 `DocumentStudy`, own fact, actual selected carrier | Present in Main. Study MRO, API intent/union/dispatch, schema and backend-derived controls were joined during this review. Source availability is conjunctive with the actual carrier, not globally true because `portable`. Learned fact survives delivery; display/redisplay teaches nothing. |
| Whole-duration owned light and eligible reader; v4:88–92,162–185; manuscript:265–271 | Existing `services.has_light(duration)`/`elapse`, study pre/post reader checks | Exact10 fuel and insufficient9 have published native probes. **Unverified temporal boundary:** a different qualifying light bearer may acquire damage/incapacity during `elapse`; study rechecks its reader/carrier, but not an interval-level bearer proof. Ordinary timed source actions also need truthful interrupted-light/eligibility evidence. This is a verification/consumer boundary, not new clock or LOS authority. |
| Paid outer shutter inspection precedes DC14 Stealth isolation20r; G1:279–286; v3:100–106 | `ActionCompleted` referencing an own inspection; `EncounterCheck`, actual alert latch/attempt, optional replay | Present. Completion uses durable `used_actions` for any committed v8 action independently of `once`; repeatability does not erase paid prerequisite evidence. v7 direct override calls successor resolution/completion when it inherits v8. Inspect is not replaced by an extra ninth flag. |
| Paid glasshouse inspection10r precedes voluntary agreement20r; living visible actual speaker; G1:287–291; manuscript:194–204 | Own action completion plus `ActorVisible`/`ActorOutcome`/`VisualWitness`; fixed `ResolveEncounter` | Present. Action, scene, display, confirmation and Use/Skip replay must evaluate the same recursive predicates against actual Program. Quiet visibility reuses current-location, alive outcome and existing light/visual eligibility; it introduces no new quiet LOS/range rule. |
| Court inspection10r activates safety; learned method + documented samples permit20r agreement, papers may be delivered; G1:292–298; manuscript:216–232 | Quest transition, exact existing `samples_documented`, fact condition, actor eligibility and own encounter resolution | Present. No carried-paper condition after delivery. Ordered vents30r → drain30r → frame40r use the exact three flags; final campaign fact is `experiment_isolated`. Wrong order/repeat refuses atomically. |
| Peaceful/combat/departed method claims and preserved non-alive outcomes; G1:317–346 | `Encounter.resolution_reward_variants`; actual `_resolve_encounter` and combat callback | Present. Nonempty mapping covers explicit resolves plus native combat entries: `StartEncounter`, `EncounterCheck.failure_encounter`, legacy force noise and authored-object damage noise. Missing method refuses before default payout; empty maps preserve historical behavior. No equal-budget rule is imposed. Peaceful resolution preserves dead/unconscious/departed members. |
| Safe access personal supply, scout20r, repair100r, preparation100r, detour100r; G1:148–153; manuscript:130–151 | Actual six botanical operation handlers, own operation definitions, real personal gear/currency/attempt revision, shared checks | Present. Scout checks actual jump≥5ft and returns without party travel/chart/XP. Repair consumes two personal spikes only on success, retains Rope, records failure/re-preparation; repair/detour share one2400 event with status-preserving variants. Outer action0 delegates exact operation time. |
| Retained-key unlock10r, light, personal carrier, no roll/noise; G1:153 | `UnlockContainer`; actual `BotanicalOperations.unlock` | Present. Key source/item/actual selected carrier, actual locked cabinet and full10 light are enforced. Key remains; opening grants neither optional contents source. New quiet movement/position semantics still require the bounded joins below. |
| Cabinet real AC15/HP10 attack, one Attack round/Extra Attack/settled noise; G1:154,167–199 | `DamageAuthoredObject`; actual `DistrictObjectRoundMixin` and `GameAuthoredObjectAttackMixin` | Real pending round machinery is present: actual action classification, first target, remaining legal strikes, resources/RNG, acknowledgement/Finish,1-round settlement and post-settlement noise. **Production frame still refuses**, and current ordinary-grid binding rejects the declared gallery. Constructor recognizing the round mixin does not supply a real scene frame. |
| Cabinet ground(5,10),1×1, body5ft, solid, actual-intersection sight/cover; user answer relayed4 October | Existing c8 object inherits v6 `AuthoredObject`; actual `ObjectPlacement` supplies origin/footprint | **New successor source and typed join required.** Inspected object fields contain no placement/body/sight declaration; projection does not prove these choices. No implicit default body/solid/LOS may substitute for approved source data. Source-owned geometry must flow into actual collision, target range, sight and cover. |
| Quiet first Herbarium entry from southern formation; actual charged approach, retained positions/actions/loads/postcombat; user answer relayed4 October | Actual location scene frame, backend paths/full footprints/effective speed, durable actual position storage | **New successor source and actual consumer required.** Both consequential choices are now answered. Name the bounded first-entry/approach/retention policy explicitly; walking costs `ceil(path_feet/effective_speed_feet)`, minimum1. The existing Web-only aftermath position table is not proof of general quiet position retention. Do not regenerate formation on every action/load or normalize postcombat origins. |
| Source Herbarium15×15 gallery10ft, walls/handhold links/ceiling20ft; G1:390–460 | Typed `ArenaGeometry`, actual botanical arena and measured movement owner | Measured arena preparation exists. **Object/Web preparation remains bounded to flat ground in inspected code**, rejecting any nonzero `Grid.heights`; it cannot certify this Herbarium even for a ground cabinet. Root must join actual measured targeting/contact/scene frames without flattening gallery or admitting unsupported flight. |
| Retained Web destruction and approach; G1:155–156,469–529; manuscript:253–263 | `FreeRetainedWeb`, `ApproachRetainedWeb`, `RetainedWeb`, result-only `TargetWebDestroyed`; real HP/tombstones/aftermath | Free operation has real round preparation but the frame/geometry gaps above. Approach has no production botanical handler and refuses runtime admission. Preserve actual target context, supported origins/contact/source Restrained, reachable path and charged rounds. Contextless target selector is never true for scenes/routes; resolved messages are ordinary persisted TextRefs. |
| Native encounter at a declared noise location | Actual owner/encounter/location Web binding | Inspected Main accepts `encounter.location` or declared `noise_locations`, fixing the earlier noise-only-location preparation limitation. This does not release measured geometry or let arbitrary locations claim encounter ownership. |
| Exact travel costs/admission, known-only disclosure and actual L5 annex gate; G1:111–122,302–311; manuscript:113–128,234–251 | `Route.requires`, strict route rounds, `ConfirmedPartyLevel`, own `RevealLocation` in result/on-talk | Present. Offer reveals known annex location without visit/travel/admission; acceptance admits it separately. Actual supported quartet Unit/record/selections must be confirmed L5;6500XP is insufficient. Annex scene900 and report40gp are separate claims; return route is not gated by victory/active quest. |
| Rest/light/state/history/Life Drain; G1:201–256,531–546; manuscript:253–278 | Actual services, schema6 durable fields/digest/migration, pending-round quiet guard | Existing consumers/storage are present; real integrated load/old-save/no-respawn/retained-position evidence remains required. Apron Short Rest600r, town normal Long Rest, regional travel1800r each way; no reset/refill/endings invented. Pending object round cannot be saved or bypassed by unrelated quiet intents. Severe BM23 Life Drain remains unchanged. |

## Narrow pre-G2 corrections

1. **Add a successor source supplement without rewriting published v4 bytes.**
   Record the user's cabinet origin/footprint/body/solid/intersection choices and
   quiet first-entry/approach/retained-position choices. Preserve the measured
   gallery, ground access, exact control graph, source clocks, eight flags,
   ownership surface and approved text. This needs no additional identity or
   mechanics question: the two consequential geometry choices are answered.
2. **Finish source-owned geometry and actual operation consumers.** Admit only
   typed, owned, validated scene placement/body/blocking data. Provide the real
   production object frame and approach handler; join the measured object/Web
   adapters, complete party origins/support/contact, effective-speed path/time
   and real postcombat/load retention. Preserve the intentional unsupported
   flight/volume refusals. The current flat preparation and synthetic adjacent
   positions cannot be declared minimum support.
3. **Enforce source light for bound-cache collection and prove timed boundaries.**
   Apply the actual associated container light rule in collection and backend
   affordances. Verify whole-duration light/eligibility, including exact expiry
   and a separate bearer becoming ineligible during timed effects, through real
   District/Player services. Do not silently weaken source wording or claim an
   unexecuted negative already passed.
4. **Keep room-read and carried study authoring distinct.** Preserve the guarded
   original room action and the explicit portable10r actual-carrier study. The
   final guide/schema/control record must include reciprocal item identity,
   `Document.available_when`, strict scalar/nullability, solver availability,
   consumed-source suppression and no learning from display. Main's inspected
   native schema and API/MRO now agree; Root owns focused/full/UI acceptance.
5. **Freeze only after actual joins and guide/source/schema consistency review.**
   Prove real composition with the exact three accepted providers, actual
   operation support and recursive predicates. Then Root may create a new
   immutable complete source/input packet for five fresh contexts. This audit
   supplies no YAML recipe, hidden expected-output template, oracle or repair of
   an old candidate. Initial failed generations remain historical evidence.

Routine choices already locked by source/SRD include the paid inspections,
DC14 shutter check,10r study/cache, actual capacity/once semantics, printed
Attack/Magic classification, source-owned Restrained, method-specific claims,
disjoint transitions and exact travel/repair/control clocks. Their implementation
does not justify another permission request. Missing tactical/body/quiet geometry
was consequential and has now received explicit user authority; implementation
and truthful typed source declaration remain separate work.

The BM24 decisions stay intact: botanical0814 first; Champion/Draconic/Life/Thief
L5 first; actual earned2775 plus15000 party gives6525each with real advancement;
optional connected arcs; severe BM23 Life Drain unchanged. No annex selection,
reward, rest or readiness is inferred from this documentation.

## Fingerprints and verification boundary

Approved source LF SHA-256 values matched Main during this review:

| Source file | LF SHA-256 |
| --- | --- |
| `BOTANICAL_AUTHORING_V4.md` | `a2b0928bdc3223b41dc3c059f35bdb1eaa6da841b2553b5f93cddf635aeeed11` |
| `botanical-dependency-surface-v4.json` | `9e1d91e54ded1d40e2fc82e52e0b58411918d5c131990072dfe54d5411f06a5b` |
| `blackmarsh_botanical_authoring_v4.yaml` | `a9d4de5ddc6399f015b9526c7ddd52e8526de61664d160919e82ca090bbb17c3` |
| `blackmarsh-botanical-authoring-v4.md` | `ca44be0f605dac0730d9a7f49474ed640ee415d0987a192cdb45a36933319ac7` |
| source prompt | `b51f80aa17390821346f12a528976fed336e4173a3f727963c235f28612274cc` |
| source learning | `58590805144dacddc141c5f2b3c595225d5b1862c2dff7e37521c608a82f01fc` |

Inspected ignored preparation packets remain in this checkout under
`tmp/candidate-v8/`: shared hooks LF SHA
`87d200abf468bc6c2fd0ebd2f0e3e089e38b9aeeb9c663f98a81e434feee4b1a`;
document-study hooks
`0e159e74469a12790ab309bdd15232b671a0415d816905666cb086e00d8251d5`;
complete corrected reward-method hooks
`e1cd431d4df5f5a29ed3afb72cd4769c86a27346fdd32f8d5b0125ec45325658`.
The incomplete reward attempt1 and its pins remain preserved. Its corrected
clean-apply receipt has LF SHA
`9e67c4cfc1af7d0ba4ff1164f4f0b8de61f3cf1ce93cf7feb9dddef4437cfce3`.
Use the complete predecessor-relative patch, not the incomplete earlier packet.

The actual read-only import probe found native schema equality, exported
`DocumentStudy`, API `StudyDocument` and real MRO order
`DistrictObjectRoundMixin → DistrictDocumentStudyMixin → DistrictV8OperationsMixin
→ DistrictV7OperationsMixin → _DistrictSessionBase`. It also confirmed that the
inherited authored-object fields lack approved placement/body/sight source data.

| Inspected Main interface | LF SHA-256 at snapshot |
| --- | --- |
| `candidate_v8.py` | `beddad84fd4317adcab2020bff3013237cd34ebd721d884fecdef6d1bd758215` |
| `candidate_v8_validation.py` | `48345b31866cabb60bd3acc54201a0a394f24efc835ef7c1e9f883d5aa1c0b25` |
| `district.py` | `ab223c7d3b3d6392ca3ba2eda7ee4f043bab682102581a8bbb31b6cf5fc516c8` |
| `district_object_round.py` | `e34e85d47ce0ce624e704496be0a0005611f3fec2e34ea3cea089c5b757403bb` |
| `district_document_study.py` | `bd88d9cd63b5a33ff21d691d7f6cca57667ae525513bf5d1d1ac0fe9b2afa05c` |
| `game_authored_object_attack.py` | `bf515277364c637b7edc57ae46faf9ea0e0b7d9a447c41a547920a80132c8356` |
| `game_monster_web.py` | `f92bac85b43263ca3c2ecdd1dfad8832f8c1bfb5014e16e224557b2230c60e1d` |
| `v8.schema.json` | `8dcad73f0350d81bd9c8f4bba1be37c4ef31f7108b1d3194e5bd72001d0d8fa3` |
| v8 authoring guide | `6443ed42eac8b4dec4b5084f1307ac30cf3aaaa686c7b7f3651c2376e17cf8ea` |

This documentation step checks links against the published Main source corpus
and this checkout's own published preparation files, plus scoped diff/whitespace
and write ownership. It runs no heavy verifier, browser or service. Root's
ongoing focused/full/visual/player checks remain separate. Hosted Actions were
explicitly waived by the user and disabled; no lookup/retry/wait or PR occurs.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
