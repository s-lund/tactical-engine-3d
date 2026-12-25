# BM29a — grounded botanical navigation preparation

Status: reviewed pure graph preparation; local publication checks passed.
Exact hosted revision is reported after commit and push. Author
BM25a/BM29a; separate source/code reviewer the coordinator. This packet owns
only the new grounded navigation module, its unique tests and this evidence,
task prompt and learning. No shared Game, playback, movement, models, AI, LOS,
Web, UI, service, source candidate or historical freeze changes.

The actual Program-bearing World base is
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`,
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37118091262).
Required actual arena/geometry dependency is
`b51a12c0d12b445cf427abe31b51b1e7f26c411e`,
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37120819591).
Required exact trait helper is
`ca9e2c6a3475c7e1f07085c5d7431a637158abcd`,
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37123630652).
The coordinator explicitly released navigation from exact-green ca9, with
Arena b51 cherry-picked as a preparation dependency. Its resulting own branch
dependency revision is157a9d3 (same reviewed Arena content). No combined-base
acceptance is claimed before this tree's full verification and exact CI.

## Exact interfaces and scope

Read the accepted [G1 geometry](BOTANICAL_CONTRACTS.md), actual Grid/pathfinding/
movement/visibility interfaces and named canonical PDF entries. New
`adventure.botanical_navigation` has immutable context/frame/body/link/edge/
route/prefix records with scalar/tuple/frozenset children. Context compiles actual
ArenaGeometry plus matching Grid; frame validates real GameSession/Unit/roster
identity, actual retained BotanicalArenaContext, current canonical movement
layers, held companions and real effective Speed/source traits.

The APIs are `navigation_context`, `navigation_frame`, `botanical_reachable`,
`botanical_path_cost`, `botanical_legal_prefix` and `as_path_result`. The last
converts checked results into fresh old PathResult containers; it does not
grant a new path or validate arbitrary old paths. A retained prefix checks the
chosen route against current facts without rerouting. No module mutates Game,
spends, rolls, decides a Reaction or fabricates a source-owned move award.

Full-footprint ordinary steps stay on uniform support and retain corner checks,
current occupant/no-stand/difficult layers and5-foot diagonal/orthogonal costs.
Only declared size-aware links change support. Medium/Small links at x3,4,9,10
charge25/15 feet without/with actual Climb Speed; Large links x3/9 charge30/20.
Huge has no declared link. Current source climbing/difficult/crawling costs
apply to physical legs before drag multiplier; multiple difficult suppliers
do not multiply the same entering-footprint charge. Prone has no new vertical
link until source-legal standing. Held companions require matching legal
support/links and collective swept occupancy; no actor-only drag teleport.

Forced routes have physical uniform-height horizontal legality only; no forced
climb/fall permission. Ordinary/feature actors with actual incapacitation or
Speed0 have no routes. All airborne actor/companion/roster state refuses this
bounded grounded consumer; the new Fly geometry contract is a separate step.
No body height, roof, underdeck, arbitrary ceiling path or flight interpretation
is inferred from support metadata. Original flat consumers remain intact.

## Review and actual checks

The coordinator read the complete v2 source/tests and independently passed37
navigation cases in6.42s from an actual World+Arena+creature-v2 source packet,
manifest `ae20cb779a350dacad883d3fe0559a1a9a9a698cd14dbdf5337e11f138156441`.
The original v2 source/test pins were
`bbc784e66e9b0c70eb223c8b8d6d0fa2b579b1e5b9311548cc281c79774ed75f` and
`4ae1c4d90a5fced516b33552a5271dc6631c6461702a77637f061f5cbcdada05`.

A fresh canonical source read identified source-locator corrections only:
Prone p186 and Speed p188, replacing erroneous p190/p192 in both headers and
one comment. The separately named v3 preserves predecessor packets and changes
no executable code or test logic. Current source/test raw SHA-256 pins:
`e2a472356152ed3beb6bb30f53f1125bb7419ea7f430f29fc9e67b30c2ad9930` and
`49cceeaee335c1794e42445d65de1a54cfa5420f2336deda9f5aa5c4d44c149f`.
The coordinator separately reviewed that exact tiny correction against the
immutable v2 packet and all three draft documents, approving the five-file
publication on the explicitly arranged dependency tree.

Own fresh1,462-file hash-checked real source copy passed69 navigation+trait
cases in5.15s. Actual tests cover declared Large/Medium links and costs,
unsupported/mixed/full-footprint corners/swept blockers, occupied pass-through
versus destination, movement/source state, drag/crawl/difficult aggregation,
stable prefixes, real Game identity refusal, no mutation/RNG and old flat-grid
path/cost/facing agreement. All fixtures are explicitly synthetic diagnostic
IR with real Package/Program/Game consumers, not generated or earned records.
No oracle or future generation output was accessed.

Actual final own-checkout results on `codex/blackmarsh-bm29a-navigation`:

- All 107 arena/geometry/navigation/trait cases passed in 5.96 seconds.
- Root `uv run --project engine-backend python scripts/verify.py` passed:
  2,141 backend tests, three skipped in 826.18 seconds; every static/schema/
  source/release/text/catalog, 894 image-decode, TypeScript/lint and frontend
  assertion check passed. Log: ignored `tmp/bm29a/navigation-root-verify.log`.
- Exact five-file link/anchor/whitespace review passed: one local link,
  no local anchors; staged diff check passes before publication.

The published SHA and exact hosted GitHub Actions Verify run/conclusion are
reported to the coordinator after push. No pending run is reported complete;
independent preparations continue while hosted checks run.

## Remaining integration and acceptance

Root owns actual legalpath/reachable/move/playback spending and turn/reset calls,
source-owned feature awards, ordinary OA/drag release, current Web height-layer
adapters and discovery stops. Those calls must retain checked link IDs/physical
costs and revalidate actor/current context each beat. Actual authored climb AI,
range/LOS/volume/contact and live arena installation are separate consumers.
The reserved actual integration test is held until those real hooks exist;
no mock Game interface or pure test claims their completion.

Real runtime/persistence/restart/visual/earned quartet and G2/G3/BM33 acceptance
remain open. Exact hosted CI for this graph does not certify those gates.

Source: Movement/Size pp14–16, Climbing pp178–179, Crawling p179, Prone p186,
Speed p188, `rules/SRD_CC_v5.2.pdf`, SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
