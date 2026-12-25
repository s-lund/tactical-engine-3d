# Learning Log: C5 Expansion — All 9 SRD Species, Monk & Warlock L1–L12, and Playable Spell Scrolls

Date: 2026-12-08

## Root Causes Caught & Fixed

### 1. Hash-Frozen `srd/equipment.py` & Schema-12 Persistence Compatibility
- **Symptom:** Adding Monk & Warlock starting equipment packages directly to `srd/equipment.py` or adding new model fields to `Unit`/`CharacterRecord` would violate the Blackmarsh authoring freezes or break Schema-12 save compatibility.
- **Fix:** Kept `srd/equipment.py` byte-identical and defined `EXTRA_CLASS_PACKAGES` using `ClassPackageDef` inside `srd/character.py`. Stored Monk/Warlock/Species/Scroll runtime state inside existing Schema-12 fields (`level_choices`, `feature_uses`, `spell_modifiers`, `carried`), preserving all 17 freeze manifests (127 hashed files) and Schema-12 round-trips.

### 2. `Unit.species_id` (`exclude=True`) Persistence Contract Break in BM30a/BM28 Resume Tests
- **Symptom:** Six tests in `test_bm30a_v7_runtime_consumers.py` and several BM28 quiet-revivify resume tests failed `assert restored.state == durable.state` with `unit.species_id 'human' != ''`.
- **Root cause:** `Unit.species_id` is declared `Field(default="", exclude=True)` as an arena-only runtime identity cleared on explore units (`adventure/resources.py:69`). `sync_species_traits()` had mirrored `unit.species_id = sp` during `record_to_unit()`, making in-memory explore units carry `'human'` while JSON-deserialized snapshots restored `''`.
- **Fix:** Removed `unit.species_id = sp` from `srd/c5_species.py:sync_species_traits()` (relying on `unit_species_id()` reading `level_choices['species_id']` and existing arena-entry hooks) and kept `CharacterRecord.level_choices` free of redundant `species_id`/`species_lineage` copies in `finalize_character()`. All 31 BM30a resume tests and BM28 quiet-scene/support tests immediately passed.

### 3. Multi-Hit Floating Number Duplicate React Keys (`BattleScene.tsx`) — Caught by Live Playtesting
- **Symptom:** Kael's 3-hit `Flurry of Blows` against `spear-1` logged React console error `Encountered two children with the same key, num:1:spear-1:dmg` during live Playwright playtesting (`:8094`/`:3094`).
- **Root cause:** `BattleScene.tsx` keyed per-result `burst`, `healburst`, `num`, and `decal` items by `cb.id` + `target.id` without the loop index `i`, colliding whenever multiple hits in one playback landed on the same creature (`Flurry of Blows`, `Eldritch Blast`, `Scorching Ray`).
- **Fix:** Included result index `:${i}` in `burst`, `healburst`, `num`, and `decal` IDs and `seedKey`s in `map-visualizer/components/BattleScene.tsx`, and added a multi-hit stacking regression test (Section 11) in `map-visualizer/lib/combatJuice.test.ts`.

### 4. Reversed Actor/Target Copy on On-Hit Rider Modals (`CombatDecision.tsx`) — Caught by Visual Inspection
- **Symptom:** Visual inspection of `02b_monk_open_hand_modal.png` showed `Goblin spear strikes Kael (Monk)` beneath `OPEN HAND TECHNIQUE`, even though Kael struck the goblin.
- **Root cause:** `CombatDecision.tsx` unconditionally rendered `{trigger.name} strikes {reactor.name}` whenever `trigger_unit_id` was present, assuming every modal with a spotlighted target was a defensive reaction.
- **Fix:** Added `isActorStrikeRider` detection in `map-visualizer/components/CombatDecision.tsx` so on-hit rider modals (`Open Hand Technique`, `Stunning Strike`, `Eldritch Smite`, `Lifedrinker`, `Fire's Burn`, `Frost's Chill`, `Hill's Tumble`, etc.) render `{reactor.name} strikes {trigger.name}` while defensive reactions preserve `{trigger.name} strikes {reactor.name}`.

### 5. Combat Softlock (`400: A playback is still playing`) After `Stone's Endurance` Mid-`Breath Weapon` — Caught by Live Playtesting
- **Symptom:** In live playtesting, when Kael's fire cone triggered Vesper's `Dark One's Own Luck` and Bryn's `Stone's Endurance`, clicking `Use Stone's Endurance` closed the modal with `playback = None`, yet the next portrait click failed with `400: A playback is still playing`.
- **Root cause:** `_hurt(bryn, ...)` set `pending_decision = Stone's Endurance` before `_decide_breath_weapon_shape` called `_queue_ability_playback(...)`, so `_enqueue()` parked the fire-cone playback in `self._playback_queue`. When `_decide_stones_endurance` resolved and returned `self.to_state()`, `_c5_ext_handlers` in `game_decisions.py` did not call `self._advance_queue()`, leaving the fire-cone playback stranded in `_playback_queue` forever.
- **Fix:** Updated `_c5_ext_handlers` dispatch in `engine-backend/game_decisions.py` to call `self._advance_queue()` whenever `pending_decision` and `_pending` are `None` while `_decision_queue` or `_playback_queue` is non-empty, and added regression test `test_breath_weapon_stones_endurance_drains_queued_playback` in `engine-backend/tests/test_c5_species_traits.py`.

### 6. Custom Status Sources in `srd/effects.py` & HUD Icon Border Cleanup
- **Symptom:** `to_state()` raised `KeyError: 'stunning_strike_grazed'` when `srd/effects.py` looked up custom status `spell` IDs directly in `ABILITIES[spell]`; and `patient_defense.png` initially retained a visible square frame border on the contact sheet.
- **Fix:** Added dedicated `UnitEffectView` labels/icons for `stunning_strike`, `stunning_strike_grazed`, `open_hand_addle`, and `frosts_chill` with a safe `ABILITIES.get(spell)` fallback in `srd/effects.py`; applied a 16% interior crop + smooth circular vignette to pure `#000000` in `process_icons.py` and re-verified on the contact sheet and live Abilities drawer.
