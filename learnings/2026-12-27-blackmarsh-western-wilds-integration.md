# Learnings — Blackmarsh Western Wilds & Oldan Hold Integration (27 December 2026)

## Context

Implemented the 9-hex **Western Wilds & Oldan Hold (L6–11)** Blackmarsh campaign arc across Slice 1 (`0217`, `0318`, `0211`, `0413`, `0415`, `0515`) and Slice 2 (`0105`, `0616`, `0214`), adding `faction.bm.northern_company`, closing 5 unwired rumors (`01` FALSE, `02` TRUE, `11` FALSE, `16` TRUE, `19` TRUE), connecting Oldan Hold's 200 gp/Viz market bidirectionally to Smoking Bay's `VizLedger`, grounding verbatim SRD 5.2 stat blocks (`rules/SRD_CC_v5.2.pdf` pp. 261, 279–280, 287, 292, 295–296, 299, 319, 346), and shipping 46 bespoke 2D assets (7 four-pose 8-direction sprite suites, 8 portraits, 10 scene plates + region map).

## Root Causes & Fixes

### 1. Lazy K1/K3 seeding keeps pre-existing arcs and `combat_rules_v1` byte-identical
- **Symptom:** Adding `faction.bm.northern_company`, Western Wilds knowledge entries, K3 clocks, and K3 large forces directly into the shared Blackmarsh baseline ledgers caused `k3_western_wilds_large_forces_incomplete` when entering Ostrobard/Dragon Mountain and risked altering historical regional snapshots in `combat_rules_v1`.
- **Root Cause:** Pre-existing arc sessions only merge baseline K1/K3 dictionaries (`BLACKMARSH_FACTIONS`, `BLACKMARSH_CORE_KNOWLEDGE`, `BLACKMARSH_CORE_CLOCKS`, `BLACKMARSH_BASELINE_LARGE_FORCES`), while campaign-wide ledger validators needed to recognize `faction.bm.northern_company` once present.
- **Fix:** Split Western Wilds K1/K3 definitions (`BLACKMARSH_WESTERN_WILDS_FACTIONS`, `BLACKMARSH_WESTERN_WILDS_KNOWLEDGE`, `BLACKMARSH_WESTERN_WILDS_CLOCKS`, `BLACKMARSH_WESTERN_WILDS_LARGE_FORCES`) from the baseline core, seeded them lazily only when entering or acting inside `western_wilds` (or if already present on resume), and passed `factions=BLACKMARSH_ALL_FACTIONS` to `validate_faction_ledger` across `campaign_state.py`, `campaign_regions.py`, and `borders_operations.py`.
- **Verification:** `206/206` SQLite migration, live-checkpoint, and Dragon Mountain integration tests plus `5/5` frozen `combat_rules_v1` replay fixtures passed with zero regressions.

### 2. Multi-shape regional checkpoint verification (`v4` with lossless `v3`/`v2`/`v1` fallback)
- **Symptom:** Extending `RegionalSnapshot` with `western_wilds` changed canonical digest shape from `"v3"` to `"v4"`, which could fail verification of historical `"v3"` / `"v2"` / `"v1"` checkpoints and manual saves.
- **Fix:** Updated `campaign_regions.py` to emit shape `"v4"` while exposing `historical_digest_shapes()` (`"v3"`, `"v2"`, `"v1"` strictly when omitted arcs are empty), and verified `region_sha256` and `regional_combat_digest` across `("v4", *region.historical_digest_shapes())` in `campaign_live_checkpoint.py`, `campaign_combat.py`, and `campaign_manual_saves.py`. Added strict downgrade refusal (`western_wilds_cannot_downgrade_to_baseline_v1`) when Western Wilds progress exists.

### 3. Missing `facing_toward` import in `engine-backend/game_monsters.py`
- **Symptom:** Firing directional Black Dragon Acid Breath lines raised `NameError: name 'facing_toward' is not defined` at `game_monsters.py:1670`.
- **Fix:** Imported `facing_toward` from `combat` in `game_monsters.py` and covered directional Acid Breath targeting in `engine-backend/tests/test_creatures_western_wilds.py`.

### 4. Quadruped 8-direction sprite sizing and foot-contact leveling (`check_sheet.py`)
- **Symptom:** Initial `build_sheet.py` runs failed `check_sheet.py` on `giant_boar` (wide quadruped bodies clamped vertically when built at bipedal target height) and 4 isolated frames with slightly uneven bottom-foot contact.
- **Fix:** Set `giant_boar` target height to `128` px (matching quadruped proportions), tuned `lake_king/attack` build height to `203` px, and added minimal source-frame foot-leveling in the build script. Achieved `28/28` `check_sheet.py` PASS (`0` failures) across all 7 combatant sprite suites (224 frames).

### 5. Live Playwright visual inspection caught two defects invisible to unit tests
- **Defect A — Raw `"WW"` status badge over hero billboards and portraits:** Adding `"ww_acid_res"` and `"ww_viz_alloy_edge"` conditions to heroes without registering them in `srd/effects.py:_BUFF_ROWS` caused `collect_unit_effects()` to emit `label="Ww Acid Res"`, `icon=""`, which `UnitStatusIcons.tsx` and `PartyPortraitBar.tsx` truncated to `"WW"` chips above all four heroes in `ww10b_0214_black_dragon_3d_combat.png`.
  - **Fix:** Registered `"ww_acid_res"` (`acid_ward`, icon `protection_from_energy`) and `"ww_viz_alloy_edge"` (`viz_alloy_edge`, icon `magic_weapon`) in `engine-backend/srd/effects.py:_BUFF_ROWS`. Re-captured and inspected `ww10b` and `ww10c` confirming the glowing emerald elemental-ward icon and `"Acid Ward · Bolzak Acid-Ward / Viz Acid Mantle: Resistance to Acid damage"` action-bar label.
- **Defect B — Stale location portrait name at Ruchill Burn (`0616`):** Reusing the `earth_elemental` portrait key at `loc.bmww.ruchill_burn_0616` labeled the portrait `"Daur Anthar Guardian"` instead of a Ruchill Burn bridge guardian in `ww09_0616_ruchill_burn.png`.
  - **Fix:** Added a distinct `"gorge_elemental"` portrait entry (`"Gorge Bridge Guardian"`, `"Ruchill Burn Earth Elemental"`) for `loc.bmww.ruchill_burn_0616` in `engine-backend/campaign_arcs_western_wilds.py`, added a regression test covering both fixes in `engine-backend/tests/test_western_wilds_campaign_integration.py`, and visually re-verified `ww09_0616_ruchill_burn.png`.
