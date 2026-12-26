<!--
Independent Read-Only Semantic Review Provenance:
- Reviewer subagent conversationId: 4f219c1f-386c-41ed-b5c8-49d28fb23949 (type: botanical_v12_independent_reviewer, EnableWriteTools=false, EnableMCPTools=false, EnableSubagentTools=false)
- Dispatched strictly AFTER sealing primary-review-notes.md (SHA-256: 36aae6a2ae4ab4e846fc1ce5ff4b4fec175dc9edfbeeeaa85cbd940b97b9a2a9)
- Transcript access audit: tool_calls={"read_file": 176, "send_message": 1}, total_path_accesses=176, unique_paths=44, forbidden_accesses=0
-->

# Botanical Dwellings v12 — Independent Read-Only Semantic Review Report

## 1. Executive Verdicts

### Overall Gate Verdict: **REJECT**

Under the withheld generation gate ([botanical-expectations-v2.json](file:///C:/Users/big10/projects/tactical-engine/tmp/bm-support-default-v10/docs/adventures/blackmarsh/botanical-expectations-v2.json#L635-L636) and [authoring-guide-candidate-v8-botanical-v8.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v8.md#L171-L176)), **all 5 of 5** fresh independent raw initial outputs from the frozen v12 packet must pass every structural, semantic, reference, composition, source, and presentation check.

In this 5-run batch (`procedure-v12`, `run-01` through `run-05`):
- **1 of 5 runs passes** (`run-03`).
- **4 of 5 runs fail** (`run-01`, `run-02`, `run-04`, `run-05`) with concrete, consumer-verified blocking defects.

### Per-Run Verdict Summary

| Run | Verdict | Blocking Defects | Notable Non-Blocking Observations |
| --- | --- | --- | --- |
| **`run-01`** | **REJECT** | 1. Giant Spider portrait declares `visibility: revealed_interior` instead of `dialogue` → fails `validate_presentation` (`presentation_portrait_visibility`). | Dark Herbarium resolved scenes omit light/witness; plural `any(actor_visible)` on Court/Annex unresolved; `court_tree_*_ready` reuses `requirements` text; `carried` document branch omits `visual_witness`. |
| **`run-02`** | **REJECT** | 1. Giant Spider portrait declares `visibility: revealed_interior` instead of `dialogue` → fails `validate_presentation` (`presentation_portrait_visibility`). | Hardcoded static `confirmation` on `action.bmb.cabinet_attack` persists after spider resolution; dark Herbarium resolved scenes omit light/witness. |
| **`run-03`** | **PASS** | **None confirmed.** Passes every checked gameplay, dialogue, state-machine, geometry, reward, additive-narration, and presentation-visibility contract (sole run with `visibility: dialogue` on the Giant Spider portrait). | Non-frozen asset IDs differ from existing `blackmarsh_botanical.presentation.json` (expected for fresh raw candidates, requires updated bindings); combined `court_tree_*_unresolved` scene keeps `requirements` prompt when ready; `any(actor_visible)` on Court/Annex unresolved; `carried` document branch omits `visual_witness`. |
| **`run-04`** | **REJECT** | 1. **Catastrophic `on_talk` re-talk crash** on **both** `scene.bmb.gate_offer` and `scene.bmb.gate_annex_offer`: `requires` matches `[unavailable, offered]` while `on_talk` transitions `from_states: [unavailable]` → `IntentError("quest_transition_rejected")` on every re-talk after refuse/defer/dismiss.<br>2. Giant Spider portrait declares `visibility: revealed_interior` instead of `dialogue` → fails `validate_presentation` (`presentation_portrait_visibility`). | 11 assets include `loc.bmb.fork` & `loc.bmb.east_walk` backgrounds (collides with `supplemental_assets` in frozen presentation fixture); hardcoded static `confirmation` on `action.bmb.cabinet_attack`; four shared `*_leave` actions declare `speaker: null` inside speaker scenes; `once: true` on `combat_resolved` callbacks; `herbarium_work` / `cistern_work` expose carried document nav in dark rooms. |
| **`run-05`** | **REJECT** | 1. Giant Spider portrait declares `visibility: revealed_interior` instead of `dialogue` → fails `validate_presentation` (`presentation_portrait_visibility`).<br>2. `loc.bmb.apron.rest.requires` adds cross-room `retained_web(encounter.bmb.herbarium, false)`, which evaluates `web.location == state.location` (`loc.bmb.apron`) at runtime and is vacuously `True` (broken guard; also high risk of static `Rest.requires` scope rejection). | 11 assets include `loc.bmb.fork` & `loc.bmb.east_walk` backgrounds (collides with frozen presentation fixture); hardcoded static `confirmation` on `act.bmb.herbarium.attack_cabinet`; dark Herbarium resolved scenes omit light/witness; `speaker: null` leave & attack actions listed inside speaker scenes; no Ilvaren annex-active reminder scene before annex intervention completes. |

---

## 2. Cross-Run Defects & Shared Patterns

### Pattern A (Blocking in 4/5 runs: `run-01`, `run-02`, `run-04`, `run-05`) — Giant Spider Portrait Visibility Violation
- **Consumer contract:** [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L241-L244):
  ```python
  if request.role == 'portrait':
      require(request.visibility == 'dialogue', 'presentation_portrait_visibility')
      require(bool(request.subjects) and set(request.subjects) <= actors,
              'presentation_portrait_subject')
  ```
- **Failure across batch:** `run-01`, `run-02`, `run-04`, and `run-05` all set `visibility: revealed_interior` on their Giant Spider portrait (`role: portrait`, `subjects: [actor.bmb.spider_1, actor.bmb.spider_2]`), apparently reasoning from the spiders' interior room (`loc.bmb.herbarium`, `map_layer: interior`) and non-speaking role. Only `run-03` (`visibility: dialogue`) satisfies `validate_presentation`.
- **Packet root cause:** [AUTHORING_PREFLIGHT.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md#L79-L93) explicitly detailed the `background` visibility vs `map_layer` rule (`exterior` vs `revealed_interior`) but did not state `district_presentation.py:242`'s invariant that **every** `role: portrait` request must declare `visibility: dialogue`.

### Pattern B (Behavioral defect / static-check risk in 3/5 runs: `run-02`, `run-04`, `run-05`) — Static `confirmation` on `damage_authored_object`
- **Consumer contract:** [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L1206-L1213):
  ```python
  operation = getattr(action.resolution, 'operation', None)
  if isinstance(operation, c6.DamageAuthoredObject):
      obj = self.authored_objects[operation.object]
      force = self.containers[obj.container].force
      if (state.encounters[obj.noise_encounter] == 'unresolved' and force and force.noise
              and force.noise.encounter == obj.noise_encounter):
          warning = force.noise.warning
  confirmation = warning or action.confirmation
  ```
- **Authoring guide precedent:** [authoring-guide-v6.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-v6.md#L120-L122) explicitly instructs: *"Do not put a static confirmation on forcing a container with noise; the engine previews the noise."*
- **Batch split:**
  - `run-01` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L3641-L3674)) and `run-03` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L3462-L3475)) leave `confirmation: null`, so the spider-alert warning displays **only** while `encounter.bmb.herbarium == 'unresolved'`.
  - `run-02` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L4862-L4876)), `run-04` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L3613-L3645)), and `run-05` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L4794-L4825)) hardcode `confirmation: {text_id: bmb.confirmation.cabinet.noise}`, causing a false spider-alert confirmation prompt even **after** the spiders are peacefully resolved or slain. (See Open Question #3 regarding whether static v8 validation rejects this on `DamageAuthoredObject`.)

### Pattern C (3/5 runs: `run-01`, `run-02`, `run-05`) — Dark Herbarium Resolved Narration Unlit Leakage
- `run-03` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5810-L5869)) and `run-04` properly gate their Herbarium `peaceful` and `combat_resolved` ambient scenes on `carried_light(minimum_rounds: 1, active: true)` + `visual_witness: true`.
- `run-01` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L5875-L5918)), `run-02` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L7342-L7385)), and `run-05` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7105-L7148)) omit light/visual witness on those two scenes, so an unlit return to a resolved Herbarium displays `bmb.herbarium.peaceful` / `bmb.herbarium.combat_resolved` alongside the dark fallback `bmb.herbarium.dark`. Non-blocking, but degrades dark-room fidelity.

### Pattern D (2/5 runs: `run-04`, `run-05`) — 11 Declared Assets vs 9-Asset Presentation Fixture
- The installed fixture [blackmarsh_botanical.presentation.json](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json#L4-L73) binds 9 candidate asset requests (`site_map`, 6 room backgrounds omitting `fork`/`east_walk`, 2 portraits) and supplies `art.bmb.fork` and `art.bmb.east_walk` via `supplemental_assets`.
- `run-01`, `run-02`, and `run-03` match the 9-asset structure (differing only in non-frozen asset ID naming conventions).
- `run-04` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L231-L243), [L296-L308](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L296-L308)) and `run-05` ([candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L231-L243), [L296-L308](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L296-L308)) declare 11 assets, adding single-room backgrounds for `loc.bmb.fork` and `loc.bmb.east_walk`. Under [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L245-L257), binding the unmodified fixture alongside those candidates fails with `presentation_ambiguous_scene_asset` (if `supplemental_assets` remain) or `presentation_missing_assets` (if `require_complete=True` and the 2 new request IDs are unbound). This is a non-blocking fixture-adaptation divergence (a candidate-matched presentation file can simply drop `supplemental_assets` and bind all 11 declared IDs).

### Pattern E (2/5 runs: `run-04`, `run-05`) — `speaker: null` Actions Attached Inside Speaker Scenes
- `run-01`, `run-02`, and `run-03` declare 76 actions with dedicated per-speaker dismiss actions (`speaker: <actor_id>`).
- `run-04` (73 actions) defines 4 shared `*_leave` dismiss actions with `speaker: null` (`action.bmb.gate_leave`, `glasshouse_leave`, `court_leave`, `annex_leave`) referenced inside speaker scenes.
- `run-05` (73 actions) defines 3 shared tree `leave_dialogue` actions with `speaker: null`, and additionally attaches its `speaker: null` ordinary attacks (`act.bmb.glasshouse.attack`, `court.attack`, `annex.attack`) to **both** ambient room scenes and speaker scenes.
- At runtime, [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L1184-L1203) evaluates ambient scenes and matching speaker scenes together and deduplicates `action_ids`, while [district_v8_operations.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_v8_operations.py#L130-L133) only checks alive-speaker availability when `action.speaker is not None`. Classified as non-blocking pending static-validator confirmation (see Open Question #2).

### Pattern F (All 5 runs) — v12 Preflight Fixes Landed Cleanly
Every single run in v12 cleanly satisfied all major v12 preflight repairs:
- Distinct `reward.bmb.annex` variants (`peaceful` 900/0 and `combat` 900/0) with `resolution_reward_variants: {peaceful: peaceful, combat: combat}`.
- Split `first`/`post` Safe Access actions on `fact.bmb.safe_access` at all 4 endpoints (`fork`/`glasshouse` repair + `fork`/`east_walk` detour) with `facts([fact.bmb.east_plan], 0, 0)` on all `survey_detour` actions.
- `container_open(container.bmb.herbarium_cabinet, false)` on cabinet `damage_authored_object`.
- Un-gated running/standing `scout_span` at both `loc.bmb.fork` and `loc.bmb.glasshouse` (no broken-span phase guard).
- Unconditional neutral base descriptions (`variants: []`) on `glasshouse`, `court`, `annex`, plus both far-bank span scenes (`bmb.fork.unrepaired` & `bmb.fork.repaired`) at `loc.bmb.glasshouse`.
- `loc.bmb.annex` declared `map_layer: exterior` + `visibility: exterior` background + `initially_known: false` + `reveal_location` on offer + `fact.bmb.annex_admitted` route guard (no over-gating on victory/active quest).
- Both Court guardians (`court_tree_1`, `court_tree_2`) remain talkable when prerequisites are met, exposing peaceful agreement.
- Un-gated dark Herbarium ordinary attack (`start_encounter` without light/visual witness) and no overbroad `retained_web` gate on `route.bmb.fork_herbarium`.
- `document.bmb.sample_record` readable both `available` at Cistern (after `flag.bmb.samples_documented == true` with light/witness) and `carried`.
- Zero empty no-op fixed actions (except timed `glasshouse` inspection read via `action_completed`).

---

## 3. Detailed Per-Run Findings

### `run-01` — **REJECT**

- Candidate: [run-01/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml) (7,029 lines, 76 actions)
- Report: [run-01/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/generation-report.md)

#### Blocking Defects
1. **Portrait visibility violation (`presentation_portrait_visibility`):**
   - [run-01/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L217-L227) declares `asset.bmb.portrait.spider` with `role: portrait`, `subjects: [actor.bmb.spider_1, actor.bmb.spider_2]`, and `visibility: revealed_interior`.
   - [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L241-L242) unconditionally enforces `require(request.visibility == 'dialogue', 'presentation_portrait_visibility')` for all `role == 'portrait'` requests. Presentation validation fails unconditionally.

#### Non-Blocking Observations
1. **Unlit resolved Herbarium narration:** `scene.bmb.herbarium.peaceful` ([L5875-L5896](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L5875-L5896)) and `scene.bmb.herbarium.combat_resolved` ([L5897-L5918](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L5897-L5918)) omit `carried_light` and `visual_witness: true`, allowing resolved room descriptions to render alongside `bmb.herbarium.dark` in darkness.
2. **Plural guardian prose guarded by `any(actor_visible)`:** `scene.bmb.court.unresolved` ([L6417-L6449](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L6417-L6449)) and `scene.bmb.annex.unresolved` ([L6760-L6792](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L6760-L6792)) check `any(actor_visible)` rather than `all(actor_visible)` even though the prose describes plural guardians (partial-slaying edge case; see `BOTANICAL_AUTHORING_V7.md`).
3. **Court ready scenes reuse requirements text:** `scene.bmb.court.tree1_ready` and `scene.bmb.court.tree2_ready` display `bmb.court.requirements.1` / `.2` after both `fact.bmb.research_method` and `flag.bmb.samples_documented == true` are already satisfied (functional because peaceful agree actions are exposed, though `paragraphs: []` avoids repeating unmet-requirement prose).
4. **Carried document `visual_witness` omission:** `document.bmb.ledger` ([L1356-L1363](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L1356-L1363)) and `document.bmb.sample_record` ([L1405-L1415](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L1405-L1415)) omit `visual_witness: true` on their `carried` branch (note that `study_document` still enforces `visual=True` and carried light natively in [district_document_study.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_document_study.py#L43-L54)).
5. **Ilvaren post-completion availability:** `scene.bmb.gate.deliveries` ([L5610-L5632](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L5610-L5632)) matches whenever `fact.bmb.admitted == true` with `paragraphs: []` + `action.bmb.gate.leave_dialogue`, keeping Ilvaren talkable after all quests finish (harmless).
6. **Strengths verified:** `action.bmb.cabinet.attack` ([L3641-L3674](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L3641-L3674)) cleanly leaves `confirmation: null`; `on_talk` offer scenes ([L5536-L5587](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L5536-L5587), [L5633-L5699](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml#L5633-L5699)) cleanly split `unavailable` vs `offered`; 9-asset structure aligns with fixture roles.

---

### `run-02` — **REJECT**

- Candidate: [run-02/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml) (8,688 lines, 76 actions)
- Report: [run-02/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/generation-report.md)

#### Blocking Defects
1. **Portrait visibility violation (`presentation_portrait_visibility`):**
   - [run-02/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L294-L304) declares `asset.bmb.portrait_giant_spider` with `role: portrait`, `subjects: [actor.bmb.spider_1, actor.bmb.spider_2]`, and `visibility: revealed_interior`.
   - Fails [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L241-L242) (`presentation_portrait_visibility`).

#### Non-Blocking Observations
1. **Hardcoded static confirmation on cabinet attack:** `action.bmb.cabinet_attack` ([L4862-L4876](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L4862-L4876)) sets `confirmation: {text_id: bmb.confirmation.cabinet.noise}`. Per [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L1207-L1213) (`confirmation = warning or action.confirmation`), this forces a spider-alert confirmation prompt even after `encounter.bmb.herbarium` is resolved (contrast `authoring-guide-v6.md:120-122`; verify whether static validator rejects this).
2. **Unlit resolved Herbarium narration:** `scene.bmb.herbarium_peaceful` ([L7342-L7363](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L7342-L7363)) and `scene.bmb.herbarium_combat_resolved` ([L7364-L7385](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L7364-L7385)) omit `carried_light` and `visual_witness: true`.
3. **Strengths verified:** Otherwise one of the strongest drafts in the batch — explicitly imports `blackmarsh_opening@1` (`site.bm.castle`) alongside `blackmarsh_undercastle@3`, checks `visual_witness: true` on `carried` documents, uses `all(actor_visible)` on Court/Annex unresolved scenes, uses `paragraphs: []` on `court_tree_*_ready`, splits both `on_talk` offers cleanly ([L6925-L6969](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml#L6925-L6969)), and matches the 9-asset structure.

---

### `run-03` — **PASS**

- Candidate: [run-03/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml) (6,732 lines, 76 actions)
- Report: [run-03/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/generation-report.md)

#### Blocking Defects
- **None found.** `run-03` is the **only** candidate in the batch to satisfy every checked semantic, operational, dialogue, additive-narration, geometry, reward, and presentation-visibility invariant:
  - **All 9 asset requests pass `validate_presentation` visibility & subject rules:** `asset.bmb.portrait.giant_spider` ([L1555-L1565](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L1555-L1565)) declares `visibility: dialogue`; `asset.bmb.bg.annex` ([L1527-L1539](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L1527-L1539)) declares `visibility: exterior`; interior rooms (`herbarium`, `cistern`) declare `revealed_interior`; exterior rooms (`apron`, `glasshouse`, `court`, `annex`) declare `exterior`; `fork`/`east_walk` are left to supplemental presentation bindings.
  - **Clean `on_talk` offer splits:** `scene.bmb.ilvaren_first_offer` ([L5349-L5377](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5349-L5377)) vs `scene.bmb.ilvaren_offered` ([L5378-L5399](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5378-L5399)), and `scene.bmb.ilvaren_annex_first_offer` ([L5442-L5477](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5442-L5477)) vs `scene.bmb.ilvaren_annex_offered` ([L5478-L5507](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5478-L5507)), disclosing `loc.bmb.apron` and `loc.bmb.annex` on offer and re-talking cleanly after refuse/defer/dismiss.
  - **Clean dynamic cabinet noise confirmation:** `action.bmb.herbarium.damage_cabinet` ([L3462-L3512](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L3462-L3512)) sets `confirmation: null` so [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L1207-L1213) surfaces `bmb.confirmation.cabinet.noise` only while spiders are unresolved.
  - **Clean dark Herbarium gating:** `scene.bmb.herbarium_peaceful` ([L5810-L5839](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5810-L5839)) and `scene.bmb.herbarium_combat_resolved` ([L5840-L5869](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5840-L5869)) require both `carried_light(minimum_rounds: 1, active: true)` and `visual_witness: true`, while ordinary spider combat start remains un-gated in darkness.
  - **Clean per-speaker dismiss actions:** All 7 dismiss actions bind `speaker` to their exact NPC (`actor.bmu.ilvaren` and each of the 6 tree actors).

#### Non-Blocking Observations
1. **Non-frozen asset request IDs vs existing fixture:** Asset IDs (`asset.bmb.bg.*`, `asset.bmb.portrait.awakened_tree`, `asset.bmb.portrait.giant_spider`) differ from the existing fixture's `asset.bmb.background.*`, `asset.bmb.portrait.tree`, `asset.bmb.portrait.spider` (only `asset.bmb.site_map` matches verbatim). Asset IDs are not frozen in `BOTANICAL_CONTRACTS.md`, so adapting `blackmarsh_botanical.presentation.json` request keys for an accepted candidate is standard.
2. **Combined Court guardian unresolved scene:** `scene.bmb.court_tree_1_unresolved` ([L6347-L6377](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L6347-L6377)) and `scene.bmb.court_tree_2_unresolved` ([L6405-L6435](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L6405-L6435)) keep both before-ready and ready states in one scene displaying `bmb.court.requirements.1` / `.2` even once prerequisites are satisfied. Both guardians remain talkable and expose `action.bmb.court.agree_1` / `agree_2` once ready, fully satisfying the preflight consistency requirement.
3. **Plural guardian prose with `any(actor_visible)`:** `scene.bmb.glasshouse_unresolved` ([L5927-L5958](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5927-L5958)), `scene.bmb.court_unresolved` ([L6224-L6256](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L6224-L6256)), and `scene.bmb.annex_unresolved` ([L6463-L6495](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L6463-L6495)) use `any(actor_visible)` (partial-slaying prose nuance).
4. **Carried document `visual_witness` omission:** `document.bmb.ledger` ([L971-L978](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L971-L978)) and `document.bmb.sample_record` ([L1020-L1027](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L1020-L1027)) omit `visual_witness: true` on their `carried` branch. Their in-room open actions (`action.bmb.herbarium.open_ledger` [L3240-L3279](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L3240-L3279), `action.bmb.cistern.open_sample_record` [L4330-L4371](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L4330-L4371)) are hosted inside lit+witnessed ambient scenes (`scene.bmb.cistern_lit_actions` [L6196-L6223](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L6196-L6223)), and `study_document` enforces `visual=True` and light natively.
5. **Timed inspection with empty result:** `action.bmb.glasshouse.inspect` ([L3732-L3769](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L3732-L3769)) has `duration_rounds: 10`, `once: true`, `effects: []`, `messages: []`, and is read by `action_completed` on `agree_1`/`agree_2` — explicitly permitted by [AUTHORING_PREFLIGHT.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md#L117-L120). Similarly, `action.bmb.inspect_court_controls` ([L4517-L4560](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L4517-L4560)) sets `messages: []` while transitioning `quest.bmb.safety` to `active` (avoiding inline duplication of `document.bmb.boundary`, per `authoring-guide-v4.md`).
6. **Persistent Ilvaren independent-accounts scene:** `scene.bmb.ilvaren_independent_accounts` ([L5422-L5441](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5422-L5441)) remains matched whenever admitted (exposing `leave_ilvaren` even after all accounts settle; harmless). `scene.bmb.ilvaren_annex_active` ([L5508-L5532](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L5508-L5532)) reuses `bmb.annex.accepted` as reminder prose. `flag.bmb.offer_refused` is write-only via `action.bmb.refuse_survey` ([L1997-L2029](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml#L1997-L2029)), matching `BOTANICAL.md` (acknowledgment flag only).

---

### `run-04` — **REJECT**

- Candidate: [run-04/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml) (6,943 lines, 73 actions)
- Report: [run-04/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/generation-report.md)

#### Blocking Defects
1. **Catastrophic `on_talk` re-talk crash on BOTH Survey Offer and Annex Offer (`IntentError("quest_transition_rejected")`):**
   - **Consumer behavior:** [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L873-L882) selects all scenes matching `scene.requires` on the pre-talk snapshot, collects every `scene.on_talk` effect into a single `Result`, and runs `self._preflight(result, state)`. [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L583-L586) raises `IntentError("quest_transition_rejected")` if `state.quests[e.quest] not in e.from_states`.
   - **Survey offer lockout:** `scene.bmb.gate_offer` ([L5435-L5467](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L5435-L5467)) sets `requires: quest_status(quest.bmb.survey, [unavailable, offered])` AND `on_talk: [transition_quest(quest.bmb.survey, from_states: [unavailable], to_state: offered), reveal_location(loc.bmb.apron)]`. On first talk, `quest.bmb.survey` becomes `offered`. If the player chooses `action.bmb.survey_refuse` or dismisses dialogue (`action.bmb.gate_leave`), the quest remains `offered`; **every subsequent `talk("actor.bmu.ilvaren")` matches `scene.bmb.gate_offer` again and immediately crashes with `IntentError("quest_transition_rejected")`**, permanently locking the party out of accepting the survey!
   - **Annex offer lockout:** `scene.bmb.gate_annex_offer` ([L5551-L5594](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L5551-L5594)) commits the identical defect (`requires` matches `quest.bmb.annex` in `[unavailable, offered]`, `on_talk` transitions `from_states: [unavailable]` to `offered`). Choosing `action.bmb.annex_defer` or dismissing dialogue permanently crashes all future talks with Ilvaren via `IntentError("quest_transition_rejected")`.
2. **Portrait visibility violation (`presentation_portrait_visibility`):**
   - [run-04/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L337-L347) declares `asset.bmb.portrait_giant_spider` with `role: portrait` and `visibility: revealed_interior` instead of `dialogue`, failing [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L241-L242).

#### Non-Blocking Observations
1. **11 declared assets collide with frozen presentation fixture:** Declares `asset.bmb.bg_fork` ([L231-L243](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L231-L243)) and `asset.bmb.bg_east_walk` ([L296-L308](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L296-L308)), colliding with `supplemental_assets` (`art.bmb.fork`, `art.bmb.east_walk`) in [blackmarsh_botanical.presentation.json](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json#L56-L73) under [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L245-L257).
2. **Hardcoded static confirmation on cabinet attack:** `action.bmb.cabinet_attack` ([L3613-L3645](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L3613-L3645)) hardcodes `confirmation: {text_id: bmb.confirmation.cabinet.noise}` (persists after spiders are resolved).
3. **Shared `speaker: null` dismiss actions:** `action.bmb.gate_leave` ([L2709-L2735](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L2709-L2735)), `action.bmb.glasshouse_leave` ([L4386-L4409](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L4386-L4409)), `action.bmb.court_leave`, and `action.bmb.annex_leave` all set `speaker: null` while attached exclusively to speaker scenes (verify static validator behavior; also bypasses alive-speaker `_guard` in `district_v8_operations.py:130-133` on direct API invocation).
4. **Carried document open actions exposed in unlit rooms:** `scene.bmb.herbarium_work` and `scene.bmb.cistern_work` require only `fact.bmb.admitted == true`, and `document.bmb.ledger` / `document.bmb.sample_record` omit `visual_witness: true` on `carried`, so the in-room open-document nav choice remains visible while `carried` in dark Herbarium/Cistern (minor).
5. **`once: true` on `combat_resolved` callbacks and peaceful agree actions:** All four `combat_resolved` callbacks and six `*_agree_1/2` actions set `once: true` (verify whether static validator allows `once: true` on `trigger: combat_resolved` callbacks; runtime adds callback IDs to `used_actions` on resolution).
6. **Loose `scene.bmb.gate_settled_independent` safety check:** [L5531-L5540](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml#L5531-L5540) checks `fact.bmb.experiment_isolated == true` without repeating the three ordered control flags (harmless since `action.bmb.safety_report` enforces all three flags).

---

### `run-05` — **REJECT**

- Candidate: [run-05/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml) (8,204 lines, 73 actions)
- Report: [run-05/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/generation-report.md)

#### Blocking Defects
1. **Portrait visibility violation (`presentation_portrait_visibility`):**
   - [run-05/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L207-L217) declares `asset.bmb.portrait.giant_spider` with `role: portrait`, `subjects: [actor.bmb.spider_1, actor.bmb.spider_2]`, and `visibility: revealed_interior` instead of `dialogue`.
   - Fails [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py#L241-L242) (`presentation_portrait_visibility`).
2. **Broken cross-room `retained_web` guard on `loc.bmb.apron.rest.requires`:**
   - [run-05/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L346-L358) declares:
     ```yaml
     rest:
       profile: existing_srd52_hub_rest
       short_rest: true
       long_rest_gp: null
       requires:
         op: all
         conditions:
           - op: campaign_fact
             fact: fact.bmb.admitted
             value: true
           - op: retained_web
             encounter: encounter.bmb.herbarium
             value: false
     ```
   - **Consumer proof of bug:** [district_v8_operations.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_v8_operations.py#L47-L49) evaluates `RetainedWeb` as:
     ```python
     any(web.encounter == value.encounter and web.location == state.location and web.hp > 0
         for web in state.monster_webs.values()) == value.value
     ```
     Because resting at `loc.bmb.apron` always evaluates with `state.location == 'loc.bmb.apron'`, whereas Herbarium spider webs always have `web.location == 'loc.bmb.herbarium'`, this predicate is **vacuously `True` in every reachable state** — it can never detect a Herbarium web (the actual living-binding rest refusal is enforced by the engine rest consumer, per [botanical-expectations-v2.json](file:///C:/Users/big10/projects/tactical-engine/tmp/bm-support-default-v10/docs/adventures/blackmarsh/botanical-expectations-v2.json#L630)). In addition, under [authoring-guide-v6.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-v6.md#L173-L176), `rest.requires` carries restricted predicate-scope checks (see Open Question #1: static v8 validation may also directly reject `retained_web` inside `Rest.requires`).

#### Non-Blocking Observations
1. **11 declared assets collide with frozen presentation fixture:** Declares `asset.bmb.bg.fork` ([L231-L243](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L231-L243)) and `asset.bmb.bg.east_walk` ([L296-L308](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L296-L308)), colliding with `supplemental_assets` in [blackmarsh_botanical.presentation.json](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json#L56-L73).
2. **Hardcoded static confirmation on cabinet attack:** `act.bmb.herbarium.attack_cabinet` ([L4794-L4825](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L4794-L4825)) hardcodes `confirmation: {text_id: bmb.confirmation.cabinet.noise}` (persists after spider resolution).
3. **Unlit resolved Herbarium narration:** `scene.bmb.herbarium_peaceful` ([L7105-L7126](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7105-L7126)) and `scene.bmb.herbarium_combat_resolved` ([L7127-L7148](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7127-L7148)) omit `carried_light` and `visual_witness: true`.
4. **Shared `speaker: null` dismiss and duplicated attack actions in speaker scenes:** `act.bmb.glasshouse.leave_dialogue` ([L5551-L5574](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L5551-L5574)), `act.bmb.court.leave_dialogue`, and `act.bmb.annex.leave_dialogue` declare `speaker: null` inside speaker scenes; additionally, `act.bmb.glasshouse.attack`, `act.bmb.court.attack`, and `act.bmb.annex.attack` (`speaker: null`) are attached to **both** ambient scenes and tree speaker scenes ([L7441](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7441), [L7470](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7470), [L7707](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7707), [L7746](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7746), [L7814](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7814), [L7853](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L7853), [L8117](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L8117), [L8146](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L8146)) — redundant at runtime because [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py#L1184-L1192) merges ambient + speaker scenes and deduplicates `action_ids`.
5. **No Ilvaren annex-active reminder scene:** `scene.bmb.gate_annex_report` ([L6903-L6937](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L6903-L6937)) only matches after `flag.bmb.annex_inspected`, `flag.bmb.annex_repaired`, and encounter resolution are all complete, so Ilvaren has no active-annex reminder dialogue mid-intervention (harmless; quest log tracks `quest.bmb.annex == active`).
6. **Carried document `visual_witness` omission:** `document.bmb.ledger` and `document.bmb.sample_record` omit `visual_witness: true` on their `carried` branch.

---

## 4. Core Contract Agreement Summary

| Contract Area | `run-01` | `run-02` | `run-03` | `run-04` | `run-05` | Notes |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| **Identity, `extends`, 44 frozen `sources`, text catalog + 3 supplements** | PASS | PASS | PASS | PASS | PASS | Exact schema v8 / `authored-district-v8`, 44 LF SHA-256 digests, `blackmarsh_undercastle@3` (`run-02`/`run-04` also list `blackmarsh_opening@1` for `site.bm.castle`). |
| **8 Locations & 10 Routes** (layers, lighting, rest, costs, gates) | PASS | PASS | PASS | PASS | **FAIL** | All 5 match 8 rooms, `map_layer`, lighting, 10 bidirectional routes, exact round costs (1800, 50, 20, 20, 200, 30, 30, 20, 80, 30), and route guards. **`run-05`** injects dead/misplaced `retained_web` into `loc.bmb.apron.rest.requires`. |
| **5 Quests, 7 Facts, 4 Campaign Facts, 8 Flags** | PASS | PASS | PASS | PASS | PASS | Exact IDs, states, terminals, nonempty `required_success` (incl. `resolved` on `quest.bmb.annex`), engine-owned `flag.bmb.herbarium_alerted` never set by authored `set_flag`. |
| **10 Rewards & Safe Access Split** (`repair`/`detour` both orders) | PASS | PASS | PASS | PASS | PASS | Exact XP/gp budgets (15,000 XP / 360 gp core; 900 XP / 40 gp annex), `reward.bmb.annex` split `peaceful`/`combat`, `reward.bmb.safe_access` split `first`/`post` at all 4 endpoints + `fact.bmb.east_plan` absence guard. |
| **8 Actors, 4 Encounters, Geometry, Callbacks, Shutter Check, Ordinary Attacks** | PASS | PASS | PASS | PASS* | PASS | Exact SRD refs (`Giant Spider`, `Awakened Tree`), `facing: S`, `second_language: elvish`, 15×15 Herbarium gallery (9 blocked, 36 @10ft, 180 @0ft, ceil 20, 6 climb links), 3× flat 21×21 arenas, `(6,12)` deployment, `(5,10)` cabinet, DC 14 Stealth 20r `encounter_check`, un-gated dark Herbarium attack. (*`run-04` sets `once: true` on `combat_resolved` callbacks.) |
| **Items, Sources, Documents, Cabinet, Cache, Object, Span, Web, Supply** | PASS | WARN | PASS | WARN | WARN | Exact items/sources/reciprocal portable docs/`study`/container/cache(DC 14, 7-item pool)/object(AC 15, HP 10)/span(DC 10, 2 spikes)/rope(1 gp, 5 lb)/web ops; `run-02`/`04`/`05` hardcode static `confirmation` on `damage_authored_object`. |
| **Dialogue Scenes, `on_talk`, Court Ready Consistency, Dismiss** | PASS | PASS | PASS | **FAIL** | PASS* | **`run-04`** crashes on re-talk (`IntentError("quest_transition_rejected")`) for both survey and annex offers. (*`run-04`/`05` attach `speaker: null` actions inside speaker scenes.) |
| **Assets, Presentation Visibility & Additive Narration** | **FAIL** | **FAIL** | PASS | **FAIL** | **FAIL** | Neutral base fallbacks + far-bank span scenes pass in all 5. **Only `run-03`** passes `presentation_portrait_visibility` (`visibility: dialogue` on Giant Spider portrait); `run-01`/`02`/`04`/`05` fail with `visibility: revealed_interior`. (`run-04`/`05` also add `fork`/`east_walk` backgrounds.) |

---

## 5. Open Questions Requiring Live Runtime / Static Validator Verification

Because this review is strictly read-only without executing Python or reading `candidate_v8_validation.py`, the following edge cases should be confirmed by running the frozen static validator and composition suite on `run-01`..`run-05`:

1. **`Rest.requires` predicate scope in `run-05`:** Confirm whether the static v8 validator rejects `retained_web(encounter.bmb.herbarium, false)` inside `loc.bmb.apron.rest.requires` ([run-05/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml#L350-L358)) in addition to its confirmed runtime vacuity at `district_v8_operations.py:47-49`.
2. **`speaker: null` actions listed in speaker scenes (`run-04`, `run-05`):** Confirm whether static v8 validation permits `speaker: null` dismiss actions (`run-04`, `run-05`) and `speaker: null` ordinary attack actions (`run-05`) inside speaker-bound scenes, or requires `action.speaker == scene.speaker`.
3. **Static `confirmation` on `DamageAuthoredObject` (`run-02`, `run-04`, `run-05`):** Confirm whether static v8 validation rejects hardcoded `confirmation` on `damage_authored_object` (mirroring `authoring-guide-v6.md:120-122` for `force_container`) or treats it as runtime-only behavior.
4. **`once: true` on `trigger: combat_resolved` callbacks (`run-04`):** Confirm whether static v8 validation allows `once: true` on `combat_resolved` callback actions in `run-04`.
5. **Transitive `site.bm.castle` import (`run-01`, `run-03`, `run-05` vs `run-02`, `run-04`):** Confirm during live composition that importing `loc.bmu.gate` (`site: site.bm.castle`) solely via `blackmarsh_undercastle@3` (`run-01`, `run-03`, `run-05`) composes identically to also declaring `blackmarsh_opening@1` (`run-02`, `run-04`).
6. **Presentation binding verification for `run-03`:** Confirm `validate_presentation(..., require_complete=True)` passes on `run-03` once a presentation binding maps `run-03`'s 9 request IDs (`asset.bmb.site_map`, `asset.bmb.bg.*`, `asset.bmb.portrait.awakened_tree`, `asset.bmb.portrait.giant_spider`) alongside the 2 supplemental assets (`art.bmb.fork`, `art.bmb.east_walk`).

---

## 6. Complete Audit List of Exact Files Read (44 Files)

### Gate Metadata & v12 Packet
1. [generation-inputs.json](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/generation-inputs.json)
2. [validator-contract.json](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/validator-contract.json)
3. [retention.json](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/retention.json)
4. [AUTHORING_PREFLIGHT.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md)

### Withheld Evaluation Expectations
5. [botanical-expectations-v2.json](file:///C:/Users/big10/projects/tactical-engine/tmp/bm-support-default-v10/docs/adventures/blackmarsh/botanical-expectations-v2.json)
6. [botanical-expectations-v3.json](file:///C:/Users/big10/projects/tactical-engine/tmp/bm-support-default-v10/docs/adventures/blackmarsh/botanical-expectations-v3.json)

### Frozen Public Packet Sources & Text Catalogs (Listed in `generation-inputs.json`)
7. [BOTANICAL.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL.md)
8. [BOTANICAL_CONTRACTS.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md)
9. [BOTANICAL_AUTHORING_V3.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V3.md)
10. [BOTANICAL_AUTHORING_V4.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V4.md)
11. [BOTANICAL_AUTHORING_V5.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V5.md)
12. [BOTANICAL_AUTHORING_V6.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V6.md)
13. [BOTANICAL_AUTHORING_V7.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V7.md)
14. [authoring-guide-v2.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-v2.md)
15. [authoring-guide-v4.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-v4.md)
16. [authoring-guide-v6.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-v6.md)
17. [authoring-guide-candidate-v8.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8.md)
18. [authoring-guide-candidate-v8-botanical-v5.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v5.md)
19. [authoring-guide-candidate-v8-botanical-v6.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v6.md)
20. [authoring-guide-candidate-v8-botanical-v7.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md)
21. [authoring-guide-candidate-v8-botanical-v8.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v8.md)
22. [authoring-guide-candidate-v8-botanical-v9.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v9/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v9.md)
23. [authoring-guide-candidate-v8-additive-narration.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v10/packet/docs/adventure-candidates/authoring-guide-candidate-v8-additive-narration.md)
24. [blackmarsh_botanical.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/content/text/blackmarsh_botanical.yaml)
25. [blackmarsh_botanical_authoring_v3.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/content/text/supplements/blackmarsh_botanical_authoring_v3.yaml)
26. [blackmarsh_botanical_authoring_v4.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/content/text/supplements/blackmarsh_botanical_authoring_v4.yaml)
27. [blackmarsh_botanical_neutral.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v8/packet/content/text/supplements/blackmarsh_botanical_neutral.yaml)

### Installed Runtime Consumer Contracts
28. [district.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district.py)
29. [district_v8_operations.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_v8_operations.py)
30. [district_presentation.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_presentation.py)
31. [botanical_operations.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/botanical_operations.py)
32. [district_document_study.py](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/district_document_study.py)
33. [blackmarsh_botanical.presentation.json](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json)
34. [blackmarsh_botanical.bindings.json](file:///c:/Users/big10/projects/tactical-engine-3d/engine-backend/adventure/fixtures/blackmarsh_botanical.bindings.json)

### Untouched Raw v12 Trial Pairs (`procedure-v12`)
35. [run-01/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/generation-report.md)
36. [run-01/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-01/candidate.yaml)
37. [run-02/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/generation-report.md)
38. [run-02/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml)
39. [run-03/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/generation-report.md)
40. [run-03/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-03/candidate.yaml)
41. [run-04/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/generation-report.md)
42. [run-04/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml)
43. [run-05/generation-report.md](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/generation-report.md)
44. [run-05/candidate.yaml](file:///c:/Users/big10/projects/tactical-engine-3d/docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-05/candidate.yaml)

*(Isolation confirmed: zero forbidden review/results/reconciliation/authored/prior-trial files or unpermitted scripts/logs were opened.)*

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
