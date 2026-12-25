# BM29 measured quiet approach preparation

Prepared 4 October 2026 by `/root/botanical_v4_readiness`. Root reviewed the
pure spatial contract before implementation. Final code/evidence review remains
pending. This is an isolated helper preparation; no Source quiet frame,
position installation, clock spender, API control or G2/gameplay admission is
installed by these five new files.

## Authority and exact inputs

Base: `868410c52f0985c07c3db401757aa2f05d175be3`, branch
`codex/blackmarsh-measured-quiet-approach`. The walking authority is unchanged
[Source v5](BOTANICAL_AUTHORING_V5.md#actual-quiet-entry-walking-and-retained-positions),
lines60–92, and [G1](BOTANICAL_CONTRACTS.md),156,401–445,511–529. Use the actual
retained origin and full supported body; never recreate a formation or invent an
adjacent endpoint. First quiet southern entry/position persistence remain Root's
separate source-frame/State consumers.

Root supplied two frozen runtime dependency receipts, preserved separately:

| Receipt under sibling `measured-runtime-integration/tmp/root-measured-assembly-v1/` | Raw SHA256 / role |
| --- | --- |
| `full-verify-attempt2-inputs.json` | `e993527d8a41a969ecaf4655ceed20a39896f37f99b0847a43523ab1b218ffaa`; initial74 inputs, checked before first ignored staging. |
| `full-verify-attempt3-inputs.json` | `8b6f6c4684382f2418bd4cc29e4acad507e87c996400f71236bcac0c44333ff8`; separate79-input compatibility successor supplied after Root's223 focused checks passed. |

The initial runtime adapter reused a preparation-only strict L3–5 quartet body
helper for lower-level ground heroes. Root's successor changes only the actual
runtime body adapters to admit checked owned L1/L2 ground heroes with empty
subclasses; lower-level flight still refuses. Original frozen flight frames and
the initial74 staging/pins are retained unchanged. This preparation adds no
new level/subclass/body rule and must consume the reviewed successor honestly.

## Reviewed API and ownership contract

[`botanical_quiet_approach.py`](../../../engine-backend/adventure/botanical_quiet_approach.py)
defines strict closed, recursively immutable Pydantic models:

| Type / function | Required inputs and result |
| --- | --- |
| `GroundApproachPoint` | Required strict integer `x`, `y`, `z=0`, `support_feet`; no floor/coordinate defaults or numeric Boolean/float equivalence for integer/literal fields. |
| `GroundApproachEdge` | Required immutable actual start/end points, facing, walk/climb kind, nullable declared link ID and finite nonnegative square cost. |
| `QuietGroundApproachPlan` | Actual hero/encounter/location IDs, geometry/frame SHA256, tuple of supported path points/edges, weighted square/feet cost, actual positive finite effective Speed in feet and positive integer duration. Internal path/cost/clock consistency is validated. |
| `plan_quiet_ground_approach(game, actor, endpoint, *, expected_origin, expected_context)` | Actual `GameSession`, exact registered Hero Unit and real personal record, explicitly chosen typed endpoint, required expected supported origin and actual declared `BotanicalArenaContext`. Return an immutable spatial proposal only. |
| `revalidate_quiet_ground_approach(plan, game, actor)` | Rebuild from actual current source context, roster/body/terrain/crawl/climb/Speed facts; reject changed origin, route, cost or frame fingerprint before any caller execution. |

The helper requires an actual registered player Hero Unit/record, living conscious
movable eligibility and a positive actual effective Speed. It refuses flight,
nonzero ground altitude, unsupported dragging/held companions, HP0/dead/bound
heroes, stale context/origin/support, bad roster identities, nonfinite Speed,
nonzero measured-map Unit.z, unsupported bodies and illegal endpoints. It does
not filter dead/downed party identities out of Root's retained party storage;
only the selected moving actor must be eligible.

It borrows the real released `volume_ground_frame` and `volume_ground_reachable`
from Root's ignored hash-checked runtime. Those own full footprints, source
supports/ceiling, actual body intersections, declared climb links, ordinary
terrain/effect cost and crawling. The current released hero body is1×1/5ft;
native creature bodies retain their exact dimensions. This helper grants no
unsupported hero size or body height. Existing actual Game
`fear_approach_prefix` filtering is retained after route selection: a closer-source
path refuses, with no blanket Frightened movement ban or new fear routing.

The complete actual current Game frame is the planner input. Geometry equality
and frame hashes prove stable spatial facts; they are not authorization flags,
a portable resource owner or proof of actual composed Program/Work ownership.
Root must validate the actual source declaration/location/package owner and
`Work.game`/RNG/record authority before calling and publishing. Native Web and
authored-object projection/record validation remains in the genuine runtime
body consumers. Unknown scenery refuses rather than gaining an invented height.

Portability is explicit: the base checkout does not contain the reviewed
`adventure/botanical_volume_navigation.py`, `botanical_runtime_bodies.py`,
`botanical_effect_volumes.py` and their new measured sight/flight/object/native
consumers. The frozen runtime also changes real Game/Unit models and dispatch,
record validation, statuses, playback and spell adapters. All37 runtime overlays
differ from this base. These five files therefore require Root's reviewed shared
runtime join; their standalone base checkout has not passed backend verification.
The full result below belongs to the exact complete79-input stage, rather than
claiming those dependencies are already installed by this branch.

## Path cost and finite search bound

The endpoint is chosen explicitly by Root/backend intent. This module selects
the actual cheapest released route to that endpoint; it never chooses the
closest/adjacent attack point or changes the requested endpoint. Waypoint heights
are actual uniform full-footprint support heights; ground is never inferred by
flattening an airborne actor or gallery route.

The search allowance is a finite **map-derived bound**, not the actor's remaining
combat movement and not fresh movement. Enumerate legal released edges on the
actual declared origin graph. With at most `N` supported origins and maximum
actual positive edge cost `M`, a simple shortest route costs at most `(N-1)*M`.
Feed that bound to the released reachable planner. Positive finite costs, actual
supports and declared links are reused; no alternate movement solver or new
terrain/corpse rule is introduced.

`cost_feet = actual_route_cost_squares * 5` includes actual terrain/crawl/climb
movement cost. `effective_speed_feet = effective_speed(actual_unit) * 5`, using
the existing Game authority and actual modifiers. Source v5 owns
`duration_rounds = max(1, ceil(cost_feet / effective_speed_feet))`. Root explicitly
approved a legal same-origin endpoint: immutable one-point path, no edges/cost,
and a one-round proposal under that formula. This result does not itself elapse
that round, perform a cabinet action or award anything.

## Required Root joins and proof boundary

Root still owns actual quiet Source frame/geometry/object declarations,
per-location position receipts and initialization/load/return, State/schema/
digest/migration, transaction/CAS/replay, API/Player controls and movement/tick
execution. It must retain actual Hero Unit/Record/RNG owners and ephemeral
projection dictionaries, capture actual positions before cleanup and charge
genuine shared ticks/resources. No teleport, HP/slot/equipment refill, Dash,
free Fly or duplicated time is supplied here.

Revalidate at the actual execution boundary and whenever real timed effects,
body/source conditions or effective Speed change during the charged movement.
This initial snapshot proposal does not implement interruption, status/fuel/death
settlement, movement spending or a route-wide resource forecast. Root's execution
consumer must honestly combine those actual changes rather than treating a
stale plan/hash as permission. Cabinet/Web attack/free action budgets and source
completion/target messages are separate actual consumers.

The genuine diagnostic tests use actual GameSession construction, Units,
records, geometry and released path consumers. They exercise spent movement/
actions without refresh, same-origin0/1, multi-round cost, terrain/crawl/climb,
Speed modifiers, native body footprints/dead-body endpoints, actual paid Fly
neighbor clearance, inherited Frightened refusal, stale/corrupt ownership and
recursive immutable JSON plans. They are not generated botanical route tests,
quiet Source admission, normal-UI or earned-party journeys.

## Verification and publication

The matching ignored stage `tmp/measured-quiet-approach/full-runtime-v2/` is an
opaque materialization of the exact base plus all79 raw-matching Root inputs and
these five new files, including matching runtime/catalog/schema/static inputs.
The original74 stage, successor runtime-only stage and every owned draft pin
remain separate. Actual backend verification runs inside that complete stage,
using checkout-local locked uv/QA dependencies and separate verification data.

Focused attempt1 preserved13 PASS/47 setup failures: this worker's fixture tried
L5 advancement before actual subclass initialization. It now advances the real
L3 sheet before L5. Attempt2 preserved59 PASS/1 failure: strict JSON validation
materialized tuple arrays as lists. A JSON-only conversion restores recursively
immutable tuples while actual Python-list inputs still refuse. Attempt3 passed
all60 owned tests; the separately broadened actual consumer run passed100 tests
in20.06s, including ground-volume, checked runtime-body and lower-level ground
compatibility consumers. These are actual tests, not capability flags or doubles.

Focused command from the assigned checkout:
`uv run --project engine-backend --locked --group qa python -X utf8 tmp/measured-quiet-approach/focused_consumer_driver.py`.
Its actual pytest command is `python -X utf8 -m pytest
tests/test_bm29_measured_quiet_approach.py tests/test_bm29a_volume_ground_consumers.py
tests/test_bm29_runtime_lower_level_bodies.py tests/test_bm29a_runtime_body_admission.py -q`,
with working directory `full-runtime-v2/engine-backend`. Logs/pins remain under
the assigned checkout's ignored `tmp/measured-quiet-approach/` directory.
Default full command from the assigned checkout:
`uv run --project engine-backend --locked --group qa python -X utf8 tmp/measured-quiet-approach/full_driver.py`.
Its actual consumer is checkout-local Python running the complete stage's
`scripts/verify.py`, with stage-root working directory and separate QA data;
no `--browser` or service launch. **PASS, exit0**:3885 backend tests, three
existing skips, and all55 Verify stages including reviewed text, schemas,
catalogs/freezes, assets, generated inventories, fresh frontend route types,
TypeScript, zero-warning lint and all eight frontend assertion scripts.
Backend pytest took965.48s. Hosted Actions remain explicitly waived/disabled.

Exact preserved evidence under `tmp/measured-quiet-approach/`:

| Evidence | Raw SHA256 |
| --- | --- |
| `full-verify-attempt1-inputs.json` | `f22a041a725a204dc00626e552027d9bdaff9ea207458c75973a19567cb36e46` |
| `full-verify-attempt1.log` | `3526b1d66f33fe6ba126cce02468566df74bfd97048e348d5809aca827e94dd2` |
| Broadened `focused-consumers-attempt1.log` | `d646997b86e25b13e9717dd3dec75ae1a35bb0eaa65757c6ca7c0175e9157b41` |
| Verified helper bytes | `366166e331f1cab37a7c361b304cad94bacb43b460edf62aa500067242fa952a` |
| Verified test bytes | `c356d4ccd16b71ececbeca395c1465ad258442b4bfd8904900d778b8551fc326` |

Post-run raw checks confirmed every frozen79 runtime/static input and all five
frozen owned inputs stayed unchanged during verification. Only this evidence
document and the learning were updated after that completed run. Original full
inputs/logs and all focused failures remain intact. Publication uses scoped
diff/link checks for those documentation updates, without rerunning unchanged
implementation tests. The staged full result does not certify Source quiet
admission, actual normal-UI movement, portability before the shared join or G2.

Only five new tracked files are reserved: helper, tests, this document and unique
[prompt](../../../prompts/2026-10-04-blackmarsh-measured-quiet-approach.md)/
[learning](../../../learnings/2026-10-04-blackmarsh-measured-quiet-approach.md).
No existing tracked backend/shared/source/frontend file changes. Ignored staging
and pins are evidence/dependencies, not an installed runtime. Hosted Actions are
explicitly waived/disabled; no Actions, browser, service, PR, source/candidate
generation, private oracle, golden botanical YAML or original raw trial is read
or produced. Root alone owns visuals and final integration/promotion.

Keep BM24's botanical0814, first Champion/Draconic/Life/Thief L5, actual2775 plus
15000 party giving6525each, optional connected arcs and severe BM23 Life Drain.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
