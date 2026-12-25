# C1 Druid & C2 Wave D2: Summon Lifecycles, `choose()` Replay, and Visual Presentation

Date: 2026-12-02
Scope: Druid C1 (`Land's Aid`, `Wild Companion`, `Primal Order: Magician`, `Druidic`, `Herbalism Kit`) and C2 Wave D2 (`goodberry`, `feather_fall`, `find_familiar`, `unseen_servant`). Rules baseline: `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.

## 1. Registering new `choose()` abilities in `tactical_checks.py`

**Symptom:** `Land's Aid` (choosing which injured ally inside the 10-ft Sphere to heal) and `Wild Companion` (choosing between spending a Wild Shape use or a 1st-level+ spell slot) raised a `PendingDecision` cleanly, but confirming the choice via `DecideAction` failed to replay the resolver.

**Root cause:** `engine-backend/tactical_checks.py` maintains an explicit `spell_choice` allowlist for abilities that call `feature_choices.choose(...)` and replay from a deepcopied baseline snapshot when `DecideAction` arrives.

**Fix:** Added `"lands_aid"` and `"wild_companion"` to `spell_choice` in `engine-backend/tactical_checks.py`. Also remember in tests that `choose()` replays from the baseline snapshot, so always re-fetch unit references from `game.units[uid]` after `DecideAction`.

## 2. Suppressing the `"Hidden"` overhead badge on `unseen_servant`

**Symptom:** Live Playwright inspection of `?check=wave_d2` (`tmp/visual-checks/wave_d2_01_druid_default.png`) revealed an opaque dark square icon (`cunning_action` cloak silhouette, tooltip `"Hidden"`) floating over the translucent `Unseen Servant` sprite.

**Root cause:** `Unseen Servant` carries `"invisible"` in `unit.conditions` per SRD 5.2 p. 171 (making `SpriteBillboard` render it at `opacity = 0.45`). `engine-backend/srd/effects.py` maps any unmanaged `"invisible"` condition in `_BUFF_ROWS` to the `"hide"` status badge.

**Fix:** Skipped emitting the `"hide"` `_BUFF_ROWS` entry in `srd/effects.py` when `condition == "invisible" and unit.kind == "unseen_servant"`. The translucent force silhouette and subtle slate ground ring communicate its nature cleanly with zero visual clutter.

## 3. Contact-shadow stripping vs. dark wispy silhouettes (`build_sheet.py`)

**Symptom:** `check_sheet.py` failed `unseen_servant_spritesheet_2048x256.png` with `foot pad 18, expected ~15`.

**Root cause:** `build_sheet.py` trims dark pixels along the bottom edge to remove baked contact shadows; the faint bottom tip of the translucent spectral robe dipped below the darkness threshold and lost 3 pixels.

**Fix:** Gently lifted the bottom-22% wisp luminance (`>= 36`) before stitching with `--target-height 196 --luma-floor 44`, bringing foot placement cleanly onto the `15/256` foot line (`check_sheet.py` PASS).

## 4. `PartyPortraitBar` overflow when a party brings a familiar

**Symptom:** With a 4–5 hero roster plus an Owl familiar (5–6 player-side entries in `GameState.party`), full-size `h-24` portraits extend down toward the bottom combat Action Bar on `1440×900` screens.

**Fix:** In `map-visualizer/components/PartyPortraitBar.tsx`, switch to compact portrait dimensions (`w-16 h-20`) when `party.length > 4` and constrain the stack with `max-h-[calc(100vh-14rem)] overflow-y-auto`.

## 5. Unobstructed diagnostic placement in `place_wave_d2_demo`

**Symptom:** Random sandbox trees/boulders near `(7, 11)` blocked the Owl familiar's initial two spawn offsets on the first Playwright pass.

**Fix:** Cleared random scenery in `x in 4..10, y in 8..14`, gave both `familiar_owl` and `unseen_servant` multi-tile fallback spirals, and positioned one goblin within 20 ft of the injured Fighter so `Land's Aid` can be previewed and cast immediately.

## 6. Historical `CampaignRecord` and `NativeSceneReceipt` strict `Unit` field contracts

**Symptom:** Running the full `scripts/verify.py` suite failed 20 historical BM10/BM15/BM17 `CampaignRecord` tests (`incomplete_campaign_snapshot`) and, after attempting a `Unit` `@model_serializer`, failed 97 BM28/BM29 `NativeSceneReceipt` tests (`native_scene_incomplete_unit_snapshot`).

**Root cause:** Two strict schema invariants govern `Unit`:
1. `adventure/campaign_state.py` (`Snapshot.complete_snapshot`) requires exact recursive key equality (`data.keys() == normalized.keys()`) against historical `SCHEMA5_UNIT_DEFAULTS` saves.
2. `adventure/botanical_scene_positions.py` (`NativeSceneReceipt.complete_units`) requires `set(_complete_native_unit(unit)) == set(Unit.model_fields)` and fixed `_NATIVE_UNIT_EXCLUDED_FIELDS`.

**Fix:** Kept `Unit.model_fields` closed and implemented `Unit.familiar_state`, `Unit.summon_owner_id`, and `Unit.summon_kind` as `@property` accessors backed by `Unit.spell_modifiers` (`"familiar_state"` and `"summon_meta"`), matching the existing `c5_aid` and `magic_initiate` pattern. Kept `CharacterRecord.familiar_state` omitted when empty in `_serialize_record` (matching `magic_initiate`). All 203 tests across `bm15`, `bm17`, `bm28`, `bm29`, and `wave_d2` passed.
