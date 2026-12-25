# BM11 — campaign ownership across districts (K2 slice)

Status: complete, 27 September 2026. Backend ownership, migration and
composition only. No player-visible change, no presentation, no registration of
the undercastle for player campaigns and no BM13 import. Author and reviewer:
Claude (Opus 5.5) primary agent, with a separate same-agent review pass over the
diff; no independent reviewer is claimed.

## What shipped

| Area | Delivery |
| --- | --- |
| Pinned package set | Campaign record **schema 2** (`adventure/campaign_state.py`) owns an ordered `packages` list of exact pins (id, version, fingerprint of IR + catalog + bindings). `packages[0]` is the primary (the opening). Each package keeps its own fingerprint, so a joined district never changes the opening's pin. |
| Versioned migrations | `record-v1-to-v2` upgrades a BM06/BM08 schema-1 payload explicitly: the flat `package_*` pin moves unchanged to `packages[0]` and exactly the new `campaign_facts` state field is added. Any other missing field still fails the complete-snapshot check. `join-district-v1:<id>@<version>` pins a newly registered district. Both markers are recorded in the record's append-only `migrations` list. |
| Atomic join | `join_districts` (`adventure/campaign.py`) composes the pinned set plus the new district, adds only the district's declared initial state (quests, flags, sources, caches, encounters, actors, initially known locations), validates the whole candidate record against the composed program and commits through the new `CampaignStore.migrate` compare-and-swap. `migrate` permits appending pins/markers only; identity and existing pins stay byte-identical. |
| When a district joins | New expeditions pin every registered district from the start. Resume, manual-save load and the explicit `join_districts` call add newly registered districts to existing records — only at a quiet exploration checkpoint (no interrupted combat, precombat point or defeat); otherwise the join is deferred (`JoinDeferred`) and nothing is written. |
| Registration | `campaign_packages.registered_districts()` is **empty** for players. The undercastle is registered in BM15 after its BM13 package and BM14 presentation. Tests register the development fixture explicitly. This keeps live autosaves from pinning a fixture that BM13 will replace. |
| Cross-package extensions | Draft **candidate contract v2** (`adventure/candidate_v2.py`, not frozen until BM12). `extends` declares typed imports from an earlier pinned package: sites, locations (with site and reviewed name), actors (with location), quests (read-only statuses) and campaign facts. Imported locations accept this package's routes (one endpoint must be its own), actions and scenes. Imported actors may speak here. Imported quests and facts are read-only. |
| Campaign-owned facts | `campaign_facts` declares typed boolean facts (`fact.bm.temple_recommendation`, `fact.bmu.admitted`). `campaign_fact` reads one; `set_campaign_fact` sets one and is permitted only in the declaring package. They are stored in the campaign state, not in any package's state. |
| Composition | `adventure/composition.py` proves each import against the actual pinned dependency (existence, site, name, actor location, quest statuses, fact owner, dependency order and version), rejects shared identities, attempts and text IDs across packages, and rejects divergent copies of the same speaker profile (Mara's profile is copied into both catalogs). It records an owner for every entity. |
| Interpreter | `DistrictSession` runs the composed program; the single-package surface (`ir`, `catalog`, `bindings`) is the primary package. v2 adds extension scenes (choices without paragraphs), `on_talk` greeting transitions (chart becomes offered when the party first speaks to the warden holding the letter) and the `departed` encounter resolution (actors leave with their gear). |
| Manual saves | New saves are version 2. A version-1 exploration save verifies its digest over the schema-1 state shape, then loads as a branch and joins registered districts. Combat and pending-decision saves still require the exact engine fingerprint and are refused with the existing clear message. |
| Development fixture | [`development/blackmarsh_undercastle.yaml`](../../../engine-backend/adventure/fixtures/development/blackmarsh_undercastle.yaml): hand-authored from the three frozen BM10 inputs, clearly labelled, **not one of the five BM13 imports**. BM12 completes it with traps, the strongbox, shop, services and exact creatures. |

## Evidence

Legacy inputs are **genuine payloads written by the BM10 engine** (`3c55c11`,
run in a separate worktree): a full-survey autosave, a refused-survey autosave,
an interrupted-combat autosave, an exploration manual save and a combat manual
save (`engine-backend/tests/fixtures/bm10_legacy_saves.json`).

New tests (`test_campaign_districts.py`, 38; `test_campaign_district_saves.py`, 6):

- Old opening-only autosave resumes with no write until played; its first write is
  schema 2 with the unchanged pin.
- The district joins an existing expedition, appends a pin and markers, preserves
  every opening state entry and party resource, and is idempotent.
- A joined BM10 expedition requests the recommendation at the temple, is offered
  and accepts the commission at the gate, descends and charts the stair; a
  refused survey gets Mara's dialogue only, with no state change.
- True subprocess restart of a joined campaign; the old in-process owner is stale.
- Interrupted legacy combat defers the join (source bytes unchanged) and joins
  after explicit recovery; the same through the REST API.
- Refused joins (unknown extension target, shared identity, wrong dependency
  version), a stale competing writer, an injected storage fault and a damaged
  legacy payload all leave the stored source untouched.
- The store rejects rewritten pins and marker-free migrations.
- Resume requires the exact pinned district (missing or changed fingerprint).
- Standalone v2 validation rejects cross-package writes (quest transition,
  imported campaign fact, greeting transition on an imported quest), non-imported
  flags/facts, undeclared imported statuses, routes between two imported
  locations, encounters at imported locations and misplaced imported speakers.
- Composition rejects unknown extension targets, wrong site/name/actor location,
  unknown statuses, versions, packages and facts, wrong dependency order, and
  divergent copied speaker profiles.
- Legacy exploration manual save loads as a joined branch; legacy combat manual
  save is refused clearly; a new joined save round-trips both pins.

Existing campaign, district, manual-save, API, Mill/Hollowbeck and opening tests
pass unchanged except the store fixture, which now builds a schema-2 record.
Local root Verify passed: **1,526 backend tests, 3 skipped** (1,482 before plus 44
new), 842/842 image decodes, all source/freeze/text/asset checks and
TypeScript/lint/frontend assertions (`tmp/bm11-verify.log`). The first full run
found one failure: the development fixture sat in the legacy fixture directory
that the text inventory scans, so it moved to `adventure/fixtures/development/`.
Hosted CI for this commit is recorded in the [Blackmarsh plan](PLAN.md#delivery-and-resume-record).

## Constraint found for BM12

`candidate-contract-freeze.json` and the v2 procedure freeze hash, besides the
candidate modules, `gear.py`, `srd/sheets.py`, `srd/equipment.py`,
`srd/checks.py`, `srd_ref.py`, `deployment.py`, `loader.py`, `text_assets.py`,
`pyproject.toml` and `uv.lock`. They must stay byte-identical. BM12's exact
creature stat blocks, price table and item weights therefore go into new modules
used only by v2 packages; the legacy sandbox sheets and v1 evidence stay as they are.

## Retained limits

- The v2 contract is a draft until the BM12 freeze; BM13 generation waits for it.
- Presentation for undercastle locations is BM14; the opening's maps still project.
- Package *upgrades* (a pinned package whose fingerprint changes) remain refused
  with the original save preserved; only new districts can join.
- Every combat or pending-decision manual save made before this change is now
  refused (engine fingerprint changed), as documented for any engine change.
- New internal failure codes are listed in the [prompt log](../../../prompts/2026-09-27-blackmarsh-bm11-ownership.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
