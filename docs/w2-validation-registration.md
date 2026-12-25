# W2 — Validation, Loading and Package Registration

Delivered **5 December 2026**. Closes **W2** in [PLAN.md](../PLAN.md) on top of [W1](w1-ir-contract.md), without modifying frozen Blackmarsh candidate contracts or legacy fixture prose.

## What W2 delivers

### 1. Complete reference, target, and ID validation ([adventure/validate.py](../engine-backend/adventure/validate.py))
- **Unique IDs:** enforces uniqueness across all 15 top-level collections (`locations`, `sites`, `actors`, `encounters`, `obstacles`, `containers`, `traps`, `items`, `interactables`, `quests`, `clues`, `gates`, `services`, `outcomes`, `flags`) and nested scopes (`quest.objectives`, `actor.knowledge`, `dialogue.nodes`, `node.options`, `obstacle.solutions`, `encounter.resolutions`, `encounter.interactions`, `creature_stats.abilities`). Cleaned 5 accidental duplicate flag declarations from [hollowbeck.yaml](../engine-backend/adventure/fixtures/hollowbeck.yaml).
- **Entry points, sites, and travel:** checks `adventure.entry_location`, `adventure.entry_site` membership, `site.locations`, `site.services`, `site.unlocked_by`, `travel.edges` endpoints, and `requires_gate`.
- **Entity & dialogue graph cross-references:** checks `location.contains`, `location.unlocked_by`, `actor.location`/`yields`, `dialogue.root`, `option.leads_to` (including `"combat"` requiring an encounter at the actor's location), `node.reopenable_via`, `grants_knowledge`/`requires_knowledge`, `accepts_quest`, `starts_clock`, `outcome`, `consumes`, `item.found_on`/`used_by`/`enables`, `container.contents`/`solutions`/`retry_flag`/`noise_encounters`/`trap_spec`, `trap.location`/`route_to`/`container_id`, `obstacle.blocks_exit` exit matching, `interactable.socket_fits`, `encounter.loot`/`bystanders`/`combatants.ref`/`resolutions`, `clue`, `gate` (`requires_any_n <= len(from)`), `service.provider`, `clock.thresholds`, and `quest.giver`/`acquisition_node`/`completion.all_of`/`objectives`.
- **Typed AST target checks:** validates every target referenced inside W1 `IRCondition`, `IREffect`, and `ObstacleCost` (flags, items, clues, knowledge, gates, quests, encounters, sites, locations, outcomes, and clock presence for `advance_clock` / `clock_halfdays`).

### 2. Circular locks, consumed keys, and solvability ([adventure/validate.py](../engine-backend/adventure/validate.py))
- **Reachability is not solvability:** `_validate_progression_and_keys(ir)` executes a monotone unlock fixpoint starting from `entry_location` without bypassing `blocked_by` exits, locked containers, gated obstacles, or gated dialogue branches.
  - Detects circular locks and deadlocked rooms that are graph-connected when ignoring locks but unreachable under real lock dependencies.
  - Verifies every non-optional objective in `quest.completion.all_of` is satisfiable from entry, while explicitly allowing valid failure endings (`quest.failure` and terminal failure `outcomes`).
- **Consumed-key budget:** tallies obtainable item supply across ground placements, containers, actor yields, encounter loot, clues, and `GrantItemEffect`, rejecting both over-consumed single-copy keys (`total_consumed > supply`) and keys exhausted by one mandatory consumer before satisfying another distinct exclusive lock/interactable.

### 3. Enforced validation on playable loading & metadata registration ([adventure/loader.py](../engine-backend/adventure/loader.py), [adventure/catalog.py](../engine-backend/adventure/catalog.py))
- `validate_playable_ir(ir)` and `load_validated_ir(path)` enforce:
  1. `ir_version` compatibility (`SUPPORTED_IR_VERSIONS = {1}`),
  2. pinned ruleset (`srd_5_2`) and canonical rules pin (`rules/README.md` → `rules/SRD_CC_v5.2.pdf`),
  3. complete W2 semantic/lock/key/solvability validation (`assert_valid`),
  4. reward review (`validate_rewards`),
  5. exact `srd_ref` resolution (`resolve_creature`/`resolve_item`), and
  6. W1 capability audit (`audit_executable_contract`, rejecting `has_unsupported`).
- `load_adventure(adventure_id)` now runs `load_validated_ir()` on every playable load path (`main.py`, `parties.py`, `party_api.py`).
- `list_adventures()` derives standalone adventure titles and summaries from validated package metadata (`AdventureMeta.title`, `AdventureMeta.summary`, `AdventureMeta.ir_version`).
- `register_adventure()`, `inspect_package()`, `inspect_registered_adventures()`, `GET /meta/adventure-packages`, and [scripts/ir_contract.py](../scripts/ir_contract.py) report structured version, ruleset, SHA-256 fingerprint, validation errors, and W1 supported/stored-only/unsupported diagnostics.

## Next: W3 — Generic runtime and presentation
With W1 strict typing and W2 validation/loading/registration complete, W3 generalizes `adventure/world.py`, `adventure/arena.py`, and `adventure/derive_assets.py` to remove hardcoded Mill/Hollowbeck runtime branches and move per-quest state, outcomes, rescue/escort, combat placement/triggers, and package style/assets into IR data.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
