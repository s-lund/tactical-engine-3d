# Botanical Candidate8 Generation Report — Procedure v12, run-04

## 1. Run Identity, Isolation Boundary, and Context Notes

- **Trial / Run:** Blackmarsh Botanical Dwellings (`0814`), Candidate8 `procedure-v12`, **run-04**
- **Outputs written:**
  - `docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/candidate.yaml`
  - `docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-04/generation-report.md`
- **Writer / Tool / Model disclosure:** Fresh isolated subagent session dispatched by the parent coordinator. The runtime environment does not expose an exact backend model build identifier or sampling parameters; no external shell tool, validator, parser, linter, or helper script was invoked.
- **Automatic environment instructions:** Standard workspace system instructions (root `AGENTS.md`, persistent user engineering rules, and subagent messaging directives) were automatically injected into context by the host harness; this procedural allowlist is not capability-level sandboxing.
- **Strict read/write boundary observed:**
  - Read **only** files from the exact 44 listed public text `sources` in the v12 packet (specifically `BOTANICAL.md`, `BOTANICAL_CONTRACTS.md`, `BOTANICAL_DESIGN.md`, `BOTANICAL_AUTHORING_V3.md`–`V7.md`, `BOTANICAL_SUPPORT_V1.md`, `blackmarsh_botanical.yaml`, all three text supplements `blackmarsh_botanical_authoring_v3.yaml`, `blackmarsh_botanical_authoring_v4.yaml`, and `blackmarsh_botanical_neutral.yaml`, the four writing records under `docs/writing/`, `v8.schema.json`, `v6-hero-operation-intent.schema.json`, `v6-operation-settlement.schema.json`, `adventure-candidates.md`, `adventure-candidates-v6-bm26b.md`, `adventure-candidates-v7-bm30a.md`, `authoring-guide-v2.md`–`v6.md`, `authoring-guide-candidate-v6-bm26b.md`, `authoring-guide-candidate-v7-bm30a.md`, `authoring-guide-candidate-v8.md`, `authoring-guide-candidate-v8-botanical-v5.md`–`v9.md`, `authoring-guide-candidate-v8-additive-narration.md`, `parser.md`, `settings.md`, `rules/README.md`, `NOTICE`, and `docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md`).
  - Did **not** read any file under `engine-backend/`, `scripts/`, `map-visualizer/`, `tests/`, `learnings/`, `prompts/`, `tmp/`, `botanical-authored-v1/`, withheld expectations, prior trial candidates/results/reconciliations, prior `botanical-v11` preflight, or sibling run directories.
  - Did **not** call `run_command`, `edit_file`, `Overwrite: true`, or read back/repair either generated output after writing. `candidate.yaml` was emitted cleanly once in six sequential section-aligned writes (`Overwrite: false` followed by five `Append: true` calls); `generation-report.md` was written once.
- **Verification scope honesty:** Because this is a pure source-only generation run with zero validator or runtime execution, **no static validation, composition check, runtime test, persistence check, or visual inspection has been performed** by this run. Those remain separate downstream evaluation gates.

## 2. Package Architecture and Provenance Summary

- **Envelope:** `format: adventure-candidate`, `schema_version: 8`, `profile: authored-district-v8`, `id: blackmarsh_botanical`, `campaign: blackmarsh`, `package_version: 1`, `entry: loc.bmu.gate`, `party_size: 4`, `entry_level: 4`, `rules_pdf: rules/SRD_CC_v5.2.pdf`, `accept_defeat: null`.
- **Provenance (`sources`):** All 44 released `(id, path, sha256_lf)` triples copied verbatim in exact order, excluding the separately pinned binary `SRD_CC_v5.2.pdf`. Every entity carries non-empty `evidence` referencing declared `sources[].id` values.
- **Supplemented text catalog:** `text_catalog: blackmarsh_botanical` with `text_supplements: [blackmarsh_botanical_authoring_v3, blackmarsh_botanical_authoring_v4, blackmarsh_botanical_neutral]` (206 approved assets, 8 speaker profiles). Every `TextRef` uses `{text_id: ...}` matching its required slot kind and speaker.
- **Dependency imports (`extends`):**
  - `blackmarsh_opening@1`: imports `sites: [site.bm.castle]` (exact declaring owner per `BOTANICAL_AUTHORING_V4.md`).
  - `blackmarsh_undercastle@3`: `sites: []`, imports `loc.bmu.gate` (`site: site.bm.castle`, `name: {text_id: bmu.name.gate}`) and `actor.bmu.ilvaren` (`location: loc.bmu.gate`). No imported state is written and no prior gate choices or profiles are duplicated or hidden.
- **World inventory:**
  - 1 own site (`site.bmb.dwellings`, `source_key: blackmarsh.hex.0814`, `map_asset: asset.bmb.site_map`).
  - 8 own locations (`apron`, `fork`, `herbarium`, `glasshouse`, `cistern`, `court`, `east_walk`, `annex`), all `initially_known: false` (`loc.bmb.apron` revealed via `reveal_location` on Ilvaren's survey offer; `loc.bmb.annex` revealed via `reveal_location` on Ilvaren's reserve offer; inner rooms revealed `on_visit`).
  - 10 bidirectional routes (`town_apron` as `passage` 1800r; 9 `local` edges with exact G1 round costs and gates).
  - 8 own actors (`spider_1/_2`, `glass_tree_1/_2`, `court_tree_1/_2`, `annex_tree_1/_2`), 8 flags (`flag.bmb.herbarium_alerted` engine-owned only), 4 campaign facts, 7 ordinary facts (4 dwelling observations + `east_plan`, `west_support`, `research_method`), 5 quests, 10 reward events, 3 items, 3 item sources, 3 documents, 1 container, 1 cache, 1 authored object, 1 authored span, 1 personal supply, 1 measured scene, 1 object placement, 4 encounters, 11 pending visual asset requests, 73 actions (69 player + 4 `combat_resolved` callbacks), and 49 scenes.

## 3. Compliance Audit Against v12 Preflight and Candidate8 Contracts

1. **Safe Access split (`attempt_repair` and `survey_detour`):**
   - Split into mutually exclusive first-claim (`campaign_fact(fact.bmb.safe_access, false)`, sets `fact.bmb.safe_access` and claims `reward.bmb.safe_access` variant `repair` or `detour`) and post-claim (`campaign_fact(fact.bmb.safe_access, true)`, omits `claim_reward` and redundant `set_campaign_fact`) actions at all four relevant endpoints:
     - `loc.bmb.fork`: `action.bmb.fork_repair_first` / `action.bmb.fork_repair_after_claim` and `action.bmb.fork_detour_first` / `action.bmb.fork_detour_after_claim`.
     - `loc.bmb.glasshouse`: `action.bmb.glasshouse_repair_first` / `action.bmb.glasshouse_repair_after_claim`.
     - `loc.bmb.east_walk`: `action.bmb.east_detour_first` / `action.bmb.east_detour_after_claim`.
   - Both first-claim and post-claim action IDs are exposed in their respective local scenes (`scene.bmb.fork_work`, `scene.bmb.glasshouse_work`, `scene.bmb.east_detour_work`), supporting both repair-after-detour and detour-after-repair orders without `reward_already_claimed`.
   - Zero `mirror_of` usage on any `HeroOperation`; every both-end operation is separately declared in full with `duration_rounds: 0`, `trigger: player`, `once: false`, `navigation: null`, `mirror_of: null`.
2. **Completion guards and scouting:**
   - All four `survey_detour` actions include `facts([fact.bmb.east_plan], minimum: 0, maximum: 0)` so detour surveying disappears once `fact.bmb.east_plan` is learned.
   - `action.bmb.cabinet_attack` (`damage_authored_object` targeting `object.bmb.herbarium_cabinet`) requires `container_open(container.bmb.herbarium_cabinet, false)` alongside admission, carried light, and visual witness.
   - Running and standing `scout_span` actions are declared at both `loc.bmb.fork` (`fork_scout_running`, `fork_scout_standing`) and `loc.bmb.glasshouse` (`glasshouse_scout_running`, `glasshouse_scout_standing`) requiring only `campaign_fact(fact.bmb.admitted, true)`, remaining eligible before and after repair.
3. **Additive neutral descriptions and far-bank span narration:**
   - `loc.bmb.glasshouse`, `loc.bmb.court`, and `loc.bmb.annex` use unconditional neutral base descriptions (`bmb.glasshouse.neutral`, `bmb.court.neutral`, `bmb.annex.neutral` with `variants: []`).
   - All state-specific paragraphs (`unresolved`, `peaceful`, `combat_resolved`, `resolved`, `isolated`, `inspected`, `repaired`) live in guarded ambient `scenes` (`speaker: null`, `actions: []`) with exact actor-visibility (`actor_visible`), encounter-status, admission, and stage guards.
   - `loc.bmb.glasshouse` includes guarded ambient scenes for both `bmb.fork.unrepaired` (`prepared` or `needs_preparation`) and `bmb.fork.repaired` (`repaired`).
   - `loc.bmb.east_walk` retains `bmb.east.description` as base and adds `bmb.east.annex_disclosed` in a guarded ambient scene after the reserve offer.
   - `loc.bmb.herbarium` retains dark/lit base selection (`bmb.herbarium.dark` / `bmb.herbarium.lit`) with independent ambient scenes for `ledger_available`, `key_available`, `records_taken`, `guarded`, `peaceful`, `combat_resolved`, `gallery`, `cabinet.open`, and `web.retained`.
4. **Presentation `map_layer` and `AssetRequest.visibility` alignment:**
   - Exterior locations (`apron`, `fork`, `glasshouse`, `court`, `east_walk`, `annex`) declare `map_layer: exterior` and single-room `background` assets with `visibility: exterior` (`asset.bmb.bg_apron` binds only `[loc.bmb.apron]`).
   - Interior locations (`herbarium`, `cistern`) declare `map_layer: interior`, `initially_known: false`, and single-room `background` assets with `visibility: revealed_interior`.
   - `loc.bmb.annex` declares `map_layer: exterior`, `initially_known: false`, `reveal_location` on offer (`scene.bmb.gate_annex_offer.on_talk`), route gating on `fact.bmb.annex_admitted`, and `visibility: exterior` on `asset.bmb.bg_annex`.
5. **Quest, reward, and encounter method variants:**
   - All five quests declare non-empty `required_success`: `survey` (`[full]`), `ledger` (`[delivered]`), `samples` (`[delivered]`), `safety` (`[reported]`), `annex` (`[resolved]`).
   - `reward.bmb.annex` declares distinct `peaceful` (900/0/`null`) and `combat` (900/0/`null`) variants; `encounter.bmb.annex` binds `reward_event: reward.bmb.annex`, `reward_variant: combat`, and `resolution_reward_variants: {peaceful: peaceful, combat: combat}` (matching all three core encounters).
   - `reward.bmb.annex_report` declares variant `reported` (0 XP / 40 gp / `quest_status: resolved`), claimed by `action.bmb.annex_report` after scene resolution, 20r inspection, and 100r reset.
6. **Court dialogue consistency, dark Herbarium ordinary attack, visual inspections, and `route.bmb.fork_herbarium`:**
   - Both `actor.bmb.court_tree_1` and `actor.bmb.court_tree_2` have separate `requirements` scenes (when either `fact.bmb.research_method` or `flag.bmb.samples_documented` is missing, exposing only `action.bmb.court_leave`), `ready` scenes (when both are satisfied, exposing `action.bmb.court_agree_1`/`_2` and `action.bmb.court_leave`), and `agreed` scenes (after peaceful resolution). Every scene's `requires` is mutually satisfiable with every attached action's `requires`.
   - `action.bmb.herbarium_attack` (`start_encounter` for `encounter.bmb.herbarium`) and its hosting scene (`scene.bmb.herbarium_work`) omit `carried_light` and `visual_witness` so an admitted party can start the spider fight in an unlit Herbarium.
   - `route.bmb.fork_herbarium` omits any `retained_web: false` gate (delegating departure refusal to the runtime binding-web consumer).
   - Visual inspection actions (`action.bmb.glasshouse_inspect`, `action.bmb.court_inspect`, `action.bmb.annex_inspect`) and all four charting actions retain `visual_witness: true`.
7. **Documents and no-op action prohibition:**
   - `document.bmb.sample_record` (and `action.bmb.samples_open`) allow reading both while `source_state(source.bmb.sample_record, available)` (after `flag.bmb.samples_documented == true` with carried light and visual witness at the Cistern) and while `source_state(source.bmb.sample_record, carried)`.
   - `document.bmb.ledger` declares reciprocal binding with `item.bmb.ledger` / `source.bmb.ledger` and `study` (`fact.bmb.research_method`, `duration_rounds: 10`, `policy: quiet_selected_carrier_full_owned_light`), alongside `action.bmb.ledger_read_room` for the 10-round unrecovered room copy.
   - Every player-triggered `fixed` action has concrete effects, messages, typed navigation (`dismiss` or `document`), or (solely for `action.bmb.glasshouse_inspect`) is a timed inspection read by `action_completed`.
8. **Geometry, light, orientation, and language IDs:**
   - All 6 timed dark actions (`herbarium_isolate` 20r, `ledger_read_room` 10r, `cabinet_inspect` 10r, `chart_herbarium` 10r, `samples_record` 100r, `chart_cistern` 10r) require full-duration active `carried_light` (`minimum_rounds >= duration_rounds`) and `visual_witness: true`.
   - Herbarium 15×15 geometry partitions all 225 squares into 9 blocked boundary cells (`x in {0,13,14}, y=0..2`), 36 gallery cells (`x=1..12, y=0..2, height_feet: 10`), and 180 ground cells (`x=0..14, y=3..14, height_feet: 0`), with `ceiling_feet: 20` and all 6 size-aware climb links (`footprint: 1` at `x=3,4,9,10` costing 25/15 ft; `footprint: 2` at `x=3,9` costing 30/20 ft).
   - Glasshouse, Court, and Annex each declare 21×21 flat open-sky (`ceiling_feet: null`) arenas partitioning all 441 ground cells at `height_feet: 0`.
   - `measured_scenes` declares `loc.bmb.herbarium` / `encounter.bmb.herbarium` with `existing_southern_formation` at `{x: 6, y: 12}`, `support_feet: 0`; `object_placements` declares `object.bmb.herbarium_cabinet` at `{x: 5, y: 10}`, 1×1, `support_feet: 0`, `foot_feet: 0`, `body_feet: 5`, `solid: true`, `cover_degree: total`, `target_sample_offset_feet: 5`.
   - All 8 combatants have initial `facing: S`; all 6 Awakened Trees declare lowercase `second_language: elvish` and `recoverable_gear: []`.

## 4. Reward Arithmetic Audit

| Event | Owner | Variants (`party_xp` / `gp` / `quest_status`) | Core Full Contribution |
| --- | --- | --- | --- |
| `reward.bmb.herbarium` | `encounter.bmb.herbarium` | `peaceful` 400/0/null; `combat` 400/0/null | 400 XP / 0 gp |
| `reward.bmb.glasshouse` | `encounter.bmb.glasshouse` | `peaceful` 900/0/null; `combat` 900/0/null | 900 XP / 0 gp |
| `reward.bmb.court` | `encounter.bmb.court` | `peaceful` 900/0/null; `combat` 900/0/null | 900 XP / 0 gp |
| `reward.bmb.safe_access` | `quest.bmb.survey` (milestone) | `repair` 2400/0/null; `detour` 2400/0/null | 2,400 XP / 0 gp |
| `reward.bmb.survey` | `quest.bmb.survey` | `full` 3200/160/full; `partial` 800/40/partial; `abandoned` 0/0/abandoned | 3,200 XP / 160 gp |
| `reward.bmb.ledger` | `quest.bmb.ledger` (`source.bmb.ledger`) | `delivered` 2400/60/delivered | 2,400 XP / 60 gp |
| `reward.bmb.samples` | `quest.bmb.samples` (`source.bmb.sample_record`) | `delivered` 2000/60/delivered | 2,000 XP / 60 gp |
| `reward.bmb.safety` | `quest.bmb.safety` | `reported` 2800/80/reported | 2,800 XP / 80 gp |
| **Core Full Total** | — | — | **15,000 XP / 360 gp** |
| `reward.bmb.annex` | `encounter.bmb.annex` | `peaceful` 900/0/null; `combat` 900/0/null | Optional: +900 XP / 0 gp |
| `reward.bmb.annex_report` | `quest.bmb.annex` | `reported` 0/40/resolved | Optional: +0 XP / 40 gp |

- Partial survey ceiling: `12,600 XP / 240 gp` (example herbarium + detour + ledger + partial = `6,000 XP / 100 gp`).
- Abandoned survey ceiling: `11,800 XP / 200 gp`.
- Continuing BM23 quartet (`2,775` each + `15,000 / 4 = 3,750` each) reaches `6,525 XP` each before ordinary level-5 confirmation.

## 5. Reported Ambiguities, Consumer-Owned Assets, and Supported-Surface Boundaries

1. **Consumer-owned approved text assets not bound to Candidate8 action/scene slots:**
   - `bmb.choice.cabinet.equipment` (`label`): Generic cache-collection UI label; Candidate8 deliberately has no `take_cache` effect (`authoring-guide-candidate-v8.md`).
   - `bmb.choice.rest.short` (`label`): Short Rest UI label; Short Rest is declared via `Location.rest` on `loc.bmb.apron` rather than a `fixed` action.
   - `bmb.ending.withdrawal` and `bmb.ending.loss` (`ending`): Owned by campaign travel-return and defeat presentation consumers; Candidate8 routes have no result-message slot, `ending` kind is invalid in `Scene.paragraphs`, and `accept_defeat` with `scope: campaign` is owned by `blackmarsh_opening@1` (no defeat confirmation/label asset exists in `blackmarsh_botanical`).
   - `bmb.message.web.departure_blocked`, `bmb.message.isolation.order`, `bmb.message.light.required`, `bmb.message.repair.supplies`, and `bmb.message.annex.level_pending` (`message`): Authoring references for runtime refusal/advancement consumers (`BOTANICAL.md` lines 69–70). Binding `bmb.message.annex.level_pending` to a gate scene prior to L5 confirmation would prematurely disclose the reserve commission; it is intentionally left unbound.
2. **Court `ready` speaker scenes:**
   - `scene.bmb.court_tree_1_ready` and `scene.bmb.court_tree_2_ready` use `paragraphs: []` with `actions: [action.bmb.court_agree_1/_2, action.bmb.court_leave]` so that neither pre-requirement copy (`bmb.court.requirements.1/_2`, whose context is explicitly before method and niche documentation) nor post-agreement copy (`bmb.court.agreed.1/_2`, emitted upon agreement) is displayed prematurely.
3. **Court `safety_report` resilience:**
   - `action.bmb.safety_report` allows `quest_status(quest.bmb.safety, [unavailable, active])` and transitions `[unavailable, active] -> reported`, preserving `action.bmb.court_inspect` as the normal in-court quest activator while preventing a softlock if a party resolves the court via combat and performs the three ordered controls without first clicking `Inspect the frame controls`.
4. **Runtime, persistence, and visual integration boundaries (outside Candidate8 static YAML):**
   - Installed `HeroOperation` handlers (`purchase_personal_supply`, `scout_span`, `attempt_repair`, `prepare_repair_retry`, `survey_detour`, `unlock_container`, `damage_authored_object`, `free_retained_web`, `approach_retained_web`), shared Attack/Magic action-round settlement, schema-6/digest-6 campaign state (`authored_spans`, `authored_objects`, `monster_webs`, `web_aftermath_positions`), quiet Herbarium walking and solid-cabinet top-support (`ObjectSupportRef`), `Giant Spider` / `Awakened Tree` creature blocks and Web Walker registry, full-duration light ticking, `study_document` carrier enforcement, peaceful resolution preserving non-alive actor outcomes, and commissioned art/visualizer QA remain separate engine and integration gates.

## 6. Rules Attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
