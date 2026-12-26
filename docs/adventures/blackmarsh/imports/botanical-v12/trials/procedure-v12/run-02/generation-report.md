# Botanical Dwellings (0814) Candidate8 v12 Import — Generation Report (`run-02`)

## 1. Run identity, isolation boundary, and access disclosure

- **Trial / Run:** `procedure-v12` / `run-02`
- **Target candidate:** `docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/candidate.yaml`
- **Target report:** `docs/adventures/blackmarsh/imports/botanical-v12/trials/procedure-v12/run-02/generation-report.md`
- **Writer / Tool / Model identity:** Isolated subagent invoked under the workspace agent runtime; the session does not expose a more specific deployment string beyond the agent tool environment. No external script, validator, parser, linter, browser, or shell command (`run_command`) was executed.
- **Automatic environment instructions:** Standard workspace root instructions (`AGENTS.md`) and global engineering rules were automatically injected into the system prompt by the host harness. In accordance with this trial's isolation instructions, those general repo verification/live-playtest directives were superseded by the trial's strict source-only non-execution boundary (no shell commands, no validators, no file inspection outside the 44 allowed public text Sources).
- **Read boundary adherence:** Only allowed text files from the 44 listed public Sources were read via `read_file` (specifically: `AUTHORING_PREFLIGHT.md` [v12], `authoring-guide-candidate-v8-additive-narration.md`, `authoring-guide-candidate-v8-botanical-v9.md` through `v5.md`, `authoring-guide-candidate-v8.md`, `v8.schema.json`, `BOTANICAL.md`, `BOTANICAL_CONTRACTS.md`, `BOTANICAL_AUTHORING_V3.md` through `V7.md`, `BOTANICAL_SUPPORT_V1.md`, `BOTANICAL_DESIGN.md`, `blackmarsh_botanical.yaml`, `blackmarsh_botanical_authoring_v3.yaml`, `blackmarsh_botanical_authoring_v4.yaml`, `blackmarsh_botanical_neutral.yaml`, `docs/writing/blackmarsh-botanical*.md`, `docs/adventure-candidates*.md`, `authoring-guide-v2.md` through `v6.md`, `authoring-guide-candidate-v6-bm26b.md`, `authoring-guide-candidate-v7-bm30a.md`, `parser.md`, `settings.md`, `rules/README.md`, and `NOTICE`). No file under `engine-backend/`, `scripts/`, `map-visualizer/`, `tests/`, `learnings/`, `prompts/`, `tmp/`, `botanical-authored-v1/`, withheld expectations, prior trial results, or sibling runs was read or listed.
- **Write boundary adherence:** Only `candidate.yaml` (written sequentially in 7 top-level section chunks with initial `Overwrite: false` and subsequent `Append: true`) and `generation-report.md` (written once with `Overwrite: false`) were written. Neither file was edited, overwritten, re-read, or validated after writing.
- **Verification scope:** Static schema/semantic validation, pinned dependency composition, runtime/persistence testing, visual inspection, and earned-player acceptance were **not** performed by this source-only generator and remain separate downstream gates.

---

## 2. Candidate structural summary

- **Envelope:** `format: adventure-candidate`, `schema_version: 8`, `profile: authored-district-v8`, `id: blackmarsh_botanical`, `campaign: blackmarsh`, `package_version: 1`, `entry: loc.bmu.gate`, `party_size: 4`, `entry_level: 4`, `rules_pdf: rules/SRD_CC_v5.2.pdf`.
- **Sources:** All 44 exact `(id, path, sha256_lf)` triples copied literally in exact released order. The binary SRD 5.2 PDF is cited only via `rules_pdf` and excluded from LF `sources`.
- **Text catalog membership:** `text_catalog: blackmarsh_botanical` with `text_supplements: [blackmarsh_botanical_authoring_v3, blackmarsh_botanical_authoring_v4, blackmarsh_botanical_neutral]` (206 approved assets, 8 speaker profiles). Every referenced `text_id` matches its slot's permitted catalog kind and exact speaker.
- **Dependencies (`extends`):**
  - `blackmarsh_opening@1`: `sites: [site.bm.castle]` (exact declaring owner per `BOTANICAL_AUTHORING_V4.md`).
  - `blackmarsh_undercastle@3`: `sites: []`, `locations: [{id: loc.bmu.gate, site: site.bm.castle, name: {text_id: bmu.name.gate}}]`, `actors: [{id: actor.bmu.ilvaren, location: loc.bmu.gate}]` (avoids claiming `site.bm.castle` under `blackmarsh_undercastle@3`).
- **Entities declared:**
  - 1 site (`site.bmb.dwellings`, `source_key: blackmarsh.hex.0814`)
  - 9 pending visual asset requests (1 `site_map`, 6 single-room `background` paintings, 2 `portrait` requests)
  - 8 locations (`apron`, `fork`, `herbarium`, `glasshouse`, `cistern`, `court`, `east_walk`, `annex`), all `initially_known: false`, `map_reveal: on_visit`
  - 10 bidirectional routes matching G1 durations and admission/resolution/repair gates
  - 8 creature actors (`spider_1/2`, `glass_tree_1/2`, `court_tree_1/2`, `annex_tree_1/2`)
  - 8 boolean flags, 7 ordinary facts (4 observations + `east_plan`, `west_support`, `research_method`), 4 boolean campaign facts (`admitted`, `safe_access`, `experiment_isolated`, `annex_admitted`)
  - 5 quests (`survey`, `ledger`, `samples`, `safety`, `annex`), all with nonempty `required_success`
  - 10 `once_per_campaign_instance` reward events totaling 15,000 party XP / 360 gp core full (2,200 scene + 12,800 objective), 12,600/240 partial max, 11,800/200 abandoned max, and 900/40 optional annex (900/0 scene + 0/40 report)
  - 3 items, 3 item sources, 3 documents (reciprocal `item.document` / `document.source` bindings on `ledger` and `sample_record`, plus `document.bmb.ledger.study` for 10-round quiet carried study)
  - 1 container (`container.bmb.herbarium_cabinet`), 1 HP-owned authored object (`object.bmb.herbarium_cabinet`), 1 cache (`cache.bmb.herbarium_choice` bound to `container.bmb.herbarium_cabinet`), 1 authored span (`span.bmb.west`), 1 personal supply (`supply.bmb.rope`)
  - 1 `measured_scenes` row (`loc.bmb.herbarium` / `encounter.bmb.herbarium` / `origin: {x: 6, y: 12}`, `support_feet: 0`) and 1 `object_placements` row (`object.bmb.herbarium_cabinet` at `{x: 5, y: 10}`, `1x1`, `support_feet: 0`, `foot_feet: 0`, `body_feet: 5`, `solid: true`, `cover_degree: total`, `target_sample_offset_feet: 5`)
  - 4 encounters (`herbarium` 15×15 with 9 blocked cells, 36 gallery cells at 10 ft, 180 ground cells at 0 ft, 20 ft ceiling, 6 size-aware climb links; `glasshouse`, `court`, `annex` each 21×21 flat 0 ft open sky with 441 surface cells)
  - 76 actions (72 player-triggered + 4 `combat_resolved` engine callbacks) and 56 scenes (ambient narration/action scenes + speaker dialogue scenes)

---

## 3. Compliance check against v12 preflight and inherited rules

1. **Safe Access first-claim / post-claim split (`fact.bmb.safe_access`):**
   - `attempt_repair` is split into `action.bmb.fork_repair_first` / `action.bmb.fork_repair_post` (at `loc.bmb.fork`) and `action.bmb.glasshouse_repair_first` / `action.bmb.glasshouse_repair_post` (at `loc.bmb.glasshouse`).
   - `survey_detour` is split into `action.bmb.fork_survey_detour_first` / `action.bmb.fork_survey_detour_post` (at `loc.bmb.fork`) and `action.bmb.east_survey_detour_first` / `action.bmb.east_survey_detour_post` (at `loc.bmb.east_walk`).
   - First-claim actions require `campaign_fact(fact.bmb.safe_access, false)` and set `fact.bmb.safe_access` + claim `reward.bmb.safe_access` (`repair` or `detour`). Post-claim actions require `campaign_fact(fact.bmb.safe_access, true)` and omit both `claim_reward` and redundant `set_campaign_fact` while still executing the real span/detour operation (and `learn(fact.bmb.east_plan)` on `survey_detour`), supporting both repair-after-detour and detour-after-repair orders without `reward_already_claimed`. Both pairs are exposed in local scenes at each endpoint.
2. **Completion & state guards:**
   - All four `survey_detour` actions include `facts([fact.bmb.east_plan], minimum: 0, maximum: 0)` in `requires` (and `scene.bmb.east_walk_detour` matches).
   - `action.bmb.cabinet_attack` (`damage_authored_object`) includes `container_open(container.bmb.herbarium_cabinet, false)` alongside admission, `carried_light(1, true)`, and `visual_witness: true`.
   - Running and standing `scout_span` actions are declared separately at both `loc.bmb.fork` and `loc.bmb.glasshouse` gated only on `campaign_fact(fact.bmb.admitted, true)`, remaining available both before and after repair.
   - Zero `mirror_of` on any `HeroOperation` (and `duration_rounds: 0`, `trigger: player`, `once: false`, `navigation: null` on all `HeroOperation` actions).
3. **Additive neutral descriptions and far-bank span narration:**
   - `loc.bmb.glasshouse`, `loc.bmb.court`, and `loc.bmb.annex` all use unconditional neutral base descriptions (`description.fallback: bmb.<loc>.neutral`, `description.variants: []`), with all state-specific paragraphs (`unresolved`, `peaceful`, `combat_resolved`, `resolved`, `isolated`, `inspected`, `repaired`) placed in guarded ambient `scenes`.
   - `loc.bmb.glasshouse` exposes both `scene.bmb.glasshouse_span_unrepaired` (`bmb.fork.unrepaired`, when `prepared` or `needs_preparation`) and `scene.bmb.glasshouse_span_repaired` (`bmb.fork.repaired`, when `repaired`).
4. **Presentation `map_layer` and asset `visibility`:**
   - `loc.bmb.apron`, `fork`, `glasshouse`, `court`, `east_walk`, `annex` use `map_layer: exterior`; all declared single-room `background` assets for exterior rooms (`bg_apron`, `bg_glasshouse`, `bg_court`, `bg_annex`) use `visibility: exterior`.
   - `loc.bmb.herbarium` and `loc.bmb.cistern` use `map_layer: interior`, `initially_known: false`, and their background assets (`bg_herbarium`, `bg_cistern`) use `visibility: revealed_interior`.
   - `asset.bmb.bg_apron` binds `subjects: [loc.bmb.apron]` only.
   - `loc.bmb.annex` has `initially_known: false`, is revealed via `on_talk: [{op: reveal_location, location: loc.bmb.annex}]` on `scene.bmb.gate_annex_offer_first`, and its route `route.bmb.east_annex` requires `fact.bmb.annex_admitted == true`.
5. **Encounter reward method variants & quest settlements:**
   - `reward.bmb.annex` declares distinct `peaceful` (900 XP / 0 gp / `quest_status: null`) and `combat` (900 XP / 0 gp / `quest_status: null`) variants; `encounter.bmb.annex` sets `reward_event: reward.bmb.annex`, `reward_variant: combat`, `resolution_reward_variants: {peaceful: peaceful, combat: combat}` (matching all three core encounters).
   - `reward.bmb.annex_report` declares variant `reported` (0 XP / 40 gp / `quest_status: resolved`), claimed by `action.bmb.gate_annex_report` when `quest.bmb.annex` transitions `active -> resolved`.
   - All 5 quests have nonempty `required_success` (`full`, `delivered`, `delivered`, `reported`, `resolved`).
6. **Court dialogue consistency, dark Herbarium combat, visual witness, documents, and actions:**
   - Both `actor.bmb.court_tree_1` and `actor.bmb.court_tree_2` have non-overlapping `requirements` (missing prerequisite, exposes only `leave`), `ready` (both `fact.bmb.research_method` and `flag.bmb.samples_documented == true`, exposes `court_agree_1/2` + `leave`), and `agreed` scenes. Every `(scene.requires, action.requires)` pair across the entire package is jointly satisfiable.
   - `action.bmb.herbarium_attack` and `scene.bmb.herbarium_ordinary_attack` do not require `carried_light` or `visual_witness`. `route.bmb.fork_herbarium` does not add `retained_web: false`.
   - `visual_witness: true` is kept on visual inspections (`action.bmb.glasshouse_inspect`, `action.bmb.court_inspect`, `action.bmb.annex_inspect`) and all lit interior visual tasks.
   - All 6 timed dark actions (`herbarium_isolate` 20r, `herbarium_read_method` 10r, `herbarium_chart` 10r, `cabinet_inspect` 10r, `cistern_record_samples` 100r, `cistern_chart` 10r) require full-duration `carried_light(minimum_rounds: <duration>, active: true)` and `visual_witness: true`.
   - `document.bmb.sample_record` is readable both while `source_state(source.bmb.sample_record, available)` (at Cistern after `flag.bmb.samples_documented == true`, with admission/light/visual witness) and while `source_state(source.bmb.sample_record, carried)`.
   - Zero empty no-op `fixed` actions exist: dismiss actions use `navigation: {kind: dismiss}`, document-open actions use `navigation: {kind: document, ...}`, `action.bmb.gate_annex_defer` emits `bmb.annex.deferred`, and `action.bmb.glasshouse_inspect` is a 10-round timed inspection read by `action_completed`.
7. **Creature language IDs and initial orientation:**
   - All 6 Awakened Trees declare lowercase `second_language: elvish`; both Giant Spiders declare `second_language: null`.
   - All 8 combatants declare initial `facing: S` at their exact Source-v7 coordinates.

---

## 4. Ambiguities, design notes, and remaining supported-surface gaps

### Design notes / minor ambiguities resolved from sources
1. **Direct vs. transitive `site.bm.castle` import:** Per `BOTANICAL_AUTHORING_V4.md`, `site.bm.castle` is owned by `blackmarsh_opening@1` while `loc.bmu.gate` and `actor.bmu.ilvaren` are owned by `blackmarsh_undercastle@3`. `extends` explicitly imports `site.bm.castle` from `blackmarsh_opening@1` and leaves `blackmarsh_undercastle@3.sites: []`, which satisfies both direct provider-ownership declarations and transitive composition proof without misattributing `site.bm.castle` to `blackmarsh_undercastle@3`.
2. **Safety quest activation vs. direct isolation order:** Inspecting the root-court controls (`action.bmb.court_inspect`, 10r) activates `quest.bmb.safety` (`unavailable -> active`) and unlocks `document.bmb.boundary`, and is available before or after resolving the court guardians. Because `BOTANICAL.md` does not prohibit performing the ordered isolation actions (`vents -> drain -> frame`) after guardian resolution if the party skipped `court_inspect`, `action.bmb.gate_report_safety` permits `from_states: [unavailable, active]` -> `reported` so reporting completed isolation cannot softlock.
3. **Unresolved guardian narration cardinality:** Following `BOTANICAL_AUTHORING_V7.md`, `bmb.glasshouse.unresolved` and `bmb.herbarium.guarded` make singular actor claims and check `any([actor_visible(_1, true), actor_visible(_2, true)])`, whereas `bmb.court.unresolved` and `bmb.annex.unresolved` make plural claims ("The guardians watch...", "the guardians hold...") and check both guardians `actor_visible(..., true)` via `all`, falling back cleanly to the neutral physical base if a guardian is dead, unconscious, or departed while unresolved.
4. **Cabinet attack confirmation:** `Container.force.noise.warning` and `action.bmb.cabinet_attack.confirmation` both reference `bmb.confirmation.cabinet.noise`, whose approved wording ("If the spider encounter remains unresolved, it will start when that action is finished") is truthful in both unresolved and resolved states. Legacy `force_container` is never used.

### Supported-surface / engine-consumer gaps (not representable as authored Candidate8 actions)
The following 9 approved assets in `blackmarsh_botanical.yaml` belong to generic runtime/HUD/refusal consumers rather than custom authored Candidate8 `Action`/`Scene` slots (per `BOTANICAL.md` and `authoring-guide-candidate-v8.md`), and therefore are not bound to fabricated actions:
1. `bmb.choice.rest.short` — Short Rest at `loc.bmb.apron` is authored via `Location.rest` (`short_rest: true, long_rest_gp: null`); Candidate8 has no custom `short_rest` effect op.
2. `bmb.choice.cabinet.equipment` — Cache collection of `cache.bmb.herbarium_choice` uses the engine's generic cache-loot consumer; Candidate8 explicitly has no `take_cache` effect op.
3. `bmb.ending.withdrawal` — Summarized safe return along `route.bmb.town_apron` uses normal route traversal; Candidate8 routes have no result-message hook, and inventing a zero-time withdrawal action would violate G1's 3-hour travel rule.
4. `bmb.ending.loss` — Defeat state copy for campaign-level defeat recovery; `accept_defeat` is omitted (`null`) because `blackmarsh_opening@1` owns the single campaign-scope `accept_defeat` declaration and the botanical catalog does not declare separate defeat `label`/`message` slots.
5. `bmb.message.web.departure_blocked` — Engine departure-refusal message enforced by the runtime retained-Web consumer when a party member or retained body is web-bound.
6. `bmb.message.isolation.order` — Runtime refusal message for out-of-order or repeated isolation control attempts (guarded out in authored action prerequisites).
7. `bmb.message.light.required` — Runtime refusal message when carried owned light is insufficient for the full duration of a timed interior task or document study.
8. `bmb.message.repair.supplies` — Runtime refusal message when the selected hero lacks personally carried Rope, two Iron Spikes, or a held blunt object for `attempt_repair` / `prepare_repair_retry`.
9. `bmb.message.annex.level_pending` — Authoring reference for the G0 `confirmed_party_level(5)` advancement gate; intentionally not attached to a gate scene so as not to disclose the hidden reserve commission prematurely.

Additional runtime/integration surfaces that static YAML declarations alone do not install (and that remain separate downstream gates):
- Runtime operation handlers for all 9 `HeroOperation` subtypes, shared Attack/Extra Attack action-round settlement, quiet Herbarium southern arrival / charged walking / retained positions, solid-cabinet top support (`ObjectSupportRef`), schema-6/digest-6 persistence and migration (`authored_spans`, `authored_objects`, `monster_webs`, `web_aftermath_positions`), registered Web Walker contact registry, Giant Spider / Awakened Tree stat blocks and AI, commissioned site/background/sprite/portrait art bindings, and earned BM23 → L5 player acceptance.

---

## 5. Rules attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
