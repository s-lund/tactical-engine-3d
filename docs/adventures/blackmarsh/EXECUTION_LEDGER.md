# Blackmarsh parallel execution ledger

Coordinator and integration reviewer: Codex primary agent. Execution authorized
2 October 2026 by the user and [execution prompt](../../../prompts/2026-10-02-blackmarsh-parallel-execution.md).
Scheduling and gate definitions remain in [PARALLEL_PLAN.md](PARALLEL_PLAN.md).

## Baselines and publication

- Accepted gameplay baseline: `b778f1a34c0ca0c9ad9e8fbf5fca601e60549278`,
  [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36973304155).
- Planning publication: `810f991f981831af879e77e3f38ea51b57c7561c`, branch
  `codex/blackmarsh-parallel`; [Verify](https://github.com/s-lund/tactical-engine/actions/runs/37056968032)
  passed for that exact commit. It is the accepted first-wave worker base.
- Planning checks: 312 local links across seven documents, source line bounds,
  trailing whitespace and `git diff --check` passed. Prior planning records retain
  their own heading/DAG checks.

BM24's four decisions remain fixed: botanical dwellings 0814 next; level five
for Champion/Draconic/Life/Thief first; at least 14,900 new party XP on the full
continuing route; connected optional campaign arcs. Source-only generation will
use a new agent with only the approved frozen packet and no oracle history.

Additional scope answer, 3 October: the user selected Fireball for Sorcerers as
the ordinary third-level addition, retaining existing lower-level selections.
Required Life and Draconic subclass spells remain in scope. The user subsequently
selected measured Fly on the existing tile map: 60-foot flying Speed, hovering
while active, backend altitude/clearance, legal landing and falling on expiry.
The geometry interface and real consumers still require review/implementation.
The gallery visibility sight-height choice remains pending.

BM25q reports a verified 16-file immutable copy, with every file hash matching
and the retained source unchanged before/after. Source SQLite was never opened;
queries use only copied databases in read-only immutable mode. Coordinator reviewed
the durable provenance record separately.

Coordinator subsequently rehashed all 16 source/copy files and checked their
byte sizes independently, without opening SQLite. Documentation/source/route
reviews accepted BM25q preparation and BM25b design after the recorded edits.
Neither review closes a gameplay gate.

## Active reservations

The first wave used base `810f991f981831af879e77e3f38ea51b57c7561c`;
subsequent task bases are recorded individually below.
Checkout paths below are relative to the repository root. Every worker command
uses its assigned checkout. Coordinator owns this ledger, shared integration
hooks, root/campaign roadmap edits and integration Git operations.

| Task / owner | Branch / checkout | Exclusive writes | Reviewer / current state |
| --- | --- | --- | --- |
| BM25a / `bm25a` | `codex/blackmarsh-bm25a`; `tmp/blackmarsh-parallel/bm25a` | `docs/adventures/blackmarsh/{C5_L5_CONTRACTS,C5_L5_INTERFACES,BM25A_VERIFICATION}.md`; task-specific prompt/learning | Separate review accepted except Fly consumer; worker exact Verify passed; integration verification pending |
| BM25b / `bm25b` | `codex/blackmarsh-bm25b`; `tmp/blackmarsh-parallel/bm25b` | `docs/adventures/blackmarsh/{BOTANICAL_DESIGN,BM25B_VERIFICATION}.md`; task-specific prompt/learning | Review accepted; worker exact Verify passed; integration verification pending |
| BM25q / `bm25q` | `codex/blackmarsh-bm25q`; `tmp/blackmarsh-parallel/bm25q` | `docs/adventures/blackmarsh/{BM25_ACCEPTANCE,BM25Q_VERIFICATION}.md`, `evidence/bm25q-provenance.json` in that directory; task-specific prompt | Coordinator review accepted; exact branch Verify attempt2 passed; integrated green at `ba0235a` |
| BM25c / `bm25b` | `codex/blackmarsh-bm25c` from accepted `eb41608`; same assigned checkout | `docs/adventures/blackmarsh/{BOTANICAL_CONTRACTS,BM25C_VERIFICATION}.md`; unique BM25c prompt/learning | G1 authoring specification separately reviewed; exact worker Verify passed at `41a100e`; combined verification pending |
| BM25d / `bm25b` | `codex/blackmarsh-bm25d` from green `41a100e`; same checkout | `BOTANICAL.md`, `docs/writing/blackmarsh-botanical.md`, `content/text/blackmarsh_botanical.yaml`, BM25D verification and unique prompt/learning | Dedicated writer/separate coordinator review accepted 194 assets/eight profiles; exact `1e64699` Verify passed; current incremental integration under verification |
| BM26a / `bm25a` | `codex/blackmarsh-bm26a` from accepted `eb41608`; same assigned checkout | Exact G0 foundation files plus `adventure/campaign_store.py`; `world.py` only legacy preview cap; `srd/feature_rules.py` only dead-HP passive guard; four explicitly assigned historical migration tests; new `test_bm26a_*.py`; evidence/prompt/learning | Independent corrected-tree review accepted, 93 tests; final root 1,920 passed/three skipped, all later checks passed; exact `9fec241` Verify passed; combined verification pending. Schema5/JSON2 only |
| BM27-F / `bm25q` | `codex/blackmarsh-bm27-f` from accepted `eb41608`; same assigned checkout | `srd/c5_fighter.py`, `tests/test_bm27_fighter.py`, BM27-F verification/prompt/learning | Separate review accepted; 1,867 backend tests plus root static checks passed; `2245ecc` exact Verify passed; actual hooks separately prepared |
| BM27-R / `bm25q` | `codex/blackmarsh-bm27-r` from accepted `eb41608`; same checkout | `srd/c5_rogue.py`, `tests/test_bm27_rogue.py`, BM27-R verification and unique prompt/learning | Separate source/code review accepted; independent72 checks; full1,886/3 plus static checks and exact `2f3a776` Verify passed; current integration verification pending |
| BM27-CS / `bm25q` | `codex/blackmarsh-bm27-cs` from exact-green `9fec241`; same checkout | Three new `srd/c5_{cleric,sorcerer,cantrips}.py` modules, unique CS tests/evidence/prompt | Separate source/code review accepted; independent80 checks passed; publication root checks underway |
| BM26b / `bm25a` | Publication assigned `codex/blackmarsh-bm26b` from accepted `0a1b764`; same checkout | New candidate-v6 models/semantic validator, versioned schema/CLI/guide, unique tests/evidence/prompt/learning; new bounded `scripts/adventure_candidates_v6.py` | Separate pinned v2 source/code review and37 actual independent checks passed; static/transport/level predicate only; concrete runtime/G2 remain |
| BM31a source art / `bm25b` | Same checkout, separately owned source-only task | New natural Tree/Spider source sheets/species catalogs/portraits; unique art evidence/prompt/learning | Reviewed identities and source geometry; Tree frame generation underway; no public manifests/frontend/map operation; pixel and later actual map acceptance required |
| Withheld oracle / coordinator | Integration checkout, unpublished draft | `docs/adventures/blackmarsh/botanical-expectations.json` and unique evidence | Independently derived from reviewed source/G1/text; unavailable to generators; final review/freeze and G2 actual validator remain |
| Fighter hooks / coordinator | `codex/blackmarsh-fighter-hooks`; `tmp/blackmarsh-parallel/fighter-hooks`, from green `dd803c9` | Shared `game.py`, `game_c5_actions.py`, `combat.py`, `srd/abilities.py`, `game_initiative.py`, `game_decisions.py`, `game_playback.py`, unique tests/evidence/prompt | Actual Attack/Shift corrections independently reviewed21 checks; final98 targeted and full1,884/3 plus static checks passed; inspected ordinary diagnostic HUD/refresh/playback/four-yaw PNGs; `b545a5e` Verify pending; equipment/authored rounds/true restart/earned campaign remain |
| BM28-L / `bm25q` | Separate ignored packet; publication on accepted foundation base after CS | `srd/c5_life_spells.py`, unique Life test/evidence/prompt; exact copy of root-authored `C5_LIFE_INTERFACES_V2.md` | G0-L v2 source/code review accepted; independent79 tests passed; actual corpse/material/consent/cast consumers remain |
| BM29a reference preparation / coordinator | Integration checkout, accepted base `eb41608` | `srd/monsters_v6.py`, `tests/test_bm29a_registry.py`, reference-preparation evidence/prompt | Separate BM25q pinned-source/code review; 17 focused checks and final root 1,844 backend tests plus static checks passed; integrated green `ba0235a`; real trait/AI/Web/geometry consumers remain |

Each worker may write its own gitignored task scratch under its checkout. No
worker may mutate the retained `tmp/bm23-accepted-data` source. BM25q reads it only
to produce and verify its isolated copy. The coordinator is the sole visualizer
owner; all sub-agents are prohibited from visualizer edits and battle-map operation.
Ports 3000/8000 and unrelated existing worktrees remain outside worker scope.

## Gate and task queue

| Gate / packages | Current status | Release needs |
| --- | --- | --- |
| G0 / BM25a | Unaffected slices reviewed, published and integrated green at `eb41608` | FND/F/R/CS/L/D-FEAR/S source/interfaces accepted. Measured Fly scope answered; its reviewed geometry and actual consumers remain |
| G1 / BM25b → BM25c | Reviewed and integrated exact-green `0a1b764` | Exact gallery links, shared Attack accounting, schema6 patch request, same-ID web contacts and ground annex accepted as authoring specification; actual consumers remain |
| BM25q | Integrated green `ba0235a` | Provenance and independent acceptance preparation; final G0/G1 values and all runtime gates remain |
| BM25d | Writing/editorial/source review accepted; exact worker publication green | Incremental integration verification and separate oracle/G2 freeze remain |
| BM26a / BM27-F/R/CS / BM28-L/D/S | Pending specific G0 slices | Exclusive foundation/module ownership and actual integration consumers |
| BM26b / BM29a/b / BM31a | Pending specific G1 slices | Strict next-version admission, exact creature references, world semantics, reviewed asset briefs |
| G2 / BM30a | Pending | Complete frozen packet plus actual validator/resolvers; fresh-context source-only generation |
| G3 / BM30b / BM31b | Pending | Integrated runtime package and required assets; sole visualizer owner |
| BM32a / G4 | Pending stable interfaces | Rolling shared dispatch/registry/migrations and accepted runtime/visual package |
| BM32b / G5 | Pending player-ready package | Real earned continuation/new-tool use, alternatives/loss, true restart/manual load, legacy and root checks |
| BM33 | Pending G5 | Truthful reconciliation, exact publication evidence and next increment |

No contract, implementation, asset, runtime or player gate is marked accepted
solely because preparation exists. Each handoff will record branch, final SHA,
exact Verify URL, changed files, local checks, contract versions and remaining
integration needs. Each reviewed integration revision receives its own Verify.

## Integration history

Planning bootstrap passed. First reviewed integration batch merges the green
BM25a mechanics/interfaces and BM25b source/adaptation design. Documentation
diff/link/anchor/whitespace checks precede its publication; exact combined Verify
remains required before the revision becomes an accepted implementation base.
Combined local review passed: eight documents, 62 local links, five anchors,
no trailing whitespace; both branch diffs stay within their reviewed allowlists.
No gameplay/visual acceptance is attributed to this documentation batch.

Published combined revision: `eb41608b400b0425721d98942a060ccad8a86afc`.
[Verify attempt1 failed](https://github.com/s-lund/tactical-engine/actions/runs/37099671321)
at the shared-potion pointer journey: no cast POST followed the computed canvas
click, then its response wait timed out. All 1,830 backend tests and prior static,
freeze, asset and TypeScript checks passed. The personally inspected failure PNG
shows the potion still armed, without console/backend errors; it does not prove
the pointer cause. The unchanged exact revision is rerunning in
[attempt2](https://github.com/s-lund/tactical-engine/actions/runs/37099671321/attempts/2).
Attempt2 passed the complete run for the unchanged exact SHA, including the
main Verify, C1 HUD and final W7 equipment/reward journeys. `eb41608` is now the
accepted implementation base. The first failure remains recorded; its pointer
cause is unresolved and no check or timing budget was weakened.
BM25q's first attempt hit the 30-minute hosted job limit during the final W7
equipment/reward journeys. Prior steps passed; the whole run remains cancelled.
The unchanged exact commit passed the complete rerun in
[attempt2](https://github.com/s-lund/tactical-engine/actions/runs/37059057354/attempts/2),
including the final equipment/reward UI journeys. The cancelled attempt remains
recorded; no check or timeout budget was weakened.

| Worker step | Exact publication | Local checks / remaining integration |
| --- | --- | --- |
| BM25a | `dd803c965f686341b000d23a445793e2ae695868`; [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37061085110) | 32 links/1 anchor, pinned source/architecture review and staged whitespace checks. Reviewed FND/F/R/CS/L/D-FEAR/S; Fly movement held. Tactical Shift uses the whole-action no-op rule and actual free-path revalidation. All runtime consumers remain. |
| BM25q | `11f5f0a8b114b45721358a54d44ca265c7e81242`; [Verify passed, attempt2](https://github.com/s-lund/tactical-engine/actions/runs/37059057354/attempts/2) | 24 links/3 anchors, whitespace/JSON/staged diff checks; 16-file provenance independently rechecked. QA preparation complete; integration, G0/G1 final values, oracle and all actual runtime/player/visual gates remain. |
| BM25b | `a262def7e30a697924db7b0aee961dfb58e1fa76`; [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37059076638) | 28 links/4 anchors, source hashes, both index mappings, reward/route arithmetic and staged diff checks. Reviewed 15,000-XP full route, 12,600 partial cap, distinct optional 900-XP annex; exact G1 operations and consumers remain. |

Next reviewed integration combines the green BM25q provenance/preparation with
the separately reviewed, unused exact botanical reference module. Root local
verification passed 1,844 backend tests (three skipped) and maintained static,
freeze, asset, TypeScript, lint and frontend assertions. The only changes after
that code check are reviewed preparation/evidence documents. Combined document
checks passed: six documents, 29 local links, three anchors and whitespace.
Exact new-SHA Verify remains required. No arena, Web/AI, pixels or
earned-player acceptance is attributed to reference metadata or QA preparation.

Published QA/reference integration: `ba0235a1abb5b34f1609288e0c7b66e80974f7b0`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37102952857).
This is an accepted preparation base, with no gameplay gate attributed to it.

Next reviewed integration combines foundation
`9fec2417a29a27d7e6198f67af802362ebceb655`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37103142954))
and botanical contracts `41a100eceadcafa174fc2c26eadd388da831b315`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37102971981)).
Coordinator reviewed actual foundation code/migrations and all historical test
changes, plus literal source/G1 geometry/reward semantics. G0-FND v2 records the
additive preview cap and real JSON2 closure. Combined local verification passed:
110 focused checks in 47.04s; full root 1,937 backend tests passed, three skipped,
838.90s, followed by all maintained text/schema/freeze, asset/image/presentation,
inventory/configuration, TypeScript, zero-warning lint and frontend assertions.
Five-document review passed 17 local links, three anchors and whitespace. Root
log `tmp/blackmarsh-parallel/coordinator/foundation-g1-root-verify.log` SHA256
`79107876a0282a08c3ce986d1fda5aa7ee79e5df14401558bfd16c94073e23fe`.
No live services or original player data were used. Exact combined publication
remains required; schema6 operations, actual class/spell/creature consumers,
pixels and earned-player acceptance remain separate gates. The unpublished
withheld oracle draft is excluded from this integration commit.

Published foundation/G1 integration: `0a1b764f1ce1f68ceeadc9a66dbfea6fb016030e`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37106144498).
This combined base is released for the next-version validator and live consumers.

The next reviewed integration contains botanical writing
`1e64699d96c8023f2f014381254317421d9561a1`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37106512137))
and Rogue helpers `2f3a776c545b143c6ff13c5f3541e4fd4d111b9b`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37105114814)).
The coordinator separately reviewed the full manuscript/catalog and source rules,
plus72 independent Rogue checks. The additive G0-L v2 body/provenance contract
is included after source/code review and79 independent checks. The oracle remains
untracked and withheld. Combined local verification passed 1,996 backend tests,
three skipped, in 967.15s, followed by all maintained static, text/schema/freeze,
asset, TypeScript, zero-warning lint and frontend checks. Root log
`tmp/blackmarsh-parallel/coordinator/text-rogue-root-verify.log` SHA256
`f41db494fca24bdd79a80d5bb6c8a3a92a8a95378cc09023156f572407339e70`.
Exact new-SHA publication remains required; no live Rogue, Life, botanical or
earned gate is closed here.

Published text/Rogue integration: `712da4b9b721d9180b453c71dea2d1ac43913713`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37109323539).

The next reviewed integration combines Fighter consumers
`b545a5e53f92ab148859b32ed38ffd98b3d7656d`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37107534334))
and CS helpers `211bb6b72befb7f9b01f93a895417aa3ae4699f8`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37107582971)).
Root separately reviewed the source/code, independent worker reviews and
actual isolated Fighter HUD/map PNGs; G0-F v2 is linked before publication.
Combined verification and exact new-SHA Verify remain required. CS live consumers,
authored-object attacks, runtime persistence and earned campaign gates remain.
Combined local verification passed 2,133 backend tests, three skipped, in705.10s,
followed by every maintained static/text/schema/freeze, asset, TypeScript,
zero-warning lint and frontend check. Log
`tmp/blackmarsh-parallel/coordinator/fighter-cs-root-verify.log` SHA256
`473d55803b94b35731b9b0b68bc3e3e637633d02a6c5de8e3ca1e4ec8ed39096`.

Published Fighter/CS integration: `e58183b0fa701e28fa66e8bc37b6fd964e84dc10`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37110753188),
including all maintained browser, C1 and W7 journeys. This is the accepted
shared consumer base; actual campaign and earned-player gates remain open.

The next reviewed integration combines the bounded v6 validator/schema/CLI
`3657734724d59ec49209d4e5fdb7a9c89c84f28c`
([Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37108856903)),
Life helpers `3a3dc0f719c264a93405f5a55b3ebfdd8f2d7fd6`
([Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37109039186)),
unchanged Model/Roll alias and typed State helpers
`d858d1a8796eab3ca8b1ab6c07fdbe5776b6251c`
([Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37110746935)),
and Tree source art `9cee1be92cbc1f8aa9719ffcd84181d8a6bdbc54`
([Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37110319447)).
Root separately reviewed exact source/migration/release/test changes and passed
41 validator,79 Life and32 State checks. All82 declared Tree source hashes/bytes
passed independent integrity review; root personally inspected the four pose
contacts and portrait. Public bindings, Large/Huge maps, creature/Web consumers,
State6 world operations, paid third-level casts and all G2–G5 acceptance remain
separate work. Combined root verification and exact publication are required.
The withheld oracle remains untracked and excluded from this integration.

Combined local verification passed **2,283 backend tests,3 skipped in821.50s**,
then every maintained static/text/schema/freeze, asset/image, TypeScript,
zero-warning lint and frontend assertion check. The first command accidentally
used the root Python environment without backend dependencies and therefore
could not run backend checks; the unchanged source was verified through the
actual locked `engine-backend`/`qa` environment. No check was weakened. Log:
`tmp/blackmarsh-parallel/coordinator/schema-state-life-tree-root-verify-v2.log`.
Eight-document link/anchor/whitespace review and staged diff checks passed.
Exact new-SHA hosted publication remains required.

Published validator/State/Life/Tree integration:
`17d475af9481343a0eabd8d6384933061a347ae5`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37113697470).
All maintained hosted browser/C1/W7 steps passed. This is the released combined
dependency; the source-only and open runtime/visual/earned boundaries above remain.

The next independent reviewed integration contains Fear predicates
`32dac5abb36ebaed333f2a89df82ed5320c19de1`
([exact Verify attempt2 passed](https://github.com/s-lund/tactical-engine/actions/runs/37110661168/attempts/2))
and selected Fireball/Font source helpers
`4ca21c489dd7faf369e3ae19776b4a107307dfb2`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37111529799)).
Root separately reviewed source/code and independently passed65 Fear and32
selected-spell checks. The Fear first run's inherited lighting browser race
was retained; unchanged exact-SHA rerun passed, without weakening checks.
These bounded predicates/costs/counts and audited spell worksheet do not add
owned spells or runtime casting. Actual spell/AI/movement/material/death-time
consumers, pending Fly adaptation and G2–G5 remain. Combined local verification
and exact new-SHA hosted Verify are required before releasing this revision.

Combined local verification passed **2,380 backend tests,3 skipped in918.35s**,
then every maintained static/text/schema/freeze, asset/image, TypeScript,
zero-warning lint and frontend assertion check. Log
`tmp/blackmarsh-parallel/coordinator/fear-selected-root-verify.log` SHA256
`6327dcd39ed61c2f507967bd2687577b667f1aa43535c5cb8fba6ab3a3853a03`.
No helper scope or remaining runtime/visual/earned boundary is expanded by this
green local result. Exact new-commit hosted publication remains required.

Published Fear/selected integration: `d58b78bc39407c4a22af7005ac853c771a676a42`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37116270018).
All maintained hosted Verify/browser/C1/W7 steps passed for this exact commit.

Next reviewed incremental integration: Spider source task
`985fe0a47b11badda0e32889af7c98445f64267c`,
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37116273788).
Root separately inspected all four pose contacts and portrait, and independently
checked all88 declared source files' hashes, byte lengths, PNG dimensions/modes
and actual staged blobs. The exact manifest
`8ba02859f9dc707270875e0f5c16762b09a887c1f45f0bb8ff69e7fc97aad110`
retains the original reviewed86-file package history. Narrow species/portrait
transport attributes preserve exact metadata bytes; no global Git policy changed.
This source-only task does not add public/index bindings or claim Large2×2,
four-yaw/pose/HUD/downed inspection. Combined verification and exact integration
CI are required. The separately reviewed World-v6 branch is published at
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`;
[Verify pending](https://github.com/s-lund/tactical-engine/actions/runs/37118091262).
Its final local root run passed2034/3 in762.88s plus all maintained checks,
and106 focused persistence/release cases in56.52s; exact-green dependency release
still awaits that run. The withheld oracle remains excluded.

Spider combined local verification passed **2380 backend tests,3 skipped in836.30s**,
then every maintained static/text/schema/freeze, asset/image, TypeScript,
zero-warning lint and frontend assertion check. Log SHA256
`820bb618efdb549a685dcf615b2dfa119d02e9b773956fb9b5e539883605c8a3`.
Exact integration publication remains required. World3a5b6a2 meanwhile passed
[its exact Verify](https://github.com/s-lund/tactical-engine/actions/runs/37118091262),
including every maintained hosted browser/C1/W7 step. This releases the worker's
separate arena and six-operation publications; actual combined integration,
runtime registration and G2–G5 acceptance remain open.

Published Spider integration: `dde55126941701fbcd554e892485e9ea3282dbcf`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37119733503),
including every maintained hosted browser/C1/W7 step.

Next reviewed integration combines exact-green World
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`
([Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37118091262))
and exact-green Tree transport `2059becced62840fd05b2e884cb29e0d67c7df07`
([Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37118580148)).
Root authored/reviewed the actual State6 composition, world context and save
migrations, retained prior release pins and failed-run evidence, and reviewed
the Tree's exact source package with unchanged raster bytes. The additive
`district_state` import conflict was resolved by retaining all four actual typed
botanical imports. An initial verifier launched during that unresolved conflict
failed and is discarded. The clean final combined run passed **2,406 backend
tests,3 skipped in815.97s**, followed by all maintained static/text/schema/freeze,
asset/image, TypeScript, zero-warning lint and frontend assertions. Log
`tmp/blackmarsh-parallel/coordinator/world-integration-root-verify-clean-v1.log`
SHA256 `8a298e286d6cf4910d1dfa62c188f1958ad1c6d02b551792f2649e2a5e94b9bf`.
Exact new-commit push/Verify remains required before releasing this combined base.
The withheld oracle is excluded. The six operations, installed arena, Web/AI,
public creature bindings and actual runtime/visual/persistence/earned gates remain.

Independent completed work awaiting subsequent reviewed integration includes
Arena `b51a12c0d12b445cf427abe31b51b1e7f26c411e`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37120819591))
and Aid source ledger `46554f3e50c6669609177b9b9c7017fd600d56dc`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37120490769)).
Root independently passed38 actual Arena and103 Aid checks. These helpers still
require their declared shared runtime consumers. Six icons
`e6f4bd16e776ad38454a9adad21478d5f7a1d1a6`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37118865248))
are assigned to the separate caster integration after source/pixel review.
Source-only G2 packet preparation has an independent worker with exclusive new
`imports/botanical-v1` files; root retains oracle review and generation release.

Published World/Tree integration: `eb4e84e8da2795748661196f63b1b8689aaf3a8d`;
[exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37123316195).
All maintained hosted Verify, C1 and W7 phases passed for this exact commit.

The next reviewed integration combines Arena `b51a12c0d12b445cf427abe31b51b1e7f26c411e`,
six real world operations `82089853bd6820c514575b0d47c4cededa8f9a5c`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37122193491))
and Aid source ledger `46554f3e50c6669609177b9b9c7017fd600d56dc`.
All sixteen new paths integrated cleanly; root separately reviewed the actual
source and tests, including38 arena,35 operation and103 Aid cases. The final
combined root verifier passed **2582 backend tests,3 skipped in733.88s**, then
all maintained static/text/schema/freeze, asset/image, TypeScript, zero-warning
lint and frontend assertions. Log `tmp/blackmarsh-parallel/coordinator/arena-operations-aid-root-verify.log`
SHA256 `0efa64e301eb10cf5b62fc28b9203912c3ae993bf16f675a7405113f3a0b8d09`.
Exact combined push/Verify remains required before releasing this dependency.
Actual shared Arena dispatch/AI/Web/movement and multisource Aid lifecycle hooks
remain; this preparation does not close runtime, visual or earned-player gates.

Independent additional publications passed: exact creature helper
`ca9e2c6a3475c7e1f07085c5d7431a637158abcd`
([Verify](https://github.com/s-lund/tactical-engine/actions/runs/37123630652))
and source-only G2 packet preparation `9f9b673e6a1ec0a139196865029c3bfe4b31fa0b`
([Verify](https://github.com/s-lund/tactical-engine/actions/runs/37124325823)).
Root independently read/checked those exact sources; neither is integrated in
this sixteen-path revision. G2 release still requires withheld final peer review.
All frozen sources and both withheld oracle versions remain excluded from this
implementation commit. The new independent v2 expectations correct provenance
labels and expand source coverage without changing v1 expected gameplay values;
both versions precede any botanical trial and remain unavailable to generators.

The user accepted authored Fly collision heights: quartet heroes5 feet, Giant
Spiders10 feet, Awakened Trees15 feet; support surfaces are solid below their
declared height. Root reviewed the new absolute-altitude/body/ceiling packet and
accepted paid planar steps plus separate5-foot vertical legs. This version
supersedes only the historical held additive-flight sentence. Source-loss/fall,
actual shared lifecycle and sight integration remain separate consumers; the
gallery sight-point question is still pending. Navigation v3 publication has
exclusive new paths on explicitly combined green creature/arena dependencies;
its actual shared movement hooks remain coordinator-owned.

Arena/operations/Aid integration `ac03f824de0d2d54625b51117580b5a6603c65d9`
passed exact [Verify37126154817](https://github.com/s-lund/tactical-engine/actions/runs/37126154817).

The next combined revision includes separately reviewed green creature `ca9e2c6`,
G2 packet `9f9b673`, and actual caster publication
`0d9de35a480b3406099b63ab94a2492de5f4c5a7`
([exact Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37126430361)),
together with its coordinator shared preparation `16a870b`. Three narrow Game
conflicts joined the slot/caster imports, mixin bases and effective action preview;
no whole-file replacement or dependency code was discarded. Focused actual
casting checks passed121 cases. Root personally inspected the isolated Burst
type/extra Skip, Sear Use/Skip, paid-third Life heal and Font create/convert HUDs.
These diagnostic visuals do not certify the earned journey.

Initial full backend pytest ended at94 percent without a failure report; all
other maintained checks passed. The unchanged tree's required repeat with crash
diagnostics passed **2735 backend tests,3 skipped in758.24s**, all static/text/
schema/freeze and inventories,906 image decodes, TypeScript, zero-warning lint
and frontend assertions. Final log
`tmp/blackmarsh-parallel/coordinator/caster-creature-g2-root-verify-attempt2.log`
SHA256 `961a03e6baf4865535d3ccd95e774d0d333463ef99285e3ede52c016b482e038`.
The initial failure log remains retained. Exact combined publication/Verify is
required before releasing this integrated revision. Both withheld oracle files
remain untracked and excluded; neither packet includes them.

Independent navigation `c2db0156fc4ff9b2327b273ea5f71341bce30d38` passed exact
[Verify attempt2](https://github.com/s-lund/tactical-engine/actions/runs/37126998340/attempts/2).
Its first pointer timeout and screenshot are retained; root inspected the Hunter
selected in that failed Paladin check. No source changed for the rerun. Native
combat hook publication `1198483673ffd64a97b2788c2d9ff040c4f904ac` has independently
accepted actual source and a2627-test local full pass; its exact hosted Verify
37129219488 is pending. Both revisions remain outside this integration.

G2 publication procedure2 `247c19bbde8aa02115d058cc563f10b4d19820b3` passed exact
[Verify37127424980](https://github.com/s-lund/tactical-engine/actions/runs/37127424980).
Root reviewed its three new files, all27 immutable v1 files, whole inherited
World3a executable and actual schema/input/contract checks. Independent withheld
source expectations v2 were frozen before any botanical generation and separately
approved by `/root/bm25q`. Root explicitly released five fresh `fork_turns:none`
source-only trials under procedure2. Run01 started from247c19b in its own worktree;
initial candidate/report raw bytes and complete actual access transcript were
preserved before any parsing/checks. Its publication phase is separate and may
not rewrite raw output. No trial validation, composition or source-acceptance
result is inferred. The new procedure is not yet integrated here.
# 3 October — native hooks and navigation/procedure integration

Coordinator `/root` independently confirmed combined caster/creature/G2-v1
revision83444205859edd5ed6418a91b98c943eaf7875f1 green at
[Verify37130779558](https://github.com/s-lund/tactical-engine/actions/runs/37130779558).
The next incremental batch installs reviewed exact-green native hooks1198483
([Verify37129219488](https://github.com/s-lund/tactical-engine/actions/runs/37129219488)),
pure grounded navigationc2db015
([Verify37126998340 attempt2](https://github.com/s-lund/tactical-engine/actions/runs/37126998340/attempts/2))
and preserved-publication procedure247c19b
([Verify37127424980](https://github.com/s-lund/tactical-engine/actions/runs/37127424980)).
Own helper/current exact-source reviews and retained failure evidence are in
their task documents. Combined root verification passed:2,785 backend tests,
three skips in742.38s, with all schema/freeze/text/assets/TypeScript/lint/assertion
checks passing. The complete retained log is
`tmp/blackmarsh-parallel/coordinator/native-navigation-procedure-root-verify.log`.
Exact new integration CI is pending; no older green SHA certifies this batch.

Fresh source-only procedure2 initial raw outputs for runs01–03 were copied as
bytes and hashed with complete actual initial generation JSONL before candidate
parsing. Runtime JSONL omits collaboration dispatch input; that limitation is
recorded separately from the exact approved prompt/source-row preservation.
Run01 publicationdfa31b1fc99a491ca9548a9ab8debfd5550eaf0b passed
[Verify37131857376](https://github.com/s-lund/tactical-engine/actions/runs/37131857376),
with2034 backend tests/3 skips plus all root checks. Only its two unchanged raw
files were committed. The worker recorded and removed transient push-introduced
tracking settings, without touching raw artifacts. Run02 publication4428c751
passed [Verify37133757749](https://github.com/s-lund/tactical-engine/actions/runs/37133757749);
run03 publication25ffe3b passed
[Verify37133804974](https://github.com/s-lund/tactical-engine/actions/runs/37133804974).
Both workers preserved raw artifacts; both reported push-introduced tracking
configuration changes. Run03 removed its upstream and did not claim whole shared
config byte equality. Fresh runs04/05 use separate fork-none contexts and the
same approved19 source paths. No static/composition,
source acceptance or G2/runtime admission is claimed for any trial.

Root reserves actual navigation consumers in its isolated botanical-hooks
checkout, now on codex/blackmarsh-botanical-navigation-hooks. Twelve actual move,
settlement, stale-prefix, optional award, native enemy, forced movement and
printed-reach boundary cases pass; combined focused79 cases pass. Initial browser
inspection exposed absent native creature asset bindings; Root connected the
ten reviewed sheets/portraits through both rich indexes and generated tables.
Root personally inspected both creatures at four yaws, held attack/defend/hit
poses, matching Inspect portraits and existing idle-fallback downstate, plus
1366/1920/3440 viewport PNGs. Refresh settled a queued measured climb at the
correct five-square cost while preserving Action/Bonus Action. These are
diagnostic checks. Own publication/full verification, flight/contact/sight and
real candidate/earned acceptance are still pending.

Frozen flight-v2/source packet was independently copied byte-for-byte and tested
by Root against the actual current Game/arena:114 passed in8.19s. Mode allowances
use the same distance already spent, and no source, frame or cast mutates budgets.
Actual casting, source clock, movement, fall, persistence and visual consumers
remain the coordinator's responsibility. Worker publication release is separate.

## 3 October — completed publications and rejected original imports

Root independently confirmed exact integration `d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`
green at [Verify37135609895](https://github.com/s-lund/tactical-engine/actions/runs/37135609895).
All five original import publications are now exact-head green; every original
output failed real static validation before composition. Raw bytes/transcripts,
actual dependency objects and errors are retained in
[the rejection record](BM30A_PROCEDURE_V2_REJECTION.md). No candidate is admitted.
A separate contract reviewer and dedicated writing worker prepare a versioned
successor; neither may be a fresh generator. Old validators/text/freezes remain.

Root's actual grounded navigation/public bindings publication
`1906fc67077290d12cea5175f6fc3a13af3344aa` passed full local verification
(2,681 tests/three skips, 914 image decodes and all remaining checks), with
personally inspected native PNGs and actual climb refresh settlement. Its exact
[Verify37139504640](https://github.com/s-lund/tactical-engine/actions/runs/37139504640)
completed successfully. Root's real Mass Healing Word publication
`45fe1be46b9826932155f7e3785ca965370d831e` passed full local verification
(2,378 tests/three skips, 906 images and all remaining checks), plus ordinary
select/Cancel/Confirm and personally read four-yaw PNGs. Its exact
[Verify37139534574](https://github.com/s-lund/tactical-engine/actions/runs/37139534574)
completed successfully. Both were independently confirmed exact-head green by
Root before integration; the combined revision still needs its own evidence.

Separately reviewed Sorcerous Restoration consumers
`91d17aa8f26d83f4a581980099ddfd768acf915c` passed
[exact Verify37139005561](https://github.com/s-lund/tactical-engine/actions/runs/37139005561)
and full local verification (2,763 tests/three skips plus all remaining checks).
The narrow append-only historical source-path release preserves all older freeze
records/tests. Root independently reran 81 real tests. Frontend rest controls,
ordinary visual use, combined integration and earned use remain unfinished.

Fresh worker `/root/flight_frame_publication` owns only four new source/frame/test
paths plus unique documentation on exact-green d3738a. It preserves the reviewed
source/v2 frame packet with only the released test import locator change. Root
retains all actual cast/movement/fall/contact/persistence and visual consumers.
The user-approved body heights remain heroes5/Spiders10/Trees15 feet and solid
declared supports; the gallery sight-point choice remains pending.

Root's current incremental integration includes the five rejected raw trial
publications, exact-green grounded consumers1906fc6, Restoration91d17aa and
Mass Healing Word45fe1be. Three asset/Game conflicts retained every existing
453 metadata row and added exactly ten reviewed native rows, with all caster
and navigation mixins preserved. The later Game/QA conflicts preserved both
real consumers/adapters; the generated catalog now has51 named cases/86 aliases.
Combined actual navigation/healing/restoration/reliability checks passed207 tests
in86.23s. All integrated initial raw blobs still equal their original bytes.
Complete root verification of integrated source revision
`dc9eb26c92e21489220d9fca3bfa460e81e40f31` passed: 2,843 tests/three skips
in 1089.22s, 926/926 image decodes, and all source, schema, freeze, asset,
TypeScript, lint and frontend assertion gates. The retained root log is
`tmp/blackmarsh-parallel/coordinator/navigation-mass-restoration-integration-root.log`,
SHA-256 `bcc2acd6204e5450f81db1c4c09a91d2ddf8b7f9cb39e48287c48322cff20968`.
The final documentation record does not change that tested implementation.
Final integration `fa9c6a905917702c514bb55c4be15bb48f7e1f29` passed
[exact Verify37142877249](https://github.com/s-lund/tactical-engine/actions/runs/37142877249).
Root independently confirmed the run's exact head and successful conclusion.

Root separately completed ordinary Sorcerous Restoration UI checks on a
disposable diagnostic campaign: actual travel to the Temple, 600-round Short
Rest, free Finish, later reoffer after declining, actual one/two-point choices,
one-point-only cap, and no reoffer after use until a Long Rest. The source-owned
resource projections retained slots, HP, Action, Bonus Action and Reaction.
Root personally read the dedicated generated icon at native/256/64/32 sizes
and the real dialog PNGs at 1366/1920/3440 widths. Its isolated publication still
passed full local verification: 2,763 tests/three skips, 908 image decodes and
all remaining gates. Final publication `f92ca693500cfe2a9402f4bce540f3e904080fce`
is waiting for its own exact Verify37144115625. These are diagnostic consumer
checks; earned progression and final combined acceptance remain required.

## 3 October — flight frame, reviewed authoring and contract integration

Root independently confirmed three exact-head worker publications before
cherry-picking them: flight frame `b22b261707fc928a0f9a2f1ad129966396eb9fbd` at
[Verify37141924703](https://github.com/s-lund/tactical-engine/actions/runs/37141924703),
eight additive reviewed authoring messages `866bd30568c1bdce60804bae1e6fe1e9305b82c6`
at [Verify37141455720](https://github.com/s-lund/tactical-engine/actions/runs/37141455720),
and the separately reviewed v7 contract proposal
`dfa024e043e91c1a79b39c175cab99696f462282` at
[Verify37140053762](https://github.com/s-lund/tactical-engine/actions/runs/37140053762).
No conflicts occurred. The frame's 114 focused tests passed in 5.62s.
Complete root verification of integrated source revision
`484690768350fafdd599b89de622a5db168edd8e` passed: 2,957 tests/three skips
in 556.26s, 926/926 image decodes, and all remaining gates. The retained log is
`tmp/blackmarsh-parallel/coordinator/flight-authoring-integration-root.log`.
Its SHA-256 is `0c1000a0ea4acda42e40a7dce08e8cca34b4f6220f79be19244c41685dbc745f`.
The final documentation record does not change that tested implementation.
Final integration `4f600ab3fed7249158e77365bf4bcdca8096e022` passed
[exact Verify37145798586](https://github.com/s-lund/tactical-engine/actions/runs/37145798586).
Root independently confirmed the exact head and successful conclusion.

Actual Fly casting, clock cleanup, movement, landing/falling, contact, sight,
durable persistence and player presentation remain open. The new messages are
reviewed authoring inputs; the v7 runtime consumer and fresh procedure trials
remain open. Existing source packets and all five rejected originals remain
unchanged.

## 3 October — restoration controls and direct v7 authoring integration

Root independently confirmed final restoration publication
`f92ca693500cfe2a9402f4bce540f3e904080fce` at
[Verify37144115625](https://github.com/s-lund/tactical-engine/actions/runs/37144115625),
then integrated its implementation and final documentation bytes. The two rich
index conflicts preserved all 463 existing rows and added exactly the reviewed
restoration icon; actual public/generated asset drift checks passed. Root's
already inspected ordinary rest-dialog evidence remains diagnostic rather than
earned-player acceptance.

Root also independently confirmed direct v7 authoring implementation
`7f91cb57dd1edd57ce41ead30560ba518e9ef83b` at
[Verify37145244855](https://github.com/s-lund/tactical-engine/actions/runs/37145244855),
reviewed its actual typed input/check/milestone/latch boundaries and direct
validation/CLI separation, and integrated the twelve new files without conflicts.
Root added its exported schema check to the canonical verifier; all older checks
remain. Independent combined contract/CLI/restoration checks passed369 tests
in74.31s. Complete root verification of integrated source revision
`5005f897ad5e1dfb65cee8bc48bc5c5f4bcc475c` passed: 3,262 tests/three skips
in1139.06s, 928/928 image decodes, and all remaining gates. The retained log is
`tmp/blackmarsh-parallel/coordinator/v7-rest-controls-integration-root.log`,
SHA-256 `606eae3bf4323f9cbc8ae162dd7489182aacb906bcac7f720842f1809111ba8a`.
The final documentation record does not change that tested implementation.
Final integration `abb1467914396028aea99a39d6bc6c5f0794e591` passed
[exact Verify37149152216](https://github.com/s-lund/tactical-engine/actions/runs/37149152216).
Root independently confirmed the exact head and successful conclusion.

The v7 worker now prepares actual runtime check settlement and encounter alert
consumers in a separate isolated branch. Its tracked preparation cannot certify
absent shared production dispatch; ignored snapshots exercise the proposed real
dispatch. Original validators, source packets, all five rejected trial outputs,
and all historical authoring text remain unchanged. Fresh procedure3 imports,
runtime admission, measured contact/sight, durable and earned acceptance remain
open.

## 3 October — subsequent consumer reservations

Root independently confirmed exact-green Fear preparation
`a1bfe4a12760129adba65b9acab92aa9580b8d1a` at
[Verify37146812153](https://github.com/s-lund/tactical-engine/actions/runs/37146812153)
and Rogue preparation `9bc5d6f172e9577db9b55b13e6ca9bcdfb9a9eb7` at
[Verify37147134578](https://github.com/s-lund/tactical-engine/actions/runs/37147134578).
Both include all hosted UI journeys; Root reviewed their actual modules and
ignored shared-hook packets. Their tracked preparation is ready for incremental
integration, while actual shared dispatch, measured interactions, visual and
earned-player acceptance remain open.

Worker `/root/rogue_consumer_preparation` now owns the separate Revivify worktree
`tmp/blackmarsh-parallel/revivify-consumers`, branch
`codex/blackmarsh-revivify-consumers`, on exact-green4f600ab. Its exclusive tracked
paths are new `game_c5_revivify.py`, `test_bm28_revivify_consumers.py`,
`BM28_REVIVIFY_CONSUMER_PREPARATION.md`, the unique 3 October prompt and learning.
Worker `/root/fear_consumer_preparation` now owns the separate Fireball worktree
`tmp/blackmarsh-parallel/fireball-consumers`, branch
`codex/blackmarsh-fireball-consumers`, on the same accepted base. Its exclusive
tracked paths are new `game_c5_fireball.py`, `test_bm28_fireball_consumers.py`,
`BM28_FIREBALL_CONSUMER_PREPARATION.md`, the unique 3 October prompt and learning.
Each worker stages proposed shared hooks only in its ignored temporary packet;
Root retains shared backend, storage, geometry, public assets, frontend, roadmap
and integration ownership. Each new step still requires full local verification,
its own commit/push and exact-head Verify. Root remains the sole visual worker.

## 4 October — real Fear/Rogue integration and additional consumers

Root integrated the exact-green Fear/Rogue preparations and reviewed shared
packets, preserving all earlier consumers. Actual generic/L2 hit decisions,
Poison clocks, remaining Fear turns, fresh Opportunity Attack sight and source
record reconciliation have focused production checks. Four dedicated Rogue
icons, corrected Fear spell metadata and normal controls were inspected on one
disposable server pair. [Integration evidence](BM29D_FEAR_ROGUE_INTEGRATION.md)
distinguishes both unsuccessful full attempts and the reviewed cumulative
single-file releases. The third stable root run passed 3,364 backend tests/three
existing skips, all 936 image decodes and every remaining static/frontend gate.
The exact integrated commit `2c67d2e9fa3f04d915b57371c06893893e02e65f` passed
[whole Verify37183272428](https://github.com/s-lund/tactical-engine/actions/runs/37183272428),
including all W7, C1 and equipment/reward UI journeys. This is not G3.

Root independently confirmed Fireball preparation
`85aa5dc2a38089b2ef2aea346e2460a805103691` at
[Verify37179149907](https://github.com/s-lund/tactical-engine/actions/runs/37179149907),
including all browser jobs. Its five new files and reviewed six-file v3 hook
packet are ready for incremental integration; measured volumes, live burning
object clocks/storage and visual/earned evidence remain required. The same
worker now owns six new Aid-consumer preparation files in
`tmp/blackmarsh-parallel/aid-consumers`, branch `codex/blackmarsh-aid-consumers`,
from exact-green `abb1467`. Shared production files remain Root-owned.

The v7 runtime worker completed exact-green
`a182e0823839005070fa505c78395b1f0b6eb01b` at
[Verify37150520945](https://github.com/s-lund/tactical-engine/actions/runs/37150520945).
Root reviewed the full module and both real dispatch proposals; actual public
composition/runtime dispatch and six genuine API probes now pass the combined
stable root verifier: 3,401 backend tests/three existing skips, all 936 image
decodes and every remaining gate. Integrated commit
`f37a4f786d1e7819fdc07f07b7c07533b281a45e` passed
[whole Verify37187129469](https://github.com/s-lund/tactical-engine/actions/runs/37187129469),
including all four jobs; Root independently checked that exact SHA.
See [native integration evidence](BM30A_V7_RUNTIME_INTEGRATION.md).
The worker now owns
five new native-Web preparation files in `web-runtime-preparation`, followed
after that step's exact-green publication by six new common-object/cabinet
Attack files in `object-attack-consumers`. The actual native object, lifecycle,
API/Work/replay/CAS and scenery damage proposals remain explicit Root hooks.

Revivify preparation `f17c4ae18fe209a510aa6188e23097745c48d694` is pushed at
[Verify37181194352](https://github.com/s-lund/tactical-engine/actions/runs/37181194352),
now successful for that exact SHA, including all four verification/UI steps.
Stable local full verification passed 3,002 tests/three skips
and every remaining gate. Root reviewed the final v2 consumer/storage proposal
and consent copy. Its accepted shared packet remains
`c341fdf473fedc411f614c5728761fa6b4d766b9ab3ef63d4a7abfb7b0742a13`.
After exact-green publication, this worker owns six new measured-origin/quiet
flight preparation files in `quiet-flight-consumers`; Root retains all existing
schema/storage/geometry hooks and player controls. Its typed actual-origin
proposal preserves hover and settles source loss through actual same-owner
units/records/RNG, without inventing a safe landing at combat exit.

The user answered the final sight adaptation: a uniform point 5 feet above each
creature's current physical feet. Root's flight branch applies measured shared
geometry and actual vertical/contact/Reaction consumers. Focused new checks
prove selected Dash increases, height-specific cancellation, proper Prone/
automatic-critical distances, height-dependent Dexterity cover, Web top/contact
and one actual fall. Shared final persistence, presentation and combined source
interactions remain open. All four BM24 decisions, retained BM23 saves, original
source packets/freezes and rejected trial outputs remain unchanged.

Root independently confirmed Aid `6d7675a2ed67887216d0fe9a451a8c8fbecb35ab`
at [whole Verify37185049869](https://github.com/s-lund/tactical-engine/actions/runs/37185049869),
and native Web `641bf67d643cfcaf02a636ef4b09a63240ecbfe7`
at [whole Verify37184192116](https://github.com/s-lund/tactical-engine/actions/runs/37184192116).
Both exact commits passed every hosted job. Their reviewed shared packets still
need actual combined integration; branch evidence does not complete G3.
Quiet-flight v4 now runs its stable full verifier after accepted source review;
actual native/flight composition evidence remains separately labelled.

Independent worker `/root/botanical_environment_assets` owns a new worktree
`tmp/blackmarsh-parallel/botanical-environment-assets`, branch
`codex/blackmarsh-botanical-environment-assets`, based on exact-green2c67d2e.
Reserved NEW writes are seven source backgrounds under
`assets/scenes/blackmarsh_botanical/`, their proposed-bindings metadata,
`BM31A_ENVIRONMENT_ASSETS.md` and unique 4 October prompt/learning.
Reviewed G1 apron, herbarium, glasshouse, cistern, court and annex scene briefs
release this pixel-only preparation. Root retains public copies, both manifests,
all frontend files and sole browser/map/scene inspection; in-scene acceptance
still follows actual consuming-package integration.

Root personally reviewed all six original backgrounds and the separate repaired
apron variant. The herbarium cabinet now conceals state-dependent doors, and the
western span variant is guarded by actual repaired phase. Pixel/source preparation
passes; the artist now owns full local verification before publication.

The [new procedure-v3 packet](BM30A_PROCEDURE_V3_FREEZE.md) is independently
reviewed against exact-green f37a4f7: 25 exact Git source copies, 39 supplementary
executable pins and the complete native tree. Original packets/raw outputs remain
immutable. Fresh generation is held for whole exact packet Verify and the separate
withheld-expectation review; no new trial or G3 acceptance is claimed.

## 4 October — native Web and released procedure3 trials

The exact successor packet `3953c0927bf1492d016b4aa396778c4e9cafcf1a` passed
[whole Verify37189697870](https://github.com/s-lund/tactical-engine/actions/runs/37189697870).
Independent evaluator-source review `/root/rogue_consumer_preparation` then
published `d99f08c37cab704197875bbe723ceeff8a456474`, passing
[whole Verify37191782517](https://github.com/s-lund/tactical-engine/actions/runs/37191782517).
Root independently inspected all jobs/steps for both exact SHAs and reviewed
the two-file [review record](BM30A_EXPECTATIONS_V3_REVIEW.md). Its private
expectation receipts remain ignored and absent from generation inputs.

Only after those prerequisites passed, Root released five fresh source-only
contexts `/root/botanical_import_v3_01` through `_05`, scheduled within the
available slots in isolated `import-v3-NN` checkouts and matching
`codex/blackmarsh-botanical-import-v3-NN` branches. Each starts at exact3953,
receives the same verbatim procedure3 prompt, exact25 source rows and its own two
output paths, with `fork_turns:none`. Earlier generators/evaluators are ineligible.
Initially active were 01/02/03; 04/05 followed when slots became available.
All five initial candidate/report pairs and complete initial transcripts are
now preserved before candidate parsing. Generation is permanently closed;
unchanged publication/full Verify is separately scheduled. Runtime exports
retain opaque encrypted dispatch arguments, not full plaintext. Root-visible
plaintext receipts for 04/05 are separately attested; missing actual initial
plaintext for earlier contexts is reported without substituting reconstructed
prompts. No trial pass is claimed by publication or by this release.

Root's [native Web integration](BM29_NATIVE_WEB_INTEGRATION.md) installs the
exact-green preparation's actual GameSession/Work/status/contact/aftermath hooks
and backend-driven object renderer. Its first whole local check passed3,437
backend tests/three skips and every remaining gate. Independent scenery review
then found a Shatter owner bypass; the corrected real API path passed54 focused
tests. The final stable default verifier passed 3,438 tests/three skips and all
remaining gates, including 936 image decodes, TypeScript, lint and frontend
assertions. The prior log wrapper's Windows encoding failure and successful
UTF-8 repeat are both retained. This revision awaits its own exact-head hosted
Verify after push.
Root alone inspected the map in four yaws and narrow/ordinary/wide viewports.
Measured contact, quiet borrowed-roster projections and weapon Attack rounds
remain held; no G3/G4/G5 or BM33 completion is claimed.

Ready reviewed publications also include quiet-flight
`e886144958e19b17b60d94d38c8aecad28774a3e` at
[whole Verify37187980047](https://github.com/s-lund/tactical-engine/actions/runs/37187980047),
environment source art `9fe0900bfc951cbe2e44ca481fbde4139166eb00` at
[whole Verify37190966092](https://github.com/s-lund/tactical-engine/actions/runs/37190966092),
and cabinet/common-object Attack `81c492e9828e5f4fdea4cf45847e4245e016a8b4` at
[whole Verify37191804679](https://github.com/s-lund/tactical-engine/actions/runs/37191804679).
Root independently confirmed each exact whole result. Quiet-flight retains its
unchanged-SHA infrastructure rerun evidence. Art needs actual scene/public
bindings and in-scene inspection; object Attack needs Root's actual source
frame/API/storage controls and measured admission. Their tracked new-file
preparations and ignored shared proposals remain distinct from combined gameplay.

## 4 October — user waiver of hosted Actions and continuing local work

The user reported100% of included GitHub Actions minutes used and explicitly
instructed continuation with local verification, commits and pushes, without
Actions. The sole Verify workflow354302265 is disabled_manually. Root does not
look up, wait for or rerun Actions under that override. The b28da23 hosted run
[37196738957](https://github.com/s-lund/tactical-engine/actions/runs/37196738957)
failed before execution with the account billing/minutes block. Its local
3,438-pass/three-skip root result remains local evidence, not hosted success.
Original historical exact-green results remain historical only.

Procedure3's five initial unmodified trials all fail the authoring gate.
Actual CLI/composition evidence is retained under the ignored coordinator
evaluation packet: run01 validates but names the wrong castle-site owner;
run02/run03 omit required container/cache-time fields; run04 supplies null
message conditions; run05 has quest self-transitions. No exhaustive oracle or
runtime pass is claimed for inadmissible imports. Generation is permanently
closed and original bytes/transcripts remain intact. Unchanged raw publications
01 (`75a809c02bd27d560a14d5aa0f37a54cb2ca879e`) and02
(`251029c87d8d21b51d799f95933e52ed3ca2253d`) pass their isolated local default
verifiers,3,401 tests/three skips and remaining gates, and their remote raw bytes
are confirmed. No new hosted result exists. Publications03–05 remain queued.

Root now integrates [common object Attack](BM29_OBJECT_ATTACK_INTEGRATION.md)
and its actual API/manual/CAS controls, with focused43-pass and separate real
API12-pass evidence. The production source-frame refusal remains explicit;
the current step does not release G3 or certify measured/earned behavior.

Independent `/root/botanical_v4_readiness` owns only new Candidate8 models,
validator, runtime module, schema/guide, task tests/docs in `candidate-v8`,
branch `codex/blackmarsh-candidate-v8`, from b28da23. Existing dispatch hooks
remain ignored proposals reviewed/installed by Root. Independent
`/root/g2_v3_contract_review` owns five new measured-native preparation files
in `native-web-measured`, branch `codex/blackmarsh-native-web-measured`, also
from b28da23; existing native/body/flight hooks remain Root-owned proposals.
Their isolated nonbrowser full verifiers may run concurrently with separate
data/dependencies. Root remains sole visualizer/browser/service worker.

`/root/botanical_import_v3_01` owns only new revision4 source/dependency-surface,
one additive cabinet-name supplement/writing record and unique prompt/learning
in `botanical-authoring-v4`, branch `codex/blackmarsh-botanical-authoring-v4`,
from b28da23. Source preparation excludes all trials/evaluation/private oracles;
this writer remains ineligible for future source-only generation. Root separately
approves exact new text/context/fingerprint and source mappings before publication.
The user settled cache inspection at10 rounds/one minute, and first timed method
learning from the actual carried ledger at any quiet location with10 rounds of
sufficient owned light. Delivery removes unread-ledger first-learning availability;
the learned fact persists. No second copy, automatic learning or reward is added.
Fresh input freeze/all-five imports and real G3–G5/BM33 acceptance remain open.

## 4 October — object integration local verification and next independent steps

Root's frozen ordinary-grid object integration passes full local Verify:
3,482 backend tests/three existing skips, all936 image decodes, all static and
frontend gates, and all eight isolated browser regressions. Complete log:
`tmp/blackmarsh-parallel/coordinator/object-integrated-root-verify-attempt1.log`;
process exit0. Focused43 and actual API12 checks plus personally read diagnostic
PNG evidence are in [the integration record](BM29_OBJECT_ATTACK_INTEGRATION.md).
Production source frames remain refused; this is no G3/G4/G5 admission.

Candidate8 preparation is pushed as `0478cd86e62a8cda39ba2d1f35a48a8567178b91`,
with3,494 backend passes/22 explicitly recorded skips and all other local gates;
native staged56 static/19 runtime checks pass. Root reviewed its unchanged
inherited checker inventory and the three successor function deltas. Shared
dispatch and approved study/reward refinements remain Root-owned integration.
The separate new document-study release is being verified in the same isolated
checkout; its schema/guide/API/player projection integration remains separate.

Measured-native preparation is pushed as
`d34ce3df75465359870da31373f43d0c6079c69f`:3,460 backend/three existing skips,
all local gates,34 tracked focused and45 final actual staged integration probes.
Its current ignored hooks/pins retain corrupt-before-spend and nested-fall
corrections, with every earlier failed probe retained. The worker now owns only
new measured-authored-object preparation files in `authored-object-measured`,
branch `codex/blackmarsh-authored-object-measured`, from that published commit.
Root supplies an exact ignored eight-file object dependency snapshot; shared
native/body/flight/object hooks, source frame and frontend remain Root-owned.

Revision4 source preparation is pushed at `5ee5f7efc947c7c0baf1fc0c8203172848d16e86`,
including its first source commit `bfe365db9c9f71ddd1c25481420275e75b08b88a`.
Root approved exact source/name/fingerprint/ownership/carried-read scope;
integration is queued after this object publication. That worker now publishes
only the unchanged closed run03 raw bytes with its own full local verification.

The user separately approved cabinet geometry: ground square(5,10), footprint1×1,
five-foot solid body, actual body-based sight/cover. Quiet entrance/approach
policy is still awaiting the other answer. These new choices will be recorded
in successor source/runtime declarations; historical G1 and packets stay intact.
Read-only GitHub inspection found no currently open pull requests. Hosted
Actions remain disabled/waived; no new hosted success is claimed.

Root object integration is now pushed and exact remote-confirmed at
`6a81ba1ab042fa3239082ff69ad54261562b1154`, with the local/visual evidence above.
The next source-only integration takes both reviewed revision4 commits together.
All six new files match the reviewed branch's raw Git bytes exactly; all19
historical dependency/source LF/Git pins remain exact; additive203 assets/eight
profiles and all prior text/fingerprints are preserved. Text verification,
22 local links and staged whitespace pass. The writer's raw-checkout checker
initially refused nine Main files whose existing LF/CRLF checkout formats differ;
independent byte comparison confirms their complete LF content equals the exact
historical Git blobs, with differences explicitly retained in
`tmp/blackmarsh-parallel/coordinator/source-v4-integration-checks.json`.
No source pin or historical file was changed to remove that refusal.
This documentation/catalog integration does not need new gameplay tests and
does not certify Source/runtime/G2 admission. New physical/quiet geometry choices
will be authored separately without changing these published source files.
## 4 October: native Candidate8, study and approved geometry-source integration

Root reviewed producer core `0478cd86e62a8cda39ba2d1f35a48a8567178b91`,
study `3d1cc43f6f3b4178a322b8b0c2a0127a4ab49708`, independent audit
`5e6419d4b09bbbd18be41fb384bf883d82a0ca8f`, and source-v5
`b92f2c1c2a0c5cb50cb94372be95fe3ae60027dd`. Source/audit documents are joined
unchanged; the independent Root approval is recorded in
[the integration receipt](BM26B_CANDIDATE_V8_INTEGRATION.md).

Reviewed shared hooks include the complete corrected reward-method export
`e1cd431d4df5f5a29ed3afb72cd4769c86a27346fdd32f8d5b0125ec45325658`;
the incomplete first export remains retained. Root resolves actual object-round
target messages/completion, noisy-location binding, study API/MRO/schema/controls,
full-duration light during real ticks, and cabinet-bound collection light/capacity.
Final focused integrated117PASS and personally read desktop/390px study/cache
screenshots precede whole local `verify.py --browser` attempt2, now PASS exit0:
3,599 backend tests/three existing skips, all936 decodes, all static/frontend
checks and eight isolated browser cases. All57 tested inputs were rehashed
unchanged before the final documentation result update. The first interrupted
run exposed historical loader freeze checks; reviewed cumulative successor
releases retain every original frozen hash, and a separate v7 trace-v2 records
one identical expression's line relocation. Three affected focused checks pass.
No final botanical admission, runtime, persistence or earned-player gate is claimed.

Both user geometry answers are now accepted: cabinet ground(5,10),1×1/body5/solid,
actual intersection sight/cover; first Herbarium southern formation, genuine
charged backend approach and retained action/load/return/postcombat positions.
Source-v5 records them without changing G1/v4/text/dependency bytes. Actual
production scene/position/geometry consumers remain separate integration work.
Independent strict measured-object preparation and retained-position preparation
continue with exclusive new-file ownership. Root is the sole visualizer operator.

The unchanged fourth rejected raw import is independently published at
`a5df11e2165e3600bea2a27716db46c7e8810739`, exact remote/raw bytes confirmed;
default local3401PASS/3existing skips/all936image decodes/allremaining gates.
The fifth raw publication is now exact remote-confirmed at
`253fb87c447470b39cd247ce86d06effa04c9296`, default local3401PASS/3skips/all936
decodes/allremaining gates. Root independently compared all ten published raw
files to preserved originals byte-for-byte. Publication does not repair
or accept any initially failed procedure-v3 candidate. Actions remain waived
and disabled; no new CI URL/green result is claimed.

## 4 October: original raw v3 deliveries integrated as rejected history

All five independently verified raw worker publications are joined unchanged;
[the receipt](BM30A_RAW_V3_PUBLICATION.md) records their exact producer commits,
the ten original bytes/hashes and all retained gate failures. Root independently
reviewed each two-file producer scope and every original/published byte pair.
The integration is documentation/history only; no candidate parsing or repair,
packet/expectation update or G2/runtime/player acceptance is performed. Scope,
local links and staged whitespace are checked before commit/push; exact remote
confirmation follows publication. Actions remain disabled and waived.

The current implementation publication is exact remote-confirmed as
`6d040625f03f984fac9adf255f6298c7ddcd380b`, with the whole local3599/3/all936/eight
browser result recorded above. Root's isolated measured-runtime successor now
joins the actual Fly, height/volume, native Web and authored-object consumers.
Actual paid-Fly/Web regressions exposed stale movement projection on restraint
and release; the corrected projection preserves the actual spent-distance ledger.
Focused and final combined verification remain required before that code release.

## 4 October: source-v6 declaration mapping independently reviewed

Root read and approved the complete technical source mapping published at
`c6f102a3d0d6a2b41fb1025a3e1a08dfa45438d0`. Its three producer files are promoted
unchanged; [the independent receipt](BM26B_SOURCE_V6_REVIEW.md) records actual
writer/reviewer and the bounded physical/ownership approval. Source-v5 and all
earlier source/text/dependency bytes remain unchanged. Exact raw Git comparison,
local link/anchor and scoped whitespace review precede documentation-only
publication. Complete packet freeze, actual declaration consumers and all
remaining runtime, persistence, visual and earned-player gates remain open.
Actions stay disabled and waived; no hosted pass is claimed.

## 4 October: measured runtime and declaration successor integrated

Root's reviewed97-file branch is published at
`84c1776033e27f4564b8db5c4947d1f23edda8ec`, exact remote SHA confirmed and the
publication checkout clean. Complete local `scripts/verify.py --browser` passed:
3,959 backend tests, three existing skips, all936 decodes, all static/frontend
checks and all eight browser cases. All97 tested bytes were rehashed unchanged;
only four result-documentation files were then updated and separately reviewed.
The [evidence](BM29E_MEASURED_RUNTIME_INTEGRATION.md) records exact input/log
hashes, prior failures, the independent metadata review and personally read
desktop/four-yaw/ultrawide/390px paid Fly and landing checks.

The integration branch fast-forwards the reviewed publication unchanged. This
ledger-only coordination update is separate from those tested source bytes.
The combined checkout will run complete local Verify again before its next push;
the branch's passing result is not represented as that pending combined result.
Root remains the sole frontend/browser operator. Revivify replay, authored-object
burning and measured scene/position workers continue in isolated owned scopes.

The user additionally approved the solid cabinet top as a genuine landing/falling
support: retain elevation and settle another fall if the cabinet is destroyed.
That successor needs actual support, destruction, persistence and ordinary egress
consumers. No solid-scenery overlap exception is accepted. Actual quiet scene/time,
production Revivify/Aid/Fireball, canonical replay/save joins, final source-only
imports, botanical registration and G3–G5/BM33 remain open. The four BM24 choices
and BM23 severity remain unchanged. Actions stay disabled and waived; no hosted
run or success is claimed.

## 4 October: combined measured revision locally verified and published

The integration branch is exact remote-confirmed at
`ff157da7b9991cb3398eb8e284c4c8a559a667fc`. Its own complete local
`scripts/verify.py --browser` passed with exit0:3,959 backend tests/three existing
skips (1,427.75seconds), all936 image decodes, every static/frontend check and
all eight isolated browser cases. Root rehashed all98 frozen inputs unchanged,
checked the committed tree and tracked-clean checkout, then pushed that exact
revision. This result is separate from the producer branch's earlier result.

Evidence under `tmp/blackmarsh-parallel/coordinator/`:
`measured-integrated-root-verify-attempt1-inputs.json`, raw SHA256
`2fd31e73e9ed84ac0a2f0ec86df93c54690e1ecbb742c1a64a02130c74d33bbd`;
complete log raw SHA256
`8b83fdea79b05402f5dd0e5c9f4553310b55e3ca42a5f70e380e01f8d73f1a1a`;
result receipt raw SHA256
`e34a0a36e5eafa825c3e7cca3919a2f1bfe4da9e4e78d385678d53964f64e54f`.
This result-recording change is documentation only and has separate diff/link
review. No implementation input changes after the completed run are certified.

Root now prepares the reviewed Aid production consumer in isolated
`codex/blackmarsh-aid-runtime-integration` from the tested revision; the native
death, actual shared clocks and support-aware targeting joins remain pending.
Revivify replay/persistence, burning and measured scene/support workers continue
independently. G3–G5 and BM33 remain open. Actions remain disabled and explicitly
waived; no hosted run or pass is claimed.

## 5 October: source-only packet v4 and continuing runtime verification

The support source is independently promoted on `971cf056e0d960151e2f4314cf3355a9228aa4be`.
The source-derived expectation review is published at
`9ce8472c00b371fc397ee04f098949775f4ffd84` and integrated unchanged as
`b4066193f8adbbe496675188b0dc23f850380219`. Root now records the new
[33-source packet/procedure](BM30A_PACKET_V4_RELEASE.md), the exact published84
minimum executable and separate raw PDF pin. Private expectations are separately
frozen before any new generation. `/root/expectations_v4_review` owns the two
exclusive final-byte review documents; five fresh source-only contexts may start
only after exact final-byte review, publication and Root dispatch.

Root's isolated Aid runtime branch has 29 focused consumer passes, 17 actual
API/named cases passed within the retained broader focused attempt, and a later
41-test L2 successor module pass. One full attempt was interrupted because the
pre-run scope guard failed; its log/helper remain, with no acceptance claim.
The correctly pinned second `scripts/verify.py --browser` attempt is active;
native death and solid-support joins remain pending. `/root/botanical_import_v3_01`
owns the concurrent pinned Revivify production/replay full attempt. At most two
heavy backend jobs run. `/root/botanical_v4_readiness` prepares strict retained
native/live/dead scene receipts and State8 joins without another backend job.
The completed burning branch awaits reviewed integration. Root alone operates
frontend/browser/services. No pending or failed attempt is reported as passed.

G3–G5 and BM33 remain open. Actions remain explicitly waived and disabled; local
verification, reviewed commits, pushes and incremental integration continue.

## 5 October: initial v4 output preserved and runtime failures corrected

The reviewed source-only packet is published at
`c1339c5620af78de8b7b7a80472a6d4bdc49b7c6`; its independent final-byte review
is integrated as `bc696f63ca3b40f541072912671bf30270af91bf`.
[Packet release](BM30A_PACKET_V4_RELEASE.md) and
[final review](BM30A_PACKET_V4_FINAL_REVIEW.md) retain the precise source,
validator and generation boundaries. Run01's initial raw candidate and report
were preserved before any parsing, together with its complete 4,498,377-byte
native JSONL transcript. The raw two-artifact branch
`codex/blackmarsh-botanical-import-v4-01` is pushed at
`e4fedc7749dab901a296e8da3ad682f665c0a635`, with committed bytes unchanged.
This is preservation/publication only. No candidate has been parsed or checked;
all five initial raw outputs must be preserved first. Fresh run02 and run03
are active; run04 and run05 have exact isolated checkouts and public-only
dispatch controls ready. No oracle or sibling output is supplied to generators.

Aid's complete second full run failed: 4,004 backend passes, one failure and
the three existing skips; all 6,848 source inputs were rehashed unchanged.
The full log raw SHA256 is
`37298f2cd5fb1e1c571cd20e978abd574efda2f2285a91223bbb1e668b35823b`.
Static/frontend checks and all 936 decodes passed; six browser cases passed,
while lighting and wand cases failed. Their original 31 JSON/PNG/log artifacts
are retained before successor checks overwrite working outputs.

Root corrected the elapsed consumer to validate every Aid carrier/mirror,
then plan HP changes only for actual nonempty source ledgers. Both ordinary
span and pre-endpoint hooks retain whole-batch preflight. The existing Guiding
Bolt diagnostic, pure planner, cast and storage guards are unchanged.
Independent read-only review by `/root/botanical_import_v3_01` found no defect
in the correction or its separate quiet-RNG regression. Actual focused checks
passed 98, then 99 after the added real quiet-clock regression. These are
separate runs, not a combined invented total. All 6,851 focused input files
were unchanged. The independent review also confirmed only the two browser
fixture seeds, their matching CASES/catalog rows and explanatory comments
changed; every lighting/wand assertion remains unchanged. Root's actual-intent
probe established that removing discarded scenery's rules-RNG consumption
changes those fixtures' Initiative sequence. Corrected browser checks are
active; complete successor Verify, personal Aid inspection and integration
remain pending.

The frozen native-scene/State8 diagnostic passed 75 checks in 34.13seconds,
with all 6,852 input files unchanged. Its result receipt raw SHA256 is
`2c7945b2657df4222ebd71e2b2040e47baa0b1678186deee3a02eb1cce33e14d`.
Root executed the reviewed bounded command after the scene worker's model
capacity error occurred before launch. Strict nested-geometry completeness
and cabinet egress remain separately reviewed successor work; the diagnostic
does not certify full Source hydration, elapsed-time or quiet consent flows.
Revivify's v14 six reproductions and 87-test affected-module focus passed;
its unchanged default full verification is active. The failed v13 full
evidence remains preserved. Burning and all native/Aid/support joins remain
explicit integration work. Root is the sole browser/frontend operator and
at most two heavy backend jobs run.

No PR action or unanswered decision is required from the user. The four BM24
choices, accepted geometry/clock decisions and BM23 severity remain fixed.
G3–G5 and BM33 are open. Actions are waived and disabled; no hosted result
is claimed. Local verification, responsible branch publication and reviewed
incremental integration continue.

## 5 October: Aid integrated and verified after resume

The user pause interrupted the first combined attempt; its partial log,
input receipt and interruption record remain unchanged. The user's later
resume authorizes continued work. Root's responsible isolated Aid publication
is `9b3055b67a59f6ac97756b955173541fbd49553a` on
`codex/blackmarsh-aid-runtime-integration`: 29 exact reviewed paths, 4,017
backend passes, three existing skips, static/frontend checks, 936 image decodes
and all eight isolated browser regressions passed. Personal map/HUD inspection
also covered refusal without Unit changes and the actual three-target paid Aid
result; these seeded diagnostics do not certify an earned journey.

Root reviewed and integrated the same 29 Git blobs unchanged as
`bf9165eda18fa79c4159d2fd0bdc77073df5cc47` on
`codex/blackmarsh-parallel`. Its separate resumed default
`scripts/verify.py --browser` passed: **4,017 passed, three existing skips in
1,514.42 seconds**, all static/frontend checks, all 936 decodes and all eight
browser regressions. Wrapper exit was zero after 2,007.67 seconds. All 6,897
pre-run tracked inputs rehashed unchanged. The ignored coordinator receipts
`aid-integrated-full-v2/inputs.json`, `verify.log` and `result.json` have raw
SHA256 values `bad4ae8654cd6c2989d14fc6cb8523cd526ab1c45bc95b6c149f9f61f0350376`,
`9b7b02a9131f6f98a3f08c80aa74ad55753a3d57c96c156960a7b67c15a8081a`
and `fd82743796db1f6bc6487ee5cfeaf45a710921acd7192d16ada97f7a873fda3f`.
This post-run entry and its prompt are documentation only; implementation,
tests, fixtures and checked inputs are unchanged.

All five botanical v4 initial candidate/report pairs and complete initial
native transcripts were preserved before candidate evaluation. Independent
procedural audit `b1fdf9384680dd0be8c835b36eeb829f588bac74` records clean observed
tool-driven authoring access with material limits: encrypted native dispatch
plaintext, automatic repository/environment instructions and incomplete older
schema-path read coverage in two runs. Root has authorized the exact unchanged
schema/static checks, with these qualifications retained; this is not an
unconditional packet-only or hard-isolation claim. No frozen source, procedure,
candidate, report or private expectation is changed for the evaluation.

Revivify's normal-source metadata focus passed 22 tests; personal consent,
refusal, resurrection and layout checks exposed a shared paid-slot-per-turn
admission defect. Its unchanged six JSON and four personally read PNG captures
remain defect evidence, not complete C5 acceptance. A separate worker prepares
the canonical SRD Spellcasting p105 correction. Native State8/support/egress
focus, quiet consent/replay, burning/Fireball, actual source hydration and
earned-player gates remain open. Root remains the sole visualizer operator.
No PR action or new user decision is required. Actions remain explicitly
waived and disabled; no hosted pass or CI URL is claimed. G3–G5 and BM33 remain
open.

## 5 October: source-v7 and runtime recovery after resume

The human explicitly confirmed the exact repository/payload push request:
“Authorize these Blackmarsh pushes.” It names
`https://github.com/s-lund/tactical-engine.git`, spell-turn commit
`f51df257eec954d9ce565e8db11576999539809e` and subsequent reviewed BM25–BM33
code, tests, text, assets and documentation. Actions remains waived/disabled.
The spell worker resumes its responsible publication; earlier rejected push
attempts remain preserved and do not count as remote publication.

Root reviewed source-v7 producer `753835cc26c7f3a84a04f2da08bc4ae19b0bcc86`
and its exact remote match. Its five final Git blobs integrate the eight explicit
initial S orientations and three approved neutral paragraphs. Root's initial
standalone-catalog assignment was corrected with a separate retained producer
commit; the final file extends the actual base under `content/text/supplements/`.
The real combined loader passes with 206 approved assets, the same eight profiles
and all prior 203 assets unchanged. Root rechecked the ten original source pins,
private-file preservation, exact five producer blobs, complete text validation
and 43 local links/anchors including the new procedure-v5 guide. That additive
guide clarifies unchanged inherited types and truthful text selection. It is
not a released packet or generation certificate. Independent final packet and
source-derived expectation review still precede five entirely new contexts.

Root's frozen 6,899-input Revivify/spell-turn complete verifier is active and
has actual failures in progress; no complete pass is claimed. Its separate
136-test focus and personally inspected paid-turn/next-turn UI evidence remain
qualified diagnostics. The quiet worker's successive source/native/replay/manual
save focus now passes **221 tests with zero failures/errors/skips**, with all
6,864 input files unchanged. Its complete verifier and publication remain pending.
Native's prior incomplete default attempt is retained as incomplete, followed by
the actual 76-pass/two-failure diagnostic. The reviewed test-only successor binds
the genuine declared Source8 scene for self-Shatter's lost-Fly settlement; its
four-module focus is active. No runtime ownership or support guard was relaxed.

Root alone owns frontend/browser/services and shared adoption; workers retain
their recorded disjoint source/evidence paths and hand over shared changes as
reviewed patches. At most two heavy backend jobs run. Source-v7 is frozen;
the spell, quiet and native workers keep independent work moving. Actual
botanical hydration/elapsed survivors, support-aware revival, burning/Fireball,
art/registry, true persistence and earned BM23 continuation remain open through
G3–G5 and BM33. The four BM24 decisions and Life Drain severity are unchanged.

## 5 October: procedure-v5 input release and complete verification

Independent final source/type/text/control review is published at
`947e00450cb85d72f7cd2d29a75e9056713e9bbb`. Root read its exact three-file diff
and integrates those Git blobs with the new 44-file packet: 38 preserved/additive
source texts, raw-pinned SRD PDF, four controls and a receipt. Its exact final
review manifest is `9af7571d5c708955789c7310663bbdfc306f0476689b8f6d9d26355b7ce4e199`;
the 43-row inventory excluding its receipt is
`23d0900888441e7b1048ee0a12717183a164259e7aee7dc1bf3300c6748df917`.
All original33 source bytes,34 executable pins and16 dependency pins remain
unchanged. The actual merged text set has206 assets/eight unchanged profiles.
Controls distinguish the required historical design from the later released
manuscript/G1/authoring/support semantics; no paper key/climb or roof shortcut
is promoted into current gameplay.

Root's actual installed generation-source and executable check-freeze commands
and schema check all exited0. All44 bytes rehashed unchanged; the complete local
receipt is `8fb153bc41af0c0f06af83d5e1695f1db28b3157269ea609ccb390d7361b38c9`.
The separately reviewed private values were frozen before generation with only
status/provenance added; all seven private parent/read inputs remain unchanged.
Private material stays withheld. Exact publication and Root dispatch precede
five entirely new initial contexts and preservation of all raw outputs/transcripts
before evaluation. Earlier failed five-run sets remain immutable. Details:
[procedure-v5 release](BM30A_PACKET_V5_RELEASE.md).

Spell runtime publication `f51df257eec954d9ce565e8db11576999539809e` is remotely
confirmed. Its responsible worker's qualified three-document follow-through is
`79292768c51f2546a903f4dcde7d3e2c71f491a6`. Root's full-v1 retained3996 passes,
five failures and three existing skips, with all6899 inputs unchanged; all static,
frontend,936 decodes and eight browser checks passed. Reviewed legacy test
successors preserve all old assertions, reject same-turn paid repeats and use
real later turns. A first focus retained99 passes/two stale-reference failures;
the exact live-reference successor passed101 with zero failures/errors/skips.
Root adopted only those four tests, with all other6895 inputs unchanged. The
fresh full-v2 `--browser` gate is active; no joined complete pass is claimed.

Native's measured-support four-module focus passed78 with zero failures/errors/
skips. Its following complete default retained3633 passes/eight failures/497
setup errors/three existing skips; every later static/frontend gate passed.
The setup failures came from Windows backslashes parsed in PYTEST_ADDOPTS;
the eight failures came from legacy test interceptors dropping the new actual
Work keyword. Root reviewed POSIX isolation paths and identical real-Work
passthrough plus identity assertions; no runtime ownership/support guard changed.
Its fresh stage22 unchanged default verifier is active. Quiet-scene focus221
remains green; a fresh composed stage adopts the seven reviewed shared tests,
qualified own docs and separate successor witness before its pending full gate.

Root remains the sole visualizer/service operator; at most two heavy backend
runs execute. Actions stays waived/disabled and pushes remain authorized. Runtime
hydration/elapsed survivors, support-aware revival, burning/Fireball, art/registry,
true persistence, alternatives/loss and earned level-five use remain open through
G3–G5/BM33. Source publication and diagnostic focus do not certify those gates.

## 6 October: complete joined Aid/Revival verification

Root's actual Main full-v3 `--browser` verifier exited0: 4,059 backend tests
passed, three existing skips, every static/frontend gate, all936 image decodes
and eight isolated browser regressions passed. All6,982 recorded inputs remained
unchanged. Result SHA256:
`9bc3c4b3bc5a9b6432ccac1a61f62ff6496d4e6878d983c84641db04c0a07695`.
The prior complete4058-pass/one-failure result remains retained. Its sole
Aid/healing fixture attempted a second paid spell after manually replenishing
an Action; the reviewed test-only successor uses actual EndTurnAction, preserves
all old assertions and proves the elapsed Aid round. Its247-test focus passed
before the fresh complete repeat. Production/check/freeze bytes stayed exact.

Root also personally inspected six seeded consent/paid/later-turn screenshots,
three desktop sizes and all four yaws. These diagnostics and browser regressions
do not certify earned-player acceptance. [Joined evidence](BM28_AID_REVIVIFY_INTEGRATION.md)
records exact receipts, limitations, reviewed overlap and the separate successor
witness. Only five qualified evidence/ledger/roadmap documents changed after the
frozen pass; scoped review, commit/push and exact remote confirmation follow.

Native's qualified seventeen-file producer is published at
`b1a1202b0aef0c6cf04f9db6af46f32fefa1654f`, with independent scoped review and
complete default4138-test pass; shared Main integration remains pending. Quiet's
complete-default-v2 ended without a final receipt or observable exit/cause;
all6,867 inputs are unchanged. Root retained that incomplete evidence, removed
only its exact stale dependency junction and launched the identical-source/check
v3 complete repeat. No test, expectation, guard or time bound was relaxed.

The five new initial procedure-v5 pairs and native traces were preserved before
evaluation. Four fail unchanged static validation and one passes static/full
composition; all-five acceptance therefore fails. Independent source review
continues. The published access audit has qualified observed procedural
compliance with encrypted-task/truncated-display limits; Root independently
rehashed all32 input receipts,38 packet pins,10 dispatch lines and269 actual
call/output pairs. Audit integration remains a separate reviewed documentation
step. No raw output is repaired or admitted to players.

The newly answered foreign-room Fear adaptation uses the caster's last actual
in-room position as its retreat anchor and normal end-turn saves while the
caster is out of sight. The elapsed-time worker applies it to an actual owned
source/Work clock, with strict area-origin and absent-caster geometry guards.
Native/quiet elapsed integration, support-aware revival, burning/Fireball,
botanical source admission/assets/registry, true persistence and earned level
five remain open through G3–G5/BM33. Root is still the sole visualizer operator;
Actions stays waived/disabled and authorized pushes continue.

## 6 October: qualified access audit integration

The reviewed Aid/Revival combined revision is committed, pushed and exact on
the remote as `6b56e868d67311dbac58f8ced8b540b81f95797e`. Its complete local
verification remains scoped to that tested runtime, with the five documented
post-verification evidence updates. No hosted result is claimed.

Root reviewed and now integrates exactly the access auditor's three published
files from `7d5bf52446073099bb30abe7adc5b8371223723a`, plus this ledger entry.
[Audit](imports/botanical-v5/ACCESS_AUDIT.md) and
[machine receipts](imports/botanical-v5/access-audit.json) support qualified
observed procedural compliance only. Root read both complete Markdown records
and independently checked the32 frozen inputs,38 source pins,10 literal dispatch
rows and269 actual call/argument/output receipt pairs against the complete five
initial traces. Exact review receipt:
`00e653e2d1d492eb6be42e8f4858f662047109fbd27ea37293729fa4011e1eb8`.
The first two Root reader preflights are retained: raw Windows checkout/Git line
normalization and structured native-output serialization. Their successors
preserve native raw-line hashes and record explicit transformations.

The audit records actual fresh-context dispatches and every required source-path
access, with no recorded forbidden authoring access. Encrypted task/reasoning
bodies, compaction, truncated/filtered output and runtime-internal plumbing
remain explicit limits. No hard isolation, plaintext prompt equality, full
model-visible exposure, source-semantic correctness or runtime acceptance is
inferred. The all-five static rejection stands; independent source review
continues. This documentation-only integration uses scoped blob/diff/link review;
it adds no implementation or earned-player claim. Actions remains waived/disabled.


## 6 October: immutable botanical v5 evaluation integration

Root integrates exactly16 published files from
`288402463654a4e7037afe201769a74e8fd6a06e`, plus this ledger entry.
[Results](imports/botanical-v5/RESULTS.md) and
[verification](imports/botanical-v5/VERIFICATION.md) retain all ten initial raw
candidate/report files, actual typed/static exits1/1/1/1/0, and the sole valid
candidate's full native dependency composition. The all-five gate is rejected;
none of the outputs is repaired or admitted to gameplay.

Root's scoped independent final-byte receipt is
`934f6a93b850b0fa8a43ddca398dd9f935ce38a3f2efd2c9d4f4a17ef39e1ff8`.
It rechecked the16 exact files,123 unchanged before/after inputs,94 public pins,
ten raw copies and five initial native transcript hashes, actual CLI logs and
composition record, and nine actual evaluator failure line/call-ID pairs. Root
read the complete four evidence Markdown files and critical semantic/outcome
mappings; this is not a fresh manual reread of all1,472 mapped declarations.
Consistent arbitrary annex selector IDs map semantically to the frozen families;
run02's undeclared claimed selector and run03's own-room noise remain genuine
source discrepancies. Discovered-document portability is expressly permitted.
Withdrawal/loss delivery is engine-owned and unverified, rather than an invented
missing Candidate field. Expected families and source/code/dependency pins stay
unchanged. No evaluator feedback is sent to any generator.

The first Root reader retained its pre-output classification-key mismatch; its
successor requires the explicit classification then compares every original
check-row field exactly. Published raw CRLF bytes trigger Git's default trailing
whitespace diagnostic; an explicit per-command cr-at-eol check passes while
preserving every reviewed byte. Original diagnostics remain retained. This
documentation/raw-evidence integration requires scoped blob/link/diff review;
it adds no implementation, runtime, visual or earned-player credit. Actions
remains waived/disabled. Native/Main runtime52 and Quiet's separately completed
4,169-test/55-gate preparation are still pending their combined publication.

## 6 October: native Main runtime slice passes combined verification

Root's52-path native/shared/planner adoption retains23 current Aid/paid paths,
the original BaseGame body and previous mixin order,15 historical release rows
and31 exact current LF runtime pins. [Integration evidence](BM29_NATIVE_MAIN_INTEGRATION.md)
records the independent review/adoption and exact source inventories. The
27-module focus passes783 with no failures/errors/skips. Actual normal-source
root `scripts/verify.py --browser` passes4,278 backend tests/three existing skips,
all63 default/browser gates and all7,029 unchanged inputs. Result SHA256:
`56ceeb6a7d3a3ad26a24fd2490dc31b246cf585bd756873d81717375c787806e`.
No timeout or launcher error occurred. Prior failures remain preserved.

Root personally inspected the existing disposable paid Fly fixture at1366×768
through ordinary controls: slot2→1, Action spent, Bonus retained and actual
100-round Fly source. Zero console errors; readable status/portraits/height
controls. This is a presentation regression only, not Native-top, flight/landing,
restart or earned-player proof. The owned services were stopped afterwards.

Support's isolated action/view/sight/reach package is now testing against a
Source7029 copy; Main writes remain coordinator-owned. Quiet revival's published
producer `0b54194b75d4c3e0813e7a860c2bd08405f364c7` has a reviewed current Main
hunk proposal awaiting its own joined verification. Native elapsed's strict
room-source, consumed-phase and schema9 proposal remains unexecuted pending
review. The foreign Fear retreat anchor is the caster's last actual in-room
position, with normal saves out of sight; no copied absent caster grants geometry.

All five original procedure-v5 workers have now published exactly their two raw
candidate/report files. Their final SHAs are01 `39458cd1d3db5a7abdb297068b9d2814cb84a7b7`,
02 `9ea7611e0c87ea57b4ff4f24c59be9717c3e7533`,
03 `7705d7f128c424d3791b90f2423b602118a2a3e6`,
04 `0d735aa3fede621e01ada8f7e92ecdb647fc1f18`,
05 `96de6300cd647e0456b642995fc5def38143845a`. Actual working/index/commit hashes,
exact two-file scope, remote SHA and clean owned status pass. Those publication
acknowledgements do not change the rejected all-five gate or admit gameplay.

The three new integration evidence documents, ledger and two roadmaps added
after the full run qualify those exact checked bytes; no runtime changes follow
the pass. Root will verify the final publication's exact remote SHA. Source
admission/assets/registry, actual route/fight/persistence and earned level-five
journeys remain open through G3–G5/BM33. Actions remains waived/disabled.

## 6 October: quiet Revivify passes combined Main verification

Root integrates14 exact quiet/shared/test/witness paths with the current native,
Aid and paid-spell runtime. [Evidence](BM28_QUIET_MAIN_INTEGRATION.md) records
original ownership/replay custody, reviewed producer and immutable historical
freezes. The16-module focus passes456; normal Main `scripts/verify.py --browser`
passes4,309 backend tests, three existing skips and all63 gates. All7,038 actual
inputs remain unchanged; result SHA256
`1c05904766e2a523a80c3b39ce3392ac7fb8888713ab295907cc8edd1d02d18b`.
Root personally inspected ordinary Revivify Refuse/Accept controls in an existing
disposable diagnostic at three desktop sizes: no-spend refusal, paid slot2→1,
Action spent and1 HP revival. This is control regression evidence only. Owned
services closed; no frontend edit. Six later evidence/roadmap documents qualify
the checked runtime and will be scoped separately before exact publication.

Support's actual chosen-floor movement regression still awaits correction and
verified integration. Native elapsed/burning/Fireball/current combat custody and
foreign-area sight remain source proposals. Botanical v5 stays rejected; the
new public v6 packet has no admitted candidate. Source admission, assets/bindings,
registry and real route/fight/restart/earned-player gates remain open through
G3–G5/BM33. Accepted BM24 choices and Life Drain stay unchanged. Actions remains
explicitly waived/disabled; no hosted pass or CI URL is claimed.

## 6 October: reviewed strict-wire Guide6 integration

Root integrates the exact four published documentation files from
`e536191f7758fdfd952b60e060c5dbd8d89b0a1a` plus this entry.
[Guide6](../../adventure-candidates/authoring-guide-candidate-v8-botanical-v6.md)
clarifies current strict Candidate8 shapes with fictional examples, without
changing source facts, authored gameplay, clocks, rewards or expectations.
Independent Root review checked all four raw files,26 public inputs,17 links
and actual typed fields/conditions/effects. Review receipt SHA256:
`f6aee18c9d07f752c88c4817be7b80819e749bf3a185479f338731d15dba02de`.
Scoped exact blob/link/whitespace checks qualify this documentation-only join.
The previously published quiet integration is
`8c729863fe35099a1dd3cecfc4ba6d1dd5da68e7`; runtime bytes are unchanged here.
The new public v6 packet, private freeze, installed checks, five fresh contexts
and source/runtime/player admission remain separate. Actions stays waived/disabled.

## 6 October: exact published botanical v6 packet integration

Root integrates exactly48 published additions from
`fcb6bd5b75925ac5e964ad175471bbeb2fe543a0`, plus this entry.
[Preparation](BM30A_BOTANICAL_V6_PACKET_PREPARATION.md) and the
[procedure](imports/botanical-v6/procedure-v6.json) preserve every38 prior
published source text and the raw canonical PDF, adding the approved Guide6 as
source39. Original34 executable/16 dependency pin arrays and their historical
scope remain unchanged. All five initial runs remain not_started. Root's actual
public exact-byte review rehashed48 files,39 source rows,44 inventory entries,
native PowerShell inventory codec and original pin arrays, and read the changed
control/prose/visibility/prompt declarations. Review receipt SHA256:
`b7866adf13a85bdfe0c6d6c1fb32dd87bd449742212d88cca703f79c1727ca41`.
Earlier Root reader key/codec failures remain retained; no source was rewritten.
Scoped raw blob/whitespace/link review qualifies this documentation-only join;
runtime bytes and the rejected original all-five v5 set remain unchanged.
Private freeze, installed source/schema/pin checks and explicit Root dispatch
are separate prerequisites; no generator or candidate is admitted by publication.
G3–G5/BM33 remains open. Actions stays waived/disabled; no hosted pass is claimed.

## 13 October: independent v6 expectation review integration

Root resumes from `eebb548ce474ed1e2d87d519de8eeca5c27d767f` and integrates
the exact three public review records from
`3b481d39888defc6ea89ffc9520635e443381b5a`, plus this entry.
[Review](BM30A_BOTANICAL_V6_EXPECTATION_REVIEW.md) records30/30 preservation
assertions, only permitted metadata/source-membership changes, all inherited
requirements unchanged, exact39 source membership and original34/16 declarations.
Root read all three records, rechecked exact producer/publication scope and
local links, and confirmed the independent review receipt. Private content,
paths and pins remain withheld. The Windows long-path reader failure is retained;
its exact retry proved the Guide6 blob present without changing source bytes.

Installed v6 source freeze, original validator freeze and typed Candidate8
schema checks already passed with exits0/0/0 on the actual combined Main packet;
all49 adopted files stayed unchanged. Their result receipt is
`6b6c8e8a83a138adc201bda4b8b05002f610901e1eea8d929ab3d0c70aa09f51`.
Root final private freeze, public release and fresh dispatch remain distinct.
No generation, runtime or player gate is closed by this documentation join.
Support and native elapsed workers resume in disjoint existing checkouts; a
measured Fireball worker has its own isolated branch. Root remains sole visualizer
operator. Actions stays expressly waived/disabled and authorized pushes continue.

## 13 October: v6 source-only release prerequisites complete

[Release](BM30A_BOTANICAL_V6_RELEASE.md) qualifies exact public review, published
39-source packet, independent30-assertion expectation preservation, completed
private freeze and actual installed0/0/0 source/validator/schema checks. Root may
dispatch five genuinely new no-history initial contexts only after this release's
exact push/remote verification. No v6 output exists yet. Original v5 rejected
artifacts remain immutable, and all five new raw outputs/transcripts must be
frozen before any evaluation. Source-only readiness grants no candidate/runtime/
visual/earned-player acceptance. Mechanics workers continue with exclusive files;
Root alone operates the visualizer. Actions remains waived/disabled.

## 14 October: continued generation and actual consumer diagnostics

All five new no-history procedure-v6 contexts were dispatched against the exact
published release `564536f38a7192c8ae3da458b94fb391d409c78e`. Four initial
candidate/report pairs and their complete actual native streams are now preserved
as literal bytes. Run05 is continuing after an account usage interruption.
Earlier interruptions and technical continuations remain in the actual evidence;
no evaluator feedback was supplied. No candidate/report has been parsed or
evaluated. Complete fifth-output and parent-dispatch preservation plus access
review remain required before the all-five evaluation. Historical v5 rejections,
public Source39 and the withheld expectations remain unchanged.

Root's isolated Support default run completed all 55 normal gates: 54 passed,
while backend pytest reported 4,205 passes, 68 failures, 30 setup errors and three
existing skips. Every failure/error stopped at an obsolete assertion naming
Scene as the entry method ahead of the new Support wrapper. Complete traces and
the failed run remain retained; all 7,036 stage inputs,7,035 ancestor inputs,
external pins and reviewed packet bytes stayed unchanged. Failed result SHA256:
`c01988aa249d77d593c63551a607913ecf5d417d7e0a6c050bccb5b2a235db06`.

Root's five-test successor checks the exact Support→Scene→Authored Object chain
and retains every original behavior, downstream guard and import-order case.
Its 12 whole-module focus passes 282 with no failures/errors/skips, plus the
existing deliberate nonfinite-HP serializer warning. Result SHA256:
`089508684b5d304d4e65c4085fe7a0e2209814beea8128f2e6cc2798b547d5bf`.
All stage/ancestor/environment/packet inputs remain unchanged. The normal full
Verify successor is running in a separate frozen source copy. No Support producer
publication or current Main integration is qualified by this focused pass.

Root independently reviewed Native elapsed current-v7's complete 62 source rows,
51 Python syntax files, actual Main before bytes and bounded portable precombat
capture. Its diagnostic six-module run completed 120 passes and 108 failures,
with no errors/skips and unchanged stage/Main/packet. The actual failure groups
are 83 invalid diagnostic Source setups, one correctly refused malformed Burn
record with an overly narrow test regex, and 24 quiet initial-birth transactions
refused by exact ownership checks. The worker is correcting fixture setup under
the unchanged validator and preparing a strictly proven actual first-visit birth
transition. Ordinary travel currently marks a measured first visit without those
factory receipts; this runtime path still requires implementation and proof.
No caller-made receipt, equal clone, replaced table or changed old row may grant
the missing admission. The precombat fix and combat/source-clock proposals remain
unqualified until the corrected real diagnostics and required default checks pass.

The separate projection finding concerns synchronous cleanup: its aggregate
refresh set omits the actual combat Game. Later Web/status/view consumers already
refresh that Game, so no persistent stale returned view is claimed. A bounded
causal cleanup regression is being prepared. The measured Fireball worker retains
its unexecuted source-v1 and is checking paid Web departure/return through existing
Source-area owners, without inventing spell access for Spiders/Trees. Root is
still the sole visualizer/service operator; no browser services are running.

These results do not close G3–G5/BM33. Reviewed incremental publication, candidate
admission, actual runtime/visual/persistence and earned-player acceptance remain
open. Accepted BM24 decisions and Life Drain are unchanged. Authorized pushes
continue; GitHub Actions remains expressly waived/disabled, with no hosted pass
or CI URL claimed. [Continuation record](../../../prompts/2026-10-14-blackmarsh-consumer-diagnostics.md)
and [failure findings](../../../learnings/2026-10-14-blackmarsh-consumer-diagnostics.md)
preserve the scope and correction instructions.

### 16 October — qualified v6 access review and consumer continuation

Root reviewed and integrates the unchanged three-document
[v6 access audit](BM30A_BOTANICAL_V6_ACCESS_AUDIT.md), published by the responsible
worker as `a32b040e2096ab933ecc7f3b2d3bf4531381fa18`. Independent rehashing covered
451 audit evidence files, 72 original frozen/public inputs, all five actual worker
packets and raw pairs, 382 native action/output records and 195 source-read
coordinates. Eighteen parent records and nine actual child turn contexts match.
This is qualified observed access only: encrypted message plaintext, absence of
message-carried feedback, complete model-visible exposure and capability isolation
remain unestablished. Root releases all five unchanged preserved pairs to actual
CLI/composition and independent source evaluation with those limits visible.
No candidate acceptance or runtime admission follows from this audit.

Support own-five publication is `fe754e9ba4a3de23f23e34ed3c62013a382990fc`.
The isolated five-entry-assertion successor passed 282 focus tests; retained full
verification contains 55 passing gates and 4,303 passed/3 skipped backend tests.
The wrapper failed afterward because its gate parser did not normalize CRLF.
An independent successor receipt rehashed the unchanged 7,036 source/stage rows
and nine environment pins; the original failure remains retained and the child
exit status was not independently persisted. This does not certify the newer
Main/Quiet composition. Its minimal join, additive current witnesses and fresh
combined verification remain pending. Native elapsed v8 has passed source-only
review for isolated diagnostics; cabinet-top Flight remains source-only work.
Root retains sole visualizer/service ownership. G3–G5 and BM33 remain open;
GitHub Actions stays waived/disabled and no hosted result is claimed.

## 17 October: reviewed generic Guide7 integration

Root integrates the exact three published documentation files from
`c13890610bebfc864b95459889f035a550cd0605`, plus this entry.
[Guide7](../../adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md)
clarifies literal frozen InputSource paths and UTF-8/LF digest scope. Root's
independent review checked the full addition, exact preservation of all 91 old
table rows/two examples, 19 approved inputs and 21 links. Source39 and original
34/16 declarations remain unchanged. This publication grants no candidate,
runtime, visual, persistence or earned-player acceptance. New packet/private
freeze, installed checks and dispatch remain separate prerequisites.
Actions remain waived/disabled by the user. No hosted run or CI URL is claimed.

## 17 October: unchanged botanical v6 evaluation integration

Root integrates the exact six reviewed evaluation documents from
`701cfcd40279d35a6b47dba82ddc46f06b1b8f5d`, plus this entry.
[The unchanged five-import set is rejected](imports/botanical-v6/RESULTS.md):
static exits are 1/0/0/1/1; only 02/03 pass full native dependency composition
and bounded declaration review. The other three preserve all 39 IDs/digests
but use incorrect literal source paths; no output was repaired. Root rehashed
715 original inputs, all ten raw copies and committed blobs, six recorded CLI
outputs and the original 34/16 arrays/tree; independently recomputed all195
source memberships and read selected actual source declarations. The 2,564
overlapping mappings are bookkeeping, not independent tests or an acceptance
denominator. Root's review does not claim a fresh execution or exhaustive manual
review of every mapping. Qualified encrypted-message/access limits remain.
No candidate is admitted. Native runtime, visuals, persistence, earned journeys
and BM33 remain open; raw preservation integration is a separate step.
Actions remain waived/disabled by the user. No hosted run or CI URL is claimed.

## 17 October: literal botanical v6 initial output integration

Root preserves the exact ten published initial candidate/report files from
the five procedure-v6 generator branches. The assigned literal-publication worker
published the original bytes; original generation and later publication remain
distinct roles. Each Main file is checked against its frozen initial and exact
producer Git blob. All raw files remain unchanged, including the three static
rejections. [The recorded evaluation](imports/botanical-v6/RESULTS.md) rejects the
all-five set; preservation grants no candidate or gameplay acceptance. Native
transcripts and parent history remain retained privately, with their access
qualifications. No private expectation content, path or digest is published.
Actions remain waived/disabled by the user. No hosted run or CI URL is claimed.

## 17 October: reviewed public botanical v7 packet integration

Root integrates the exact49 public additions from
`4a75f6ec38b85a0c07c5c5f6a82ed4ab4d6f9b43`, plus this entry.
[Preparation](BM26B_BOTANICAL_PACKET_V7_PREPARATION.md) and the
[procedure](imports/botanical-v7/procedure-v7.json) retain all39 old source
texts and the exact canonical PDF. Published Guide7 adds literal provenance
guidance as Source40. Root independently checked all49 files, all62 declared
readset Git pins, every inherited blob, all40 copy-provenance rows, the45-member
noncircular inventory plus separate receipt, all34/16 original declarations,
all five exact prompts/write paths and unchanged protocol fields, normalized
control changes and ten documentation links. No schema, validator or gameplay
value changed. Exact Main blob/link/whitespace review qualifies this
documentation-only integration. Separate installed checks, actual private
freeze chronology and recorded release/dispatch still remain; publication
does not admit a candidate or close runtime, visual, persistence or earned gates.
Actions remain waived/disabled by the user. No hosted run or CI URL is claimed.

## 17 October: independent V7 expectation preservation review

Root independently reviewed the private preparation agent's metadata-only
successor. All inherited gameplay values/types/obligations remain exact;
49 permitted metadata/source-path changes add only published Guide7 as Source40.
The [public review occurrence](BM30A_BOTANICAL_V7_EXPECTATION_REVIEW.md) records
11 retained private parents,45 old and46 new public file checks and actual
installed0/0/0 source/schema/executable results. Private bodies, paths and digests
remain withheld. Actual private freeze chronology and a separate recorded
release still precede any generation. No candidate or G3–G5/BM33 gate is granted.
Actions remain waived/disabled; no hosted result or CI URL exists.

## 17 October: reviewed source-only V7 authoring release

[The release](BM30A_BOTANICAL_V7_RELEASE.md) qualifies exact published Source40,
original34/16 declarations/tree, actual installed0/0/0 and independent expectation
preservation review. Root completed the actual private freeze after reviewed
publication and before generation, retaining all11 private parents and every
inherited gameplay obligation. After exact release push/remote verification,
five fresh no-history contexts may receive only their procedure prompt,40 public
text rows and raw PDF. Preserve all initials/native evidence before evaluation;
no feedback, repairs or old outputs go to generators. No candidate or runtime,
visual, persistence, earned-player or BM33 acceptance is granted. Actions remain
waived/disabled; no hosted run or CI URL is claimed.

## 24 October: reviewed Support/Quiet runtime integration

Root adopts the reviewed current SupportAction/Quiet composition and additive
39-path zzd witness. [The integration record](BM29_SUPPORT_CURRENT_MAIN_INTEGRATION.md)
identifies producer `fe754e9ba4a3de23f23e34ed3c62013a382990fc`, exact scope and
retained limits. Before adoption, the immutable combined tree passed4,344 backend
tests/three existing skips/all55 default gates and all8 isolated browser gates.
Root personally read8 diagnostic Fly PNGs at3 desktop sizes/four yaws and checked
the actual slot/Action/ascent/landing cost readbacks. This is diagnostic
presentation evidence; quiet movement, cabinet-top Flight and earned play remain
open. Fresh combined-Main verification and scoped publication are pending.
The separate Native V10 diagnostic finished252 passed/8 failed with all source
pins unchanged; its actual failures are assigned for causal correction.
SupportFlight's first diagnostic timed out after recording a failure; no passing
42-case or runtime acceptance is claimed. Three v7 raw initial pairs and actual
native streams are preserved unevaluated; the last two runs resume their original
source-only scope after interruption. No evaluation feedback goes to generators.
G3–G5/BM33 remain open. Actions remain waived/disabled; no hosted result is claimed.

## 25 October: fresh Support/Quiet integrated-tree verification passed

The exact integrated source passed4,344 backend tests with3 existing skips and
all55 root default gates. The child exited0; all7,185 source rows, stage and9
environment pins stayed unchanged. Result digest:
`eb086687f42b8045262c417e3e08b6985e71713dbcc18a643067d68838681957`.
[The integration record](BM29_SUPPORT_CURRENT_MAIN_INTEGRATION.md) retains the
actual log/JUnit identities, earlier unchanged-bound timeout, separate8 browser
gates and personally inspected diagnostic screenshots. The passing retry used
one heavy backend lease. Only documentation/evidence metadata follows the run.
Scoped publication is the next step; Actions remain waived/disabled.

All5 botanical v7 initial pairs and native streams were preserved before
evaluation. The qualified access audit is independently reviewed and published
as `18a6d671da61fc9fd86f13eefbcabe101b0f3fa4`; Root integration remains separate.
Encrypted plaintext/no-feedback, implicit accesses and complete source exposure
remain unestablished. V7 evaluation preparation detected Windows checkout CRLF
drift before opening a candidate; its failed preparation is retained pending
exact-byte materialization review. No candidate admission is claimed.

Native V11 now has259 passed/1 failed of260. Its V12 source-only fixture successor
handles the actual Initiative chooser and preserves315 assertions; runtime must
observe the inferred tie cause. SupportFlight V4 source/performance and fixture
reviews passed, but its named case/full54 runtime checks remain pending. Quiet
movement has a source-only implementation and unresolved defeat-settlement and
dynamic transit revalidation findings. Native composition, foreign Fog, measured
Fireball/burning, candidate admission, art bindings, true restart/named load and
earned-player gates still remain. G3–G5/BM33 are open.

### 25 October reviewed access-audit integration

The Support/Quiet integration is pushed and remotely confirmed at
`d741752e385b517784243dd617d47a5b173dcae7`; its fresh4344 passed/3 skipped/all55
local result is recorded above. Root now integrates only the access auditor's
three reviewed documents from `18a6d671da61fc9fd86f13eefbcabe101b0f3fa4`, plus
this ledger entry. All three committed source blobs match their reviewed bytes;
local link, whitespace and privacy checks apply to this documentation-only
revision. No runtime source changes and no private evidence is published.

[The qualified audit](BM30A_BOTANICAL_V7_ACCESS_AUDIT.md) preserves the limits on
encrypted message plaintext, feedback absence, implicit accesses and complete
Source exposure. It grants no candidate, runtime or player acceptance. Fresh
independent evaluation remains in preparation; the initial artifacts remain
unchanged. Actions are waived/disabled; no hosted run or CI URL is claimed.


## 29 October: unchanged v7 evaluation retained as a rejected set

Root integrates the six exact reviewed artifacts from producer
`7dcf3f54e1a2b8e2fbf7d1225c1d9241e17c17df`. The original evaluator and a fresh
independent reviewer completed the source/evidence review; after the worker
usage interruption, the coordinator performed the verified literal publication.
The producer branch and its exact remote SHA were confirmed. These artifacts
retain their 25–27 October pre-publication handoff metadata; the commit and this
ledger are separate subsequent publication evidence.

Schema passed, static exits were0/0/0/0/1, and all4 attempted genuine full native
compositions passed with the real dependencies/catalog. Run05 has7 forbidden
HeroOperation mirrors. The canonical all-five gate therefore fails; no initial
was repaired or admitted. [Results](imports/botanical-v7/RESULTS.md) and
[verification](imports/botanical-v7/VERIFICATION.md) preserve actual outputs,
qualified access, source-family mappings and explicit runtime/presentation gaps.
Mapping/check totals are bookkeeping, not gameplay executions. All739 inputs
and10 literal copies remain unchanged. Private expectation provenance and chat
history are not published.

Local integration checks cover exact committed blobs, JSON, links, whitespace
and the documentation-only path list. Runtime code is unchanged. Actions remain
waived/disabled; no hosted result or PR is claimed. G3–G5/BM33 and fresh source-only
import acceptance remain open.


## 29 October: reviewed no-mirror guidance integrated

Root integrates only the three reviewed Guide8 documents from
`74f729745cb55670c35cfb3c437de81750dd7773`, plus this ledger and the roadmap.
The exact producer remote SHA was confirmed. Independent public-contract review
and Root review accepted the existing no-mirror/locality/settlement rules; the
single correction makes clear that action_completed reads completion state.
[Guide8](../../adventure-candidates/authoring-guide-candidate-v8-botanical-v8.md)
uses source-neutral pseudocode and separate owned endpoint Actions, retaining
actual shared target state and all existing guards. It invents no operation ID,
source fact, reward, clock, schema revision or validation exception.

The rejected v7 set is separately integrated/pushed at
`fb81312a2130c7ce50c46278dcf5dd3c7c71c430`. Its originals remain unchanged.
New public packet preparation, independent private expectation preservation and
five new source-only initial generations require their own reviewed release;
this documentation publication releases none. Local exact-blob/link/whitespace
and documentation-only integration checks pass. No runtime source changed,
no new PR was created, and Actions remain waived/disabled.

## 29 October: rejected initial artifacts archived; first quiet entry passed

Root reviewed and published the ten unchanged v7 initial candidate/report bodies
and their two archival documents on producer branch
`codex/blackmarsh-botanical-v7-initials`, commit
`c8810df5231625a9dae02ba7cd79468af1ea9875`; the exact remote SHA was confirmed.
Every staged and committed blob matches its reviewed original bytes. All five
reports received direct review; five local links and whitespace checks passed.
The [archival record](imports/botanical-v7/RAW_INITIALS.md) preserves the rejected
all-five result. No candidate body, Source, schema, validator or runtime changed.
Private expectations and native conversation records remain outside publication.
Root integration includes only those twelve reviewed files and this ledger;
exact integrated-blob, narrow-diff, link and whitespace checks apply. Actions
remain waived/disabled; no hosted run or PR is claimed.

Separately, one actual isolated composed quiet first-entry/repeated-read/free
preexecution-cancel case passed in424.26 seconds, with child exit0, no failures,
errors or skips. All source/stage/environment pins remained unchanged. Its log
digest is `7ae2c799f14a50474fcf797c16e4a22a3d0d26b70f516ba30e9a7af787a9de21`
and JUnit digest `a81f1a3ad881f3ca41d12c94b6a3404172d85d449c5038c1ee5c955ddd8696b8`.
This diagnostic composes current Main, the reviewed Native/full Support merge,
Quiet V3 and frozen SupportFlight V4. It executes no elapsed interval and grants
no elapsed Reaction, full quiet movement, performance, persistence, visual or
earned-player acceptance. The slow query cost remains under investigation.
Reaction V2 and the performance successor require independent source review
before their next runtime checks. G3–G5/BM33 remain open.

## 30 October: reviewed v8 packet installed; generation remains held

Root integrates the exact fifty reviewed files from producer
`55978887ec9863d0f9241eae6c0c8350f0497865`; its independent remote SHA was
confirmed. [The packet record](BM30A_BOTANICAL_V8_PACKET.md) retains its original
pre-publication metadata. Independent public review and private metadata
preservation review both passed. All forty inherited Source IDs/order/raw Git
bodies/LF digests remain exact; Guide8 is the sole forty-first Source. The PDF
remains separately raw-pinned; Candidate8 schema and original34 executable/16
dependency declarations are unchanged. Earlier Guide7 count/path examples are
historical; the current manifest controls only the new count/path representation.

The three actual installed checks passed with exits0/0/0: source freeze,
executable contract freeze and strict Candidate8 schema. Root preserved49
Windows CRLF checkout bodies before materializing their exact already-staged Git
blobs; the PDF already matched. All fifty staged blobs and resulting stored raw
bodies match the independently reviewed handoff. This distinguishes raw bytes,
LF source digests and Git identity without changing any Source. Integration
checks cover the narrow documentation/packet path list, exact blobs, links and
whitespace. No runtime code changed; Actions remain waived and no PR was created.

The independently reviewed private metadata successor remains unfrozen pending
separate review publication and chronology checks. No GEN has started, no G2
generation release is claimed, and no new candidate is admitted. The unchanged
rejected v7 initial set is integrated/pushed at
`2607599578b83ffce45ce14e6fa2b28f2eaa8374`. Runtime, visual, persistence,
earned-player and BM33 gates remain open.

### 30 October: independent preservation review published and integrated

Root reviewed the three sanitized documents from
`f28e7656d5d00160d3739296a37e99eca9eab9c0`, confirmed its exact remote SHA and
integrates only those committed blobs plus this ledger.
[The independent review](BM30A_BOTANICAL_V8_PRESERVATION_REVIEW.md) records both
public-packet and private metadata-preservation PASS, unchanged inherited
gameplay expectations and the sole additive public Source. Private evidence
remains sealed outside Git. Actual reviewer identity and limits are explicit.
Local checks cover exact three producer blobs, the four-path integration diff,
links, privacy and whitespace. No runtime code changed. The packet itself is
integrated/pushed at `f06f1ae1b3db9915603419bea9dc0982c8e8da5d`, with installed
source/contract/schema exits0/0/0. Actual private freeze and explicit generation
release are the next separate steps; no GEN has started. Actions are waived;
no hosted result or PR is claimed.

## 30 October: v8 actual private freeze and source-only dispatch release

After the exact packet and independent review integrations were pushed and
remotely confirmed, Root completed the actual withheld v8 freeze before any new
GEN. The reviewed metadata successor preserves all inherited gameplay values
and actual parent inputs. The public41-row manifest matches its frozen Source
membership. Installed source/contract/schema exits remain0/0/0. No private
contents, inventories, paths or digests enter Git or generator assignments.
[The release record](BM30A_BOTANICAL_V8_RELEASE.md) authorizes five NEW fresh
source-only initial pairs under the frozen procedure; it admits no candidate.
Exact Root dispatch, unchanged output/native-record preservation and all-five
independent evaluation remain separate required work. Local release checks cover
links, privacy, the narrow documentation diff and whitespace. No runtime code
changed, no Actions/PR ran, and G3–G5/BM33 remain open.

## 31 October: five v8 initials preserved; decisive authoring rejection

All five unchanged initial pairs and their actual generation records, followed
by the actual parent dispatch snapshot, were preserved before evaluation.
Evaluator `/root/botanical_v8_evaluation` published six bounded evidence files
at `f52d2ba22ebe1406c2cbcb74443d2602c7f8dca5`; Root independently confirmed that
remote SHA and reviewed all six exact producer blobs, ten actual command
receipts and their raw output hashes, original-pair pins, ten local links and
whitespace. This integration adds only those six files plus this ledger and
the root roadmap. No runtime code changed.

[The v8 set is rejected](imports/botanical-v8/RESULTS.md): actual schema exit0,
static exits0/0/0/0/1 and four genuine complete Candidate8 composition exits0.
Run05 has six `second_language: Elvish` fields that violate the unchanged
lowercase-ID pattern. No initial was repaired or retried. Once this decisive
contract failure made the set ineligible, Root authorized ending exhaustive
family mapping; semantic acceptance is explicitly incomplete for every run.
The evaluator's598 recorded inputs and all original pairs remained unchanged.
Qualified access observations retain their encrypted/implicit-read/exposure
limits. Private history stays outside Git; literal raw publication remains a
separate step. No new generation cycle starts here.

Independent runtime work continues: the exact revised cabinet/combat diagnostics
passed5, and the two focused Fly-query checks passed2. The full106-case Flight
suite and17-case foreign-Fog composition are separate unfinished checks, not
evidence for this documentation revision or shipped consumers. Combined runtime,
visual, persistence, earned-player and G3–G5/BM33 gates remain open. Actions are
expressly waived/disabled; no hosted Verify URL or PR is claimed.

### 31 October: literal rejected v8 initials retained publicly

Root reviewed producer `814aa627b039d7709a70991955d7957e58faf601` and confirmed
its exact remote SHA. All ten committed initial candidate/report blobs equal
the original raw preservation bytes and published evaluation hashes. Only those
ten files, [the retention record](imports/botanical-v8/RAW_INITIALS.md), its
publication prompt and this ledger are integrated. Twelve producer files,
seventeen local links, exact scope and whitespace were checked without parsing,
repairing or reevaluating any initial. Git's committed blobs preserve the raw
originals independently of Windows working-copy line endings.

The all-five gate remains rejected and full semantic acceptance remains
incomplete for every run. Private expectations and actual native/parent history
remain outside Git. No new generation cycle, candidate admission or gameplay
registration follows from retention. The preceding bounded rejection evidence
is integrated and pushed at `8a35175c5fac336f1bf76b4116766a94dc150486`.
Runtime fixes and their current isolated checks remain uncommitted development;
G3–G5/BM33, visuals, persistence and earned-player acceptance stay open. Actions
are waived/disabled; no CI URL or PR is claimed.

## 9 November: measured Fireball and quiet flight

The development checkout passed the paid Fly regression through airborne
reload, travel within the room, landing on the cabinet, cabinet-top reload,
refused departure, actual ground egress and travel out and back. The test
checks saved position, time, spell slots and unchanged state and RNG after the
refusal. The Fireball regression also passed through normal arming, preview
and cancellation with no spell slot spent. Both used the ordinary engine and
a disposable diagnostic campaign or encounter.

Playwright reached the measured combat map within the existing handshake
limit. The same isolated projection read fell from 22.23 seconds to 3.86–4.31
seconds with identical output. The browser run exposed and then verified the
Fireball area catalog fix. Root inspected PNGs at 1366×768 and 1920×1080 with
a 90-degree yaw change. The actual UI aimed at a map tile, raised the aim to
5 feet, cancelled with both slots intact, then confirmed a new cast, spent
one slot and settled combat playback. The diagnostic did not exercise an
elevated gallery target. The room-map controls passed TypeScript and lint.

The room map also submitted an actual ascent to 10 feet and acknowledged its
playback through the campaign API. The committed campaign advanced one round
and retained the new height after a diagnostic API restart. Root inspected the
selection and airborne PNGs, including a 90-degree yaw change. A separate hero
selection was too slow. The projection now reuses Opportunity Attack forecasts
for identical route edges within the same read. The isolated scalar and batched
responses both held 204 destinations and were exactly equal. The read fell from
22.61 to 3.80 seconds without changing state or RNG. Switching to the Rogue in
Playwright returned all 204 destinations in 7.65 seconds while tests ran.

The wider local verification remains open. The first complete invocation
reported stale action-order assertions in older fixtures and stale generated
Fireball inventory rows. The fixtures now check the Flight wrapper and its
delegation to the same measured Support and object action handlers. The
generated importer and capability inventories now include Fireball.

Two older encounter API paths exposed a compatibility defect. Their arena
geometry predates retained-room declarations. The engine now preserves their
local arena construction and fog reads while keeping the retained-room checks
for declared locations. Two historical API regressions and three copied-source
refusal cases passed with this distinction.

The older Specter fight also exposed repeated full Program hashing within
the Native combat loop. Campaigns without retained scenes now check the full
Program at the transaction boundaries and retain the live Work, clock, RNG
and roster checks inside the transaction. Declared scenes keep their existing
source checks. The Specter fight passed in 109 seconds after the prior run
exceeded its 180-second stack-report threshold. An explicit source change
still rolls back before publication, and the paid measured healing test passed.

The measured Mass Healing Word worker published `74fa29a59fad93b840a1472676d06061ba4576b1`
after 23 focused tests and text and schema checks passed. In Playwright, the
actual campaign service opened Mass Healing Word, selected a wounded fighter,
settled playback and finished the cast. HP rose from 32 to 39, one third-level
slot was spent and the campaign advanced one round. Root inspected the targeting
view and the shared quiet-cast HUD after removing unrelated combat controls.

The v8 import set remains rejected. The [v9 source trials](BM30A_BOTANICAL_V9_RELEASE.md)
were released after independent review and a private freeze. Candidate
registration, earned-player acceptance and BM33 remain open. GitHub Actions
is waived.

## 10 November: historical save checks

The combined verifier passed 1,203 backend tests before its failure limit.
The follow-up confirmed schema 9 migrations against the existing autosave and
manual-save bytes, while retaining assertions for the historical steps. The
Fireball fixture now checks the actual missing scene-owner refusal for an
unsupported botanical context. All 29 targeted tests passed. The remaining
quiet Revivify regressions are under separate investigation.

## 11 November 2026 — published source and presentation progress

The integration branch includes the reviewed seven botanical environment source
images at `4bb9f4ab3ffc860dffe306cc9e87fb0c34a7ceff`, followed by the ten literal
v9 initial candidate/report files at
`ff36e020587abd2184eed4d58e5c3cd36b62f8cb`. Root compared every retained output
with its original preserved bytes, checked committed blobs, local links and the
exact thirteen-path retention scope. The
[retention record](imports/botanical-v9/RAW_INITIALS.md) contains public sizes
and hashes. A scoped Git attribute preserves report bytes across checkouts.

The repaired-span presentation consumer is integrated and remotely confirmed at
`9ceb82bc99dd570ef63a26f28c1487a202df027d`, from reviewed worker
`b9f345206dbde58331502814d7b0fe4b09c41cdc`. Both the worker and the integration
revision passed all 72 focused presentation tests. The integration run completed
in 35.85 seconds with the same commit before and after and a clean tracked
tree. Actual repair selects the declared repaired image and survives reload.
Detour, pending and failed repair retain their applicable images. The consumer
validates location, site and package ownership and rejects unguarded image reuse.
The exact botanical package bindings and in-game visual acceptance remain open.

Independent v9 evaluation reports five strict static passes and five complete
compositions with the existing opening, undercastle and lower-works packages.
Source review identified a lit-description mismatch in run 04. Its final
bounded evidence is awaiting coordinator review and integration. Source
acceptance remains open, and the original candidates stay unchanged.

The isolated combined runtime branch has local development commits. Its last
complete root verification failed after 1,203 passing backend cases, with
historical schema assertions and quiet Revivify setup errors. The schema and
Fireball fixture corrections passed 29 focused cases. Worker
`d941498b8d3553fdac9146094cc07aa2a3e5c71f` passed all 31 quiet Revivify scene
cases, and `2aba1fd6169f1a6e13fface7058a551ca924cf6a` passed all ten cabinet-top
cases. These fixture corrections retain the original assertions. Their
combined runtime integration and final verification remain pending.

One broad later-runtime run was stopped after fourteen CPU minutes without
another reported result. A separate verbose reproduction passed all 31 casting
and presentation cases in 10.62 seconds. The remaining flight and district
regressions now report individual results and timed stack traces. Their outcome
and the flight performance investigation remain open.

Root remains the sole visualizer operator. G3–G5, botanical runtime acceptance,
final visuals, true persistence and earned-player journeys through BM33 remain
open. Actions are waived by the user. These publications have no hosted Verify
result or CI URL.

## 13 November 2026 — reviewed v9 rejection, v10 preparation and earned-save check

Root integrated and pushed the bounded v9 evaluation at
`a71ca55e683a45e1971f7f740902bd3b9c2a403a`. Five static checks and five full
compositions passed. Run 04's native description selector loses the required
lit Herbarium base beneath its additional warning. The all-five source gate is
rejected. Exhaustive semantic acceptance remains incomplete. The literal
originals and every historical input remain preserved.

The generic additive-narration guide is published at
`67f2f17c08143eebfb6fc9cf1389baea8deeddbc`. Root reviewed its scalar-description
and Scene consumers and verified both fictional typed examples and links. The
seven-file v10 preparation is published at
`2bd6d7059d0a1cc9dba790fe04768447a7d038b6`. Its installed source, contract and
schema checks passed. The [v10 release](BM30A_BOTANICAL_V10_RELEASE.md) records
Root's separate private preservation review and actual freeze. It releases
fresh source-only work only after its own publication. Candidate acceptance
and G3–G5 remain open.

The broad runtime suffix recorded 162 passes and three failures before a timed
stack dump coincided with a Windows access violation during the full remaining
Fog lifetime. All three failures were reproduced separately. One exposed a
real object-destruction ordering fault. The damage consumer requested a spatial
projection before settling a hero's lost cabinet support. Copying the retained
HP and Burning scalars before the existing fall consumer fixed it. Two older
quiet-expiry fixtures needed the actual native elapsed transaction. The three
cases and complete authored-object Burning/measured suites passed together,
81 tests in 73.93 seconds. The fix is published on the runtime development
branch at `632c75c157568442f57a70105295f0f79d6743db`.

Root used ordinary browser controls to load the immutable BM23 earned level-four
save from a verified disposable copy, write a schema-nine named save, stop the
owned backend process, start a new process against the same data, and load the
new save through the normal menu. The restarted process uses `632c75c`.
The earlier load/save steps used the preceding development server while the
support correction was being finished. These are bounded compatibility checks
across those revisions. Root inspected the loaded and restarted screenshots.
The complete inherited state, set membership, RNG and package pins match the
earned origin, apart from the required new branch identity. All twelve original
campaign rows, four original manual-save rows and sixteen preserved source
files remain exact. The quartet retains 2,775 XP each, 499 party gp and the
106,666-round clock. Earned level-five botanical play remains open.

The guarded support-frame performance worker published `7713f5385ac3409b269fc737e23a122f7def21ec`.
Twenty focused checks passed, including exact original/optimized projection
equality and mutation/rollback refusals. Comparable profiled test-function
time decreased from 124.47 to 87.50 seconds. Root reviewed and combined this
with the support fix in the isolated runtime branch. Durable new guard tests
and combined verification are in progress. The remaining Fog and district
regressions run without the timed dumper. The final full root run, runtime
promotion, candidate admission, final bindings/visuals and BM32–BM33 gates remain
open. Actions is waived by the user.

## 18 November 2026 — v10 evidence published and runtime fixes progressing

The ten literal v10 initial outputs are integrated and remotely confirmed at
`0034f5628732bc43ffd187e776c1e3cc541a687f`. Root verified all ten Git blobs
against their original preservation pins, reviewed the exact thirteen-path
publication scope and checked the provenance links and whitespace.

The bounded [v10 rejection](imports/botanical-v10/RESULTS.md) is integrated and
remotely confirmed at `89674e9f3b132b99da6cb04cd8e0a2fbb9fb171d`, from worker
`7869527c0350b3c5977e897477bcd5932845d402`. Root reviewed all five evidence
blobs, ten native command receipts and nine local links. The strict schema
passes; static outcomes are one rejection followed by four passes, and all four
eligible compositions pass. Run 01 leaves the Annex quest's required-success
list empty despite its existing nonempty schema requirement. Full semantic
mapping and procedural-access audit remain incomplete. No candidate is admitted
and no further generation batch is released by this entry.

The runtime development branch is remotely confirmed at
`f2eb5a7e4cd4e6b69f8a020914fe582b072900f9`. Root integrated worker
`f5c3b35bfd56cd6a8655fb021d81ddc1ec4adde6` and passed 37 actual observation,
kernel RNG and rollback cases in 107.44 seconds. Compiled storage checks avoid
repeated complete proof reconstruction within one synchronous observation;
fresh complete proofs remain at its boundaries. Every indexed runtime source
pin matches, and all fifteen historical release entries remain unchanged.
This checkpoint excludes two unverified Fear/native-turn changes in the
development checkout. Full Fear performance and acceptance remain open.

The object-round worker has repaired the original first API regression locally
and is checking the complete focused suite. Its accepted pending graph is
prepared before native and quiet owners bind aliases. Publication and Root's
combined verification remain pending. Root keeps sole visualizer ownership.
The last broad runtime verification remains failed; final root verification,
candidate admission, botanical bindings, G3–G5 and BM32–BM33 acceptance remain
open. Actions remains waived, with no hosted Verify URL for these revisions.

## 19 November 2026 — authored route authorized; runtime regressions retained

The user approved the [authored-package route](BM30A_AUTHORED_PACKAGE_OPTION.md)
after clarifying that the complete gameplay scope through BM33 remains, in
smaller verified steps. The [parallel plan](PARALLEL_PLAN.md) now records that
sequencing. No new five-run batch is commissioned. All previous initials,
expectations and rejected results remain unchanged. I1–I4 and five-run
source-only acceptance remain explicitly deferred and unproven.

The independent author/evaluator begins with retained v10 run 02, the first
strict static/composition pass in order. Its raw SHA-256 is
`8699db11e42a80507079e9341c141e39fe7337cb1d8a38294541929398e8a3c6`.
Its separately labelled authored copy, correction log and full source review
remain unadmitted until complete. Root retains registration and visual ownership.

Worker `be0956f78e1c2ff477732055b47af968b814c990` is published with all 47
object-round API/direct cases passed. Root reviewed and integrated it locally
as `6318c50820da7eecf599bdb57f365ef0df159fc2`. The combined suffix also passed
all 47 cases before later failures: 67 passed, five failed and one deselected
in 933.58 seconds. All runtime source pins and the revision remained unchanged.
Four failures are guarded quiet Fly metamagic queries; the fifth adds an empty
potion counter during quiet movement. Root and the owning worker are fixing
these failures. This is a failed partial run, not full verification.

The canonical measured object-round admission follow-up is reserved to its
worker, reusing retained Native/Quiet custody instead of recreating a shadow
map. Its default source-derived frame, pending replay and finish capture remain
in development. The reviewed reach-before-visibility optimization is published
as `36c45cf9d47441a850dce014e69367560b03d38d` with 37 focused checks passed;
Root's integration and full Fear acceptance remain pending.

No final root pass, admitted botanical package, G3–G5 or BM33 completion is
claimed. Actions remains waived; there is no hosted Verify URL.

## 21 November 2026 — authored preview and atomic named-load integration

The [reviewed authored package](imports/botanical-authored-v1/REVIEW.md) is
integrated at `dd5f145472895c393b0d6b36e658e26d0385bcbf` for development.
Its source YAML SHA-256 is
`2e70210cdebbf31ba4343d1443919afd9a682b580644dd27c4bb263d6f83f332`.
Root reviewed the source mapping, the separately authored corrections and
three actual compositions. The authored route preserves the earlier source-only
rejections. Its approval leaves five-run acceptance and I1–I4 deferred.

The atomic named-load repair is remotely confirmed on `codex/blackmarsh-parallel`
at `c073fad851b5cfa8bfbeeb75122c4f3d2b377a9c`. The exact integration tree
passed 72 campaign save, store and undercastle persistence tests in 95.19
seconds. The candidate join, migration and player projection now complete
before the new expedition is written. The original BM23 payloads remain intact.

The separate `codex/blackmarsh-authored-development` checkpoint is remotely
confirmed at `ce273622954a5af795cd65f2941c8f3a6c85a2e8`. It contains the
composed art companion and actual Room Map controls. Eight scene PNG pairs
matched byte for byte and decoded in full. Root inspected the raised apron,
the dark and torch-lit Herbarium, the Room Map at all four yaws, and the
1920 × 1080 spider deployment. An ordinary earned party read the research
method, took the ledger and key, made a named save, opened the cabinet with
the key, collected the two potions and durably moved one square in one round.
The two Room Map tests and the integrated Fear cohort passed all 39 checks.
The authored district is registered explicitly on the isolated preview.

The branch records 120 text and eight binary runtime hashes and preserves all
15 historical release entries. One actual Fear-intent diagnostic dropped
from 22.146 to 7.147 seconds after the reviewed batching. The quiet defeat
worker published `8ed2d075eb4cc51444eae1e5e8f2cbfeaad8732a` with all 48
focused regressions passing, including the six previously blocked variants.
Root's combined verification is underway. The retained object finish, battle
transport diagnosis and broader G3 runtime checks remain active. The final
full root run, other rooms' visual passes, earned level five and subsequent
ability use, and BM33 remain open. Hosted Actions remains waived.
