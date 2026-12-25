# R6 · Restructure testing and the engine

**Proposed on 14 December 2026. No implementation has shipped under this plan.**

Start with trustworthy test selection and a save baseline. Fix the three reproduced campaign failures before expanding the regional system. Then use the improved tests to extract one responsibility at a time. Keep FastAPI, Pydantic, SQLite, REST, Next.js and the backend's authority over gameplay.

- [Dispatch queue](tasks.yaml) contains the assignments, dependencies, exclusive write paths, checks and acceptance criteria. The lead owns its status.
- [Coordinator and worker prompts](../../prompts/2026-12-14-restructuring.md) are ready to use in a new implementation session.
- [Evidence and reproductions](../../learnings/2026-12-14-restructuring-review.md) distinguish measured costs from proposed targets.
- [Roadmap](../../PLAN.md) and [capabilities](../../CAPABILITIES.md) describe the behavior to preserve. Read the root and scoped agent instructions before editing.

## Dispatch order

Use one coordinator and up to three implementers at once. Each populated worker cell represents a separate assignment. Read each row as a suggested parallel batch. The queue's dependencies, release checkpoint and ownership rules determine readiness.

| Wave | Worker 1 | Worker 2 | Worker 3 | Integration checkpoint |
| --- | --- | --- | --- | --- |
| 0 | BASE · lead establishes the revision and baseline | | | Fix the starting point for all comparisons |
| 1 | T1 · collect timings | T2 · repair selection | S1 · capture save and replay cases | Select every edited test and preserve pre-change evidence |
| 2 | T3 · define test tiers | T4 · isolate cheap fixtures | P1 · build atomic storage | Exercise real rollback before switching writers |
| 3 | T5 · schedule by duration | P2 · stage regional changes | H1 · measure campaign requests | Prove travel failure leaves both records unchanged |
| 4 | P3 · manual saves and migration | P4 · validate regional combat | P5 · preserve Borders progress | **First release candidate** after all safety and verification gates |
| 5 | H2 · reduce repeated hashing | A1 · define the arc interface and pilot Borders | C1 · record combat behavior | Prove unchanged outcomes and integrity checks |
| 6 | A2 · Legacy and Raven | A3 · Vasan and Smoking Bay | C2 · centralize action dispatch | Compare each adapter and dispatch path with its baseline |
| 7 | A4 · integrate all arcs | C3 · movement and targeting | W1 · separate standalone world projections | Retire old branching after parity |
| 8 | V1 · generate transport types | C4 · damage and turn lifecycle | | Keep the public contract stable |
| 9 | V2 · split regional panels | C5 · separate ability resolution | | Review actual UI and combat traces |
| 10 | V3 · split page orchestration | | | Exercise recovery, campaigns and playback in the browser |
| 11 | FINAL · lead verifies the integrated tree | | | Publish measured results and remaining work |

**First dispatch.** The lead takes BASE. Once the baseline revision is recorded, give T1, T2 and S1 to three separate workers. They can run while the lead's full baseline completes, with performance measurements serialized on the same machine. The first independent deliverable is the test tooling. The first player-facing deliverable is the campaign safety repair. Neither needs to wait for the UI or combat decomposition.

**First release checkpoint.** Once P3–P5, T5 and H1 are accepted, the lead runs the integrated release checks below and records the result under `campaign_safety` in the queue. Reproduce all three cases on the combined tree, rerun the old-save matrix on copies, and compare the selected and full test inventories. Resolve newly introduced failures before starting H2, A1 or C1. Use this verified revision as the comparison point for the later extractions.

## Coordination and ownership

1. **Protect existing work.** Smoking Bay was integrated into `master` at `130f809d` after the review. Start from the revision containing this plan, confirm it includes that merge and record the actual base. Recheck Git for newer work. Leave unrelated edits intact and derive migration fixtures from a clean integrated checkout.
2. **Claim work centrally.** The lead records the base revision, owner, dependencies and write paths in the queue. Use `pending → claimed → review → done`, or `blocked` with a concrete reason. Only the lead edits the queue, root roadmap and integration record. Workers report evidence in their handoff. New paths in a task are proposed files. Existing paths outside its write set are read-only. Negotiate shared files through the lead before editing.
3. **Isolate concurrent work.** Prefer separate checkouts at the recorded base for runtime changes. Follow the host worktree rules. In a shared checkout use disjoint paths and a stable snapshot for measurement. Give each run its own temporary data root, pytest temp directory, timing output and QA ports. Keep real saves untouched. Use one agent for all visualizer edits and screenshots, including across checkouts. Run one full verification job per integrated revision instead of competing full runs on every branch.
4. **Integrate by dependency.** A task is eligible when its `needs` have been accepted on its base, any named `gate` has passed and no active owner overlaps its files or lock. Re-run affected checks after each integration. If two tasks change behavior across a common interface, agree on the inputs, errors and examples first. Cross-check each high-risk change with a different agent using its public entry point.
5. **Accept evidence.** Every fix includes a reproducible failure on the old revision and a passing regression on the candidate. Keep failing experiments on the task branch until fixed. A handoff states what changed, test IDs, counts, timing, skipped checks, compatibility and rollback. Close a release only after the combined verification below. Do not publish, push or modify user saves as part of this plan.

## Test strategy

Keep the domain and execution-layer markers for filtering. Add a separate time-based selection for iteration. The following tiers and budgets are proposals. Existing commands remain available throughout the transition.

| Tier | Selection policy | Initial local goal |
| --- | --- | --- |
| Quick | Preselect a small, deterministic set of core tests before collection. Cover each subsystem with a focused example. Include cheap routing and state invariants. | 5–15 s |
| Affected | Always include changed tests plus dependent domain, contract and integration checks. Explain each choice and show fallbacks. | 30–90 s for a typical scoped edit |
| Integration | Real file storage, HTTP sessions, replay, representative multi-step journeys and injected failures. Report browser checks separately. | 2–5 min |
| Full | All backend tests and all current non-browser verification scopes. Keep browser QA and required journey evidence as distinct release checks. | 10–15 min for the non-browser run |

- **Measure fairly.** Record revision, hardware, Python and Node versions, worker count, seed, selected test IDs, cache state, collection, setup/call/teardown, wall time and slowest workers. Separate first run from repeat runs. Compare at least three repeats of focused benchmarks using the same inputs and machine. Report actual full-run samples separately. A missed budget triggers investigation. It never suppresses a test.
- **Prove coverage.** Compare full collection by node ID before and after each tooling change. Every full-suite item must be assigned exactly once across shards. Explain intentional additions, replacements, skips and any changed parametrization. Retain the five-import cases, slow fault and restart paths, balance simulations, measured geometry checks and real browser journeys. Preserve unknown-path fallback. New tests with no timings must still run.
- **Keep test isolation.** Reuse immutable inputs or independent copies of a seed. Create fresh identities, RNG state, mutable sessions, stores and database directories. Explicit tests for stale reads and restarts keep their extra reads. Preserve frozen tests and historical fixtures. Check the latest applicable releases in [the verifier](../../scripts/verify.py) before touching a frozen path.
- **Keep iteration honest.** Until T2 lands, pass the affected files explicitly. The current `fast` alias selects `unit` and is a poor speed estimate. Keep that legacy meaning during rollout and document the new quick selector. The default verifier remains comprehensive.

## Campaign safety and migration

The target flow for every regional intent is **validate → stage campaign, arc and RNG together → validate the outgoing view → commit once with a revision check → publish live state**. The actor making a request supplies a tab revision and a campaign revision. They protect different things. Preserve [session and playback semantics](../session-protocol.md), [campaign ownership](../adventures/blackmarsh/BM06_PERSISTENCE.md) and [package pins](../adventures/blackmarsh/BM11_OWNERSHIP.md).

| Case | Required outcome |
| --- | --- |
| Failure during travel, settlement, withdrawal, concession or a save | The old live and durable states still agree after restart. A failed operation spends nothing. Retrying once applies one change. |
| Response lost after a successful commit | Replaying the same request returns the committed result or directs the client to the current revision. Never award twice. |
| Stale campaign body with valid tab headers, stale second tab or late playback | Reject with the existing conflict contract before touching the arena, revision, queue, resources or RNG. |
| Borders Slice 2 → Slice 1 → Slice 2 | Preserve the accepted dispatch, clocks, inventory, discoveries and rewards. If an earlier slice cannot resume safely, offer the current progress and reject destructive transitions on the backend. |
| Old campaign, named save, pending choice or combat replay | A supported record loads equivalently. An incompatible record stays intact and returns the documented recovery response. No original gets rewritten by loading a branch. |

**Storage proposal.** Keep one authoritative SQLite transaction for each campaign commit. A revision-bound regional row in the campaign database can preserve the current campaign payload shape. Include the arc snapshot in the named save's own atomic write and integrity check. Copy it into a new branch as part of that branch's creation. Read and validate legacy sidecars during migration. Back up originals, record provenance, make re-entry idempotent and preserve conflicting or corrupt inputs for review. Avoid two independently writable copies. A previously split save may be ambiguous. Do not reconstruct missing quest progress by guesswork.

**Replay constraint.** [The current engine fingerprint](../../engine-backend/campaign_manual_saves.py#L92) includes source paths and bytes. Capture exploration, combat and pending-choice saves **before the first runtime edit**. Keep the existing refusal for unverified event histories. Test same-build replay, earlier-build refusal and any explicitly supported migration in separate processes. Require equivalent replay evidence before extending compatibility. Cover any new runtime modules in fingerprinting. Never accept arbitrary old hashes or regenerate old fixtures with the new engine.

**Cutover and rollback.** Leave legacy data readable until the migration rehearsal passes on copies. Integrate P1–P5 as one release unit. Test interruption before import, before commit and after commit. Verify counts, owners, revisions, RNG and named-save branches. Before accepting new writes, a failed cutover can return to the original build and untouched data. After new writes, preserve the new database and use a tested forward repair or verified reverse conversion. Restoring an old backup alone would discard progress.

## Boundaries for subsequent work

- **Runtime cost.** Distinguish the replay compatibility hash above from [per-action program checks](../../engine-backend/game_botanical_scene_elapsed.py#L129). Profile the latter in ordinary gameplay. Only reuse a digest when the underlying definition and nested data are demonstrably immutable or changes reliably invalidate it. Keep checks on mutable work, aliasing, RNG, callbacks and source replacement. Prove a deliberately changed nested value is still rejected.
- **Regional arcs.** A common coordinator owns version checks, storage, shared party changes and settlement. Arc adapters own typed command validation, local transitions, combat setup, outcomes and views. Pilot Borders. Keep specialized content local. Avoid a registration system that just relocates the five-way switch. Preserve old imports and REST shapes during migration.
- **Combat and exploration.** Keep `GameSession.apply`, `to_state` and `WorldSession` as stable client entry points. Move one operation at a time behind explicit interfaces. Preserve callback ordering, interrupted movement and the existing playback queue. Compare seeded traces after every action, including effects, targets, turn budgets, logs, RNG and pending choices. Replace an old path only when its successor has passed. Every extraction should remove an override or decision from the original owner.
- **Client.** Generate wire types from backend models in a one-way build step. Keep presentation types and local camera controls separate. Migrate one route family first. Preserve [deployment](../deployment-contract.md), [rendering and picking](../visualizer-invariants.md), art and player text. The visualizer remains responsible for rendering and sending intents. Backend code must remain usable without the client.

## Commands and release evidence

Run from the repository root. Task check names resolve to the existing test files listed in [the queue](tasks.yaml). Include the new tests for that task. These are current commands.

```powershell
uv run --project engine-backend --locked python scripts/verify.py --changed --dry-run
uv run --project engine-backend --locked python scripts/verify.py --backend-paths tests/test_suite_targeting.py tests/test_qa_and_verify_harness.py
uv run --project engine-backend --locked python scripts/verify.py --backend-paths tests/test_campaign_store.py tests/test_campaign_regional_arcs.py
uv run --project engine-backend --locked python scripts/verify.py --scope contracts,freezes,catalogs
uv run --project engine-backend --locked python scripts/verify.py --scope frontend
uv run --project engine-backend --locked python scripts/verify.py
uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser
```

For each integrated implementation closeout, run the full verifier and applicable visual checks. Include isolated browser smoke and the affected normal journeys. For the visualizer, follow the repository's Playwright workflow, inspect every captured PNG and record the results. Keep hosted static, backend and browser jobs required. Verify the exact remote commit after an authorized push.

Mark R6 complete only when the lead has reconciled the test inventory, recorded timings and unresolved budget misses, verified the three failure cases after restart where applicable, demonstrated migration and rollback on disposable copies, and reviewed parity evidence for each extracted path. Record follow-up work explicitly. No certification of untested player journeys follows from a green verifier.
