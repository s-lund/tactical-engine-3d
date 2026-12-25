# BM28-S Fireball consumer preparation

Worker/writer: `fireball-consumers` (the `fear_consumer_preparation` sub-agent).
Independent runtime/source/editorial reviewer: Root; approved ordinary-grid
preparation after reading the full module, filled contract, hook packet and
focused probe list. The registered radius description was corrected to match
the owned definition exactly, with an actual registration-equality check.
Publication base: `4f600ab3fed7249158e77365bf4bcdca8096e022`.
Only the assigned new module, tests and this iteration's documentation are tracked.
Shared integration proposals and synthetic review arenas remain in this worker's
ignored `tmp/fireball-consumer-v1/`. No source import/oracle inputs are changed.

## Source and accepted contract

Canonical [SRD 5.2](../../../rules/SRD_CC_v5.2.pdf): Fireball131;
Cover15, Damage16–17, Saving Throws/Damage spell rules106;
Metamagic66–67; Areas of Effect176, Burning177, Sphere188, Web174.
The full property checklist in [BM28-S](BM28_S_VERIFICATION.md) and
[G0](C5_L5_CONTRACTS.md) applies. Actual consumer seams follow
[G0 interfaces](C5_L5_INTERFACES.md) and [caster v2](C5_CASTER_CONSUMER_INTERFACES_V2.md).
The canonical PDF, rather than another edition or remembered text, controls.

The worker caught an earlier-version memory during independent source review:
the pinned Fireball entry contains no around-corners exception. Root withdrew
that memory and separately accepted p176's straight-line/Total Cover semantics.
All blast membership and Dexterity cover originate at the chosen point, not at
the caster. No source deviation is introduced by that correction.

Actual named-save acceptance also found missing production access metadata:
the accepted base had no `fireball` row in `srd/spell_lists.json`, despite the
earlier BM28-S worksheet's availability claim. The historical worksheet remains
unchanged. Root independently approved adding the freshly read source metadata
in the sixth shared hook. Actual `eligible()` still exposes ordinary rank-three
Fireball only to this release's Sorcerer5 slice; it does not open Wizard5 or
force a selection. Staged acceptance validates all nine prepared spells against
the real staged metadata, retaining the legal previous lower-level selections.

| Checklist property | Actual contract and status | Source |
| --- | --- | --- |
| Identity/class/access | Fireball, `fireball`, Evocation spell3, Sorcerer/Wizard source list; this release only ordinary selected Sorcerer5 access, never a universal grant. Existing lower picks remain. | `pdf`, bounded scope `user` |
| Cost/slot/uses/rest | Magic Action and one real personal paid3; shared paid/effective context; current represented slots only. Slots recover through existing rest consumers. | `pdf`; atomic replay `common-sense` |
| Concentration/duration/ritual/components | Instant, not Concentration/ritual; V/S/unpriced guano+sulfur M remains the accepted unpriced-component limitation. Existing Concentration survives except actual damage to its owner. | `pdf`; represented limitation `user` |
| Origin/range/shape/radius | Chosen point150ft; Sphere20ft radius; includes origin. Ordinary grid uses native5ft/Chebyshev and native clear-path/cover sampling. Measured support/airborne volume is held for Root's adapter. | `pdf`; grid adaptation `common-sense` |
| Valid/friendly/max/footprint | All living creatures, own/allied/enemy and downed, each actual full footprint once; dead excluded; no target cap or silent exclusions. Scenery uses separate authored object ignition. | `pdf`; identity projection `common-sense` |
| Preview/cancel/no-op | Backend aim/shape/affected lists. Preview/cancel no spend/RNG; invalid/stale/guaranteed whole no-effect refusal before payment. Mixed effects pay once. | `common-sense`, G0 |
| Save/DC/success/critical | Actual DEX vs caster's actual spell DC; success floor half; no attack/AC or critical dice. One common casting face list. | `pdf` |
| Damage/type/upcast/defenses |8d6 Fire +1d6 per effective rank above3; retained shared faces through Empowered/Cutting Words, half before actual typed Hurt/defenses/tempHP/death/Concentration. Arithmetic grants no higher progression. | `pdf` |
| Cure/heal/tempHP/forced move/condition | n/a: Fireball gives no healing, temporaryHP, cure, creature ignition condition or direct forced movement. | `pdf` |
| Object/terrain/light | Actual authored flammable unheld/unworn objects start burning; no blanket object HP destruction, material inference or floor-light radius. Durable burning clock/state/light consumers remain Root integration. Spell-Web's source-specific burning is separate. | `pdf`; actual state adapter `common-sense` |
| Already full/wrong condition/overlap/tags | FullHP still damageable; cure/wrong-condition n/a. Independent instant casts apply normally; adventure tags never supply flammability/defense. | `pdf`, `common-sense` |
| Metamagic | Actual Careful auto-save/no damage, Heightened selected one, shared Empowered original faces, Distant range only, Quickened bounded Bonus, Transmuted actual type; Twinned/Extended unavailable. Seeking n/a: no attack roll. Subtle retains component limitation. | `pdf` |
| AI/REST/persistence | No new automatic AI casting. Existing Cast/Decide/Settle transport, original-roll optional replay. Real Game/API/load tests required; no private callback serialized as a save. | `common-sense` |
| Icon/travel/impact/persist/pose/visual | `fireball` icon and projectile→point-area impact bindings; no miss overshoot. Root owns assets/frontend/browser, final beats and measured playback. Existing caster pose. Persist only for actual burning state. | `common-sense` |

Root independently reread and approved this Transmuted interpretation:
Transmuted changes the burst damage type; Fireball's separate flammable-object
ignition remains. The independent Burning hazard remains Fire. Spell-Web ignition
requires actual Fire exposure. Monster Web is a separate object and is never
automatically destroyed or conflated with an area.

User adaptation, relayed explicitly by Root on3 October: a burning object takes
one1d4 Fire tick per elapsed game round, including quiet travel/rest, rather than
having an independent Initiative turn. One authoritative persisted
`last_tick_round` prevents duplicate ticks/RNG across actor/caster/projection/load
boundaries. The typed snapshot helper retains actual damage after extinguishing;
only actual dousing/submerging/suffocating operations can invoke it. Root owns
schema migration, authoritative object identity/HP, shared clock and operations.
No supplied tick helper alone certifies those production consumers.

## Owned implementation and review boundary

`game_c5_fireball.py` supplies an explicit mixin with actual ordinary-grid area
preview/confirmation, actual selected ownership via the shared cast path,
slot/Action/Metamagic, real common saving throws and typed Hurt, point-origin
cover, actual placed-object ignition and source-specific spell-Web ignition.
Generic flat `_hurt` Web ignition is suppressed only while resolving this cast;
the validated actual volume supplies the complete exposure set instead.

The closed, strict, frozen `FireballPoint`, `FireballCreature`,
`FireballWebContact` and `FireballVolume` contract is Root's reviewed seam.
`_fireball_volume(caster, ability, aim_with_height)` returns actual aim, projected
cells, unique creature identities with point-origin cover, authored object IDs
and live height-filtered spell-Web contacts. Measured Web contact admission is
checked before spend/RNG. Root must replace the ordinary aim/enablement/volume
adapter together for measured arenas; this preparation refuses them honestly.
Root's approved measured sight point is5ft above each creature's current absolute
feet/support; no volume here pretends to implement that sight consumer.
Root's measured adapter will admit only authored five-foot height samples; it
must refuse arbitrary unsupported points rather than silently coerce them.

`BurningObject` is an immutable snapshot of one real authoritative object's
HP/defenses/burning/last-ticked marker, not another durable mutable object store.
Its once-only elapsed tick and source-defined extinguish transformations require
Root's atomic persistence/clock adapter. Ordinary scenery ignition currently
sets the real Unit's existing authored `object_burning`, without inventing HP loss.

## Checks and remaining acceptance

Initial focused check: **46 passed** (`focused-attempt5.log`,2.62s). These use
the real Game with test-local installation of the reviewed definition and actual
`SpellSelection`/`grant_selection`; no fake diagnostic Fireball grant is used.
The final focused fixtures additionally validate the full nine-spell selection
and explicitly install the proposed access metadata inside the test boundary.
Actual API/named-save acceptance uses production registration and the real
staged JSON, without that installation fixture.
Checks cover common faces/full footprints/friendly fire, exact payment, save and
typed damage order, held Concentration, downed/dead/charmed targets, whole/mixed
immunity, invalid resource/RNG preservation, point-origin cover/Total Cover,
actual optional Metamagic replay and source-Web ignition/cleanup. Typed volume
and burning snapshots check strictness, codec, duplicate elapsed ticks, defenses
and damage-preserving extinguishing. Failures and their fixture corrections are
retained in the ignored raw logs; no frozen oracle or source was weakened.

Final v3 integrated checks: **58 passed** (`snapshot-v3-focused-api-manual-attempt2.log`,
38.63s), covering46 owned focused cases,11 real HTTP dispatch cases and one real
campaign named save/load case. The actual Careful-plus-Empowered flow exercises
ordinary readiness, two retained optional decisions, one slot and exactly two
points on the same casting. Manual Empowered readiness correctly refuses because
the option is offered on its damage trigger. A protected creature takes0 while
another takes the retained common damage roll; both actual log entries keep the
same original/modified face list. The initial log-count expectation was corrected
to include the legitimate zero-damage entry; no production change was needed.
Refused intents preserve the current authoritative Runtime's resources, RNG,
revision and pending choice after rollback. Request retries and duplicate
playback acknowledgments apply no second damage/payment. Fresh Python processes
load named saves containing the original common dice or resolved pending burst;
replaying the same Empowered choice yields the same arena and personal resources.
These explicit synthetic arenas/character records do not claim earned levels.

The final staged shared-hook regressions also passed: **124 passed**
(`snapshot-v3-shared-access-regressions.log`,32.73s), exercising existing spell
access, selected-spell source guards, shared casting, sequential advancement and
Sorcerer/Paladin/Ranger consumers with the actual six shared hooks installed.

The ignored six-file shared packet is `tmp/fireball-consumer-v1/shared-hooks-v3.patch`,
SHA256 `5336f259bfdeace7f9f9301255ec3e1cd73b77b6c7d788e2637cd3f2889127ec`.
Its manifest is `shared-hooks-v3-manifest.json`, SHA256
`fa5d504cff0cd73cb55a70464bcd061e1740a0c2a97cffc2e149b871b2bc3448`.
Both describe base `4f600ab3fed7249158e77365bf4bcdca8096e022` and exact shared
Game, ability, area, Metamagic, optional-choice and spell-access changes.
The new ignored packet uses readable LF; historical tracked newline policies
and source/freeze files are untouched.

Full local root `scripts/verify.py` **PASSED** (`root-verify-attempt1.log`):
**3003 backend tests passed,3 skipped**,926/926 images decoded, source and coverage
tables, schemas, development/accepted imports, extension surfaces, authoring
freezes, catalogs, agent adapters, frontend route types, strict TypeScript,
zero-warning lint and all frontend assertion suites passed. Local browser work
remains exclusively Root's; this worker did not start a server or browser.
Publication requires commit/push and exact-commit hosted Verify; the final SHA/run is reported in the
handoff. Root must install the reviewed shared hooks and run CI on its integrated
revision. Actual measured volumes/sight, durable object clock/HP/operations and
light, monster-Web authored object exposure, dedicated visual inspection and the
real earned-player journey remain acceptance obligations. No BM28/G5 claim.

The worker performed a dedicated player-copy writing pass using the shared
guide. Root performed the separate source/continuity/editorial review of
description, refusal, save, damage and ignition messages and approved their
ordinary-grid scope after the radius-description correction. Dynamic Python copy
retains the current documented catalog-consumer limitation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
