# M1–M6 Missing Assets Sequential Integration & Live Visual QA (18 December 2026)

## Context
Six parallel art-generation commits (`14ad6f6b`, `43e5da81`, `a82b9326`, `5ce32e5b`, `8ac57ba5`, `794fef0c`) landed 90 asset deliverables across Smoking Bay bosses, scenes/portraits, SRD 5.2 summons, player class appearances (`dwarf_paladin`, `woodland_druid`), projectiles, HUD ability icons, adventure item icons, and document plates. Sequential integration merged manifests, wired backend/frontend runtime usage, and ran live Playwright visual verification.

## Key Engineering Lessons

1. **Freeze-safe bow/crossbow projectile wiring without modifying frozen SRD modules:**
   - `engine-backend/srd/equipment.py`, `engine-backend/srd/sheets.py`, and `engine-backend/srd/monsters.py` are hashed in historical Blackmarsh authoring and import-procedure freeze manifests (`candidate-contract-freeze.json`, `candidate-contract-v2-freeze.json`, `candidate-contract-v3-freeze.json`, `imports/v2/procedure-freeze.json`).
   - Rather than modifying or refreshing any freeze manifest, all bow/crossbow attacks retain their frozen `projectile_style="missile"` / `projectile_asset="mage_bolt"` defaults on `Unit`, and non-frozen `models.weapon_projectile_asset(unit)` resolves `"crossbow_bolt"` or `"arrow"` at `ProjectileSpec` construction time in `game.py`, `game_c5_rogue.py`, `game_wave_c.py`, and `game_authored_object_attack.py`. All 17 freeze checks (127 hashed files) remain 100% green.
   - Rules authority: Equipment -> Weapons (`rules/SRD_CC_v5.2.pdf` p. 91; attribution in `NOTICE`).

2. **SwiftShader R3F `<Suspense>` texture-upload latency on `?pose=` checks:**
   - During headless Playwright checks with `--use-angle=swiftshader`, loading a `?check=<kind>&pose=<attack|defend|hit>` scene containing Large `2×2` summons (`otherworldly_steed`, `draconic_spirit`) alongside the party and monsters uploads multiple `2048×256` PNG spritesheets simultaneously. A 3-second wait after `load` can capture the canvas before `<Suspense>` finishes resolving billboards, leaving only ground tiles and selection rings visible.
   - Waiting ~7–8 seconds (or waiting until billboard textures settle) yields crisp renders across all 4 camera yaws and combat poses; always read every captured PNG via `read_file` to catch mid-Suspense frames immediately.

3. **W4 icon promotion cache-busting and visual confirmation:**
   - Model 6 staged 15 upgraded W4 painted spell icons under `assets/sprites/abilities/icons/staged_m6/` (`alarm`, `animal_messenger`, `arcane_lock`, `arcanists_magic_aura`, `continual_flame`, `create_or_destroy_water`, `detect_thoughts`, `enthrall`, `gentle_repose`, `illusory_script`, `magic_mouth`, `message`, `purify_food_and_drink`, `rope_trick`, `zone_of_truth`). Promoting them into `assets/sprites/abilities/icons/`, bumping `"version": 2` in `assets_index.json`, and running `scripts/sync_assets.py --write` cleanly replaced the older placeholders without leaving stale browser caches.

## Verification Summary
- `scripts/verify.py --without-backend`: PASS (`1,810/1,810` image decodes, `905` indexed asset entries, `17/17` freezes, `15/15` frontend tests, strict TypeScript, 0-warning ESLint, `151` demo aliases, legal/repo invariants).
- Backend pytest: targeted suites covering asset validation, M1–M6 wiring (`tests/test_m1_m6_asset_wiring.py`), Smoking Bay creatures & campaign integration, Blackmarsh opening/undercastle/lower-works presentation, regional arcs, C2/C5 classes/spells/summons, and Character Creator all PASS.
- Live isolated Playwright QA (`:3095`/`:8095`, disposable `ENGINE_DATA_DIR`): Check B (4 yaws × all poses for all 8 new `UnitKind`s), Check C (3:4 portraits in Party Bar, Initiative Bar, and right-click `river_bandit` inspect card), Character Creator Confirm step (`Dwarf Paladin` & `Woodland Druid`), live HUD spell drawer icons, 56/56 + 15/15 browser HTTP 200 image decodes, and Smoking Bay Slice 1 & 2 scenes/portraits/`1280×720` + live 3D `1112` Giant Sea Serpent & `2714` Crystalline Skeleton combats — all PNGs visually inspected via `read_file` with 0 console/HTTP/broken-image/overflow errors.
