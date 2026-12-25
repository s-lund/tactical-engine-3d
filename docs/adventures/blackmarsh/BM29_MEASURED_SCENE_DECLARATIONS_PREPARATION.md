# BM29 measured scene declarations preparation

This step supplies strict authoring geometry declarations and a pure static
checker. It does not install Candidate8 fields or certify a generated district,
runtime placement, quiet approach, persistence, presentation or earned journey.
Root owns those integrations. The implementation owner is
`/root/g2_v3_contract_review`; Root reviewed the exact pre-code contract and the
compatibility refinement to the existing runtime bounds on 4 October 2026.

The isolated branch is `codex/blackmarsh-measured-scene-declarations`, based on
`79ff299aa81d679333fc1fd8fa1c511953b766b7`. The five new tracked files are this
document, [the pure module](../../../engine-backend/adventure/botanical_scene_declarations.py),
[its static tests](../../../engine-backend/tests/test_bm29_measured_scene_declarations.py),
[the prompt](../../../prompts/2026-10-04-blackmarsh-measured-scene-declarations.md)
and [the learning](../../../learnings/2026-10-04-blackmarsh-scene-declaration-strictness.md).
Every existing source, schema, validator, catalog and runtime file remains intact.

## Authority and conventions

The additive [Source-v5 authority](https://github.com/s-lund/tactical-engine/blob/b92f2c1c2a0c5cb50cb94372be95fe3ae60027dd/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V5.md)
was read as immutable Git bytes from
`b92f2c1c2a0c5cb50cb94372be95fe3ae60027dd`; it is absent from this base checkout.
Its preserved header says Root review was pending when those bytes were written.
Root's current assignment explicitly accepts that reviewed Source. This step
neither revises the header nor promotes a Source or generation freeze.

| Authority | Declaration or boundary |
| --- | --- |
| Source-v5, cabinet placement and body; user answer relayed by Root | `object.bmb.herbarium_cabinet` at `(5,10)`, footprint `1×1`, support/absolute feet `0`, body `5` feet, solid; actual body intersection governs sight/cover. |
| Source-v5, first quiet entry | Existing southern entrance formation, with retained positions after actions, return and load. Authoring declares its origin/support; runtime owns actual arrival and retention. |
| [G1 gallery](BOTANICAL_CONTRACTS.md#declared-herbarium-gallery-and-legal-paths), lines 390–445 | Existing 15×15 room, ground/gallery surfaces, blocked boundary, ceiling20 and exact handhold links/costs; no location-derived geometry. |
| [Existing deployment](../../../engine-backend/deployment.py) | `attacking/S` yields origin `(6,12)` and reserved 3×3 zone on this room. The existing formation algorithm stays authoritative. |
| Root-approved bounded authoring policy | Fixed supported objects, dimensions1..8, body≥5, strict five-foot body/support voxels, complete owner/body/bounds/ceiling and initial overlap checks. |
| Existing accepted authored geometry | Initial hero body5, Giant Spider body10, Awakened Tree body15; unknown creature bodies refuse. These heights are not inferred from SRD Size. |
| Existing sight/target convention, separately declared | Creature sight samples are absolute feet+5. Object sample offset is explicitly5, including a five-foot object's excluded body top. It is not collision volume or a Source cover bonus. |

Creature Size and Space and the Awakened Tree/Giant Spider identities were read
in [the canonical SRD 5.2 PDF](../../../rules/SRD_CC_v5.2.pdf). The actual unchanged
source registry supplies full creature footprints. No new ability or SRD height
rule is introduced. Source-v5's quiet walking/learning/inspection requirements
remain Root consumer obligations; these declarations do not implement clocks,
rolls, learning, collection or resources.

## Required types

All models forbid extra fields and scalar coercion, are frozen, and have no
field defaults. Literal guards reject equal-valued floats and Booleans. Nested
`DeclarationCell` is strict and frozen. Boundary checks revalidate serialized
contents and reject hidden extra model storage, so mutation of a legacy geometry
list, `model_copy(update=...)`, or nested scalar cannot bypass validation.

`MeasuredObjectDeclaration` requires `object`, `location`, `encounter`,
`position: DeclarationCell`, `footprint_w`, `footprint_h`, `support_feet`,
`foot_feet`, `body_feet`, `solid`, `cover_degree` and
`target_sample_offset_feet`. Dimensions are1..8; body is at least5. Heights use
five-foot voxels and fixed feet equal support. Cover is one explicit category
(`none`, `half`, `three_quarters`, `total`); any future cover effect still requires
actual ray/body intersection. The synthetic positive uses `half` only to exercise
that category, without asserting the Source mandates it for every ray.

`MeasuredSceneDeclaration` requires `location`, `encounter` and
`initial_deployment: SouthernDeploymentDeclaration`. That nested declaration
requires `kind: existing_southern_formation`, `origin: DeclarationCell` and
`support_feet`. Origin must equal real `deployment_origin`, the encounter must
already be `attacking/S`, and the whole real deployment zone must have the
declared support and five-foot initial body clearance.

These authoring models are distinct from the reviewed runtime
`MeasuredObjectPlacement` and disposable `MeasuredAuthoredObjectUnit`. They do
not carry Program, State, Unit, HP, inventory, clocks or RNG. Runtime owner proof,
actual roster legality and projection validation cannot be inferred from them.

## Static checks and Root hooks

`scene_declaration_issues` accepts the package's actual own `locations`,
`encounters` and `authored_objects`, plus separate `scenes` and `placements`.
Root must call it per Candidate using own tables, not flattened imported rows.
Unique references must resolve within that same package. A scene must name a
declared primary/noise room of its exact encounter. The encounter's existing
`ArenaGeometry` is its only geometry binding; the checker validates it without
rewriting source or constructing a different geometry.

Every object in a declared measured scene needs exactly one placement, and every
placement needs an actual own object and matching scene. Object location and
noise encounter must match those exact declarations. Full object footprints
must fit unblocked uniform supports at declared feet; full half-open body
intervals must stay below or at the ceiling. Object samples cannot exceed it.
Initial object bodies cannot overlap other objects or actual supported creatures,
and no object footprint may touch reserved deployment. `solid=False` does not
erase this initial ownership/placement check.

The unchanged pure `geometry_issues` function retains actual arena partition,
duplicate surface/blocked/link, whole creature footprint, support, deployment,
source gear/language, exact link endpoint/swept-column and movement-cost checks.
Additional checks enforce supported authored creature body heights and ceiling
clearance. No old full validator, compatibility projection, error filtering,
neutralized effect or creature substitution is called.

The ignored review packet is `tmp/measured-scene-declarations-v1/`. Its hook
contract proposes two separate Candidate8 fields: `object_placements` and
`measured_scenes`, preserving existing dialogue `scenes`. Root installs those
fields, regenerated schema/guide, direct static validation and same-package
transitive composition enforcement. Root runtime translates only validated
declarations into actual measured placement owners, and uses the existing
southern formation with actual arriving roster/Work. It must retain positions,
support and the existing HP/resources/RNG owners. No runtime hook is tracked here.

## Evidence and remaining gates

Focused checks: `uv run --project engine-backend --frozen python -m pytest
engine-backend/tests/test_bm29_measured_scene_declarations.py
engine-backend/tests/test_bm29a_geometry.py -q` passed116 tests:105 new
static cases and11 unchanged geometry regressions. Tests cover strict literals,
required fields, JSON schema/roundtrips, nested bypasses, exact local ownership,
primary/noise rooms, complete placement coverage, clipped/straddled/overlapping
bodies, enemy deployment, original link checks, unknown bodies and ceiling bounds.

Two early test collection attempts failed due decorator syntax. A subsequent
negative incorrectly called supported cell `(14,10)` out of bounds; the failing
probe was retained and corrected to `(15,10)`, with a separate clipped-footprint
case proving origin-only checks cannot pass. No production guard was weakened.
An initial PDF console read failed on Windows encoding; the same immutable PDF
was reread with UTF-8. Retained evidence distinguishes these attempts.

Root's default full verifier is required before publication. At the focused
preparation checkpoint its heavy lease was held elsewhere. Final full results, packet fingerprints and publication
SHA will be reported in the ignored execution record and handoff. Hosted Actions
are waived by the user's explicit instruction and the workflow is disabled;
this step will not claim hosted green. No browser, service or player journey is
run by this worker.

Source fidelity and generation, actual Candidate8 dispatch/composition, measured
object/runtime bodies, initialized quiet scene and paid approach, native Web
coexistence, persistent positions/save/load, presentation and earned acceptance
remain distinct Root gates. Schema/static preparation does not close them.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
