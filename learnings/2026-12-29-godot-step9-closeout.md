# Godot 4.7.2 Client — Step 9 (Close the Gaps) Learnings (29 December 2026)

## 1. Real Client Parity Bug Caught by Live F5 Playtest (`Tactical Mind` + `ExpandMap` / `Part.waits()`)

- **Symptom:** During the live F5 `hollowbeck:bargain,drowned_mill:recite` journey in Godot, the Level 3 party arrived in *The Drowned Mill* and Tobren (Fighter 3) failed an exploration check, opening a `pending_decision` (`Tactical Mind`) while `mode == "explore"`. Clicking the map's `Expand` button opened `LargeMap` **on top of** `Questions` and allowed clicking room pins, causing the server to reject the request with HTTP 400 `"Resolve Tactical Mind before continuing."`.
- **Root cause (3 cooperating bugs):**
  1. `game-godot/scripts/story.gd`: `_map()` added `ExpandMap` without registering it via `blocks.Map.waits(b)`, and `_gear()` added `OpenGear` without `blocks.Gear.waits(b)`. While `hud.gd` disabled all registered `Part` controls whenever `questions.open()`, those two sheet-opening buttons stayed enabled.
  2. `game-godot/scripts/part.gd`: `Part.waits()` only checked `not battle.acting`, not `hud.questions.open()`. Consequently, when any `Sheet` (such as `LargeMap`) opened *after* `hud.show_state()`, its freshly built buttons ignored the active `Questions` modal.
  3. `game-godot/scripts/storyplay.gd`: `Storyplay.next(s)` never checked `s.get("pending_decision") is Dictionary` in exploration mode (unlike `autoplay.gd` in combat or `districtplay.gd` checking `pending_check`).
- **Fix:**
  - Added `Part._blocked()` checking `battle.acting or (hud.questions != null and hud.questions.open() and not hud.questions.is_ancestor_of(self) and self != hud.questions)` and wired `Part.waits()` to it.
  - Wrapped `ExpandMap` (`blocks.Map.waits(b)`) and `OpenGear` (`blocks.Gear.waits(b)`), and guarded `LargeMap._build()` with `not hud.questions.open()`.
  - Added `pending_decision` handling in `Storyplay.next(s)` (`question_explore` screenshot + pressing the active decision option).
- **Verification:** Re-ran `hollowbeck:bargain,drowned_mill:recite` live in Vulkan `1920×1080` (`exit=0`, `0` faults, `0` refusals), visually inspected `100_question_explore.jpg` confirming `Tactical Mind` sits cleanly on top while `Equipment & loot`, `Save`, `Expand`, and travel controls are disabled, and confirmed zero regressions in `same_story.mjs` (`418` states, `122,789` buttons, `153,677` texts, `118,235` while-busy checks) and `same_choices.mjs` (`115/115`, `417` states).

## 2. Live Verification of All 6 Overnight-Repaired Regional Encounter Groups (`9959369`, `d756d6b`, `b8f9477`)

All six previously blocked or uncharmed encounter groups were re-verified live in Godot across both mouse (`1920×1080`) and keyboard (`2560×1440`) with `0` faults and `0` refusals, and obsolete workarounds were removed from `game-godot/scripts/regionplay.gd` and `game-godot/tests/same_campaign.mjs`:

1. **Western Wilds (`0415_nixie_sisters` + `0515_lake_king_court`):** both start, withdraw, and settle cleanly (no `nixie_sister` ID mismatch).
2. **Southern Frontier (`1709_weretiger_monolith`):** withdrew and won cleanly with `Weretiger Curse` active and `+3` Stone Viz (no `weretiger_curse_immune` Pydantic crash).
3. **Greywoods & Halfling Shire (`0302_rednut_snakes`):** Bloodied `Swarm of Venomous Snakes` acted across 8+ rounds without crashing (no `attack_die` Pydantic crash); withdrew and won in both mouse and keyboard.
4. **Northeast Wilds (`2201_cursed_castle_fullmoon`):** `Bram` and `Corin` passed Ghost `Horrific Visage` DC 13 WIS save (`"immune for 24 hours"`, no `hv_immune` crash); visually verified `b8f9477`'s `horrific_visage` status icon and singular `1 round` tooltip on `Tamsin`.
5. **Smoking Bay (`2618_ochre_ship`):** withdrew and won while still in `slice1`, cleanly promoting `slice1 → slice2` (no `smoking_bay_slice_mismatch`).
6. **Castle Intrigue (`deep_vault_scriptorium` & `deep_vault_crucible` uncharmed + Shadow live combat autosave):** withdrew and won both fights without `Vault Anchor Charm` (verified max-HP drain on `Vampire Spawn Bite` and `Clay Golem Acid Slam` with zero `_native_reduce_hp_max` `TypeError`, restored on Long Rest), and verified mid-fight live combat autosave after `Vault Shadow`'s `Draining Swipe` (`-1` Strength) resuming across a fresh server restart at bit-for-bit identical Round 3 (`LOG (61)`).

## 3. Operational & Step 10 Notes

- **PowerShell 5.1 stderr handling:** Godot emits benign exit leak warnings (`CanvasItem` / `ObjectDB` RIDs) to stderr even on `exit 0`. Always use `$ErrorActionPreference = 'Continue'` with explicit `$LASTEXITCODE` checks in verification harnesses.
- **Transient server 500 under heavy 12-way concurrency:** In the 54-player `same_campaign.mjs` run, player 34 (`errands of Western Wilds, part 1`) hit one HTTP 500 `Internal Server Error`; running `WAYS=34` immediately passed (`83` states, goal `25/25`, `all the same`). All `4,791 + 83` states matched browser components with `0` differences.
- **Standalone packaging (`tools/pack.py`):** `2,636.2 MB` (`4,643` files, `2,324.2 MB` `.pck`) passed both `tests/packed.py --limit 180` and a packed Blackmarsh campaign save/resume run from a foreign folder with Windows-only `PATH` (`0` project files opened, `0` path leaks, `0` lingering processes). Before Step 10 installer packaging:
  - Decide whether to exclude unplaced review scenery models (`76` of `86` Rounds 1–3 models beyond the `10` placed live by `0f47f12`) and review scenes (`scenery.tscn`, `hairstyles.tscn`, `placements.tscn`) in `export_presets.cfg`.
  - Resolve every `⚠` item in `game-godot/RIGHTS.md` (especially *Blackmarsh* CC-BY-4.0 startup attribution, AI-generated art disclosure/clearing, 16 packed shop-photo items, and Mixkit sound licensing).
  - Switch `battle-trial.exe` from the `180.9 MB` Godot editor binary to the smaller Godot 4.7.2 Windows export template and freeze the server into a standalone consoleless executable.

Rules mechanics verified against `rules/SRD_CC_v5.2.pdf` (Fighter → Tactical Mind; Monster stat blocks for Swarm of Venomous Snakes, Ghost, Weretiger, Shadow, Vampire Spawn, and Clay Golem). See repository `NOTICE` for required CC-BY-4.0 attribution.
