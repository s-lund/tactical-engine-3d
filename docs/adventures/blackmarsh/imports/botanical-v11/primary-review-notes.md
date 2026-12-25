# Botanical v11 primary semantic review notes

Sealed 5 December 2026 before independent reviewer dispatch. Reviewer: primary
agent. All five frozen initial pairs under `trials/local-r2/run-01` through
`run-05` were verified byte-for-byte against [retention.json](retention.json)
before inspection. No raw candidate or generation report was modified.

## Summary verdict (primary)

- **Strict static validation (`Candidate.model_validate` + `validate_candidate_v8`)**: 5/5 pass.
- **Three-package composition (`opening@1`, `undercastle@3`, `lower-works@1`)**: 5/5 pass (206 catalog assets, 31 locations).
- **Public preflight (`scripts/audit_blackmarsh_botanical.py`)**: 5/5 pass (7/7 checks each).
- **Presentation binding validation (`validate_presentation`)**: 4/5 pass; **run-01 fails** (`presentation_background_visibility`).
- **Complete semantic review**: **All-five source-only acceptance gate fails.**
  Every one of the five initials contains at least one concrete semantic or
  runtime-blocking defect against the public packet and installed Candidate8
  consumers. Specifically, **all five** share a `reward.bmb.safe_access`
  repeat-claim defect that prevents repairing the western span after surveying
  the eastern detour (or vice versa), and individual runs carry additional
  defects summarized below.

## Cross-run semantic findings

### 1. Shared across all 5 initials (`run-01`..`run-05`): `reward.bmb.safe_access` repeat-claim lock
- **Source authority**: `BOTANICAL_AUTHORING_V3.md` (**Separately reviewed Safe
  Access ownership mapping**): *"Later repair or detour can change real access
  state without a second payment."*
- **Installed consumer**: `engine-backend/adventure/district.py:_preflight` and
  `_reward` raise `IntentError("reward_already_claimed")` whenever a
  `claim_reward` effect references an event already in `state.claimed_rewards`.
- **Observed in all 5 v11 initials**: Every run defines a single
  `attempt_repair` action per bank and a single `survey_detour` action per
  detour location whose `success.effects` unconditionally includes
  `claim_reward(reward.bmb.safe_access)`. None splits the action on
  `fact.bmb.safe_access == false` vs `true`.
- **Effect**: If a party completes the detour first and later succeeds at
  repairing the western span, the repair transaction aborts with
  `reward_already_claimed` and rolls back the repair. Conversely, repairing
  first blocks surveying the eastern detour afterward.
- **Additional detour-menu defect in `run-03` and `run-04`**: Both also omit
  `facts(fact.bmb.east_plan, 0..0)` from `survey_detour.requires`, leaving the
  detour action visible even after `fact.bmb.east_plan` is already learned.

### 2. Per-run semantic defects and notable differences

#### `run-01` (REJECTED)
1. **Presentation validation failure (`loc.bmb.annex.map_layer`)**: Sets
   `loc.bmb.annex.map_layer: interior` while setting `asset.bmb.annex.visibility:
   exterior`. `district_presentation.py:validate_presentation` enforces
   `request.visibility == ('revealed_interior' if loc.map_layer == 'interior' else
   'exterior')` and rejects `run-01` with `presentation_background_visibility`.
2. **Dead no-op court action (`action.bmb.open_boundary_document`)**: Declares
   an action labeled `bmb.document.boundary.title` with `effects: []`,
   `messages: []`, and no document-open navigation binding; clicking it is a
   no-op.
3. **Sample-record document availability**: `document.bmb.sample_record`
   requires `state: carried` only (cannot be inspected while `available` in the
   Cistern before pickup).
4. **Asymmetric Annex agreed scenes**: `scene.bmb.annex_agreed_2` requires
   `flag.bmb.annex_repaired == false`, while `scene.bmb.annex_agreed_1` omits it.
5. **One-shot refusal**: `action.bmb.refuse` requires
   `flag.bmb.offer_refused == false`, hiding the refusal option on subsequent
   visits to the offer (though the offer stays open and Leave works).
6. **Shared `reward.bmb.safe_access` repeat-claim lock** (see Finding 1).
7. **Note on dark-room predicates**: `loc.bmb.herbarium` / `cistern`
   descriptions and 0-round pickup actions check `visual_witness: true` without
   a redundant `carried_light` atom; in `district_v8_operations.py:18`,
   `visual_witness` already checks `has_light(state, 0)` in dark locations. All
   timed dark actions (`chart_cistern`, `chart_herbarium`, `record_samples`,
   `read_method`, `unlock_cabinet`, `inspect_cabinet`, `herbarium_isolate`,
   `strike_cabinet`) correctly include mandatory `carried_light` with
   `minimum_rounds >= duration_rounds`.

#### `run-02` (BLOCKED BY SHARED SAFE-ACCESS DEFECT; CLEANEST OF THE FIVE)
1. **Shared `reward.bmb.safe_access` repeat-claim lock** (see Finding 1).
2. **Conditional suppression of scout/detour messages after repair**:
   `action.bmb.scout_span_*` and `action.bmb.survey_detour_*` guard
   `bmb.message.span.scouted` / `bmb.message.detour.surveyed` on
   `span_phase in (prepared, needs_preparation)`, so post-repair scouting emits
   no message (disclosed as an intentional wording choice in its report).
3. **Otherwise semantically faithful**: Passes `validate_presentation`; preserves
   additive narration (`neutral` bases + guarded ambient scenes) for Glasshouse,
   Court, and Annex; keeps both unrepaired and repaired far-bank paragraphs at
   Glasshouse; preserves all routes, costs, clocks, SRD creatures, geometry,
   measured cabinet placement, document availability (`available` or `carried`),
   and reward arithmetic (using `peaceful`/`combat` variants on
   `reward.bmb.annex`, both 900 XP / 0 gp). Uses `carried_light(minimum_rounds=1)`
   for 0-round lit checks, which is equivalent to `>= 0` for any active torch or
   lantern with remaining fuel.

#### `run-03` (REJECTED)
1. **Additive narration violation (`loc.bmb.glasshouse`, `loc.bmb.court`,
   `loc.bmb.annex`)**: Places `unresolved`/`resolved`/`peaceful`/`combat_resolved`/
   `isolated`/`inspected`/`repaired` paragraphs in `location.description.variants`
   instead of additive ambient `scenes`. Because `Display` returns only the first
   matching variant, the required actor-independent physical base (`neutral`) is
   suppressed on normal entry and revisit, directly violating
   `BOTANICAL_AUTHORING_V7.md` and `authoring-guide-candidate-v8-additive-narration.md`.
2. **Overbroad `retained_web` gate on `route.bmb.fork_herbarium`**: Adds
   `retained_web: false` directly to the bidirectional route `requires`. The
   source contract blocks departure only when a party member or body is bound by
   a retained Web; hiding the route on any HP-positive Web overrides the native
   departure-refusal consumer.
3. **Dead no-op court action (`action.bmb.view_boundary_document`)**: Declares
   an empty fixed action (`effects: []`, `messages: []`).
4. **Stale court guardian dialogue**: `scene.bmb.court_guardian_1/_2` continue
   displaying `bmb.court.requirements.1/.2` even after both `research_method`
   and `samples_documented` are satisfied.
5. **Unguarded `survey_detour` + shared `reward.bmb.safe_access` lock** (Finding 1).
6. **Note on split tree agreements**: Declares separate `agree_*_1` and
   `agree_*_2` actions attached to each guardian's dialogue scene.

#### `run-04` (REJECTED)
1. **Shared `reward.bmb.safe_access` repeat-claim lock + unguarded
   `survey_detour`** (Finding 1: omits `facts(fact.bmb.east_plan, 0..0)`).
2. **Missing `visual_witness: true` on visual inspections**: Both
   `action.bmb.glasshouse.inspect` and `action.bmb.court.inspect` omit
   `visual_witness: true`.
3. **Extra light gate on ordinary Herbarium attack**: `action.bmb.herbarium.attack`
   and `scene.bmb.herbarium.attack` add `carried_light(min=0)` and
   `visual_witness: true`, hiding the ordinary attack option in an unlit
   Herbarium (other runs and the authored baseline expose the confirmed attack
   regardless of carried light).
4. **Otherwise clean**: Passes `validate_presentation`, preserves additive
   narration, both far-bank paragraphs, document availability, and exact
   creatures/geometry/rewards (`scene` variant on `reward.bmb.annex`).

#### `run-05` (REJECTED)
1. **Missing `container_open: false` on `action.bmb.damage_cabinet`**: Leaves
   the cabinet attack option exposed even after the cabinet has been unlocked by
   key.
2. **Missing unrepaired far-bank paragraph at Glasshouse**: Declares
   `bmb.fork.repaired` at `loc.bmb.glasshouse` but omits `bmb.fork.unrepaired`,
   leaving the broken west span undescribed from the Glasshouse bank.
3. **Overbroad `retained_web` gate on `route.bmb.fork_herbarium`**: Same issue
   as `run-03`.
4. **Dead dialogue state for Court guardians when requirements are met**:
   `scene.bmb.court_speaker.1/.2` require `any(research_method==0,
   samples_documented==false)` while attaching `action.bmb.court_agree` (which
   requires both true). Once the party has both prerequisites, neither guardian
   has an eligible dialogue scene until peaceful resolution (agreement remains
   clickable only via ambient `scene.bmb.court_unresolved_actions`).
5. **Sample-record document availability**: `document.bmb.sample_record`
   requires `state: carried` only (not `available` in the Cistern).
6. **Duplicate combat-resolution messages**: Combat callbacks emit
   `bmb.*.combat_resolved` / `bmb.*.resolved` in `messages` while matching
   ambient scenes also project the same paragraph on return to exploration.
7. **Shared `reward.bmb.safe_access` repeat-claim lock** (Finding 1).

## Validator contract note

In the current working tree (`5e5ee47`), 33 of 34 files listed in
`validator-contract.json` match the BM33 executable commit
`deadea10dfb9bcfa119a46d454f8340a7ae7b5cb` byte for byte; only
`engine-backend/adventure/loader.py` changed subsequently (commit `1e58700`,
standalone W2 AdventureIR validation). Candidate8 static validation, composition,
and botanical operation consumers are unchanged.

## Exact agreement families verified across all 5 initials

- All 44 ordered `sources` triples and binary SRD PDF identity match
  `generation-inputs.json`.
- Package identity (`blackmarsh_botanical@1`, `schema_version: 8`,
  `authored-district-v8`, `party_size: 4`, `entry_level: 4`), dependency pins,
  and read-only imports (`site.bm.castle`, `loc.bmu.gate`, `actor.bmu.ilvaren`)
  match.
- All 8 own locations, 10 bidirectional routes with exact round costs, 5 quests
  with nonempty `required_success` and exact state vocabularies, 7 facts, 4
  campaign facts, 8 flags, 3 items, 3 reliable item sources, 3 documents,
  1 container, 1 cache, 1 authored object, 1 authored span, 1 personal supply,
  8 SRD-faithful actors facing `S` with canonical `elvish` on Awakened Trees,
  4 encounters with exact Herbarium 15×15 gallery geometry and 21×21 tree
  arenas, measured arrival `(6,12)` and cabinet placement `(5,10)`, and all
  core/optional reward amounts (15,000 XP / 360 gp core; 900 XP / 40 gp annex)
  match across all 5 initials.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
