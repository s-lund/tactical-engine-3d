# BM29a — exact arena and support-geometry preparation

Worker `/root/bm25a`; separate reviewer coordinator `/root`. This is a bounded
arena-construction step, not completed creature AI, Web, climb, height-aware
combat or live adventure admission. Branch `codex/blackmarsh-bm29a-arena`
starts at the released actual World base
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`, exact
[Verify success](https://github.com/s-lund/tactical-engine/actions/runs/37118091262).
It contains the actual `composition_current.Program` v6 subclass required by
this adapter. The earlier primary17d static/State baseline was insufficient;
the worker retained the exact signature and tested isolated real World copies
until this released base passed. Final own focused and full checks passed on this released base; the exact
pushed-commit hosted Verify gate remains pending at publication. Shared Fighter consumers
remain on the primary integration and are preserved by later combined integration.

The [task prompt](../../../prompts/2026-10-03-blackmarsh-bm29a-arena.md) records
exclusive ownership. Preserve the four [BM24 decisions](BM24_RECONCILIATION.md),
the held Fly consumer and historical source/import/freeze bytes. No future
withheld oracle or generation output was read.

## Sources and released interfaces

Source is [G1 botanical contracts](BOTANICAL_CONTRACTS.md), `bm25c-g1-v1`,
Git-blob SHA256
`3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e`.
Read the named SRD 5.2 entries Awakened Tree p257, Giant Spider pp350–351 and
Creature Size/Space p16 in `rules/SRD_CC_v5.2.pdf`; the pinned PDF SHA256 is
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
The actual `srd/monsters_v6.py` registry uses Git-blob LF SHA256
`bd01586f90f09fa03327f4c983cb59dea3f982c51837e7555f17088f3adb1ca4`;
the current checkout CRLF raw hash is
`0e65e67683f4b6ce0f0f9106b084bb45dfdb733c3d3bff76ae31b0f7a0e01361`.
No sheet, natural weapon, language, immunity or loot is substituted or invented.

The coordinator accepted these concrete additive signatures and ownership:

```python
build_botanical_arena(program: composition_current.Program, state: State,
    rng: random.Random, text_lookup: Callable[[str], str]) -> GameSession
BotanicalArenaContext(encounter_id: Id, location: Id, geometry: ArenaGeometry)
footprint_cells(unit: Unit, origin: Vec2 | Vec3 | None = None) -> set[tuple[int, int]]
stand_height(geometry: ArenaGeometry, unit: Unit,
    origin: Vec2 | Vec3 | None = None) -> int
footprint_distance_feet(geometry: ArenaGeometry, a: Unit, b: Unit) -> int
```

`BotanicalArenaContext` is a strict, frozen server-only Pydantic envelope holding
an independent deep copy of the actual declared geometry. It is not a durable
state key or a second height/clock authority. Its nested geometry remains the
actual typed `ArenaGeometry`; the envelope does not claim deep immutability.
The coordinator owns the shared typed `Game.botanical_context` slot and its
reset, dispatch, movement and combat consumers. Construction here returns the
actual `GameSession` and does not advertise installed runtime capability flags.

## Implemented boundary

Construction requires a currently active, unresolved v6 encounter, its actual
composed owner, current declared encounter/noise location, living owned actors
and matching personal record/Unit identities. It resolves exact case-sensitive
Awakened Tree and Giant Spider references only. These are the two reviewed G1
families; other v6 references remain an explicit refusal in this adapter. Trees
use their native Huge 3×3 footprint and printed Slam reach10; spiders use Large
2×2, printed statistics and the actual skill-check projection. Printed spider
Perception+4 and Stealth+7 both require expertise mapping. Natural attacks yield
no recoverable weapon or equipment item.

The actual geometry validator rejects overlap, out-of-bounds or reserved-zone
deployment and invalid support. Every complete party/enemy footprint must fit
one uniform supported height. Party placement follows the existing actual
deployment origin, nine-cell zone and preferred-slot ordering; it refuses a
party whose whole footprints cannot fit. Actual solid `blocked_cells` remain
solid walls in context, never `void_tiles`, shafts or fabricated scenery actors.
The returned grid contains the declared heights in feet. Live wall movement and
line of sight still require the coordinator's consumers.

`stand_height` refuses mixed support, partial/outside/wall footprints and actual
airborne states (`flight_altitude_feet != 0` or `movement_mode != 'ground'`). This
holds the unresolved Fly slice without silently placing an airborne actor on
the floor. Height metadata grants no climbing. The distance helper implements
G1's reviewed minimum occupied-cell-pair maximum of horizontal feet and support
height difference. It proves distance only; sight, clear paths, targets, movement,
area volumes and Opportunity Attacks need their actual shared callers.

Construction spends no campaign gameplay RNG: the real constructor's discarded
sandbox receives a private RNG before the caller's RNG is installed. Party
Units and records are copied through the actual arena/resource and equipment
authorities, preserving current HP, spent slots/uses/Hit Dice, conditions and
personal inventory. Private arena mutation cannot alter the campaign party.
The caller retains encounter resolution, clock, outcome, reward, aftermath and
persistent resource settlement. Construction starts normal deployment, with no
rolled Initiative or fabricated successful combat.

## Review and local evidence

The four-file early source slice was pinned and sent for separate coordinator
review; the worker kept it unchanged while that review proceeded:

| File | Raw SHA256 |
| --- | --- |
| `adventure/botanical_arena.py` | `e329fbbba9ea1a1832347ff57d4c1dfef1a4b9b71dbc57cb1a0589dc041c9b17` |
| `adventure/botanical_geometry.py` | `69b43bf6e9fab3ac8471688101487948ee829ffc0cb490eee5d16dcc85e5ea29` |
| `tests/test_bm29a_arena.py` | `b0bc6cbaf93d6599d7b559ecbede2f5650eaea389fe2fec0ea20ec345d4b8a16` |
| `tests/test_bm29a_geometry.py` | `3edf8011534e90e97b4bf7ef5fa670b818d0d4a0afac47f390c9a9bfece80cff` |

The coordinator independently read both actual modules/tests, froze 1,079 actual
World revision `3a5b6a222c1b0ada2df633291e43a6a5ebc124b7` sources plus those
exact four files, and reproduced **38 passing tests in 3.24s**. Its review input
manifest SHA256 is
`be3eeddd256239f2a7e73ba01dd7bde954d7c0450becd8d69f322801db103f62`.
The coordinator accepted construction and grounded full-footprint measured
geometry only; movement/LOS/AI/Web/visual consumers remain open. This independent
result does not replace own final full checks or the publication's exact CI gate.

An isolated copy verifies 1,115 actual World input hashes before adding those
four files. It uses the reviewed concrete Program, `Package.of`/composition,
State6 and `DistrictSession`; `botanical_operations.py` is genuinely absent.
There is no synthetic Program class, mocked resolver or fake registration.
The IR and fresh character quartet are hand-authored diagnostic fixtures, not
generated content or the earned BM23 party. The meaningful focused run passed
**38 tests in 3.93s**. Checks cover both exact families and Tree defenses through
the real `GameSession._hurt`, full footprint deployment and geometry, exact
spider checks, resource/RNG/source isolation and atomic construction refusal.
Negative cases include wrong reference case, natural loot, dead/wrong-owner
actors, identity collision, unsupported airborne state, oversized party,
partial/mixed support and blocked/overlapping/reserved/outside placement.
Positive gallery distance tests distinguish printed Bite5 and Slam10 without
claiming that their shared attack callers have been installed.

Initial fixture assertion mistakes were corrected before this pin: actual
`occupied_cells()` returns a list; the gallery test must select its declared
height10 surface; and printed Perception+4 requires expertise as well as Stealth.
No changed resolver rule was needed. Primary17d alone correctly cannot collect
the arena test because it lacks the actual v6 Program class. That dependency is
retained; no legacy-type fallback was introduced to make a partial base pass.

Final own focused checks on the actual accepted publication tree passed
**38 tests in 2.44s**. Root `uv run --project engine-backend --locked python
scripts/verify.py` passed: **2,072 backend tests, 3 skipped in 973.36s**, plus all
reviewed text, candidate/schema, source/coverage, strict historical freeze/release,
asset/894-image, capability, importer, adapter, TypeScript, lint and frontend
assertion checks. The complete log is the ignored
`tmp/bm29a/arena-root-verify.log`; navigation and operation preparations remained
ignored and outside this verified seven-file publication. Commit, push and the
exact-commit hosted Verify gate follow these successful local checks.
Documentation and source checks passed for seven reserved files: four local
links, no anchors, and no trailing whitespace. No server was run,
frontend/asset edited or visual/player gate claimed by this worker.

## Required shared integration and next creature step

The coordinator owns the following named shared patches and their tests:

- Select this actual adapter from the v6 `district_combat` build path, preserve
  old paths, install/reset typed `botanical_context`, consume its solid walls.
- Use the actual v6 registry's legacy-fallback `block_for` in monster profile,
  printed Initiative and save lookup. Existing v5 lookup cannot resolve the new
  kinds; lookup replacement alone does not implement Spider Web AI.
- Route attack/range/Opportunity Attack, sight/area and AI target selection
  through the actual full-footprint height consumers. Tree10 cannot remain the
  old origin-adjacent melee check. Spider Bite needs its real printed poison
  rider, including doubled poison dice on a Critical Hit.
- Admit movement only through real uniform surfaces or the declared size-aware
  handhold links, validating full swept columns, body clearance, occupancy,
  current speed, confirmation and each playback step. Existing arbitrary
  `Grid.climb_cost` metadata is insufficient.
- Supply actual monster Web creation, object damage/destruction, source-owned
  Restrained, recharge, seen legal targets, full-footprint AI paths and registered
  Web Walker contact. Retain clocks, object IDs/tombstones and aftermath across
  real cleanup/restart. Do not replace an object by the existing area spell.

The separate new creature module and tests remain held until those concrete
hooks are released. This step adds no live scenario/catalog/admission, creature
AI, Web object lifecycle, general flight or climbing. G2/G3/G4/G5, complete
runtime routes, art/visual acceptance, persistence and earned new-tool player
acceptance remain required by [the parallel plan](PARALLEL_PLAN.md).

Exclusive publication paths are the two new adventure modules, two new tests,
this evidence, its unique prompt and learning. No shared frozen file changes
are included, and earlier freeze/release/source/candidate bytes remain intact.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
