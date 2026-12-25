# BM29 authored-object burning preparation

This five-file preparation defines a strict burning marker and adapters that use the actual Program, State, transaction Work, Game and RNG. It does not install the shared State field, Fireball dispatch, elapsed-time hook, save migration or measured quiet scene. Root owns those integrations. It is not a botanical import, source acceptance, G2 certificate, earned-party journey or visual acceptance.

The immutable checkout base is `868410c52f0985c07c3db401757aa2f05d175be3`. Only the new [consumer](../../../engine-backend/adventure/botanical_object_burning.py), [tests](../../../engine-backend/tests/test_bm29_authored_object_burning.py), this document, [prompt](../../../prompts/2026-10-04-blackmarsh-authored-object-burning.md) and [learning](../../../learnings/2026-10-04-blackmarsh-authored-object-burning.md) belong to this publication. All shared proposals and diagnostic composition are ignored scratch.

## Source and mechanics contract

The canonical source is [SRD 5.2](../../../rules/SRD_CC_v5.2.pdf): Fireball p131, Area of Effect p177, and Breaking Objects/Burning p178. The printed Burning clock is the start of the burning object's turn. The user explicitly chose one `1d4 Fire` tick per elapsed game round, including quiet time, for this engine's fixed objects. This is a declared adaptation, not a quotation of the printed clock.

| Contract field | Bounded behavior | Authority |
| --- | --- | --- |
| SRD name, section, English label | Fireball; Burning [Hazard]; sections/pages above | pdf |
| Machine identity and kind | Existing `fireball`, spell; this helper adds no selectable ability | common-sense: existing engine identity |
| Class source, spell level, access | Level 3 Evocation, Sorcerer/Wizard; actual selected access is checked by the existing spell consumer | pdf |
| Prepared/known/always-on | No helper grant; retain actual character spell selection and class access | common-sense: existing character consumer |
| Reuse/art key | Existing Fireball consumer/art; no new control, icon, projectile or sprite in this preparation | common-sense: ownership boundary |
| Cost, slot level, spend | Action; level 3 or higher slot; actual legal confirmation uses the existing action/slot primitive, cancellation spends nothing | pdf; common-sense: existing cancel flow |
| Concentration and duration | Fireball is instantaneous and not Concentration; burning persists separately until an admitted extinguishing event or destruction | pdf; extinguishing consumer remains outside this step |
| Uses/rest and ritual | No extra uses or ritual; existing slots are the only cast resource | pdf |
| Components | Printed V/S/M; ordinary components remain the existing engine slice; no new material inventory or debit | pdf; existing bounded engine policy |
| Shape/range/radius/origin | Point within 150 feet; 20-foot-radius Sphere at that actual point | pdf |
| Sight/energy | Area membership uses actual origin-to-location energy and Total Cover; no around-corners propagation | pdf |
| Targets and friendly fire | Creatures use their existing save/damage path; flammable objects neither worn nor carried ignite; no allegiance exemption | pdf |
| Max targets and partial area | All actual members of the admitted volume, each identity once; unaffected objects remain unchanged | pdf; common-sense: identity uniqueness |
| Footprints and measured contact | Full explicit body declarations and actual volume intersection; no guessed coordinates or flattened gallery | user: accepted physical geometry; Root-reviewed bounded validation |
| Preview/cancel | Existing backend preview/confirm/cancel lists; this helper supplies read-only source candidates, not area eligibility | common-sense: existing API |
| Attack/save/DC/success | Creature Dexterity save against actual caster DC, half on success; object ignition has no attack roll, save or burst damage | pdf |
| Critical | No critical hit for this save spell or automatic ignition | pdf |
| Damage/upcast | Creature `8d6 Fire`, plus `1d6` per slot above 3, stays in the spell consumer. Object burning is a separate `1d4 Fire` tick, with no object `8d6` burst | pdf |
| Object tick clock | First tick is the next elapsed round after ignition; stable round then object-ID order; cursor prevents duplicate settlement | user: elapsed-round choice; common-sense: deterministic cursor |
| Healing/temp HP/forced movement | n/a: no healing, temporary HP or forced movement added | pdf |
| Conditions/terrain | No creature Burning condition, fire aura, illumination, terrain or source-death cancellation added | bounded preparation scope |
| Immunity/resistance/vulnerability | Actual source-owned object damage primitive retains Poison/Psychic immunity and existing source defenses; no new Fire vulnerability | pdf; existing source contract |
| Cover | Actual volume/body intersections decide exposure; `cover_degree` is not blanket cover by object ID/kind | pdf; user: accepted cabinet geometry |
| Flammability mapping | Only actual own fixed wood AuthoredObject source with retained body declarations; projection flags cannot grant it; native Web is excluded | Root-reviewed bounded source adaptation |
| Transmuted spell | Retain separately reviewed Fireball object-ignition behavior; subsequent hazard damage remains Fire. Spell Web ignition still requires actual Fire contact | existing reviewed Fire/Aid contract; pdf: Web |
| Overheal/wrong condition/downed target | n/a to object ignition; HP0 objects do not ignite or roll more damage; existing creature path unchanged | pdf; actual source HP policy |
| Scenery/empty tile/caster in area | Source-owned objects only here; empty tile adds no object; creature/caster damage stays in actual spell path | pdf; bounded object scope |
| Ranged-in-melee/Concentration already up | n/a to automatic object ignition; existing spell attack/save and Concentration consumers unchanged | pdf |
| Overlapping/repeated ignition | Already-burning source object retains its original ignition and cursor; no extra tick or reset | common-sense: one authoritative marker |
| Adventure tags and enemy AI | No tag becomes an SRD condition; no new AI spell choice is installed | bounded preparation scope |
| HUD/art/playback/demo | n/a to this backend-only preparation; Root owns production controls, art and visual checks. No demo grant | explicit task ownership |

Printed dousing, submersion and suffocation extinguishing are not implemented by this helper. Root must retain that limitation when describing the larger Burning slice. No new extinguish intent is inferred here.

## Durable ownership and interval ordering

`AuthoredObjectBurning` is frozen, strict, extra-forbid and revalidated. Its only fields are nonnegative integer `ignited_round` and `last_tick_round`, with cursor at or after ignition. Booleans/floats and mutated model internals refuse. Root must nest it as an optional marker under the actual `AuthoredObjectState`; the existing HP field remains the sole durable HP owner. A marker on HP0 or a future cursor refuses admission. Reignition preserves an active marker. HP0 atomically removes the marker while preserving the existing damage-open container and durable object tombstone.

Every active marker must resolve an own actual Candidate8 AuthoredObject, container, encounter, allowed source room and explicit declaration. Source geometry is read from actual Program/package identity even when the party is elsewhere. Remote ticks do not move `state.location` or fabricate a Game or roster. Local projected objects must match the real owner, current Work/State/Program, RNG identity, exact runtime projection factory, HP, footprint, physical metadata, conditions and resources. Ignition independently preflights positive actual HP for every supplied volume key before any marker/projection write; a retained HP0 projection cannot receive a marker or cause partial ignition of an earlier valid key. The measured helper remains distinct from the authoring declaration protocol.

The actual `elapse_party_and_fuel` primitive is the sole elapsed-round writer in the ignored proposal. Each interval runs existing party/fuel effects, advances that actual clock once, then settles source object burning before the caller completes its owned-light check. Active burning cannot hide behind the party timed-effect optimization or a missing Work. Combat mode comes from the actual State, not a caller readiness/combat permission flag. After destruction there are no further object damage rolls. The original quiet simulation still needs Root's real measured scene coupling; aliases of party units alone cannot certify measured quiet admission.

Damage goes through the existing actual authored-object consumer. The proposed extraction accepts actual Program/State/ID and preserves its HP, defenses, open-container and damage semantics; it creates no on-death lore, reward, loot or noise rule. A post-interval key-open guard prevents a precomputed key row from overwriting a cabinet genuinely destroyed/opened during those elapsed rounds. Contents remain untaken. Completed authored Attack rounds rebind the actual current Work before settling one elapsed round; partial strikes do not tick time or dispatch completion effects.

The accepted cabinet geometry is `(5,10)`, footprint `1x1`, ground support/feet `0`, body `5`, solid, and target-sample offset `5`. Its sample at height 5 is a separately declared convention at the excluded top of the collision interval `[0,5)`. Cover depends on actual ray/body intersection. Source-v5 gallery support, ceiling, deployment and retained positions must not be flattened into the diagnostic ordinary grid.

## Replay and persistence boundary

Actions require `game.rng is work.rng`, actual owner State/Program identity, and `owner.burning_work is work`; non-None references alone are insufficient. Read-only candidates, volume validation and outgoing views never repair identities or mutate the RNG. The historical ignored replay join adopts only an equal-state RNG pointer after the actual optional restore, and refuses a differing state. It does not reset a differing Work RNG or copy an arbitrary State.

Root and the Revivify worker are preparing one canonical trusted baseline seam outside `Game.__dict__`. It must capture all relevant actual owner/context/effect and State values at the genuine optional baseline, preflight that provenance before restore, restore the actual State in place, then reattach the same Work/RNG/native authority. Root must prove mutation before Await, exceptional rollback, accepted Use/Skip and CAS exactly once. The standalone burning replay proposal and its passing subset are historical preparation evidence, not a certificate of that combined seam. No copied Work may become authority.

The required durable release order is existing State6, genuine refreshed Revivify/native-corpse State7, measured per-location receipts State8, then a Root-owned burning successor (likely 9). Existing evaluated schemas/digests remain byte-identical. The ignored current-save negative `incomplete_campaign_snapshot` is retained: missing nested burning data is not default-repaired, and the current stage does not certify a fresh named-save/load of active burning.

## Exact dependency and proposal pins

| Authority | Exact revision / provenance |
| --- | --- |
| Canonical binary SRD | Raw SHA256 `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`; binary raw hash/Git blob only, never LF normalization |
| [Source-v5](BOTANICAL_AUTHORING_V5.md) | `b92f2c1c2a0c5cb50cb94372be95fe3ae60027dd`; blob `439e324159f6ca9c1a9d46c1f529d1afdb15ac60`; Git raw SHA256 `fd136481a4df82844f632881bf7851eff8952b986fb58dffd28eb182e2956c9e` |
| [Declaration protocol](https://github.com/s-lund/tactical-engine/blob/40946b437f2e61687710dc574295880312ae0720/engine-backend/adventure/botanical_scene_declarations.py) | `40946b437f2e61687710dc574295880312ae0720`; blob `b42fe90ea52b964571322a7401a6a268df0b2d0e`; raw SHA256 `35610dd8721add7f8a80ea1c30bb5651ebb985dfea68b5fbf7ee886a640c298f` |
| [Actual Fireball consumer](https://github.com/s-lund/tactical-engine/blob/85aa5dc2a38089b2ef2aea346e2460a805103691/engine-backend/game_c5_fireball.py) | `85aa5dc2a38089b2ef2aea346e2460a805103691`; blob `7e6aea1738cff85ab290ff27ee9a4a3bc2754ac2`; raw SHA256 `e8201dd2876905e5fe89ef6ad389d1f953a7c41c36c568ad1571b83c0f6f5b51` |
| [Fire/Aid source review](https://github.com/s-lund/tactical-engine/blob/b1dfb157f1e743744b82cbe2694d996f9fbfb904/docs/adventures/blackmarsh/BM28_FIRE_AID_INTEGRATION_REVIEW.md) | Exact `b1dfb157f1e743744b82cbe2694d996f9fbfb904`; Area/Burning locator correction 177/178 |
| Original frozen 74-input receipt | `full-verify-attempt2-inputs.json`, raw SHA256 `e993527d8a41a969ecaf4655ceed20a39896f37f99b0847a43523ab1b218ffaa`; retained unchanged |
| Compatibility successor 79-input receipt | `full-verify-attempt3-inputs.json`, raw SHA256 `8b6f6c4684382f2418bd4cc29e4acad507e87c996400f71236bcac0c44333ff8`; 37 raw-checked backend sources staged separately |

The receipt files resolve under `tmp/blackmarsh-parallel/measured-runtime-integration/tmp/root-measured-assembly-v1/`. They were unpublished Root preparation when pinned. Their Source scope and failed full attempts are not replaced by another successor or a claim of certification.

The ignored packet is `tmp/authored-object-burning-v1/`. Its original frozen `review-v1/pins.json` raw SHA256 is `bd31a61d2cfb6ba16a1b5e6e01ef06cba17aaf5affc6a53aeb344d88ef32f166`. The corrected successor `review-v2/pins.json` raw SHA256 is `4a22e4f6abddfa4ba52d241ee3d87ff6bfafe5d5662a09159252686c11e56926`. Cumulative shared patch bytes are unchanged, SHA256 `543c88d3f555434e1e6e870e200cd3ef028460d9bfe650eb1ef10c38b3b5d4c3`. Each packet includes exact before/after bytes, two owned source files, diagnostic probes and 59 dependency records. Original owned-inputs-v1, earlier patch versions, raw receipts and failed logs remain immutable. This scratch packet is not included in the tracked publication.

The exact proposed shared write-set comprises 22 backend paths: `adventure/candidate_v8.py`, `candidate_v8_validation.py`, `botanical_state.py`, `district_services.py`, `district_timed_light.py`, `district.py`, `district_healing.py`, `district_v7_operations.py`, `district_v8_operations.py`, `district_document_study.py`, `botanical_operations.py`, `district_object_round.py`, `botanical_persistence.py`; plus `game_authored_object_attack.py`, `game_authored_object_measured.py`, `tactical_checks.py`, `game.py`, `game_c5_fireball.py`, `srd/abilities.py`, `srd/metamagic.py`, `srd/status_catalog.py`, `srd/spell_lists.json`. Root alone may integrate them. Save migration/version/schema paths are deliberately not part of this historical 22-path patch and remain a later reviewed Root release.

The full staged read-set is the exact base's backend and text catalog plus the separately pinned 37 Root runtime sources, two published protocol/Fireball sources, unchanged focused-party build fixture and accepted opening/undercastle/lowerworks/retired-undercastle packages. These are genuine dependencies, not botanical raw trials. Actual clock callers traced through ordinary actions, travel, encounter checks, paid hero operations, document study, botanical traversal/unlock, healing, light/rest/equipment, completed object rounds and combat settlement. Combat light management itself spends actual action/bonus resources without independently advancing an elapsed round; outgoing equipment/light views do not tick the clock.

## Verification and remaining gates

Owned unintegrated checks: `45 passed` (`owned-focus-attempt4.log`), including genuine retained-HP0 hook refusal; the earlier 44-case passes remain retained. They exercise strict marker fields, mutated internals, actual public Game/Work identities and honest refusal where future declaration/State consumers are absent. They do not install a fake session subclass, monkeypatch dispatch or grant capability flags.

Ignored composition: `24 passed` plus `2 passed` object-round checks, in separate retained logs. Those use the actual public production classes with explicit staged joins, synthetic strict declarations and genuine unchanged fixtures. They prove first/final/duplicate ticks, HP0 cleanup, off-room ownership, real paid Fireball/Empowered Use/Skip and exact RNG/slot settlement, wrong-decision rollback, CAS loss after elapsed settlement, owned-light fuel boundaries/interruption, read-only refusal, taller-body refusal and completed-round Work rebinding. The latter two checks preserve the original pending/outer Work until commitment.

Maintained regressions: a first staged run had `89 passed, 1 failed, 12 errors` because accepted package files were absent; the next had `90 passed, 12 failed` because presentation also reads retired undercastle@2. After exact Git dependency pinning, the unchanged API suite passed `12/12`. These are separate runs, not one invented aggregate result. Failed API creation returned 503 before any object operation; no middleware, route or validation guard was weakened. All failure logs remain retained.

Ten bounded Fire-height probes passed through the genuine existing botanical arena constructor and actual public Fireball wrapper: gallery/ground layer inclusion, excluded tops, missing-height refusal and Fireball's independent exposure path. A separate actual two-source HP0 test passed, preserving State, units, clock and RNG with the valid source key first and destroyed source key second. The combined 11-case run and final one-case HP0 rerun remain separate logs. Earlier wrong-fixture-ID and incomplete-context attempts remain retained; the positive probes use actual initialized geometry, without a context guard bypass. They cannot certify measured Fireball/source-cabinet admission.

Root default local Verify passed on the frozen five-file preparation: `3644 passed, 3 existing skips` in `1267.65s`, all remaining default stages and `936/936` image decodes passed. The complete UTF8 log is `tmp/authored-object-burning-v1/default-full-attempt1.log`; `default-full-result-v1.json` records its raw hash and the successful rehash of all five original inputs and review-v2 before this doc-only result update. This default run does not install or certify the ignored shared integration. Scoped diff/link/whitespace review, five-file commit/push and exact remote SHA confirmation complete publication. Hosted Actions are explicitly waived by the user and remain disabled; no hosted pass is claimed. Root must still install actual measured Fireball energy contact, persistent quiet frame/clock, complete canonical replay restoration, versioned save migration, production dispatch and actual browser/earned acceptance. Original sources, catalog, contract1–6 and freezes remain unchanged. No botanical raw trial, private expectation, golden or oracle was read.

Writer and separate editorial pass: `/root/g2_v3_contract_review`, same agent. Contract reviewer and shared integrator: Root. No independent model or visual review is claimed for this preparation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
