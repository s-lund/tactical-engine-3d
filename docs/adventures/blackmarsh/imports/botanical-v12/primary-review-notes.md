# Botanical v12 primary semantic review notes

Sealed 25 December 2026 before independent reviewer dispatch. Reviewer: primary
agent. All five frozen initial pairs under `trials/procedure-v12/run-01` through
`run-05` were verified byte-for-byte against [retention.json](retention.json)
before inspection. No raw candidate or generation report was modified.

## Summary verdict (primary)

- **Strict static validation (`scripts/adventure_candidates_v8.py static-validate --input-freeze --contract-freeze` + native `Candidate.model_validate` + `validate_candidate_v8`)**: **5/5 pass.**
- **Three-package composition (`blackmarsh_opening@1`, `blackmarsh_undercastle@3`, `blackmarsh_undercastle_l2@1`, candidate)**: **5/5 pass** (31 locations, 206 catalog assets, unique package fingerprints).
- **Public preflight (`scripts/audit_blackmarsh_botanical.py --input-freeze`)**: **5/5 pass (14/14 checks on every run, 0 diagnostics)** — confirming 5/5 adoption of all seven v12 public preflight fixes.
- **Presentation binding validation (`validate_presentation(..., require_complete=True)`)**: **1/5 pass (`run-03`); 4/5 fail (`run-01`, `run-02`, `run-04`, `run-05`) with `presentation_portrait_visibility`.**
- **Complete semantic review**: **All-five source-only acceptance gate fails (REJECT).**
  - **`run-03`: PASS (cleanest; zero blocking defects found in static, composition, audit, presentation, or semantic review; subject to live route & Playwright confirmation).**
  - **`run-01`, `run-02`, `run-05`: REJECT** due to `presentation_portrait_visibility` (`visibility: revealed_interior` on the Giant Spider `role: portrait` asset request), which fails `validate_presentation(..., require_complete=True)` and blocks live `campaign_api.resume_campaign`.
  - **`run-04`: REJECT** due to BOTH `presentation_portrait_visibility` AND a critical `on_talk` quest-transition lockout bug on `scene.bmb.gate_offer` and `scene.bmb.gate_annex_offer`.

---

## Cross-run findings

### 1. Shared across 4 of 5 initials (`run-01`, `run-02`, `run-04`, `run-05`): `presentation_portrait_visibility` on Giant Spider portrait
- **Installed consumer**: `engine-backend/adventure/district_presentation.py:241-242` enforces:
  ```python
  if request.role == 'portrait':
      require(request.visibility == 'dialogue', 'presentation_portrait_visibility')
  ```
  unconditionally for every `role: portrait` asset request, including non-speaking interior creatures (`actor.bmb.spider_1`, `actor.bmb.spider_2`).
- **Observed in v12**:
  - `run-01` (`asset.bmb.portrait.spider`): `visibility: revealed_interior` (**FAIL**)
  - `run-02` (`asset.bmb.portrait_giant_spider`): `visibility: revealed_interior` (**FAIL**)
  - `run-03` (`asset.bmb.portrait.giant_spider`): `visibility: dialogue` (**PASS**)
  - `run-04` (`asset.bmb.portrait_giant_spider`): `visibility: revealed_interior` (**FAIL**)
  - `run-05` (`asset.bmb.portrait.giant_spider`): `visibility: revealed_interior` (**FAIL**)
- **Root cause in public packet**: Neither `adventure-candidates.md`, `v8.schema.json`, nor `botanical-v12/packet/AUTHORING_PREFLIGHT.md` explicitly stated that every `role: portrait` asset request must use `visibility: dialogue`. Moreover, adding the v12 `background` `map_layer`-to-`visibility` rule (`interior` -> `revealed_interior`) without stating the `portrait` -> `dialogue` invariant caused 4 of 5 fresh runs to reason semantically that non-speaking interior Herbarium spiders should use `revealed_interior`. Because `validate_candidate_v8` does not check this rule, only `validate_presentation` rejects it.
- **Counterfactual verification (non-mutating, in-memory only)**: Replacing only the spider portrait's `visibility` with `dialogue` in memory passes `validate_presentation(..., require_complete=True)` on all four failing runs (`run-01`, `run-02`, `run-04`, `run-05`), confirming zero additional presentation-binding errors (including `run-04`/`run-05`'s 11-asset declarations).

### 2. All seven v12 public preflight fixes adopted 5/5
Every run (`run-01`..`run-05`) cleanly satisfied all seven targeted v12 clarifications:
1. Split `attempt_repair` (both banks) and `survey_detour` (both endpoints) on `fact.bmb.safe_access == false` (with `claim_reward`) vs `true` (without `claim_reward`).
2. Matched every room `map_layer` (`herbarium`/`cistern` `interior`; all 6 outdoor rooms including `loc.bmb.annex` `exterior`) with its `background` asset `visibility` (`revealed_interior` vs `exterior`).
3. Guarded `survey_detour` with `facts(fact.bmb.east_plan, 0..0)` and cabinet `damage_authored_object` with `container_open(container.bmb.herbarium_cabinet, false)`.
4. Preserved additive `bmb.<loc>.neutral` base descriptions on `glasshouse`, `court`, and `annex` plus both `bmb.fork.unrepaired` and `bmb.fork.repaired` ambient scenes at `loc.bmb.glasshouse`.
5. Declared distinct `peaceful` and `combat` variants (`900 XP / 0 gp`) on `reward.bmb.annex` mapped through `encounter.bmb.annex.resolution_reward_variants`.
6. Kept both Root Court guardians (`actor.bmb.court_tree_1`, `_2`) talkable with peaceful agreement unlocked when ready, and left ordinary Herbarium attack un-gated by carried light.
7. Kept `document.bmb.sample_record` readable while `available` at Cistern (lit + witness) as well as when `carried`, bound all three document-open actions via `navigation: {kind: document}`, and declared zero no-op actions.

---

## Per-run semantic assessment

### `run-01` (REJECT — `presentation_portrait_visibility`)
1. **Blocking**: `asset.bmb.portrait.spider` uses `visibility: revealed_interior` -> fails `validate_presentation(..., require_complete=True)` with `presentation_portrait_visibility`.
2. **Non-blocking observations**:
   - `extends` declares only `blackmarsh_undercastle@3` (relying on transitive `site.bm.castle` ownership from `blackmarsh_opening@1`; composes cleanly).
   - `scene.bmb.court.tree1_ready` / `tree2_ready` continue displaying `bmb.court.requirements.1/.2` when both prerequisites are met (alongside the now-unlocked `action.bmb.court.agree_1/.2` action).
   - `combat_resolved` callbacks emit `bmb.*.combat_resolved` / `bmb.*.resolved` in `messages` while ambient room scenes also project the same paragraph on return to exploration.
   - `action.bmb.supply.rope` attaches to an explore-mode `scene.bmb.gate.supply_rope` (`requires: always`) at `loc.bmu.gate` (same pattern as all five v11/v12 runs; exposes the rope purchase button on Castle Gate before talking to Ilvaren).
   - All core/annex quests, routes, clocks, creatures, geometry, cabinet/cache/span/web mechanics, documents, and reward math match the contracts.

### `run-02` (REJECT — `presentation_portrait_visibility`)
1. **Blocking**: `asset.bmb.portrait_giant_spider` uses `visibility: revealed_interior` -> fails `validate_presentation(..., require_complete=True)` with `presentation_portrait_visibility`.
2. **Non-blocking observations**:
   - `document.bmb.ledger` and `document.bmb.sample_record` place `visual_witness: true` outside the `any(available+light, carried)` disjunction, so reading a carried document also requires a living visual witness (works normally in bright Castle Gate and lit rooms; suppresses reading carried notes in unlit darkness).
   - Cleanest Court/Ilvaren dialogue separation: `scene.bmb.court_tree_1_ready` / `court_tree_2_ready` use `paragraphs: []` so stale requirement lines are not repeated once prerequisites are satisfied.
   - `combat_resolved` callbacks emit `bmb.*.combat_resolved` / `bmb.*.resolved` in `messages` alongside matching ambient room scenes.
   - `action.bmb.gate_buy_rope` attaches to `scene.bmb.gate_supply_rope` (`requires: always`) at `loc.bmu.gate`.
   - `extends` explicitly pins both `blackmarsh_opening@1` (`site.bm.castle`) and `blackmarsh_undercastle@3`.

### `run-03` (PASS — cleanest; only run passing `validate_presentation`)
1. **Zero blocking defects identified** across strict Candidate8 CLI, 3-package composition, 14/14 public preflight audit, `validate_presentation(..., require_complete=True)` (uses `visibility: dialogue` on `asset.bmb.portrait.giant_spider`), and full semantic inspection.
2. **Non-blocking observations**:
   - `extends` declares only `blackmarsh_undercastle@3` (transitive `site.bm.castle` ownership from `blackmarsh_opening@1`; composes cleanly).
   - Single `scene.bmb.court_tree_1_unresolved` / `court_tree_2_unresolved` scenes keep both Court guardians talkable before and after prerequisites are met, unlocking `action.bmb.court.agree_1/.2` once ready while still showing `bmb.court.requirements.1/.2` until agreed.
   - `combat_resolved` callbacks emit `bmb.*.combat_resolved` / `bmb.*.resolved` in `messages` alongside matching ambient room scenes, and reuse `bmb.choice.*.attack` as internal non-player `label` refs (never shown to players because `trigger: combat_resolved`).
   - `action.bmb.buy_rope` attaches to `scene.bmb.gate_supply` (`requires: always`) at `loc.bmu.gate`.
   - `action.bmb.herbarium.inspect_cabinet` relies on `once: true` (plus native `inspect_cache` preflight) rather than an explicit `cache_revealed: false` guard; functionally sound because the action succeeds once opened and disappears permanently.

### `run-04` (REJECT — `presentation_portrait_visibility` AND critical `on_talk` lockout bug)
1. **Blocking #1**: `asset.bmb.portrait_giant_spider` uses `visibility: revealed_interior` -> fails `validate_presentation(..., require_complete=True)` with `presentation_portrait_visibility`.
2. **Blocking #2 (critical runtime dialogue lockout)**:
   - `scene.bmb.gate_offer` has `requires: quest_status(quest.bmb.survey, ['unavailable', 'offered'])` AND `on_talk: [transition_quest(quest.bmb.survey, from_states=['unavailable'], to_state='offered'), reveal_location('loc.bmb.apron')]`.
   - `scene.bmb.gate_annex_offer` has the identical bug on `quest.bmb.annex` (`states: ['unavailable', 'offered']` with `on_talk` transitioning from `['unavailable']` to `'offered'`).
   - In `engine-backend/adventure/district.py:873-882`, `talk()` collects `scene.on_talk` from every matching scene and preflights all effects on every dialogue entry. Therefore, after the first talk transitions the quest to `'offered'`, **any second talk to Warden Ilvaren Sael (after refusing the survey, deferring the annex, or simply leaving dialogue without accepting) aborts with `IntentError("invalid_quest_transition")`**, permanently locking out Ilvaren.
3. **Non-blocking observations**:
   - Declares 11 asset requests, adding own `background` requests for `loc.bmb.fork` and `loc.bmb.east_walk` (both `visibility: exterior`, compatible with presentation mapping once duplicate `supplemental_assets` are omitted).
   - Cleanest `combat_resolved` callbacks (`messages: []`, avoiding duplicate room narration) and cleanly separates `court_tree_1_ready` / `court_tree_2_ready` (`paragraphs: []`).
   - Uses `speaker: None` on dismiss actions (`action.bmb.gate_leave`, `glasshouse_leave`, `court_leave`, `annex_leave`) attached exclusively inside speaker-scoped dialogue scenes.

### `run-05` (REJECT — `presentation_portrait_visibility`)
1. **Blocking**: `asset.bmb.portrait.giant_spider` uses `visibility: revealed_interior` -> fails `validate_presentation(..., require_complete=True)` with `presentation_portrait_visibility`.
2. **Non-blocking observations**:
   - Declares 11 asset requests (adding own `background` requests for `loc.bmb.fork` and `loc.bmb.east_walk`, both `visibility: exterior`).
   - `extends` declares only `blackmarsh_undercastle@3`.
   - Omits a standing `quest.bmb.annex == 'active'` dialogue scene for Ilvaren before annex repair completes (`bmb.annex.accepted` is emitted as a message when accepting, and `scene.bmb.gate_annex_report` unlocks once repaired).
   - Attaches ordinary `act.bmb.*.attack` inside unresolved tree dialogue scenes as well as explore scenes (zero-time confirmed attacks).
   - `combat_resolved` callbacks emit `bmb.*.combat_resolved` / `bmb.*.resolved` in `messages` and reuse `bmb.choice.*.attack` as internal non-player `label` refs.
   - `act.bmb.gate.buy_rope` attaches to `scene.bmb.gate_supply` (`requires: always`) at `loc.bmu.gate`.

---

## Validator contract note

In `HEAD` `211c6536811501c530cc02384ac11bc43a574704` (tree `552bcb492ab02da67ad06a28f8bd404eb5ce6e28`), `validator-contract.json` pins all 34 executable files (32 unchanged from BM33 plus current `engine-backend/adventure/loader.py` and `engine-backend/adventure/botanical_scene_declarations.py`) and all 3 dependency `package_pins`. `check-freeze` passed on both `generation-inputs.json` and `validator-contract.json` with exit 0.

## Exact agreement families verified across all 5 initials

- All 44 ordered `sources` triples (including `botanical_v12/packet/AUTHORING_PREFLIGHT.md`) and binary SRD PDF identity match `generation-inputs.json`.
- Package identity (`blackmarsh_botanical@1`, `schema_version: 8`, `authored-district-v8`, `party_size: 4`, `entry_level: 4`), text catalog + 3 supplements, and read-only imports (`loc.bmu.gate`, `actor.bmu.ilvaren`) match.
- All 8 own locations, 10 bidirectional routes with exact round costs (and zero overbroad `retained_web` or annex over-gating), 5 quests with nonempty `required_success` and exact state vocabularies, 7 facts, 4 campaign facts, 8 flags, 3 items, 3 reliable item sources, 3 documents, 1 container, 1 cache, 1 authored object, 1 authored span, 1 personal supply, 8 SRD-faithful actors facing `S` with `second_language: elvish` on all 6 Awakened Trees, 4 encounters with exact Herbarium 15×15 gallery geometry (`blocked=9`, `surfaces=216`, `ceiling_feet=20`) and three 21×21 tree arenas, measured arrival `(6,12)` and cabinet placement `(5,10)`, and all core/optional reward amounts (15,000 XP / 360 gp core; 900 XP / 40 gp annex with distinct `peaceful`/`combat` variants) match across all 5 initials.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
