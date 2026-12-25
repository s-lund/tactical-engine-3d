# W3 — Generic Adventure Runtime and Presentation

Delivered **5 December 2026**. Closes **W3** in [PLAN.md](../PLAN.md) on top of [W1](w1-ir-contract.md) and [W2](w2-validation-registration.md), preserving full Drowned Mill and Hollowbeck parity and all frozen Blackmarsh contracts.

## What W3 delivers

### 1. Data-driven world runtime ([adventure/world.py](../engine-backend/adventure/world.py), [adventure/ir.py](../engine-backend/adventure/ir.py), [models.py](../engine-backend/models.py))
- **Per-quest state & declared endings:**
  - `WorldSession` and `WorldSnapshot` now persist `quest_states: dict[str, str]` (`unaccepted`, `active`, `completed`, `failed`), `triggered_outcomes: list[str]`, and `used_interactables: list[str]` (backward-compatible defaults for older saves).
  - `_refresh_quest()` evaluates every quest in `ir.quests` independently (removing the `ir.quests[0]`-only assumption), supports `Quest.auto_complete`, `Quest.settlement` (`QuestSettlement`), `QuestStateCondition`, `StartEncounterEffect`, `SetOutcomeEffect`, and automatic evaluation of declared `ir.outcomes` (`epilogue`, `currency_amount`, `xp_amount`, `effects`).
- **Generic checks, costs, obstacles, clues, gates, services, and prose:**
  - `Obstacle` supports declared `skill_check` / `attribute_check` / DC, `examine_skill` / `examine_dc` / `examine_sets_flag`, `label`, `open_text`, `closed_text`, and `ObstacleSolution.label` / `failure_text` (no all-Athletics assumption, no `obstacle.sluice`-only examination).
  - `AdventureMeta` declares `currency_label`, `starting_currency`, and `starting_items`.
  - `Clue` declares `examine_label`, `sets_flag`, `xp`, and `grants_item`; `Gate` declares `satisfied_text`, `blocked_reason`, and `xp`; `Container`, `Interactable` (`once`), `Service`, and `Actor` (`presence_text`) all honor IR-authored labels and text before falling back to legacy fixture defaults.
- **Generic rescue/escort & settlement:**
  - Escortable actors derive directly from `[a for a in ir.actors if a.escortable]`, reading `freed_flag`, `returned_flag`, `rescue_xp`, and `return_xp`, returning to any `Site(is_hub=True)` or `Location(is_quest_hub=True)`, and settling via `settle:<quest_id>` against `Quest.settlement`.
- **Generic manual encounters & noncombat resolutions:**
  - Encounters declaring `trigger: "manual"` or noncombat `resolutions` (`method: "dialogue" | "item"`) stay in exploration until engaged or resolved via generic `resolve:<encounter_id>:<resolution_id>` (checking `requires_item` / `cost_currency`, applying `sets_flag` + `effects` + `outcome`, awarding loot/XP, and logging `success_text`).

### 2. Spec-driven encounter assembly ([adventure/arena.py](../engine-backend/adventure/arena.py))
- `_load_spec()` honors `Encounter.ai_policy`, `Encounter.approach`, conditional `flank_flag` / `flank_approach`, `Encounter.start_text`, explicit terrain coordinates (`cover_tiles`, `elevation_tiles`, `water_tiles`, `void_tiles`, `difficult_tiles`), per-combatant `x`, `y`, `facing`, `kind` (reusing existing indexed sprites), `name`, and `hover_z`, plus IR-driven bystander `bystander_kind` and `name`.

### 3. Data-driven presentation & manifest derivation ([adventure/derive_assets.py](../engine-backend/adventure/derive_assets.py), [adventure/world.py](../engine-backend/adventure/world.py))
- `Location.art_variants` (`IRCondition` → `art_key`) and `Location.art_key` drive room illustration selection before legacy Mill fallbacks.
- `derive_manifest()` reads `AdventureMeta.style` (`AssetStyle`), `Location.reuse_key`, `Location.env_kind`, `Item.icon_only`, and `EncounterTerrain.approx_grid` directly from IR data while preserving existing art reuse and Mill/Hollowbeck manifest parity.

### 4. End-to-end proof with a pure data-driven third adventure
- [tests/test_w3_generic_runtime.py](../engine-backend/tests/test_w3_generic_runtime.py) defines a complete standalone adventure (`adv.ash_cistern`) purely in IR data with two quests, a captive scout, a drainage valve, an examination/Arcana obstacle, a readable scroll, a manual encounter with both noncombat `resolve:` and spec-driven flanked combat `engage:`, custom `art_variants`, and custom `AssetStyle` — passing W1/W2 validation, catalog registration, save/reload, combat assembly, and manifest derivation with zero custom Python adventure branches.

## Verification
- **Full backend pytest suite:** `scripts/verify.py --backend-shard 1..8 8` (100% of default backend collection: **5,279 passed, 3 skipped, 0 W3 failures**; one transient `engine_fingerprint` mismatch in `tests/test_campaign_manual_saves.py::test_combat_save_reconstructs_rng_playback_and_continuation` caused by concurrent checkout edits during shard 5 was re-verified standalone with `7 passed`).
- **Root non-backend verification:** `scripts/verify.py --without-backend` — PASS (text assets, W1/W2 strict IR contract, candidate v1–v5 schemas, asset manifests, directional presentation coverage, asset sync, 1026/1026 image decode, QA fixtures, importer capabilities, 227 capabilities, 135 C2 spells, all authoring/procedure freezes, TypeScript, zero-warning ESLint, and all 9 frontend assertion suites).
- **Live Playwright visual check:** Isolated servers on ports `3085`/`8085` covering Drowned Mill (Mill Floor → Grain Store combat deployment → formation confirm → live AI Scavenger Dog turn + Mage active turn) and Hollowbeck (Kettle and Crow → Bettan Rus quest acceptance → Street → Cemetery Grounds → Desecrated Row spec-driven Skeleton combat deployment); 4 PNG screenshots visually inspected with 0 console, page, or HTTP errors.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
