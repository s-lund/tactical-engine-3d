# Blackmarsh — parallel delivery plan for BM25–BM33

Scheduling revision, 2 October 2026, requested by the user:
**“please work on a plan that allows for more parallel work.”** This replaces the
single BM25 → BM26 → BM27/BM28 → BM29 → BM30 → BM31 chain. BM24's four accepted
choices, story outline, evidence and acceptance scope remain the baseline.

Author and reviewer: Codex primary agent, separate same-agent planning review.
No independent reviewer is claimed. This document schedules future work; it does
not launch workers, create worktrees, implement mechanics or commission images.

## What can proceed together

**Execution amendment, approved 19 November 2026:** the user selected the
[authored-package delivery route](BM30A_AUTHORED_PACKAGE_OPTION.md), retaining
the complete gameplay goal through BM33 in smaller verified steps. BM30a now
prepares one separately labelled authored revision from a retained candidate,
with every correction traced to the reviewed source and full independent
semantic acceptance against the unchanged expectations. All historical initial
imports and rejected results remain immutable. Five-run source-only import
acceptance and I1–I4 remain deferred and unproven; BM33 must record that limit.
This amendment governs the current BM30a/G3/G4 import requirement below. It does
not waive any strict type/composition/negative check, required runtime consumer,
visual inspection, persistence, earned-player/alternative/loss journey or final
local verification. The four BM24 decisions remain fixed. The user subsequently
restored the hosted Verify requirement for the Blackmarsh work.

Release small, reviewed contracts when their particular decisions are settled.
Their consumers can start while unrelated contracts and prose continue. Completion
still requires actual engine consumers, persisted state and player/visual evidence.

| Work | Previous wait | New start requirement | Completion requirement |
| --- | --- | --- | --- |
| Level-five foundation, BM26a | Entire botanical manuscript/contract | G0: reviewed quartet rules, resource/state/API contract | Real advancement, storage/migration/recovery and API tests, including old saves |
| Class features, BM27 | Whole BM26 implementation | G0 plus the specific feature's typed interface; isolated module preparation can overlap BM26a | Hooked into real actions/turns/resources; integration and ordinary UI checks |
| Third-level spells, BM28 | Whole BM26 and BM27 | G0 plus the spell's specific targeting/component/movement/death-time contract | Actual slot/component/target/effect consumers, interaction tests and inspected use |
| Botanical runtime, BM29 | Completed C5 class/spell batch | G1: reviewed district operations, routes, creatures and persistent IDs | Real typed consumers, alternatives/once-only effects, persistence and route/fight checks |
| Candidate generation/review, BM30a | All class/spell/runtime batches | G2: frozen authoring packet/oracle and the actual minimum validator/resolvers | Preserved raw output, CLI/composition and source review; runtime acceptance remains BM30b |
| Environment/creature art, BM31a | Finished district runtime/projection | Reviewed asset-specific G1 identity/scene brief, source geography and consuming scene declaration | Pixel QA; final in-map/scene/portrait inspection after integration |
| Acceptance preparation, BM25q/BM32a | Registered district | Accepted BM24 continuation and independently reviewed requirements | Final tests against the real integrated package and ordinary UI journeys |

Shared file writes, battle-map inspection and final player acceptance remain
controlled. Parallel work removes unrelated waits; it does not turn a mock,
unregistered module, generated image or draft candidate into accepted gameplay.

## Start gates

| Gate | Exact release | Owner / evidence | Unlocks |
| --- | --- | --- | --- |
| G0 — quartet contracts | BM25a: pinned SRD level-five rules, supported roster, state/slot/death-time/movement fields, interface signatures, resource/turn invariants, version/release scope and per-feature/spell dependencies | Mechanics contract owner; separate review, file reservation and precise unresolved-choice list. An affected contract is released only after its consequential ambiguities are answered. | BM26a, independent BM27/BM28 modules and QA expectations |
| G1 — district contracts | BM25c: stable site/location/actor/creature/item IDs; reviewed graph/gates/outcomes, operation semantics, travel/rest/terrain, reward budget and disclosure; asset briefs released individually | District contract owner; source/addition and exact-rule review, paper alternatives and hazards from both sides. Final prose may still be in BM25d. | BM26b, BM29a/b, BM31a and final source expectations |
| G2 — authoring packet | BM25d input/catalog and withheld oracle frozen; BM26b actual versioned schema/semantic loader/guide and extension surface frozen; required creature references genuinely resolve through BM29a | Candidate contract owner and source reviewer; freeze/hash/negative checks. Unsupported operations or unresolved `srd_ref` fail loudly. | BM30a qualified generation and source review |
| G3 — integrated development package | BM26a, required BM27/BM28/BM29 consumers, reviewed BM30a candidate, and enough BM31a bindings/assets to inspect their consumers merged on one recorded revision | Integrator; live development registration, genuine saves and focused backend/API checks. Each finished consumer may be integrated earlier, with incomplete scope labelled. | BM30b actual frozen runtime checks and BM31b visual completion |
| G4 — player-ready package | All required runtime/import checks, C5 integration, bindings/assets and visual fixes accepted; BM32a registry/migration/QA preparation ready | Integrator plus actual reviewers; exact package/resource versions, no missing consumer or promised stand-in on a required route | BM32b earned player journeys and final root verification |
| G5 — locally accepted increment | BM32b declared success/alternative/loss, earned L5 and subsequent actual use, true restart, named load and legacy regressions; final local root checks | Player-journey owner and integrator; scoped evidence, retained risks and source coverage. Publication remains pending until an authorized push and passed exact-commit hosted Verify; BM33 records its actual status. | BM33 reconciliation and next increment |

G0/G1 are scope-specific reviewed authoring contracts, not blanket freezes of
unfinished content. They name the precise interface/identity revisions consumers
use. G2 freezes the complete evaluated authoring input. If an interface changes,
its owner identifies only the affected consumers, increments its contract and
reruns their checks; retain historical evaluated freezes. Do not overwrite a
freeze or silently change an import packet to keep other workers moving.

## Work packages and dependencies

The BM milestone numbers stay stable. Suffixes split their work into outputs
that have different start gates. A = strong reasoning/writing/review;
B = bounded wiring/evidence under a contract; C = image-capable tool.

| ID / initial status | Output and role | Start dependencies | Accepted handoff / reviewer |
| --- | --- | --- | --- |
| BM25a / ready | Quartet level-five mechanics and shared interface contracts; A | BM24 accepted decisions and current code/SRD | G0; specific state/signatures and per-feature prerequisites, source citations, frozen-path release plan. Separate A review. |
| BM25b / ready | Botanical source/adaptation design: routes, outcomes, creatures, rewards and scene briefs; A | BM24 and 0814/source ledger | Exact facts/additions, 14,900-party-XP minimum for the continuing full route, alternate/partial paper routes. Separate A review. |
| BM25q / ready | Preserve/verify BM23 earned-data copy; draft independent acceptance obligations, old-save inventory, route/feature test matrix; A/B | BM24/BM23 evidence; no gameplay changes | Provenance and isolated-data plan. Final expected values follow reviewed G0/G1; oracle stays withheld from generation. A review. |
| BM25c / pending | Stable district operations/identity and asset-brief release; A | BM25b reviewed design; only relevant BM25a interfaces | G1, including exact creature mapping and per-scene disclosure/reuse/geometry. A review. |
| BM25d / pending | Full manuscript, reviewed catalog/profiles, independent oracle and frozen generation input; A writing, separate editorial/source review | BM25b/c; explicit required mechanics contracts | Input/catalog and oracle hashes; reviewed text fingerprints and import-run decision. Does not wait for C5 implementation. |
| BM26a / pending G0 | Shared level-five resources/advancement/projection/storage/recovery and explicit save migrations; A | G0 | Actual typed API and durable resource behavior, old-save/refusal/restart tests; stable interfaces handed to feature owners. A review. |
| BM26b / pending G1 | Next candidate contract, semantic loader/guide and composed extension surface; A/B | G0/G1; required BM29a reference registration for final admission | Actual strict validation and isolated negative probes, old versions preserved; G2 freeze. Does not wait for unrelated player class/spell resolvers. A review. |
| BM27-F / pending G0 | Extra Attack/Tactical Shift module and focused tests; A | Its reviewed G0 interface; BM26a fields for real integration | Action/attack/optional-movement invariants and integration patch request. A review. |
| BM27-R / pending G0 | Cunning Strike/Uncanny Dodge module and focused tests; A | Its reviewed G0 interface; personal tool, damage/Reaction hooks | Pre-roll choice/die cost and hit visibility/Reaction invariants; accepted Sneak trigger preserved. A review. |
| BM27-CS / pending G0 | Sear Undead, Sorcerous Restoration and owned/selectable cantrip upgrades; A | Their reviewed G0 interfaces; slot/rest/damage hooks | Actual restored/spent resources, damage scaling and Turn Undead interaction. Existing correct scaling is reused. A review. |
| BM28-L / pending G0 | Life spells/material/death-time consumers and tests; A | Their G0 contracts; BM26a material/time/slot API for integration | Mass Healing Word and Revivify with real spend, deadline/refusal and HP-maximum interactions. Ability-creation and A review. |
| BM28-D / pending G0 | Fear/Fly and necessary movement/expiry consumers; A | Their G0 contracts; required shared movement primitives from named owner | Real forced movement, sight/saves, held items, concentration/hover/fall semantics. No metadata-only substitute. Ability-creation and A review. |
| BM28-S / pending G0 | Selected third-level spell, upcasting and Font tier-three consumers; A | Specific G0 contracts, selected list, resource/area/component APIs | Actual owned/selected use and Metamagic/Disciple interactions; no unbounded spell-catalog scope. Ability-creation and A review. |
| BM29a / pending G1 | Exact botanical creature sheets/reference support and focused combat tests; A | G1 creature identity and conversion | Genuine resolver registrations for G2, equipment/traits, no placeholder creature substitution. A review. |
| BM29b / pending G1 | Botanical world operations, authored terrain/travel/rest and persistence; A | G1 and only the shared API each operation uses | Solvable alternatives, real clock/resource costs, once-only outcomes/rewards and restart. Focused tests before combined runtime acceptance. A review. |
| BM30a / pending G2 | Frozen candidate generation and primary/fresh-context source review; B generation, A evaluation | G2; approved generation procedure | Raw candidate/hashes, CLI/composition, oracle mapping and retained rejections. No oracle exposure to generator. |
| BM30b / pending G3 | Frozen route/fight/negative runtime acceptance of the unchanged reviewed candidate; A/B | G3 and relevant mechanics available | Actual results retained, failures corrected through versioned procedure when required; no runtime-proven label from generation alone. A review. |
| BM31a / pending asset briefs | Source asset creation, portraits, icons, environment images and proposed binding metadata; C + A/B | Each reviewed G1 asset brief; spell/feature icon briefs can instead use their reviewed G0 ability contract | Pixel review and staged source assets; no writes to shared public manifests/front-end. Full map inspection remains BM31b. A review. |
| BM31b / pending development consumer | UI/asset binding integration, filtered maps/scenes and visual acceptance; A | Relevant real development consumer and source assets; G3 for full district completion | One visualizer owner; both indexes synchronized, desktop sizes/four yaws and personally read PNGs; fix/recheck. |
| BM32a / pending interfaces | Shared dispatch/catalog integration, player registry/migrations and journey helpers; A/B | Each stable interface/module as released; final player registration follows BM30b/BM31b and C5 acceptance, before G4 release | Small rolling integration batches, then real registry/join/recovery/compatibility checks. A review. |
| BM32b / pending G4 | Earned BM23 → botanical → confirmed L5 → actual new-tool use; final local verification; A | G4 | Ordinary UI, true restart/manual load, alternatives/loss/legacy evidence and retained X2 risk. A review; publication status recorded separately. |
| BM33 / pending G5 | Reconciliation and next increment scheduling; A/B | Declared BM32 acceptance; hosted status recorded truthfully | Whole campaign still bounded; named next district/level dependencies and preserved source coverage. A review. |

BM27/BM28 packages may prepare implementations in isolated new modules against a
reviewed interface while BM26a is unfinished. A missing runtime hook/field is a
declared integration dependency. Doubles or hand-authored fixtures support local
development only; each package needs real-engine tests before acceptance.
BM26a publishes useful field/API slices as soon as reviewed, rather than holding
them until every migration and class is finished. No broad new plugin framework
or engine rewrite is required solely for parallelism.

## Dependency graph

Arrows are required handoffs. Unconnected tracks may run together; placement on
a numbered list does not impose another dependency.

```mermaid
flowchart TD
    B24[BM24 accepted] --> A[BM25a mechanics interfaces]
    B24 --> D[BM25b district design]
    B24 --> Q[BM25q evidence and QA preparation]
    A --> G0[G0 quartet contracts]
    D --> C[BM25c district and asset identities]
    C --> G1[G1 district contracts]
    C --> T[BM25d reviewed text and oracle]
    G0 --> Core[BM26a advancement resources saves]
    G0 --> Features[BM27 feature packages]
    G0 --> Spells[BM28 spell packages]
    G0 --> Schema[BM26b minimum validator]
    G1 --> Schema
    G1 --> Creatures[BM29a exact creatures]
    G1 --> World[BM29b world routes and state]
    G1 --> Art[BM31a source art]
    T --> G2[G2 frozen authoring packet]
    Schema --> G2
    Creatures --> G2
    G2 --> Candidate[BM30a candidate and source review]
    Core --> G3[G3 integrated development package]
    Features --> G3
    Spells --> G3
    World --> G3
    Creatures --> G3
    Candidate --> G3
    Art --> G3
    G3 --> Runtime[BM30b frozen runtime checks]
    G3 --> Visual[BM31b visual acceptance]
    Q --> Registry[BM32a integration and player preparation]
    Core --> Registry
    Runtime --> Registry
    Visual --> Registry
    Runtime --> G4[G4 player ready]
    Visual --> G4
    Registry --> G4
    G4 --> Player[BM32b earned journeys and final verification]
    Player --> G5[G5 local acceptance]
    G5 --> Reconcile[BM33 reconcile and next increment]
```

BM31b and BM32a may integrate finished consumers before the complete G3 package;
the graph shows their final completion gates. BM32a's development registration
can precede runtime/visual acceptance; final player admission follows those
checks and is included in G4, avoiding a registry/G4 circular prerequisite.
Core interfaces feed each feature
and spell's real integration even though module preparation starts from G0.
BM25c/d also use any relevant mechanics contract before releasing a dependent
operation or source packet; independent district identities need not wait for
unrelated G0 contracts. Individual art briefs likewise release before all G1
scenes are finished.
The longest prerequisite branch determines the delivery path: it may be text/
schema/import, level-five mechanics, world consumers or art. There is no assertion
that all of those branches must run consecutively or that a particular speedup
has been measured.

## File ownership and integration

Reserve files before dispatching implementation. The following is the default
boundary; BM25a/c make the exact write allowlists reviewable. Proposed new module
names below are future destinations, not existing accepted implementations.
Existing files not listed belong to the integrator until deliberately assigned.
Backend shorthand paths below are relative to `engine-backend/`; other paths
are repository-relative. First-wave documents have concrete disjoint destinations.

| Owner | Exclusive writes | Other workers hand over |
| --- | --- | --- |
| Mechanics contract author, BM25a | `docs/adventures/blackmarsh/C5_L5_CONTRACTS.md` and `C5_L5_INTERFACES.md` in that directory | Reviewed fields/signatures, cited rules, required hook/primitive and freeze-release requests |
| District writer, BM25b/c/d | `docs/adventures/blackmarsh/BOTANICAL_DESIGN.md`, `BOTANICAL_CONTRACTS.md`, `BOTANICAL.md` in that directory; `docs/writing/blackmarsh-botanical.md`; `content/text/blackmarsh_botanical.yaml` | Reviewed scene/identity/reward releases; final text and fingerprints. Oracle authoring/access stays with evaluator, not candidate generation. |
| Foundation owner, BM26a | `engine-backend/models.py`, `persist.py`, `storage_records.py`, `campaign_manual_saves.py`; `adventure/{progression,resources,advancement,level_choices,district_progression,campaign_state}.py`; `srd/spell_access.py`; foundation-specific tests/migrations | Field, capacity, class-grant, preparation and migration requests. No feature worker edits these files independently. |
| Candidate/world owner, BM26b/BM29 | New next-version candidate/schema/validator/guide files and new botanical creature/world modules; task-specific tests | Semantic/reference/route requests to shared composition/dispatch owners. Separate owners may split these disjoint new files. |
| Feature/spell owners, BM27/BM28 | Separate proposed `srd/c5_fighter.py`, `c5_rogue.py`, `c5_cleric.py`, `c5_sorcerer.py`, `c5_cantrips.py`, `c5_life_spells.py`, `c5_draconic_spells.py`, `c5_selected_spells.py`; each owner's uniquely named tests | Reviewed hook/catalog patches to the integrator. The same source file/test file is never assigned to two workers. |
| Integrator, BM32a | Shared `game.py`, `game_reactions.py`, `game_decisions.py`, `srd/{abilities,effects}.py`, composition/registry hooks, root/campaign plans, verification wiring and root asset index | Small reviewed module/API/binding handoffs; implementation owner never silently bypasses another owner's allowlist |
| Asset workers, BM31a | Their assigned source asset directories and separate staging metadata in `tmp/`; unique images only | Proposed manifest entries, public-copy paths and pixel review. They do not edit either shared index or `map-visualizer/`. |
| Visualizer owner, BM31b | All `map-visualizer/` changes, including public asset copies/index and frontend types/UI; sole battle-map screenshot operator | Backend wire types and staged assets. Applies them with the integrator so both rich indexes stay synchronized. |
| QA/evaluator, BM25q/BM30b/BM32b | `docs/adventures/blackmarsh/BM25_ACCEPTANCE.md`, `botanical-expectations.json` in that directory; new uniquely named integration/QA tests and helpers; task-specific evidence/data directories | Defects with reproduction and revision; runtime fixes go to the owning worker. Generation has no access to this oracle. |

Shared hook edits are short integration batches as modules become ready; they
are not deferred as one large merge at the end. Foundation/type and integration
owners coordinate interface changes before either lands a consumer. Backend
authority, Pydantic models, strict TypeScript, original locks and all skill checks
remain unchanged. New typed files are added only for needed consumers.

An implementation assignment records: task ID, owner, base revision, exact read/
write scope, contract revisions, reviewer and expected checks. A handoff records
changed files, actual test command/results, remaining integration needs and
affected freezes. Conflicting assignments queue until the owner hands off the
file; a task may still prepare its disjoint modules/docs/tests meanwhile.

Use separate existing or explicitly created worktrees when actual execution needs
isolation. A shared checkout also works with enforced disjoint files. Each backend
test/QA job uses its own data, basetemp and allocated ports; no worker writes the
retained BM23 database or restarts live 3000/8000 as part of a background test.
The single visualizer/map operator rule applies across checkouts and isolated
services too. Worktree creation and worker launch are execution steps, not outputs
of this planning request.

## Practical launch order

Use one coordinator and up to three active workers. Rotate finished assignments
into the ready queue instead of starting every package at once. The coordinator
can own the contract review/integration while workers have separate file scopes.
Rows show assignments for available slots; an unfinished foundation or other task
keeps its owner until a recorded handoff, even when the next gate becomes available.

| Available handoffs | Worker 1 | Worker 2 | Worker 3 | Coordinator |
| --- | --- | --- | --- | --- |
| Now, BM24 complete | BM25a mechanics/interfaces | BM25b botanical design | BM25q evidence/QA and asset reuse inventory | Review early contracts, reserve ownership, resolve consequential choices |
| G0 released; district authoring continues | BM26a foundation | BM27-F or BM27-R | Continue BM25b/c/d | Review modules and land ready shared hooks |
| G0 and G1 available | Remaining BM27/BM28 package | BM26b + BM29a admission/creatures | BM29b world operations or BM31a art | Publish useful foundation slices; rotate art/text into available capacity |
| G2 available | BM30a fresh-context generation/review, under its approved procedure | Remaining mechanics/world package | BM31a remaining art | Integrate small accepted batches; keep oracle hidden from generator |
| G3 available | BM30b actual runtime checks | BM31b sole UI/visual operator | BM32a compatibility/QA preparation | Merge fixes through their owners, establish one candidate revision |
| G4 available | BM32b sole ordinary player-journey operator | Root/backend regression verification with isolated data | Read-only later-arc/source preparation or evidence review | Coordinate fixes/rechecks and exact-revision publication evidence |

These are capacity examples, not measured durations or fixed model assignments.
Reviewer/generator isolation must be preserved when moving a worker to another
role. In particular, someone who read the withheld oracle cannot become the
source-only generator by renaming their assignment.

Later Ranger/Darkheart source reconnaissance and higher-level requirements can
also be prepared in disjoint planning documents while this district is built.
They retain provisional level bands and unresolved source choices, and cannot
register another district, downscale threats or commission speculative art. This
keeps the selected botanical release first without making all future planning
wait for its engine acceptance.

## Review and verification

Run targeted checks per real change, then required root checks on integrated
milestones. No worker's focused green result closes another worker's missing
consumer. BM30's source fidelity, BM30b's runtime assertions, BM31b's inspected
pixels and BM32b's earned journeys remain separate claims. Full C5 and botanical
registration require all required consumers, including mandatory subclass spells.

Independent backend checks can run beside the sole UI journey on the same pinned
candidate revision using isolated data. If a fix changes that revision, record it
and repeat affected acceptance; previous results do not automatically certify the
new tree. Hosted Verify still needs an authorized push and the exact pushed SHA.

Scheduling revision validation passed: 312 local links and 11 heading anchors
across six planning/prompt documents; no trailing whitespace. The dependency graph
has 25 nodes and 38 edges with no cycles, all branches reach reconciliation,
the three first-wave tasks depend only on BM24, and every required implementation/
acceptance branch precedes the player gate. Same-agent review checked exclusive
file boundaries and matching root/campaign dependencies. `git diff --check`
passed. No new game tests or fresh player journeys were needed for documentation-only
work. The scheduling plan remains local and unpushed; no hosted result certifies it.

References: [BM24 decisions/audit](BM24_RECONCILIATION.md), [campaign plan](PLAN.md),
[root roadmap](../../../PLAN.md), [story integration planning](../../../.agents/skills/story-to-game/planning.md),
[candidate procedure](../../../.agents/skills/story-to-game/parser.md),
[acceptance](../../../.agents/skills/story-to-game/acceptance.md), [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
