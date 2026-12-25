# BM29a — exact botanical trait and recharge helper

Worker `/root/bm25a`; separate reviewer coordinator `/root`. This is a bounded
helper publication, not installed Web, creature AI, navigation, sight or full
botanical runtime admission. Branch `codex/blackmarsh-bm29a-creatures` starts
independently at released World
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`, exact
[Verify success](https://github.com/s-lund/tactical-engine/actions/runs/37118091262).
Pending Arena/operation revisions are not dependencies in this branch. The
[task prompt](../../../prompts/2026-10-03-blackmarsh-bm29a-creatures.md) records
exclusive ownership. Preserve [BM24](BM24_RECONCILIATION.md) and exact historical
source/import/freeze bytes. No oracle or generation output was read.

Read Limited Usage / Recharge X–Y p254 and Giant Spider pp350–351 in
`rules/SRD_CC_v5.2.pdf`, SHA256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Source registration is the immutable exact `srd/monsters_v6.py` block; G1
[botanical contracts](BOTANICAL_CONTRACTS.md) retain their original
Git-blob LF SHA256
`3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e`.

## Helper boundary

The pure queries require both native `giant_spider_natural` kind and actual
`GIANT_SPIDER` block identity. They return printed Climb Speed 30 feet,
Spider Climb/Web Walker membership and current Web availability. These facts
never grant a legal route, ceiling occupancy, collision bypass or generic
Restrained immunity. Actual current Speed, full-footprint geometry and registered
same-ID Web contact remain separate shared consumers.

`start_botanical_turn(game: GameSession, unit: Unit)->None` requires an actual
GameSession, actual matching Unit object in its roster and the actual active Unit
ID, before inspecting/spending RNG. The integrator installs it exactly once in
`_start_individual_turn` after setting that real active Unit. Planners, projections
and playback never call recharge. Unrelated or mismatched kinds remain a no-op
without requiring a Game or RNG.

Literal printed Recharge rolls one d6 at each Spider turn start, including an
already ready Spider. Faces 5–6 restore one use; failed rolls preserve a ready
use and leave a spent use unavailable. Incapacitated still recharges and gains
no Action or condition relief. `block:monster_web` uses the existing feature-use
map, with strict actual integer 0/1 validation. A fresh exact block with no retained
key starts available 1; construction need not add a durable Unit default or mutate
the separately reviewed Arena pin. Availability queries never roll or spend.
Only a later legal committed actual Web action can spend to 0. If a monster rest
consumer is ever exposed, its actual rest owns printed recharge; hero-rest
metadata cannot recharge a monster.

## Source review and local evidence

The original held v1 source/test remain unchanged at raw SHA256
`74a736e25c04b9cf7173d7f0224ee0c8e670d6ba105872f8a0b91f255de7abf9`
and
`ba262b6a3eb7637a53b887ef682eb1b13b7630669e714cbd7589d6e81dd0ef88`.
The coordinator read both complete files and accepted printed trait/start seam
scope, requesting an actual GameSession runtime check before publication.
The separately named v2 packet adds only that check and two meaningful probes:
matching Spider with an impostor Game refuses before RNG/mutation; an unrelated
Tree preserves no-op without any Game/RNG object.

Final raw SHA256 pins:

| File | Raw SHA256 |
| --- | --- |
| `game_botanical_creatures.py` | `6d5df7a11a4635ee82f1a9390e697a8c1930b5c54f5305c59405303d5c074f21` |
| `tests/test_bm29a_creature_consumers.py` | `d03bd5d1de5e7c8e328e01c019d10b9ebe4393eca247ea5f50d8103507ffbba8` |

Actual source-copy checks passed **69 tests in 4.21s**: 32 helper tests plus the
separately held 37 navigation tests. Own publication-focused checks passed
**32 tests in 0.71s** on the actual accepted World base. Tests cover every d6 face
for fresh/ready/spent uses, strict corrupt-use refusal, stale copied Unit/wrong
turn, exact/mismatched source identity, unaffected conditions/actions, no query
roll/spend and preserved following RNG roll. They call the real GameSession
helper seam directly, with actual Unit/block overlay and source Dice.

The coordinator independently read both final v2 files, pinned an actual World/
Arena source packet of 1,081 files (manifest SHA256
`218acd87a10ee0d8520ce1db0e994ac83df2937b337a85a4ceb30c17973d8450`),
and reproduced **32 passing tests in 2.62s**. It accepted standalone helper scope
and the actual Game refusal, retaining all shared integration boundaries.

Own full root `uv run --project engine-backend --locked python scripts/verify.py`
passed: **2,066 backend tests, 3 skipped in 805.35s**, plus every reviewed text,
candidate/schema, source/coverage, strict historical freeze/release,
asset/894-image, capability, importer, adapter, TypeScript, lint and frontend
assertion check. The log is ignored `tmp/bm29a/creatures-root-verify.log`.
Five-file local checks passed: four links, no anchors and no trailing whitespace.
Module/test pins stayed unchanged throughout. Commit/push and this revision's
exact-commit hosted Verify follow these successful checks; no hosted pass is
claimed yet. No server, frontend/asset or visual check was run by this worker.

## Required integration

Root owns installing the actual once-per-turn seam and using these trait queries
only through reviewed current geometry/registered contact. Root also owns actual
v6 legacy-fallback monster profile/Initiative/save lookup, printed Bite's separate
Piercing/Poison rider and Critical doubling, source-owned Web objects/Action/save/
spent use/destruction/aftermath, seen legal targets and deterministic full-footprint
AI. The existing actual block-rider resolver can consume the printed 2d6 Poison
once its real lookup uses v6; this helper adds no duplicate damage resolver.

This five-file step changes no shared hook, State/schema, historical registry,
geometry, source/freeze, catalog, asset or frontend. The Fly choice barrier was
resolved by the user's measured-flight answer after the Arena publication;
actual geometry/flight consumers still require the coordinator's reviewed contract.
Sight convention remains separately pending. Neither pure source facts nor this
step's CI closes G2/G3/G4/G5, visuals, persistence or earned-player acceptance in
[the parallel plan](PARALLEL_PLAN.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
