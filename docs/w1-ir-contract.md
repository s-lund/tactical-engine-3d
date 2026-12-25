# W1 — Strict Executable Adventure IR Contract (and W2/W3 Plan)

Delivered **5 December 2026**. Closes **W1** in [PLAN.md](../PLAN.md) without modifying frozen Blackmarsh candidate contracts (`candidate.py`–`candidate_v5.py`) or legacy fixture prose (`scripts/text_assets.py`).

## What W1 delivers

### 1. Strict model schema and explicit narrative metadata
- Every standalone `AdventureIR` model in [adventure/ir.py](../engine-backend/adventure/ir.py) now inherits from `StrictIRModel` in [adventure/ir_contract.py](../engine-backend/adventure/ir_contract.py):
  - `extra="forbid"` and `allow_inf_nan=False` across all 30+ models (replacing `extra="allow"` and silent `extra="ignore"`).
  - Explicit `bool`-for-`int` rejection so YAML booleans cannot silently coerce into quantities, DCs, HP, or currency amounts.
- Valid descriptive/editorial annotations are preserved in explicit `metadata: NarrativeMetadata` fields (`dict[str, NarrativeScalar | list[NarrativeScalar]]`) on top-level `AdventureIR`, `AdventureMeta`, `Quest`, `Location`, `Actor`, `Encounter`, `Obstacle`, `Container`, `Item`, `Interactable`, `Site`, `Clue`, and `Outcome`. Nested dictionaries / executable operations inside `metadata` are rejected at validation time.
- `AdventureIR.asset_manifest` is now a typed `AssetManifest` model hierarchy (`AssetStyle`, `SiteMapAsset`, `EnvironmentAsset`, `ArenaSpecAsset`, `EnvironmentStateVariant`, `CharacterAsset`, `PropAsset`) validated on both fixtures and `derive_manifest()` output.

### 2. Typed discriminated-union conditions, effects, costs, and abilities
- **`IRCondition`** (`discriminator="op"`): `always`, `flag`, `has_item`, `has_item_type`, `has_currency`, `has_clue`, `has_clue_any`, `has_knowledge`, `gate_open`, `quest_state`, `encounter_cleared`, `all`, `any`, `not`.
  - Exact legacy shorthand strings (`item_of_type.<t>`, `currency:<n>`, `clue:<id>`, `clue_any:<ids>`, `flag:<id>`, `not_flag:<id>`, `item:<id>`, `knowledge:<id>`, `gate:<id>`, plus bare `flag.*` / `gate.*` in `Outcome.requires`) normalize into typed `IRCondition` instances. Unknown syntax fails loudly with `ValidationError`.
- **`IREffect`** (`discriminator="op"`): `set_flag`, `clear_flag`, `grant_currency`, `spend_currency`, `grant_item`, `consume_item`, `grant_knowledge`, `grant_clue`, `grant_xp`, `reveal_site`, `modify_location`, `advance_clock`, `apply_condition`, `refuse`, `start_encounter`, `clear_encounter`, `set_outcome`.
  - Exact legacy shorthand dicts (`{set_flag: ...}`, `{grant_currency: ...}`, `{modify_location: ..., water_depth: ...}`, `{apply_condition: ...}`, `{reveal_site: ...}`, `{grant_knowledge: ...}`, `{refuse: ...}`, clock `"set_flag: ..."` strings, and interactable `"NOT_IMPLEMENTED"`) normalize into typed `IREffect` instances. Unknown keys or unknown executable operations fail loudly.
- **`CreatureAbilityEffect`**: typed `pull_adjacent` and `apply_condition` union (rejects unknown ability effect operations).
- **`ObstacleCost`**: typed `clock_halfdays`, `currency`, `consume_item`, `consume_item_type` (`"none"` / `None` → `None`; rejects unknown cost keys).
- **Closed operation enums**: `WaterDepth`, `DifficultyBand`, `ObstacleMethod`, `ContainerMethod`, `ResolutionMethod`, `ServiceEffect`, `ClockTrigger`, and `VictoryCondition` clause validation (`all_hostiles_down`, `all_hostiles_down_or_surrendered`, or `flag.<id>`).

### 3. Unsupported and stored-only requirement reporting
- `audit_executable_contract(ir)` in [adventure/ir_contract.py](../engine-backend/adventure/ir_contract.py) inspects every executable operation, SRD reference, creature ability, check, cost, service, trap, terrain flag, interactable, clue, and metadata field and classifies each requirement as:
  - `supported`: actively executed by `WorldSession` / `arena.py` / `traps.py` / `srd_ref.py`.
  - `stored_only`: valid schema data preserved without an active mechanic (e.g. Drowned Mill `noise_penalty`, `injured_shoulder`, `morale`, `leash`; Hollowbeck `socket_fits`, `buy_repair`).
  - `unsupported`: required for execution but unresolved/unimplemented (e.g. unresolved `srd_ref`, unknown creature ability, arbitrary `item.mechanical_effect`, W3-pending ops such as `quest_state` / `set_outcome` / `stealth` encounter resolution).
- CLI check [scripts/ir_contract.py](../scripts/ir_contract.py) audits registered standalone fixtures (or arbitrary YAML paths) and is wired into [scripts/verify.py](../scripts/verify.py).

### 4. Runtime & validator alignment
- [adventure/world.py](../engine-backend/adventure/world.py) evaluates typed `IRCondition` via `_eval_condition()` and executes typed `IREffect` via `_apply_effects()`, plus typed `ObstacleCost`, `skill_check` obstacles, dialogue option `effects`, and typed clock thresholds, preserving exact Drowned Mill and Hollowbeck behavior.
- [adventure/validate.py](../engine-backend/adventure/validate.py) traverses typed `IRCondition`, `IREffect`, and `AssetManifest` ASTs.

---

## Roadmap for W2 and W3

### W2 — Validation, loading and package registration (next)
1. **Complete reference & ID checks in `adventure/validate.py`**:
   - Unique IDs across every collection (locations, sites, actors, encounters, obstacles, containers, traps, items, interactables, quests, objectives, clues, gates, services, outcomes, dialogue nodes/options, obstacle solutions, encounter resolutions, knowledge).
   - Entry-point, site membership (`site.locations` ↔ `location.site`), travel graph (`from`/`to`/`requires_gate`), `location.contains`, dialogue graph (`root`, `leads_to`, `reopenable_via`, `grants_knowledge`, `requires_knowledge`), item/container/trap/service/quest references.
   - Effect and condition target validation (every `IRCondition` / `IREffect` target ID resolves to a declared flag, item, location, site, clue, knowledge, gate, encounter, or outcome).
2. **Progression & lock dependency checks**:
   - Circular locks (`A` needs item behind `B` and `B` needs item behind `A`), consumed keys (single-copy consumable required by multiple gates/obstacles/dialogue options), and unreachable required objectives while explicitly allowing valid failure endings.
3. **Validated playable loading & metadata-based registration**:
   - Enforce `assert_valid(ir)`, `audit_executable_contract(ir)` (`not has_unsupported`), `validate_rewards(ir)`, and pinned `rules/SRD_CC_v5.2.pdf` reference checks inside `load_adventure()` (not only unit tests).
   - Metadata-driven package catalog registration with version and capability diagnostics in `adventure/catalog.py`.

### W3 — Generic runtime and presentation (after W2)
1. **Data-driven world execution (`adventure/world.py`)**:
   - Execute declared skill/ability/DC/prerequisites/costs/outcomes/currency/environment effects generically; remove Mill/Hollowbeck ID branches (`_is_mill()`, hardcoded `obstacle.sluice`, `_DOCUMENT_PAGES`, `_DIALOGUE_LABELS`, `_COMBAT_START`, `_MANUAL_START`, `PRISONER_IDS`, `PRISONER_FLAGS`).
   - Per-quest state tracking and declared `outcomes` evaluation (supporting multiple quests, escort/rescue tracking, settlement payouts, and XP awards from data).
2. **Spec-driven encounter assembly (`adventure/arena.py`)**:
   - Replace hardcoded `encounter.dogs`/`bandits`/`kessel`/`specter`/`vale` placements, approach edges, triggers, cover/elevation layouts, and noncombat outcomes with declarative encounter specs.
3. **Data-driven presentation & art reuse (`adventure/derive_assets.py`, `adventure/site_map.py`)**:
   - Move fixture-specific styles, reuse keys, and site-map layout metadata into adventure data while preserving existing sprite/portrait/background reuse.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
