# 2026-12-11 — Blackmarsh Raven Pressure & Resistance (L6–10) Integration, Art & Playtest

## Goal
Complete Phase 2 sequential integration for **Blackmarsh — Raven Pressure & Resistance (L6–10)** (`1602`, `1905`, `1701`, `1911`, `2109`, `2207`, `2306`, `1807`) on isolated branch `feat/blackmarsh-raven` (`c:\Users\big10\projects\tactical-engine-raven`): wire live SRD 5.2 Hydra/Fire-gear/commander mechanics, mount Schema-13 K1/K3 & normal campaign UI, create native Huge `3×3` Hydra 4-pose sprites and Raven art, run live isolated Playwright visual/playtest QA (`:8097`/`:3097`), and close out documentation cleanly without triggering GitHub Actions before 2027-01-01 or disturbing uncommitted edits on `master`.

## Key Prompts & Generation Specs Recorded

### 1. Huge `3×3` Five-Headed Marsh Hydra (`assets/sprites/enemies/hydra/` & `assets/sprites/portraits/hydra/`)
- **Visual identity:** Olive-slate reptilian scales with segmented tan-grey ventral plates, five distinct horned dragon-like heads with spiny cheek frills (strictly 5 heads in idle/attack/defend/hit), four thick clawed feet, long spiked tail, ~40° elevated isometric tactical view on pure `#000000` background with zero shadows or VFX.
- **Sequential generation order (1 image per tool call to avoid 503 capacity contention):**
  1. `hydra_0_S`..`hydra_7_SE` (idle), followed by 3:4 oil-painted bust `hydra_portrait.png` (`384×512`).
  2. `hydra_attack_0_S`..`hydra_attack_7_SE` (lunging central/outer strikes anchored in place).
  3. `hydra_defend_0_S`..`hydra_defend_7_SE` (low coiled brace, tails & claws dug in, menacing perimeter fan).
  4. `hydra_hit_0_S`..`hydra_hit_7_SE` (staggered backward torso twist, lifted forepaw, asymmetrical recoiling necks & gaping jaws).
- **Post-process (`void_seeds.json`):** Automated interior `max(r, g, b) <= 8` 4-connected pocket scan (`>= 400 px`) across 31 frames with enclosed neck/tail loops -> `build_sheet.py --void-seeds` -> contact sheet visual sign-off -> `assets_index.json` (`SRD 5.2 (p. 308): NOTICE`) -> `sync_assets.py --write`.

### 2. Complete Raven Scenes, State Variants & Portraits (`assets/scenes/blackmarsh_raven/`, `assets/sprites/portraits/`)
- Generated sequentially (`3:2` -> `1536×1024` RGB scenes; `3:4` -> `384×512` portraits) in weathered low-fantasy CRPG oil style, zero embedded text:
  - **19/19 Maps, Scenes & Variants:** `raven_region_map-v1.png`, `raven_hq_map-v1.png`, `wessex_keep-v1.png`, `rinisar_ridge-v1.png`, `rinisar_camp-v1.png` (`_split-v1`, `_cleared-v1` continuity variants), `hydra_approach-v1.png`, `hydra_cave-v1.png` (`_cleared-v1`, `_sealed-v1` continuity variants), `bateater_hollow-v1.png`, `tribute_gate-v1.png`, `tribute_hall-v1.png`, `bloodcrusher_ledge-v1.png`, `taldane_ridge-v1.png`, `raven_ravines-v1.png`, `raven_stockade-v1.png`, `elana_sanctum-v1.png`.
  - **9/9 HUD & Dialogue Portraits (`384×512` 3:4 RGB, `NPC_PORTRAITS`):** `bedewald_atheling`, `rinisar_anothil`, `hydra`, `bateater_elder` (`Elder Grak`), `kinkaris`, `king_suduk`, `shaman_gmung`, `tarn`, and `autarch_elana`.
- **Staged Sprite Package Status (`partial_quota_paused`):** `autarch_elana` `idle` (`8/8` `check_sheet.py` PASS) and compact `attack` (`8/8` `check_sheet.py` PASS, optional `6_E` strict East profile polish noted) staged source-only under `assets/sprites/enemies/autarch_elana/proposed-bindings.json`; `defend`/`hit` and remaining `ART_SPECS.md` §3 enemy sprite packages (`orc_warrior`, `kinkaris`, `king_suduk`) hit HTTP 429 `RESOURCE_EXHAUSTED` and remain queued behind verified `RAVEN_PHASE1_KINDS` humanoid stand-ins.

## Same-Agent `text-authoring` & UI Copy Review
- Reviewed newly added UI labels and HUD copy in `map-visualizer/components/RegionalArcPanels.tsx` and `campaign_arcs.py`:
  - Filtered `raven.quests` badges in `RavenArcWorkspace` to exclude `"unavailable"` entries (caught by visual inspection of `raven_1602_supplies_1280.png`).
  - Verified `"Wessex Fire & Relief Stores"`, `"Oil Flask (+5 Fire)"`, `"Alchemist's Fire (1d4 + Burn)"`, `"Lit Torches"`, `"1807 HQ Bounded Levers"`, `"Withdraw & Regroup"`, `"Raven Pressure · Slice 1 (L6–8)"`, and `"Slice 2 (L8–10)"` contain zero Wizards/D&D trademarks, zero fake mechanics, and clear alignment with `content/text/blackmarsh_raven.yaml`.
  - Reviewer disclosure: Same-agent check against `docs/writing/guide.md` and live `1280×720` / `1440×900` Playwright screenshots.

## Live Verification Summary (Re-verified After Final Edit Below)
- Isolated Playwright Check B/C (`?check=hydra` 4 yaws × 4 poses + 3:4 portrait in Initiative) & Slice 1 (`1602` Wessex Keep / Fire Gear / `1905` / `1701` live 3D Hydra battle + `Withdraw & Regroup`) + Slice 2 (`1911` / `2109` / `2207` Suduk / `1807` Elana Sanctum + `K1`/`K3` tabs) on ports `:8097`/`:3097`, plus the 12-screen showcase across all new `1602`–`1807` portraits, scenes, and `raven_hq_map-v1.png` on ports `:8098`/`:3098`, all inspected via `read_file` with `0` console/page/HTTP/image errors.
- Full repository verification (`scripts/verify.py`, all 315 backend test files, `1466/1466` decoded images, `733` manifest entries, TS/ESLint, 17 freezes, invariants) executed cleanly on `feat/blackmarsh-raven`.
