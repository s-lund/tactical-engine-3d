# Learning: Tier 4 (L13–L20) Progression, Schema 14 & Live Playtest Root Causes (1 January 2027)

Rules authority: `rules/SRD_CC_v5.2.pdf` (Character Advancement p. 23, Classes pp. 27–83, Epic Boon Feats p. 88, Spell Scrolls pp. 241–242; attribution in `NOTICE`).

## Key Root Causes Uncovered & Resolved

1. **Zero-range sense trap in `srd/hide.py` (`observer_can_see`):**
   - **Symptom:** `test_bm29_monster_web.py::test_same_id_contact_awareness_never_grants_native_web_sight` failed because a Giant Spider sharing a tile (`dist_sq == 0`) with an Invisible hero suddenly saw through Invisibility.
   - **Root cause:** `dist_sq <= tier4_sense_range_squares(observer, "blindsight")` evaluated `0 <= 0 -> True` when the observer had no blindsight (`range == 0`).
   - **Fix:** Always require `range_sq > 0 and dist_sq <= range_sq` for both `blindsight` and `truesight`.

2. **Wizard L18 Spell Mastery & L20 Signature Spells always-prepared collision during live `LevelUpAction`:**
   - **Symptom:** Discovered during live Playwright L18→L20 playtesting — confirming a Wizard's Level 18 (`spell_mastery_1`/`spell_mastery_2`) or Level 20 (`signature_spells`) review with recommended choices failed with `ValueError: Always-prepared spells are additional grants; choose other prepared spells.`
   - **Root cause:** `apply_level_choices` wrote the newly chosen Mastery/Signature spells into `upgraded.level_choices` before `apply_choices` validated `action.selection`, which had been generated from `choice_view` before those spells became always-prepared.
   - **Fix:** Added `reconcile_newly_always_prepared(before, after, selection, target_level)` in `engine-backend/srd/spell_access.py` and called it in both `adventure/world.py` and `adventure/district_progression.py`. Only spells newly promoted by the current level-up's choices (`now_always - prev_always`) are moved out of `selection.prepared` and backfilled from eligible non-always-prepared spells, preserving strict rejection for pre-existing always-prepared duplicates. Regression-tested in `test_c5_l13_l20_progression.py`.

3. **`srd/spell_lists.json` insertion order governs `recommended()` stability:**
   - **Symptom:** `test_spell_closeout_l6.py::test_exploration_cast_costs_one_slot_reads_cleanly_and_reloads[contingency]` failed because `false_life` disappeared from an L11 Wizard's recommended prepared spells.
   - **Root cause:** Re-writing `spell_lists.json` with alphabetically sorted keys moved `alarm`/`burning_hands`/`charm_person`/`chromatic_orb` ahead of `false_life` (originally index 27).
   - **Fix:** Preserve original key ordering for existing spells in `srd/spell_lists.json` and append newly added L7–L9 spells at the end.

4. **`srd/effects.py` `wind_walk` `"permanent": True` ordering & condition icon parity:**
   - **Symptom:** `test_c5_wind_walk.py:340` reported `"Cloud form. 0 min left."` instead of `"Cloud form. 8 h 0 min left."`; Godot `same_choices` reported a browser-only `"Fl"` text badge on `giant_insect_wasp`.
   - **Root causes:** (a) Clearing `rounds = None` for `effect.get("permanent")` ran *before* `wind_walk.status_detail(unit, rounds or 0)`, which reads `rounds` from the permanent source before clearing it. (b) `"flying_capable"` and Tier-4 buff conditions (`"holy_nimbus"`, `"superior_defense"`, `"dragon_wings"`, `"etherealness"`, `"natures_veil"`) lacked `_BUFF_ROWS` entries, causing `PartyPortraitBar.tsx` to fall back to a 2-letter monogram (`"Fl"`).
   - **Fix:** Handle `wind_walk` before the generic `permanent` clear, and add `_BUFF_ROWS` entries with proper icons and non-duplicated details for `flying`, `flying_capable`, and Tier-4 buffs.

5. **Schema 14 (`_v13_to_v14`), `suite_registry.py` heuristic classification & MRO zero-override invariant:**
   - **Schema 14:** Legacy migration tests synthesize historical v4/v5/v6/v7/v8/v12 payloads by dumping a current `CampaignRecord` and popping newer fields; every synthetic legacy fixture must also pop `SCHEMA14_UNIT_DEFAULTS`, and `campaign_manual_saves._legacy_shape` must strip default `spell_slots_7..9` for versions `< 14`.
   - **Suite targeting trap:** Importing `game_botanical_scene_elapsed` inside `test_schema13_persistence.py` caused `suite_registry.classify_test_file` to reclassify it from `blackmarsh_campaign` into `blackmarsh_measured`, breaking `test_suite_targeting.py`. Iterating `party.units.values()` directly kept its suite classification intact.
   - **MRO zero overrides:** `test_combat_dispatch.py::test_gamesession_mro_overrides_retired_to_zero` enforces zero multi-class method overrides across `GameSession.__mro__`; keeping `EpicBoonMixin` as sole owner of `_resolve_blink_steps` and `_resolve_merge_with_shadows` and documenting both `EpicBoonMixin` and `C5Tier4Mixin` in `docs/restructuring/combat-boundaries.md` satisfies both dispatch and trace boundary invariants.

6. **Paladin L14 Restoring Touch, Druid L15 `hurl_flame` range & `NEXT_DIST_DIR` hygiene:**
   - Paladin L14 `Restoring Touch` must permit `lay_on_hands` targeting full-HP allies afflicted with `RESTORING_TOUCH_CONDITIONS` or `poisoned` in both `srd/abilities.py` (`legal_targets`) and `game_ability_dispatch.py`.
   - Druid L15 `Improved Elemental Fury` (`+300 ft` cantrip range) must include `hurl_flame` inside `_in_range` (`srd/abilities.py`) as well as `srd/c5_tier4.py`.
   - Isolated Next.js runs using `NEXT_DIST_DIR=.next-*` auto-append that dist dir to `map-visualizer/tsconfig.json`; always snapshot/restore `tsconfig.json` and ignore `.next-*/**` in `eslint.config.mjs`.

7. **Follow-up audit closeout traps (2 January 2027):**
   - **Wand RNG ordering in `game.py::_resolve_magic_missile`:** Moving `self._spend_cast(caster, ability)` ahead of the dart loop caused the Wand of Magic Missiles last-charge d20 destruction roll to consume the first scripted dart roll in `test_w5_content_items.py` and `test_f2_rewards.py`. Keep `_spend_cast` after the dart loop and clear `overchannel_cast_spell=None` explicitly before rolling darts (and likewise in `_resolve_mind_spike`).
   - **Frozen `campaign_player.py` vs Blackmarsh L7–L9 slots:** `tests/test_gear_pool.py::test_frozen_contract_files_unchanged` enforces `git diff HEAD` = empty on `campaign_player.py`. Keeping `campaign_player.py` byte-identical to `HEAD` and appending missing `Level 7..9 spell slots` in a `PartyHero` `@model_validator(mode="after")` in `engine-backend/campaign_api_models.py` surfaces L7–L9 slots in Blackmarsh `CampaignHUD` without touching the frozen file.
   - **Live visual QA caught `Sacred Flame` log math omission:** When Cleric L7/L14 Potent Spellcasting added `+WIS` (`+5`) to `Sacred Flame`, `combat_log.format_save_line` still printed `Sacred Flame 3d8 = 1+8+1 = 15 radiant` without `+5`. Adding an optional `damage_modifier: int = 0` parameter to `format_save_line` prints `Sacred Flame 3d8+5 = 8+2+8 +5 = 23 radiant` while keeping `damage_modifier == 0` callers byte-identical.
8. **Godot Parity Sweep (`game-godot/tests/run_all.py`) Caught Three Cross-Client Bugs:**
   - **`same_sounds` Tier-4 audio drift (`game-godot/scripts/sounds.gd`):** Adding L13–L20 abilities (`holy_nimbus`, `sunburst`, `fire_storm`, `meteor_swarm`, `finger_of_death`, `power_word_kill`, `forcecage`, `befuddlement`, `weird`, `power_word_stun`, `dominate_monster`, `hurl_through_hell`, `quivering_palm`, `overchannel`, `wish`, `dragon_wings`, `foresight`, `etherealness`, `superior_defense`, `natures_veil`, `natures_sanctuary`, `nature_magician`, `merge_with_shadows`, `stroke_of_luck`, `blink_steps`) to `map-visualizer/lib/combatAudioProfile.ts` requires mirroring the same entries in `game-godot/scripts/sounds.gd` (`KINDS`, `BUFFS`, and `kind_of` fireball check). After syncing, `same_sounds` passes 2,400/2,400 cases with 0 differences.
   - **Latent `district_w4.py:1656` torch ignition crash (`LIGHTS["torch"]["fuel_rounds"]`):** `srd.carried_light.LIGHTS["torch"]` is a `(bright, total)` tuple `(4, 8)`, not a dict. Random `Castle Intrigue by chance, part 2` exploration triggered `prestidigitation` `ignite`, raising `TypeError`. Fixed to `ONE_HOUR_ROUNDS` (`600`, SRD 5.2 Torch) with regression coverage in `tests/test_district_w4_utility.py`.
   - **IEEE-754 `.05 lb` weight rounding drift (`CampaignHUD.tsx` / `EquipmentPanel.tsx` vs `gear.gd`):** On `100.05`, `108.05`, `110.05`, JS `Number.prototype.toFixed(1)` uses the exact float64 value (`100.049999999999997...` → `"100.0"`) while Godot `"%.1f"` rounds to `"100.1"`. Standardizing both clients on `round(weight * 10) / 10` (`(Math.round(row.weight * 10) / 10).toFixed(1)` in TS and `round(r.weight * 10.0) / 10.0` in GDScript) yields 0 differences across all 100,001 two-decimal weights in `0.00..1000.00`.
