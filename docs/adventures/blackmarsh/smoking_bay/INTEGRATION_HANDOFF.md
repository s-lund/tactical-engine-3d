# Blackmarsh — Smoking Bay Exploration & Viz (L8–12): Integration Handoff

## 1. Branch & Isolation Status

- **Worktree:** `c:\Users\big10\projects\tactical-engine-smoking-bay`
- **Branch:** `feat/blackmarsh-smoking-bay` (branched cleanly from `master` commit `576173db`)
- **Schema & Package Invariants Preserved:**
  - `CURRENT_SCHEMA = 13` unchanged.
  - `Unit.model_fields` closed (all underwater breath/whelm/freeze state stored in `Unit.spell_modifiers`).
  - `registered_districts()` untouched (`blackmarsh_undercastle`, `blackmarsh_undercastle_l2`, `blackmarsh_botanical`).
  - `optional_arc_packages()` expanded cleanly from 7 → 9 (`blackmarsh_smoking_bay_slice1`, `blackmarsh_smoking_bay_slice2`).
  - `assets_index.json` updated cleanly with Smoking Bay Art Waves 1–2 (`6` bespoke 16:9 scenes, `water_elemental` 4-pose + portrait, `dragon_turtle` 4-pose + portrait, `giant_sea_serpent` portrait, `crystalline_skeleton` portrait).

## 2. New Engine Primitives Shipped (Reusable Across Future Maritime/Planar Arcs)

| Module | Public Surface | SRD 5.2 Citation |
|---|---|---|
| `engine-backend/srd/underwater.py` | `is_weapon_impeded_underwater`, `is_ranged_beyond_normal_underwater`, `underwater_attack_modifiers`, `underwater_fire_resistance_applies`, `swim_movement_cost_per_foot`, `rough_water_athletics_dc`, `max_hold_breath_rounds`, `advance_breath_turn`, `clear_suffocation_on_breath`, `assess_dive_readiness` | `rules/SRD_CC_v5.2.pdf` pp. 16, 189 |
| `engine-backend/adventure/viz_economy.py` | `VizLedger`, `grant_viz` (idempotent), `spend_viz_for_spell` (slotless `N` Viz = level `N`), `craft_viz_item` (`100 gp/Viz`), `sell_viz_to_mazardan` (`200 gp/Viz`), `join_viz_club` (`1,000 gp` / invitation), `infuse_submerged_pillar` (`2410` tiers 2/4/6) | Blackmarsh `Blackmarsh_Ver_11.rtf.txt` L43–46, L133, L250–259, L386 |
| `engine-backend/adventure/lunar_calendar.py` | `ROUNDS_PER_DAY = 14400`, `LUNAR_CYCLE_DAYS = 28`, `lunar_state_for_round`, `is_full_moon_round`, `rounds_to_advance_to_full_moon`, `count_full_moons_crossed`, `full_moon_cycle_key` | Deterministic from `elapsed_rounds` (zero wall-clock) |
| `engine-backend/srd/creatures_smoking_bay.py` | 13 exact unmodified SRD 5.2 stat blocks (`WATER_ELEMENTAL` p. 334, `DRAGON_TURTLE` CR 17 p. 278, Sharks, Merfolk, Merrow, Giant Octopus, Plesiosaurus, Chuul, Harpy, Archmage, Stone Golem) + 10 X1 Smoking Bay adaptations + pure combat resolvers | `rules/SRD_CC_v5.2.pdf` pp. 270–356 |
| `engine-backend/game_smoking_bay.py` | `SmokingBayCombatMixin` (`configure_underwater_arena`, `start_turn_underwater_tick`, `attempt_escape_whelm`, `apply_underwater_combat_modifiers`, `water_elemental_cold_check`, `resolve_dragon_turtle_steam_breath`) | Live 3D `GameSession` combat integration |

## 3. Campaign & Visualizer Wiring

- **Backend Integration:**
  - `engine-backend/adventure/smoking_bay_operations.py` — 10-hex deterministic session (`0913`, `1107`, `0909`, `1112`, `1816`, `2618`, `2114`, `2410`, `2416`, `2714`, `1914`), Schema-13 payload export/import, idempotent XP/Viz grants, and K1/K3 ledger updates.
  - `engine-backend/campaign_arcs_smoking_bay.py` — binds Smoking Bay onto `PlayerCampaignSession` via `district_services.elapse`, `_build_arc_arena` + `configure_underwater_arena`, `StoredArcRecord.smoking_bay_*`, Castle Blackmarsh hub hook (`enter_smoking_bay`), and backend-authoritative `SmokingBayArcView`.
  - `engine-backend/adventure/k1_factions.py` — added `faction.bm.azure_court`, `faction.bm.ochre_empire`, `faction.bm.viz_club`, and `BLACKMARSH_SMOKING_BAY_KNOWLEDGE` (Rumors 7, 14, 17 + 7 Smoking Bay intel leads).
  - `engine-backend/adventure/k3_travel.py` — added `BLACKMARSH_SMOKING_BAY_CLOCKS` (`clock.bm.2114.full_moon_pilgrimage`, `clock.bm.2714.crystalline_rebuild`, `clock.bm.2618.ochre_salvage`).
  - `engine-backend/models.py` — additive `GameState.underwater: bool = False` and `GameState.underwater_depth_feet: int = 0`.
- **Reviewed Text & Fixtures:**
  - `docs/writing/blackmarsh-smoking-bay.md`
  - `content/text/blackmarsh_smoking_bay_slice1.yaml` (16 approved assets)
  - `content/text/blackmarsh_smoking_bay_slice2.yaml` (13 approved assets)
  - `engine-backend/adventure/fixtures/development/blackmarsh_smoking_bay_slice1.yaml` & `slice2.yaml`
- **Frontend Visualizer (Dumb Renderer Only):**
  - `map-visualizer/lib/campaign.ts` & `map-visualizer/lib/types.ts` — `SmokingBayArcView`, `GameState.underwater`, `GameState.underwater_depth_feet`.
  - `map-visualizer/components/RegionalArcPanels.tsx` — `SmokingBayArcWorkspace` rendering lunar phase badge, Viz ledger, 2410 pillar tier, dive-readiness warnings, site progress, charters, actions, and K1/K3 dossiers.
  - `map-visualizer/components/CampaignHUD.tsx` & `map-visualizer/app/page.tsx` — Smoking Bay switcher/workspace integration + live underwater combat indicator badge during 3D battles.

## 4. Merge & Follow-Up Notes

1. Reconcile additive entries in `assets_index.json`, `models.py`, `demo_catalog.py`, `game_demos.py`, `map-visualizer/lib/types.ts`, and `PLAN.md` against `master` (`11372751`), then regenerate `map-visualizer/lib/generated-assets.ts` and `map-visualizer/public/assets/assets_index.json` via `scripts/sync_assets.py --write`.
2. **Done vs. Not Done art tracking:** [`ART_SPECS.md`](ART_SPECS.md) and [`PLAN.md`](PLAN.md#5-current-status-snapshot-14-december-2026--done-vs-not-done) record the exact remaining sprite queue (`giant_sea_serpent` 11 frames, `crystalline_skeleton` 21 frames, Wave 3 NPCs `azure_king`/`sapphire_enchantress`/`lord_travvarn`/`archon_devers`, and optional secondary site scenes).
3. Run post-merge local verification (`scripts/sync_assets.py`, `scripts/check_invariants.py`, `scripts/text_assets.py`, backend pytest suites, and `tsc --noEmit`) before pushing with `[skip ci]`.
