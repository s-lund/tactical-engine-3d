# Botanical measured declaration mapping, revision 6

Prepared 4 October 2026 by `/root/g2_v3_contract_review`. Root approved the
bounded mapping before writing. The author performed a separate same-agent
editorial and continuity pass; Root's independent final source review and
promotion remain pending. This is technical authoring preparation, not a complete
authoring packet, generated Candidate, runtime admission or G2 certificate.

This additive record maps the reviewed physical choices in
[Source-v5](BOTANICAL_AUTHORING_V5.md) to the declaration protocol published at
`40946b437f2e61687710dc574295880312ae0720`. The approved
[manuscript](BOTANICAL.md), [G1 contracts](BOTANICAL_CONTRACTS.md),
[revision 3](BOTANICAL_AUTHORING_V3.md), [revision 4](BOTANICAL_AUTHORING_V4.md),
Source-v5, catalogs and dependency freezes retain their bytes and authority.
The preparation base is `868410c52f0985c07c3db401757aa2f05d175be3` on
`codex/blackmarsh-botanical-source-v6`.

## Exact source and protocol pins

Hashes below identify raw Git-blob bytes without newline normalization. The
Source-v5 checkout at this base uses Windows newlines and has a separate raw
checkout SHA-256 of
`26ffd8dbfd62dceaa908637647bcb08792284769b6282f82a33d954008868f57`.
That checkout remains unchanged. The declaration module is read from its exact
published Git object; this step adds no code copy or consumer.

| Authority | Exact commit | Git blob | SHA-256 of raw Git bytes |
| --- | --- | --- | --- |
| [Source-v5](https://github.com/s-lund/tactical-engine/blob/b92f2c1c2a0c5cb50cb94372be95fe3ae60027dd/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V5.md) | `b92f2c1c2a0c5cb50cb94372be95fe3ae60027dd` | `439e324159f6ca9c1a9d46c1f529d1afdb15ac60` | `fd136481a4df82844f632881bf7851eff8952b986fb58dffd28eb182e2956c9e` |
| [Pure declaration protocol](https://github.com/s-lund/tactical-engine/blob/40946b437f2e61687710dc574295880312ae0720/engine-backend/adventure/botanical_scene_declarations.py) | `40946b437f2e61687710dc574295880312ae0720` | `b42fe90ea52b964571322a7401a6a268df0b2d0e` | `35610dd8721add7f8a80ea1c30bb5651ebb985dfea68b5fbf7ee886a640c298f` |

Source-v5 supplies the user-selected cabinet position/body and southern arrival.
The protocol supplies strict authoring types and static reference/geometry
validation. Required field layout, five-foot body voxels, target sample and cover
category are Root engine conventions. This record does not attribute those
technical conventions to a new user answer or to printed SRD creature heights.

## Cabinet declaration

Candidate8's separate `object_placements` list is to contain the explicit
`MeasuredObjectDeclaration` for the existing cabinet. Its source anchors are
[Source-v5 cabinet body](BOTANICAL_AUTHORING_V5.md#cabinet-body-and-measured-herbarium)
and [revision-4 physical association](BOTANICAL_AUTHORING_V4.md#cabinet-name-and-physical-association).
Every field below is required; the declaration supplies no silent defaults.

| Field | Exact value | Authority |
| --- | --- | --- |
| `object` | `object.bmb.herbarium_cabinet` | Existing G1 object; no duplicate object or HP owner. |
| `location` | `loc.bmb.herbarium` | Existing cabinet room. |
| `encounter` | `encounter.bmb.herbarium` | Existing own encounter and the cabinet's actual noise owner. |
| `position` | `{x: 5, y: 10}` | Source-v5 minimum XY footprint origin, in five-foot grid cells. |
| `footprint_w` | `1` | Source-v5 one-cell width. |
| `footprint_h` | `1` | Source-v5 one-cell height in XY. |
| `support_feet` | `0` | Actual ground support at the entire footprint. |
| `foot_feet` | `0` | Source-v5 absolute feet; this fixed object stands on that support. |
| `body_feet` | `5` | Source-v5 physical body height. |
| `solid` | `true` | Source-v5 solid body. |
| `cover_degree` | `total` | Root engine convention, applied through actual ray/body intersections. |
| `target_sample_offset_feet` | `5` | Root's separately declared object-target sample convention. |

`cover_degree: total` records the body's category. Actual sight, clear-path and
cover consumers must first determine the relevant ray's intersection with that
real body, using their reviewed sampling and boundary policy. No unrelated ray
receives cover because of the cabinet's kind, ID or room. This field grants no
blanket cover bonus and does not replace the actual physical intersection.

The cabinet's body occupies the half-open vertical interval `[0,5)` feet. Its
declared target sample is at an absolute height of 5 feet, exactly on the excluded body top.
Sampling is separate from collision volume. Creature sight samples remain the
accepted uniform absolute feet plus 5 feet convention; no new sample algorithm,
pitch, inferred body extension or eye-height rule is introduced.

The declaration preserves `container.bmb.herbarium_cabinet`, its noun
`bmb.name.cabinet`, the inside `cache.bmb.herbarium_choice`, the separate atomic
two-potion contents, existing durable damage/opening state and existing encounter
noise. It does not create a second opening flag, damage effect, encounter start,
source copy, cache pool, loot event or collection action.

## Measured first-entry scene declaration

Candidate8's separate `measured_scenes` list is to contain this explicit
`MeasuredSceneDeclaration`. It is a physical arrival declaration, distinct from
the existing dialogue `scenes` list and its choices or effects.

| Field | Exact value | Authority |
| --- | --- | --- |
| `location` | `loc.bmb.herbarium` | The actual own primary room of this encounter. |
| `encounter` | `encounter.bmb.herbarium` | Sole reference to its existing exact `ArenaGeometry`. |
| `initial_deployment.kind` | `existing_southern_formation` | Source-v5 existing southern entrance formation. |
| `initial_deployment.origin` | `{x: 6, y: 12}` | Real `deployment_origin(15,15,'attacking','S')`, not a new formation. |
| `initial_deployment.support_feet` | `0` | Entire existing southern ground deployment zone. |

The referenced encounter retains `deployment: attacking`, `approach: S` and
its existing geometry. The reserved zone remains `x=6..8, y=12..14` and the
existing formation algorithm places the actual arriving party within it. This
declaration adds no hero IDs, roster, Initiative, entry clock, resource refill
or combat trigger.

Reuse the [exact G1 gallery geometry](BOTANICAL_CONTRACTS.md#declared-herbarium-gallery-and-legal-paths):
15×15 room, 0-foot ground support, 10-foot gallery support, blocked boundary,
20-foot ceiling, and the same exact
one-/two-cell handhold links, swept columns and movement costs. No independent
scene geometry, guessed location-to-geometry map, playable space under the
gallery, roof cell or new traversal link is supplied.

## Strict ownership and geometry boundaries

The protocol uses two separate Candidate8 declaration lists. Each referenced
object, location and encounter must be an actual own declaration in the same
package. The cabinet's real object location and noise encounter must match the
placement's references, and a matching measured scene must bind that encounter.
A general supported declaration can name only the referenced encounter's
declared primary/noise room; this mapping names the existing primary Herbarium
and adds no noise room or location.

Every own object in a declared measured scene requires exactly one matching
placement. Unique scene locations and object references, complete coverage,
strict nested XY cells and required physical fields are checked. Integers cannot
be replaced by equal-valued floats or Booleans. Fixed-object dimensions are 1..8,
body height is at least 5 feet, height quantities use strict five-foot voxels, and feet
equal support. Full footprints must remain supported, unblocked and uniform;
full bodies and target samples must satisfy the existing ceiling. Initial
creature/object bodies and the reserved deployment cannot overlap illegally.
Unknown creature bodies refuse in this bounded measured scene; accepted
5-foot hero, 10-foot Spider and 15-foot Tree bodies are existing authored geometry, not SRD Size-derived
height rules.

These are pure authoring declarations, separate from runtime placement/Unit
models and actual Program, State, HP, resources, clock and RNG owners. Root
installs actual Candidate8 fields/schema/guide, own-table direct validation,
transitive composition enforcement and validated runtime translation. Static
metadata alone cannot authorize placement, target admission, movement or saving.

## Preserved operations and review boundary

[Source-v5 charged walking and retained positions](BOTANICAL_AUTHORING_V5.md#actual-quiet-entry-walking-and-retained-positions)
remain authoritative: approach starts from genuine retained origins, follows an
actual legal full-footprint backend path, and costs
`max(1, ceil(path_feet / effective_speed_feet))` real rounds. Later actions,
return/load and combat-to-quiet transitions retain actual positions/support;
no adjacent-target or entrance reset is added by this protocol mapping.

[Original room Read and carried Study](BOTANICAL_AUTHORING_V5.md#original-room-read-and-carried-study)
retain their distinct actual eligibility, the same reliable ledger/source/fact,
exact 10-round clock and owned light throughout. Pickup/redisplay does not teach;
delivery consumes the source while learned knowledge persists. The
[optional cache inspection and collection](BOTANICAL_AUTHORING_V5.md#optional-cabinet-inspection-and-collection)
retain exact 10-round first inspection, actual open cabinet/full-duration light,
persistent first DC 14 result/useful choice or none, and separate capacity-checked
collection. Opening does not collect either the equipment or atomic potions.

All G1/v3/v4/v5 mechanics, dependency ownership, catalogs, four BM24 decisions,
BM23 severity and existing source/quest/reward identities remain authoritative.
No new clues, operations, flags, rewards, rounds or creatures are added. No
player-facing text or review fingerprint changes. This preparation contains no
candidate, trial feedback, oracle, golden or evaluation material.

The [prompt](../../../prompts/2026-10-04-blackmarsh-botanical-source-v6.md) and
[learning](../../../learnings/2026-10-04-blackmarsh-botanical-source-v6.md)
record scope, same-agent editorial work and checks. Root owns independent final
review, later source promotion/freeze and actual consumers. Complete authoring
readiness, five-context generation/source acceptance, runtime/persistence,
presentation and earned-player gates remain separate. This source-only step
runs link/anchor/whitespace/byte checks, no heavy verifier, browser, service,
Actions or PR; hosted Actions remain explicitly waived by the user.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
