# Decoupled Player Portraits (`StoredPortrait`) — Learnings (29 December 2026)

## 1. `NativeSceneReceipt` Closed Conditional-Field Check on `Unit`

- **Symptom:** Adding `portrait: StoredPortrait = Field(default=None, exclude_if=lambda value: value is None)` to `Unit` in `engine-backend/models.py` caused 495 backend tests across Blackmarsh botanical / native-scene / persistence suites to fail with `ValueError: native_scene_actual_complete_unit_required`.
- **Root cause:** `engine-backend/adventure/botanical_scene_positions.py` (`_complete_native_unit`) explicitly asserts `{key for key, field in Unit.model_fields.items() if field.exclude_if is not None} == _NATIVE_UNIT_CONDITIONAL_FIELDS` (`{'wild_shape_forms'}`), and `test_bm29_measured_scene_runtime.py` asserts `set(row) == set(type(native).model_fields)` on serialized `NativeSceneReceipt` rows, while hash-frozen `adventure/campaign_state.py` (`_v11_to_v12`) migrates historical AI monster receipts without adding `'portrait'`.
- **Fix:** Added `'portrait'` to `_NATIVE_UNIT_CONDITIONAL_FIELDS = frozenset({'wild_shape_forms', 'portrait'})` in `engine-backend/adventure/botanical_scene_positions.py` so newly serialized `NativeSceneReceipt` rows include `'portrait': None` (`set(row) == set(Unit.model_fields)` holds), and defaulted missing `'portrait'` to `None` when deserializing historical `dict` rows in `NativeSceneReceipt.complete_units` (keeping strict field completeness for every other field). Ordinary hero/unit `model_dump()` payloads remain byte-identical when `portrait is None`.

## 2. Keeping `map-visualizer/` Generated Types Untouched

- **OpenAPI route parity (`test_api_schema_parity.py`):** Every route in `main.app.openapi()["paths"]` must exist in `ApiRoutes` of `map-visualizer/lib/generated-api.ts`. Declaring `@app.get('/meta/portraits', include_in_schema=False)` alongside `StoredPortrait = SkipJsonSchema[...]` exposes the 24-portrait endpoint to Godot and tests while leaving `generated-api.ts` byte-identical.
- **Asset mapping types (`scripts/asset_mapping_types.json`):** `PORTRAITS` is typed as `Partial<Record<UnitKind, string>>`. Indexing standalone portraits with `"category": "player_portrait"`, `"portrait_id"`, `"label"`, and `"frontend_bindings": []` lets `scripts/sync_assets.py --write` copy the PNGs and manifest without altering `map-visualizer/lib/generated-assets.ts`, while `game-godot/tools/import_art.py` imports them to `game-godot/art/portraits/<id>.webp`.

## 3. Blackmarsh Explore Party Bar & Wild Shape Portrait Resolution

- **Campaign exploration party projection (`game-godot/scripts/link.gd`):** In Blackmarsh exploration, `Link.shown()` constructs `state.party` rows directly from `campaign.party` (`p.unit`) rather than receiving a backend `PartyMemberView`. Forwarding `portrait = p.unit.get("portrait")` there is required so `party.gd` and `level.gd` display standalone portraits during Blackmarsh exploration.
- **Wild Shape suppression (`engine-backend/game_l2.py`, `character_art.py`):** Adding `"portrait"` to `_WILD_SHAPE_RESTORE_FIELDS` and setting `portrait=None` in `_assume_wild_shape`'s `changes` dict backs up and restores the hero's humanoid portrait across form switches and `durable_copy`/`arena_copy` persistence, while `effective_unit_portrait(unit)` defensively suppresses `portrait` whenever `wild_shape_backup` is active or `kind` is a `wild_shape_*` form (`Druid → Wild Shape`, `rules/SRD_CC_v5.2.pdf`; see `NOTICE`).

## 4. Godot Parity & Live-Playtest Harness Notes

- **`same_heroes.gd`:** Because browser `CharacterCreator.tsx` calls `/meta/appearances` (14 choices) while Godot `creator.gd` calls `/meta/portraits` (24 choices), tagging standalone portrait buttons with `standalone = true` lets `same_heroes.gd` verify exact 15-item parity with the browser while asserting that all 10 standalone portraits stay selectable and unselected, and allowing standalone portrait labels in the text diff.
- **`autoplay.gd`:** Previously clicked `"Portrait_" + m.creator.portraits[-1].kind`, which fails when `portraits[-1]` is a standalone portrait with `kind == null`. Switching to `r.get("id", r.get("kind"))` and checking `d.draft.get("portrait")` fixes `autoplay.gd` and makes `same_look.py` automatically exercise standalone portraits alongside 3D custom bodies.
