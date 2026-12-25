# BM05b — deterministic district runtime

**Bounded backend acceptance complete, 26 September 2026.** The primary role-A agent
owns runtime architecture, integration and acceptance. Two separate agents with
inherited settings implemented/reviewed resource services and combat integration.
No image generation or new story prose was needed.

Actual agents: `/root` (interpreter, integration data, route tests and final
acceptance), `/root/bm05b_audit` (resource/optional-check helpers, tests and
contract audit), `/root/bm05b_combat` (combat bridge/tests and separate final
integration review). The final reviewer reported no further concrete blocker
after the timed-start admission fix. These were separate contexts with inherited
settings, not claimed different model families or an independent human review.

The accepted authoring inputs remain frozen. A separate typed runtime layer
consumes `Candidate` and reviewed text, without teaching the legacy
Mill/Hollowbeck runner Blackmarsh IDs or modifying the import experiment.

## Delivery contract

- One authoritative in-memory district aggregate: independent quest statuses,
  facts, flags, attempts, item sources, cache rolls, encounter outcomes, claimed
  events, portable party resources and elapsed time. Transactions validate against
  pre-action state and publish all changes together; rejected/stale/cancelled
  requests preserve state and RNG. Versioned disk ownership/migration is BM06.
- Evaluate every declared condition/effect, first-match description and
  post-commit result message. Scenes compose in declared order with stable-ID
  deduplication; action eligibility remains authoritative in the backend.
- Add explicit typed presentation bindings for dismissal, current dialogue root,
  documents and objective progress. These are reviewed integration data, never
  inferred from labels or catalog delivery/context metadata. Validate targets.
- Reuse existing checks, party equipment/capacity/light and combat/deployment
  primitives. A source remains one instance through pickup/transfer/leave/delivery;
  a reward event is claimed even when its XP or currency is zero. No entry grants.
- Preserve the legacy runtime and its tests. New district entry remains an
  explicit backend API for integration/testing; picker/REST/client registration,
  map art and full UI journeys remain BM07/BM08. Backend presentation tests do
  not certify normal UI leave/history/document behavior before those consumers
  are connected. Campaign save/restart evidence remains BM06/BM08.

## Delivered backend consumers

`engine-backend/adventure/district.py:DistrictSession` is an explicit Python
integration API beside `WorldSession`. `district_state.py` defines Pydantic state
and view models. `district_services.py`, `district_checks.py` and
`district_combat.py` bridge existing resource, optional-check and combat consumers.
None imports campaign-specific IDs or interprets English labels.

Construction accepts validated candidate data and actual character records or a
portable `Party` with already-spent unit resources. It copies inputs, preserves
owned currency/XP/equipment and grants no purse, resources or acceptance reward.
Every mutation requires the current revision. The session lock covers speculative
copies of the state, arena, checkpoint and RNG, followed by one publication.
Quest transitions validate against the pre-action snapshot; messages select
against the completed transaction. Zero-XP and zero-gp events still claim identity.

The backend exposes execute/confirm, travel, talk, close-document, owned-light,
equip/transfer, source pickup/transfer/return/delivery, cache/salvage collection,
hub rests and rest decisions. Optional exploration checks suspend the entire
intent and replay the same roll for Use/Skip using the existing Tactical Mind
and Bardic Inspiration resolvers. Combat keeps its own existing decision handler.
Available actions, exits, first-match descriptions, deduplicated paragraphs and
quest progress are resolved in the backend; reading a view spends nothing.

`fixtures/blackmarsh_opening.bindings.json` is reviewed **runtime integration
data for revision-2 run 01**, not another independent import. It explicitly maps
free leave/history/read actions, the document, and objective/visibility conditions.
It adds no prose, rewards or facts. Other independently generated candidates have
different action IDs and require their own explicit bindings if selected for
player integration; the core route tests exercise all five without guessing
navigation semantics from labels. The raw candidates remain immutable.

Combat starts only from a confirmed declared action and uses normal deployment,
Initiative, movement, attacks and playback. The matching engine-only callback
settles once, with no additional creature-base XP. Actual actor outcomes determine
dead-only salvage; living/unconscious actors retain equipment. Owned torch expiry
updates the arena without ticking creature statuses twice. The final partial
combat round costs time once. Recovery is an explicit **defeat-only in-memory
precombat checkpoint**, preserving resources, event ownership and RNG; victory
cannot be rewound through that API.

The frozen authoring validator admits some callback shapes the runtime does not
support: absent, multiple or check-based completion callbacks, timed encounter
starts and timed/confirmation-bearing engine callbacks. Runtime admission rejects
these explicitly before play, requiring an immediate start and exactly one
immediate fixed callback per encounter. This additional support check preserves the historical import evidence;
it does not retroactively claim the frozen validator caught those cases.

## Acceptance and evidence

The focused tests exercise full/partial/refused/abandoned survey routes, independent supplies
settlement in both orders, known-fact rereads, mutually exclusive report choices,
confirmation/cancellation, once-only zero/nonzero rewards, stale requests and
transaction rollback (including RNG). Verify time/check attempts, light/fuel,
source capacity/identity, first cache rolls, peaceful/combat resolution and
declared actor salvage without fixture defaults. Use all five accepted imports
for compatible core route evidence; labelled synthetic probes cover negative
and malformed state cases.

- `tests/test_district.py`: all five full peaceful routes; all five partial
  routes; all five real owned-light/store/supplies routes with delivery before
  and after partial settlement; exact payouts/time, no entry grant, conditions,
  narration order, known-fact rereads, explicit bindings/progress, check failure,
  confirmation, stale requests, RNG rollback and optional decision replay.
- `tests/test_district_services.py` and `test_district_checks.py`: eligibility,
  whole-action fuel, capacity/ownership/return, frozen cache rolls/selection,
  once-only salvage, hub rests/cooldown, resource preservation and optional
  Inspiration/Tactical Mind decisions. Synthetic fixtures are labelled.
- `tests/test_district_combat.py` and `test_district_combat_session.py`: normal
  engine deployment/actions/playback, all five imports through seeded fights,
  exact shared resolution event, HP/spent-resource continuity, actual actor
  salvage, defeat recovery and rollback when the final callback fails.
- Combined new and affected legacy adventure/equipment/light/rest checks:
  **162 passed** before the final two admission probes. Final root verification
  includes those probes too: **1,328 backend tests passed, 3 skipped**.
- Both retained import-integrity checks passed after implementation: the failed
  v1 trial and accepted v2 trial, including raw candidates, oracle and frozen
  validator dependencies, remain unchanged. BM04's `runtime_proven: false` flags
  correctly describe that historical import experiment; this document owns the
  subsequent backend execution evidence.

Final command: `uv --cache-dir tmp/uv-cache run --project engine-backend --locked
python scripts/verify.py` — **passed** after the review fixes. It also passed
reviewed text, strict schema, source/143-anchor traceability, all authoring/procedure
freezes, asset copies/818 image decodes, catalog/capability/agent inventories,
fresh Next route types, TypeScript, zero-warning lint and frontend assertions.
Local command output is retained in gitignored `tmp/bm05b-final-verify.log`.
Documentation/whitespace checks and 159 local links across the updated records
passed. No optional browser run is claimed because no player-visible client
implementation changed in this milestone.

The combat and route rosters are backend fixtures, including injured/spent heroes;
they are not normal-UI creator journeys or the accepted quartet's balance proof.
No frontend files or visible player flow changed, so no new visual acceptance is
claimed. Legacy adventure regressions remain separate from Blackmarsh readiness.

## Remaining integration

Subsequent BM06 delivery: [campaign ownership and durable recovery](BM06_PERSISTENCE.md)
now implement the backend persistence requirements below. They remain the BM05b
handoff specification; public save/resume controls and normal journeys are BM08.

BM06 must make this ownership durable: campaign identity, versioned saves,
checkpoints, restart equivalence and legacy compatibility. Do not serialize a
Python session/closure or treat a copied in-memory state as that implementation.
Pending check replay and in-flight combat need an explicit save boundary.

BM07 owns maps, discovery masks and art. BM08 connects the typed backend views and
intents to REST/picker/UI, actual creator/advancement/prepared-choice controls,
documents, item controls and portraits, then proves full journeys and the intended
quartet's resource/balance contract. Existing recovery helpers and earned XP do
not by themselves expose level-up/rest-choice interfaces in the new player flow.
The backend fields for this work are not a claim that those screens already exist.

Broader W1–W3/I1/I3 and unseen-source importing remain open. Existing Mill and
Hollowbeck are not migrated to the new interpreter. The campaign beyond level four
still needs its planned progression and later-district increments.

The implementation checkpoint above records local verification after BM05a commit
`dd15c96`. The publication gate subsequently passed before BM06 began: BM04/BM05b
were pushed as `b5e138c3aa2ef2bd1b3076a08f80c45d3f1a2585`, and hosted
[Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36243250440)
for that exact revision. Later BM06 evidence is recorded separately.

Rules consumers reuse SRD 5.2 Ability Checks, Equipment, class recovery and combat
from `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
