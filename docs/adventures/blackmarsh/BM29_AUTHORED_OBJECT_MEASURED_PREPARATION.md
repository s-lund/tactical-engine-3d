# BM29 measured authored-object preparation

Worker base: `d34ce3df75465359870da31373f43d0c6079c69f`, branch
`codex/blackmarsh-authored-object-measured`. Root is the separate source and
integration reviewer. This is preparation; no installed source frame, shared
runtime, quiet persistence or player acceptance is claimed.
Hosted Actions are explicitly waived and disabled; no PR or Actions request.

## Proposed typed placement and body contract

The actual G1 cabinet definition supplies AC15, HP10, Poison/Psychic immunity,
its container and noise encounter, plus the held-melee attack/action-round
policy. It supplies no tactical origin, footprint or collision height. Neither
its picture nor location ID can supply those missing declarations. Root must
author and review a real physical frame before production binding. Root later
relayed the user's explicit cabinet geometry: one five-foot-square footprint at
`(5,10)`, ground support and feet0, body5, solid. Sight/cover must follow actual
body intersection. This answer supplies those source geometry values; it does
not certify the generic helper's synthetic gallery probes or production scene.
The explicit `total` obstacle degree in diagnostic fixtures is a bounded ray
classification input, not a kind/ID bonus or an additional claimed user answer.
The user also approved first-entry southern formation and real backend approach
paths costing at least one round by distance/effective speed, with later actions
and loads retaining actual positions, including postcombat positions. Root owns
that persistent scene and approach consumer; this helper supplies no quiet origin.

The new immutable Pydantic `MeasuredObjectPlacement` requires every field below;
it has no geometry defaults. Integer fields are strict, rejecting booleans.
It belongs to a derived owner binding and does not become a second HP or State
table. The caller supplies a complete exact object-ID mapping for the actual
current location and encounter.

| Field | Proposed declaration and validation | Source |
| --- | --- | --- |
| `object_id`, `location_id`, `encounter_id` | Exact authored object, local location and actual initialized measured arena; dictionary key equals object ID. | existing G1 identity; Root-approved validation policy |
| `position: tuple[int,int]` | Actual minimum XY footprint origin, never guessed from the location, art or recipient. | explicit user geometry for cabinet; required future authored frame for other objects |
| `footprint_w`, `footprint_h` | Explicit whole-cell dimensions1..8; every cell must exist on one unblocked supported surface. | existing ObjectPlacement bounds; user cabinet1x1; future authored frame otherwise |
| `support_feet` | Explicit absolute support height, equal to the unchanged full-footprint `_support` result. | user cabinet0; future authored frame otherwise; Root-approved validation policy |
| `foot_feet` | Explicit absolute physical feet, equal to support in this first bounded fixed-object slice; gallery10 is diagnostic only. | user cabinet0; future authored frame otherwise; Root-approved bounded policy |
| `body_feet` | Explicit positive measured vertical extent in five-foot voxels; top must not exceed an actual declared ceiling. No Size-to-height inference. | user cabinet5; future authored frame otherwise; Root-approved bounded policy |
| `solid: bool` | Explicit collision declaration. A live solid object contributes its exact half-open `[foot_feet,foot_feet+body_feet)` body to real movement/fall geometry; no walking/support grant. | user cabinet solid; future authored frame otherwise; Root-approved bounded policy |
| `cover_degree` | Explicit `none`, `half`, `three_quarters` or `total`, using existing nonstacking cover and genuine solid-intersection consumers. No scenery-kind default. | required future authored frame; existing cover policy |
| `target_sample_offset_feet` | Explicit5 preserves the existing object-target sample at feet+5. It is independent of the collision body's half-open upper boundary. | existing target sample; Root-approved bounded policy |

The proposed first slice requires supported fixed objects. Airborne caster and
recipient layers remain actual paid Fly states; no suspended cabinet or object
Fly/falling behavior is inferred. If Root needs an elevated fixed object above
its underlying support, that requires a separately explicit reviewed mounting
contract before admission. Uniform feet+5 is the accepted creature sight sample.
The existing object target sample is separately declared and remains feet+5;
for a5-foot object it lies on the excluded top of the half-open collision body.
Its targeting sample does not infer or alter physical collision height.

Binding uses the actual public GameSession, actual Program and actual State.
The context location must equal actual State.location and be the encounter's
primary room or one of its explicitly declared noise rooms, owned by the same
package. Object/container/placement remain exactly local to that actual room.
This allowance never moves the party or substitutes another room's geometry.
Program identity, package/local ownership, exact object/container/noise IDs,
actual HP row and authoritative container opening state must agree. State party,
records, GameSession units and RNG remain their actual owners. Placements are
immutable declarations; disposable projections may be rebuilt, but HP/resources
and source ownership are never reconstructed or installed from a copy.

The common projection factory derives typed `AuthoredObjectUnit` from this
binding and the real HP row. Each action, body/frame read and damage operation
revalidates exact type, actual roster identity, complete footprint, physical
metadata, defenses, object flags and resources before spend or normalization.
Validated HP0 pending projections are non-solid; durable HP/container state
persists and settled destruction never resurrects a projection. Unknown scenery,
missing live projection, mismatched placement/source and stale/corrupt object
metadata refuse. The native Web consumer must validate and coexist with these
same typed objects, preserving its own independent contact/HP authority.

## Required actual consumers and held gates

Only five new owned helper/tests/evidence/prompt/learning files are tracked.
Root's exact eight-file Main dependency now matches published
`6a81ba1ab042fa3239082ff69ad54261562b1154` (Root local3482 passed/3 skipped and
all static/frontend/browser checks; hosted waiver applies):
`object-main-dependency-v1/pins.json` raw SHA256
`44a0cdcab5fe2d462edb9ee340c9cd1bff1225edbaebc5a9117bdbfccc40358a`.
Its eight exact file pins were checked; the branch's shared files stay unchanged.
The prior native measured joins and these object dependencies are narrowly
composed only in ignored `tmp/authored-object-measured-v1/`.
Ten exact published6a81 dispatch modules were pinned by Git blob/raw SHA and
joined against b28 without conflicts. Root's three separate unpublished
noise-location proposal modules have pins SHA256
`1bdfe2d5f9357d1c41c215aecd58c90872ce6919a586527ad3bc43757739c36c`.
They are review dependencies, not accepted production/full certification.

The exact proposed shared write allowlist is six files, all ignored:

- `engine-backend/game_authored_object_attack.py`: strict measured binding,
  projection/admission before public views and actions; use actual native
  projection factory; real XYZ reach, sight/cover and clear path through the
  existing held/basic-unarmed profiles and Action/Extra Attack resolver.
- `engine-backend/adventure/botanical_runtime_bodies.py`: validate the actual
  complete owner records, include live solid authored bodies, omit validated
  HP0 bodies, retain native source checks and unknown-scenery refusal.
- `engine-backend/game_monster_web_measured.py`: permit only checked typed
  authored scenery; retain exact actual-location/declared-room geometry and
  package identity. Frozen published native helper bytes stay unchanged.
- `engine-backend/adventure/botanical_sight.py`: separately explicit object
  target sample and real half-open obstacle body; no unconditional kind bonus.
- `engine-backend/adventure/district.py`: rebind the existing copied object
  owner to actual `self.program`/current `work.state` immediately before the
  existing native binding; preserve placements, source guards and Work RNG.
- `engine-backend/adventure/district_object_round.py`: explicit measured/legacy
  placement union preserves the actual declaration type in the pending frame.
  It grants no missing measured quiet-scene context or admission.

These proposals
must retain ordinary-grid behavior and real Attack/Extra Attack/optional replay
settlement, Action/slot/RNG ownership, container damage/collection separation and
queued noise after completed rounds. Paid Shatter must reach the real owner
through ordinary GameSession casting, never only subtract projection HP.

Targeted synthetic probes will exercise real public GameSession/Work/API owners,
held weapon and paid Shatter, ground/gallery/airborne caster layers, native Web
coexistence and complete corruption-before-spend State/RNG comparisons. They do
not certify a source frame or botanical import. Root owns shared installation,
quiet/durable geometry, frontend/browser, source acceptance and earned journeys.
No heavy verifier runs before Root releases its sole local lease.

## Reused ability contract

This helper introduces no new ability, SRD sheet, icon or player control. It
admits physical targets to the real existing Attack and paid Shatter consumers.
Canonical entries actually read are Attack p177, Breaking Objects pp177-178 and
Shatter p161 in `rules/SRD_CC_v5.2.pdf`; attribution is NOTICE. Existing G1 shared
round rules are `BOTANICAL_CONTRACTS.md`167-197, Git blob
`fd079b42a07cbdcbd56d1882e26a3ce5436431bf` at the worker base.

| Checklist | Reused behavior / preparation boundary | Source |
| --- | --- | --- |
| Identity, section, ID, label, kind, access/level | Existing Attack (`attack`, weapon Action) and Shatter (`shatter`, level2 spell); unchanged labels/access, actual owned records and prepared selection. No new ability or class grant. | pdf; common-sense existing ID |
| Prepared/known/always-on, reuse key | Existing spell-access selection; no art stem changed. | pdf; common-sense existing presentation |
| Action, slot, spend, Concentration, duration, uses/rest | Actual Attack budget; actual Shatter Magic Action/level2+ slot once after legal admission, instantaneous and no new Concentration/rest counter. Optional save decisions replay through real owners. | pdf |
| Ritual/components | No new ritual path or component bypass; existing casting admission unchanged. | common-sense bounded existing slice |
| Shape, range, radius, origin, line of effect | Real held profile reach; Shatter60-foot point/10-foot Sphere through existing measured energy/clear-path consumers. | pdf; G1 bounded XYZ/floor-point adaptation |
| Valid targets, friendly fire, maximum, full footprints | Cabinet held melee only; native Web retains its own targets/basic-body profile. Shatter nonmagical non-worn/carried objects; creatures and caster remain subject to genuine area saves. Whole declared object body supplies membership/occlusion. | pdf; G1 bounded helper policy |
| Preview/cancel | Existing backend targeting/playback; corruption/illegal aim refuses before Action/slot/RNG; no frontend computation/control changed. | common-sense existing engine |
| Attack/save/DC/success/critical | Existing attack roll vs AC; Shatter actual CON save/DC and half damage for creatures, Construct disadvantage; objects take full rolled damage; no object ability score/save or fake save vs AC. | pdf |
| Dice/type/upcast | Existing held damage; Shatter3d8 Thunder and existing +1d8 higher-slot scaling; no new damage resolver. | pdf |
| Heal/tempHP/cure/forced movement/conditions/terrain | n/a: no such effect added; body admission does not grant Fly, landing, support, restraint or creature-only riders to objects. | common-sense scoped helper |
| Defenses/cover | Actual Source AC/HP/Poison-Psychic immunity, real traits and HP0 destruction; cover follows actual body/ray intersection and existing nonstacking thresholds. | pdf; G1/user body; existing reviewed mapping |
| Downed/full/wrong condition/partial area/empty tile | Healing/cure cases n/a. Actual creature saves/partial areas unchanged; live owned object required for weapon targeting; destroyed projection is non-solid. Invalid point/source refuses; no loot/XP from a strike. | pdf; G1 |
| Ranged-in-melee, existing Concentration, overlapping areas | Existing genuine creature/spell rules unchanged; this helper does not add ranged cabinet attacks, Concentration or merge effect owners. | pdf; common-sense scope |
| Adventure tags / enemy AI | No tag-to-condition reinterpretation or new AI choice. Native object/creature ownership remains source-specific. | common-sense scope |
| Icon/travel/impact/persist/caster pose/demo | n/a new deliverables: existing ability assets/playback are reused. No sprite/UI/control change; Root owns future source visual/player review. | common-sense scope |

## Actual evidence and limits

The tracked strict declarations and actual unintegrated owner refusals pass33
tests (`owned-final-03.log`). They use public GameSession, not a substitute subclass.
An actual Pydantic literal probe showed that strict `Literal[5]` alone admitted
float5.0; an explicit integer before-validator and new negative correct that
declaration boundary without changing the accepted integer5 geometry.
The ignored composed set passes36 Game/API/frame probes (`focused-final-02.log`).
The previous focused set passed35 plus the corrected exact-code frame probe;
its original
focused run's one assertion failed because the probe expected the wrong refusal
code; that log remains unsuccessful. The final frame assertion preserves actual
`botanical_flight_actual_context_required` refusal rather than enabling quiet
construction. These36 probes cover paid Fly/held reach at5/10/gallery15, actual
ground/gallery Shatter, exact solid-body movement and blocked-origin refusal,
native object coexistence, HP0 movement after destruction, declared noisy-room
identity and15 complete State/roster/RNG corruption refusals. Four actual API
probes cover Work ownership, Bardic Use/Skip, request deduplication, stale CAS,
genuine optional Shatter saves and failed rollback with no shadow RNG/resources.

Unchanged original object-round/native/Fear/Rogue regressions pass42 tests
(`regression-final-01.log`). The genuine original object fixture is pinned to
`81c492e9828e5f4fdea4cf45847e4245e016a8b4`, Git blob
`f433d54cf237cbf47f94340596d9528106b814fb`; no fixture repair was made.
All earlier failed fixture, missing dispatch, owner-identity and assertion runs
remain retained. They are not reported as passes. Final local root Verify and
scoped publication evidence are reported in the handoff; ignored staged focused
passes are not whole staged Verify, source, earned or visual acceptance.

Root still must install all six hooks, the actual source frame/persistent quiet
positions and southern approach, actual quiet geometry construction, storage,
final runtime registration, frontend and player acceptance. The typed pending
frame seam preserves declarations only; it does not supply those missing
consumers. No old v1-v6 model/schema/catalog/freeze/history file, pure geometry
frame or retained candidate is edited.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
