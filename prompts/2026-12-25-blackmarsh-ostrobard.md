# Prompt Record — Blackmarsh Ostrobard Heartland & Dragonbane (25 December 2026)

## User Request

> work on (and finish)
> Ostrobard Heartland & Dragonbane (7 hexes): 1305 Muncaester & Duke Caedwine, 1506 Ethanfeld & the Dragonbane Company, 1302 Camden iron mines, 1002 Wedmor cattle settlement, 1103 Centaur cattle rustlers, 1503 Hippogriffs at Egbert's farm, 1706 Rocs & dead young dragon.
>
> while we are moving the engine to 3d, still create the sprite maps as foundations for the 3d modelling.
>
> Make reasonable assumptions for other elements, no need to ask me.

## Delivered Scope

- **Planning, rules, writing & balance:** `docs/adventures/blackmarsh/ostrobard/{PLAN.md,GRILL_DECISIONS.md,X2_BALANCE_REVIEW.md}`, `docs/writing/blackmarsh-ostrobard.md`, `content/text/blackmarsh_ostrobard_slice{1,2}.yaml`, `engine-backend/adventure/fixtures/development/blackmarsh_ostrobard_slice{1,2}.yaml`, `engine-backend/adventure/{ostrobard_balance.py,ostrobard_operations.py}`.
- **SRD 5.2 creatures & live combat traits:** `engine-backend/srd/creatures_ostrobard.py`, `srd/creatures_legacy.py`, `srd/opportunity.py`, `game_monsters.py`, `models.py`, `demo_catalog.py`, `game_demos.py`.
- **Campaign & persistence integration:** `campaign_arcs_ostrobard.py`, `campaign_arcs.py`, `campaign_arc_contract.py`, `campaign_regions.py`, `campaign_api_models.py`, `campaign_live_checkpoint.py`, `campaign_packages.py`, `adventure/{k1_factions.py,k3_travel.py}`.
- **Frontend workspace & type parity:** `map-visualizer/components/regions/OstrobardArcWorkspace.tsx`, `CampaignHUD.tsx`, `RegionalArcPanels.tsx`, `lib/campaign.ts`, `lib/generated-api.ts`, `lib/generated-assets.ts`, `lib/assets.test.ts`, `lib/api-contract.test.ts`.
- **Bespoke art & sprite-map foundations for 3D modelling:** 16 × `2048×256` RGBA binary-alpha sprite sheets (`centaur_trooper`, `hippogriff`, `griffon`, `roc` × `idle`/`attack`/`defend`/`hit`, all `check_sheet.py` PASS), 9 × `384×512` 3:4 HUD portraits (4 creatures + 5 NPCs), 8 × `1536×1024` bespoke scenes and regional map, indexed in `assets_index.json` and synced via `scripts/sync_assets.py --write`.

## Verification Summary (Local Only — No GitHub Actions Triggered)

- `uv run --project engine-backend --locked python scripts/verify.py --without-backend` — **PASS** (`17/17` freezes, strict TS, ESLint 0 warnings, API schema parity, asset validation/sync, reviewed text assets, `158` demo aliases / `60` named cases, invariants, all frontend assertions).
- Backend pytest (`test_creatures_ostrobard.py`, `test_ostrobard_live_combat_traits.py`, `test_ostrobard_x2_balance.py`, `test_ostrobard_operations.py`, `test_ostrobard_campaign_integration.py`, `test_campaign_regional_arcs.py`, `test_campaign_atomic_store.py`) — **74/74 PASSED**.
- Adapter contract & borders resume pytest (`test_campaign_adapter_contract.py`, `test_campaign_borders_resume.py`) — **27/27 PASSED**.
- Isolated live Playwright playtest (`:8094`/`:3094`, disposable `ENGINE_DATA_DIR`, every PNG visually read): all 4 `?check=` demos (`idle` + `attack` + `roc` yaw2), all 7 hexes across Slice 1 & Slice 2 (`1440×900` & `1280×720`), regional map, live prep buffs, live 3D Centaur & Gargantuan CR 11 Roc combat, and `page.reload()` persistence — **0 console/page/HTTP/broken-image/overflow errors**.
