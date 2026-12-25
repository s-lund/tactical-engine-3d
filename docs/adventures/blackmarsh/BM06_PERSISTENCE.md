# BM06 — campaign ownership and durable recovery

Delivery record, 26 September 2026. BM06 backend acceptance is complete;
normal player saving/loading and isolated server/UI journeys remain BM08.

The accepted [ownership and recovery contract](CONTRACTS.md) supplies the choices:
one campaign instance, one portable party, persistent Castle/lighthouse histories,
one clock and a whole-party/world/RNG checkpoint before deployment. Legacy Mill
and Hollowbeck retain their independent identities, saves and behavior.

## Implementation boundary

- Add a versioned campaign record beside the frozen candidate schema. Pin the
  exact package, approved text and integration bindings, rejecting incompatible
  versions instead of guessing a migration. Preserve every original import.
- Store one authoritative current aggregate with a stable campaign ID and party
  ID. Site views reference the same owner and derive their histories from that
  aggregate; they do not save independent copies of the party or reward ledger.
- Reuse the existing district interpreter and authored bidirectional routes.
  Persist every completed exploration intent and its RNG atomically. Before
  deployment, persist the complete pre-combat checkpoint. Combat itself remains
  live-only; interrupted combat requires explicit checkpoint recovery on resume.
- Pending optional checks have made no committed changes. A restart returns to
  their unchanged baseline, without serializing closures or inventing decisions.
  A completed choice, rest window, document or conversation is ordinary state.
- Use a separate SQLite store under the configured data root for transactional
  compare-and-swap across processes. A failed write cannot publish live progress;
  stale writers cannot replace newer progress. Legacy JSON files are untouched.
- Creating another campaign is explicit and creates a new party branch from the
  supplied records/resources. Resuming selects the durable instance, never the
  character library. Legacy party import/export, public REST/picker and general
  multi-package migration remain later integration work.

## Work and evidence

Primary A: campaign schema, state validation, runtime integration, real disk/restart
route tests and final review. Separate inherited-primary agents: read-only legacy
persistence audit; isolated SQLite store and fault/CAS tests. No weaker-model
substitution is claimed. C/art is unnecessary for this backend stage.

Required checks: all five imports across travel/return/restart; independent quest
and item/reward ownership; spent party resources and RNG; combat checkpoint,
defeat recovery and atomic aftermath; pending-choice restart; future/corrupt saves,
package mismatch, duplicate/stale writes and storage failures; real subprocess
restart; unaffected legacy saves; root verification. No UI journey is certified
by these backend tests. The results below close this bounded backend milestone.

## Delivered implementation

- `engine-backend/adventure/campaign.py`: `CampaignSession.create` creates an
  independent instance/party branch; `resume` loads its persisted resources and
  progress. The inherited district intents autosave. `site_histories()` projects
  Castle/lighthouse identity, visited/known locations, actors, encounters, sources
  and caches, referring to the single campaign/party owner. No fixture IDs or
  English-label interpretation occur in the campaign consumer.
- `campaign_state.py`: strict version-one envelope and complete nested snapshots,
  typed RNG state, owner/reference/quest/reward/cache/salvage checks and a digest
  of the exact candidate, approved text catalog and presentation bindings.
  Complete persisted fields are required even where live models have defaults.
- `campaign_store.py`: `CampaignStore(root)` stores `root/campaigns.sqlite3`.
  SQLite write transactions serialize independent processes; stored revisions
  reject stale writers. Unique party identity prevents a second current owner.
  Current progress, party resources and the historical precombat checkpoint
  commit together. Damaged/future records remain preserved; `list_entries()`
  returns unavailable entries alongside healthy records.
- `district.py`: two no-op extension hooks let the campaign check its durable
  revision before speculation and persist before publishing. The existing
  in-memory district and legacy WorldSession consumers retain their behavior.

Interrupted combat stores the last complete precombat snapshot plus a marker,
while the revision advances for accepted combat intents. Resume without
`recover_interrupted=True` rejects; explicit recovery restores the same world,
party, clock and RNG with a newer revision. A defeated campaign can be resumed
and explicitly recover through `restore_precombat`. Victory retires that rewind.
Exploration defeat without a combat checkpoint persists as defeated and grants
no invented recovery. A pending optional check resumes at its unchanged baseline;
its speculative roll/resources are never saved. Rest-choice windows are ordinary
serializable data and retain the existing travel-closes-window behavior.

## Verification and review

The first combined campaign, district and legacy persistence/session run passed
**159 tests**. Final nested-completeness probes were added after that run.
Fresh root verification then passed **1,403 backend tests, 3 skipped**, including
all **75 new campaign/store tests**. Text/candidate schema/source/freeze checks,
asset manifests/mappings and all 818 image decodes, capability/agent inventories,
Next route types, strict TypeScript, zero-warning lint and frontend assertions
also passed. Updated-document local links and whitespace checks passed.

Reproduction from repository root:

```text
uv run --project engine-backend --locked python -m pytest engine-backend/tests/test_campaign.py engine-backend/tests/test_campaign_store.py -q
uv run --project engine-backend --locked python scripts/verify.py
```

The local root run used `--cache-dir tmp/uv-cache`; its console evidence is
retained in ignored `tmp/bm06-verify.log`. No optional browser run is claimed for
this backend-only increment.

Retained tests in `engine-backend/tests/test_campaign.py` cover:

- All five imports: peaceful full settlement, independent supplies after a
  partial report, owned light, frozen cache rolls, exact carrier/consumption,
  return travel and equality after reopening the disk store.
- A real separate Python process resumes the same instance/state/RNG, commits
  charter travel exactly once, exits, and makes the older handle stale.
- Spent HP, spell slots, feature uses, Hit Dice, conditions, equipment and light;
  explicit new-instance branching; failed one-shot checks and rest choices.
- Both before/after deployment interruption, synthetic defeat and whole-checkpoint
  recovery; a real seeded backend battle and persisted actual aftermath/salvage.
  Disk failure is injected after victory SQL, then the same action retries once.
- Failure to store the precombat checkpoint never publishes deployment. Other
  injected writes preserve live state, disk, arena, clock and RNG. Stale pending
  checks cannot publish a decision prompt.
- Package/binding/index mismatch, invalid owner/state/RNG and missing nested
  fields fail without rewriting the saved data. New campaign progress leaves
  unversioned independent Mill/Hollowbeck save bytes unchanged.

`test_campaign_store.py` supplies 36 storage tests, including simultaneous writers,
CAS, rollback after SQL, duplicate owners, immutable identity, hostile identifiers,
missing database constraints, future/damaged schemas/rows and mixed listings.
Affected legacy suites: `test_storage_resilience.py`, `test_party_persistence.py`
and `test_session_runtime.py`. Existing full journeys are not re-certified here.

Separate inherited-primary audit independently identified and rechecked stale
optional prompts, derived-index replacement, record/unit build mismatch and
nested-cache defaulting. Store agent implemented and tested its isolated files;
primary integrated, reviewed and fixed the complete path. No Luna run is claimed.
Root verification does not replace BM08 normal-UI and actual-quartet journeys.

## Remaining boundaries

This is one version-pinned district package with two persistent sites. Later
package additions/upgrades need an explicit migration contract; arbitrary world
simulation, faction/deadline events and cross-package entity reconciliation are
not implemented. Existing legacy parties/saves are not imported or exported by
this API. The supplied party is deliberately copied on **new** campaign creation;
resume never reconstructs it from library records. No old checkpoint merging,
live-combat serialization or automatic damaged-save repair is offered.

No REST route, picker, player control, map, art or public text changed. BM07 adds
package-driven maps/discovery/art; BM08 integrates normal entry/resume controls
and proves the player journeys. Root K1–K4/W1–W3 remain broader open work.

The implementation checkpoint above records local verification. Before BM07,
publish BM06 and require hosted Verify to pass for the exact pushed revision;
identify its commit and run URL in the publication handoff. The earlier BM04/BM05b baseline is
`b5e138c3aa2ef2bd1b3076a08f80c45d3f1a2585`, whose
[Verify run passed](https://github.com/s-lund/tactical-engine/actions/runs/36243250440).
That hosted result does not certify these later changes.

Existing rule consumers use SRD 5.2 resource/recovery/combat behavior; see
[NOTICE](../../../NOTICE). This increment adds no new mechanical resolver.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
