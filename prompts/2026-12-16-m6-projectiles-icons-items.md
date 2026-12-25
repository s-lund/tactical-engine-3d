# Model 6 Asset Pipeline — Projectiles, Ability Icons, Adventure Items & Document Pages (2026-12-16 / 2026-12-17)

## Execution Status Summary

- **Completed & visually verified (`41 / 41`)**:
  - **4** combat projectile sprite sheets (`2` orbs at `1024x256` RGBA binary alpha + `2` 8-direction missiles at `2048x256` RGBA binary alpha)
  - **7** new painted ability HUD icons (`256x256` RGBA) in `assets/sprites/abilities/icons/`
  - **15** painted W4 spell icon replacements (`256x256` RGBA) staged in `assets/sprites/abilities/icons/staged_m6/` (preserving byte equality of already-indexed files in `public/assets/`)
  - **9** painted adventure item icons (`256x256` RGBA) across `mill/`, `hollowbeck/`, and `blackmarsh/`
  - **6** weathered parchment document page plates (`864x1152` 3:4 opaque RGB PNG) in `assets/sprites/items/documents/`
  - **1** binding manifest: `assets/sprites/items/documents/proposed-bindings-m6.json` (`41 / 41 ready`)
- **Exclusive write scope honored**: Zero edits to `assets_index.json`, `map-visualizer/**`, `engine-backend/**`, `PLAN.md`, or any existing indexed PNG.

---

## Visual Verification Contact Sheets (All Inspected via `read_file`)

- `tmp/visual-checks/m6-icons-projectiles/projectiles_contact_sheet.png` — All 4 projectiles (`fireball`, `lightning_bolt`, `arrow`, `crossbow_bolt`) on checkerboard and dark gray.
- `tmp/visual-checks/m6-icons-projectiles/icons_new_7_contact_sheet.png` — All 7 new ability icons on `#1c1917` dark HUD socket and checkerboard alpha (after refining solid-dark alpha masks on `metamagic_subtle`, `alchemists_fire`, and `grapple`).
- `tmp/visual-checks/m6-icons-projectiles/icons_w4_15_contact_sheet.png` — All 15 staged W4 painted spell icons on `#1c1917` dark HUD socket and checkerboard alpha (including two-zone hood/ripple alpha refinement on `detect_thoughts`).
- `tmp/visual-checks/m6-icons-projectiles/items_9_contact_sheet.png` — All 9 adventure item icons on `#1c1917` dark HUD socket and checkerboard alpha (after refining solid-dark alpha masks on `vale_purse` and `bmr_rinisar_dispatch`).
- `tmp/visual-checks/m6-icons-projectiles/documents_6_contact_sheet.png` — All 6 document page plates (`864x1152` RGB; regenerated `darkheart_orders_page.png` and selected the tight asemic-squiggle variant for `bmu_recommendation_page.png` to eliminate pseudo-English words).

---

## Complete SHA-256 Digest Manifest (`41 / 41`)

### A. 4 Combat Projectile Sheets (RGBA, binary alpha `{0, 255}`)

| Deliverable | Dimensions & Mode | Frames | SHA-256 |
| --- | --- | --- | --- |
| `assets/sprites/projectiles/orb/fireball/fireball_spritesheet_1024x256.png` | `1024x256` RGBA | 4 unique pulse | `4630ee5708f8e0dbc806ffbf33f9206cb9bb78e1c0059e293e267e0d3e153435` |
| `assets/sprites/projectiles/orb/lightning_bolt/lightning_bolt_spritesheet_1024x256.png` | `1024x256` RGBA | 4 unique pulse | `c02a19b2e3538f2cec387e33da10c56c29ea32a7062dafe097a13b6168cb1e55` |
| `assets/sprites/projectiles/missile/arrow/arrow_spritesheet_2048x256.png` | `2048x256` RGBA | 8 clockwise (`0_S..7_SE`) | `e73317e3cdd6349a7d1682690b090e5a37cfa85d1144221d1308ef47888bb621` |
| `assets/sprites/projectiles/missile/crossbow_bolt/crossbow_bolt_spritesheet_2048x256.png` | `2048x256` RGBA | 8 clockwise (`0_S..7_SE`) | `3c9653b14052fd22a6055a59afd7cf23061c210f8f61f058dc6684347b8cb9dd` |

### B1. 7 New Painted Ability HUD Icons (`256x256` RGBA)

| Deliverable | SHA-256 |
| --- | --- |
| `assets/sprites/abilities/icons/shield.png` | `6166adc2308f781d2017e288d7cfd96ee22a0d59f7d384752d452d0c5ca9baaa` |
| `assets/sprites/abilities/icons/metamagic_seeking.png` | `01962e673811b114ac3a8835580420f16dedd46dce38c0d28137c46b97ff64dd` |
| `assets/sprites/abilities/icons/metamagic_subtle.png` | `88228c409ca0275cc78a6efae24cf31eda75d8e376caf81d53a24b1790d2b206` |
| `assets/sprites/abilities/icons/alchemists_fire.png` | `3fd529e0cd520d201a2863feadfd14369420f77ae032a31dd264432eb25799be` |
| `assets/sprites/abilities/icons/oil_flask.png` | `e7c5917510315e0cb80584537f4764934d68bf56f2b4b007249dad53008700af` |
| `assets/sprites/abilities/icons/grapple.png` | `52cdeda6d64276b10036bc3a8e46a5de529e1072e25cdcae6349caf2ca2c70b5` |
| `assets/sprites/abilities/icons/stabilize.png` | `b8247fb2daf4232d73bfa1f63fc0059b92bdf0af2848be59915e108d39c803bb` |

### B2. 15 Painted W4 Spell Icon Replacements (`256x256` RGBA, staged in `staged_m6/`)

| Deliverable | SHA-256 |
| --- | --- |
| `assets/sprites/abilities/icons/staged_m6/alarm.png` | `fadc34fc181eecf93ebbf8d9fd8d79ad94366988a094b108edc2a8a054ef652d` |
| `assets/sprites/abilities/icons/staged_m6/animal_messenger.png` | `e3f6d7e3d2dd3c1ad2168dc83b589bde5062a50e0f5c6f393804dfe8abaae5d4` |
| `assets/sprites/abilities/icons/staged_m6/arcane_lock.png` | `039520f03610a56ba4cef58bc1f3f34a31c24f13dc038e0fda64e49ee947b9c3` |
| `assets/sprites/abilities/icons/staged_m6/arcanists_magic_aura.png` | `22678ea711c426af2013a7741473ea43409f156f91f9e0396ff09d50d7ef3bcd` |
| `assets/sprites/abilities/icons/staged_m6/continual_flame.png` | `28b554c360a82b75b76e577e554fa92819de721ae7e73cbe33746f9ebbcf6eb0` |
| `assets/sprites/abilities/icons/staged_m6/create_or_destroy_water.png` | `ac4ac4831e40c359abe7d87b8e7665a37bb518ea684049ba4e106863ec23c9bc` |
| `assets/sprites/abilities/icons/staged_m6/detect_thoughts.png` | `3a664c020bc5b63f6f1a18ab2046cfb91efe9b08cb05630d6497a605aa6e1787` |
| `assets/sprites/abilities/icons/staged_m6/enthrall.png` | `4e5f7e48ca041c98bc8c6bd8313e29c78d50890656bf2f4b6477701cd0857ee9` |
| `assets/sprites/abilities/icons/staged_m6/gentle_repose.png` | `b629c28295f31635426059f1da6b9db7625d4a8d60e763d97d2718e8b11fcc3c` |
| `assets/sprites/abilities/icons/staged_m6/illusory_script.png` | `0e1721f08d28a6a9ccb6d9fa474e784cae31211bdb8cc65c874d6c667d5e9bf0` |
| `assets/sprites/abilities/icons/staged_m6/magic_mouth.png` | `2488743621de7debe3a23036d2337a236952daa74d82e76ab97d7b28553d15ce` |
| `assets/sprites/abilities/icons/staged_m6/message.png` | `f2bb8713204851f6ee436a3fd5793c2e9feb2fcb14e549c5a2d3278ab60a2971` |
| `assets/sprites/abilities/icons/staged_m6/purify_food_and_drink.png` | `637c1fc2d1ba46e9e22f5be606c604bbdf2ad50754c5ea2f067f064706ed4348` |
| `assets/sprites/abilities/icons/staged_m6/rope_trick.png` | `bcc7cf2d6653bb463e7371e7ef4d4f4f1d114ba5a1cc75887f589e679d4b0b3a` |
| `assets/sprites/abilities/icons/staged_m6/zone_of_truth.png` | `e7d78e31bf8fa81742f47475c3d33f7593e2fea296720c2d446f5006f7a0add6` |

### C. 9 Adventure Item Icons (`256x256` RGBA)

| Deliverable | Item ID | SHA-256 |
| --- | --- | --- |
| `assets/sprites/items/mill/silver_sixty.png` | `item.silver_sixty` | `f85cc0a045d45c7b41f7db23523b069ab718f96cf9f3632a9323f99e2b1f61e4` |
| `assets/sprites/items/hollowbeck/grave_goods_40gp.png` | `item.grave_goods_40gp` | `1a12fdf06b8cc99622e42817194dff073fccb3e998729cb61892c2ea6a5c447a` |
| `assets/sprites/items/hollowbeck/vale_purse.png` | `item.vale_purse` | `2bc5f0cc4bec531298c61263fb083e027627103bd2caefaf4dc55fb3c532163d` |
| `assets/sprites/items/blackmarsh/bmu_papers.png` | `item.bmu.papers` | `e7172cb054c79f057a29eba61a383b401e782e538fac110980274fc99885a475` |
| `assets/sprites/items/blackmarsh/bmu2_ledger.png` | `item.bmu2.ledger` | `bd293b3e6b6763986963a5de11548e1f864604097a408cc60a15a70396410b5f` |
| `assets/sprites/items/blackmarsh/bmu2_notes.png` | `item.bmu2.notes` | `f2266e094815f0b9742992415e6263e632b6012f5e19acb4a684c5c201d84c35` |
| `assets/sprites/items/blackmarsh/bmr_rinisar_dispatch.png` | `item.bmr.rinisar_dispatch` | `0790f52d80ffab6fe74b2d28637400be80454cafeffc5d505b2d26f87d074e03` |
| `assets/sprites/items/blackmarsh/bmr_kinkaris_double_ledger.png` | `item.bmr.kinkaris_double_ledger` | `293c144e9c8076119506542603378b589c84e5a5ca1c36d3f0ef2c76ce2af8f7` |
| `assets/sprites/items/blackmarsh/bmr_scytheback_cipher.png` | `item.bmr.scytheback_cipher` | `a54cfc7d0dc4d0c6b92c8f37a283680ddde32bd939a7409b71d2f55940e7b4b9` |

### D. 6 Document Page Plates (`864x1152` Opaque RGB PNG)

| Deliverable | Document ID | SHA-256 |
| --- | --- | --- |
| `assets/sprites/items/documents/burial_ledger_page.png` | `burial_ledger` | `8a19f04daf1a376791bc6e4e95540fef277402d3e3c7f5d17a55d1c3bc4f0323` |
| `assets/sprites/items/documents/inuacus_muster_page.png` | `doc.bmb1.inuacus_muster` | `5d3b2ec91d8e72eaf365bd03e02975213369a2cdbd3e8b3bcea357d4d9b01744` |
| `assets/sprites/items/documents/muncaester_ledger_page.png` | `doc.bmb1.muncaester_ledger` | `4ed3fcc79de340946c145c5d40608c319b9ae6199e7a0e11c98bf53d48ccdf4f` |
| `assets/sprites/items/documents/conclave_ledger_page.png` | `item.bml.conclave_ledger` | `6e227c103f163d28cb0ff64ea445d2b9e52585085eb7c6500e6247493c8dca24` |
| `assets/sprites/items/documents/darkheart_orders_page.png` | `item.bml.darkheart_orders` | `7900e28afb00767b231b6d244c6a0e28783cc163c9dc9c57779c77f2cb00c8d2` |
| `assets/sprites/items/documents/bmu_recommendation_page.png` | `document.bmu.recommendation` | `3d48a6d03714e095cb625a71e16e5dd30d61da8590c9b1d3eaa8b745544e6043` |

---

## Integration Handoff Notes (Coordinator Sync Pass)

1. **Projectiles (`PROJECTILES` in `assets_index.json`)**:
   - Register `fireball`, `lightning_bolt`, `arrow`, and `crossbow_bolt` per `proposed-bindings-m6.json`.
   - `engine-backend/game_c5_fireball.py:449` (`asset='fireball'`) and `engine-backend/game_c5_l3.py:695` (`asset='lightning_bolt'`) already emit those keys and will automatically switch off `mage_bolt` once indexed.
   - Update `engine-backend/srd/equipment.py`:
     - Lines 94 (`shortbow`) & 129 (`longbow`): `projectile_asset='arrow'` (keep `projectile_style='missile'`).
     - Line 96 (`light_crossbow`): `projectile_asset='crossbow_bolt'` (keep `projectile_style='missile'`).
2. **7 New Ability Icons (`ABILITY_ICONS` in `assets_index.json`)**:
   - Register `shield`, `metamagic_seeking`, `metamagic_subtle`, `alchemists_fire`, `oil_flask`, `grapple`, `stabilize`.
   - Remove `metamagic_seeking` and `metamagic_subtle` alias bindings from `sprites/abilities/icons/metamagic_empowered.png` in `assets_index.json`.
   - Update backend icon bindings:
     - `engine-backend/srd/c2_catalog.py:28`: `catalog['shield'].icon = 'shield'` (was `'mage_armor'`).
     - `engine-backend/srd/abilities.py:378`: `ABILITIES['alchemists_fire'].icon = 'alchemists_fire'` (was `'burning_hands'`).
     - `engine-backend/srd/abilities.py:399`: `ABILITIES['oil_flask'].icon = 'oil_flask'` (was `'produce_flame'`).
     - `engine-backend/srd/status_catalog.py:106`: map `grapple` → `'grapple'` and `stabilize` → `'stabilize'`.
3. **15 Staged W4 Icons (`W4_ICON_SWAPS`)**:
   - Promote all 15 PNGs from `assets/sprites/abilities/icons/staged_m6/*.png` over `assets/sprites/abilities/icons/*.png`, bump `?v=2` on their `ABILITY_ICONS` bindings in `assets_index.json`, and remove `staged_m6/` after sync.
4. **9 Adventure Item Icons (`ITEM_ICONS`) & 6 Document Page Plates (`DOCUMENT_PAGES`)**:
   - Register all 9 `ITEM_ICONS` and all 6 `DOCUMENT_PAGES` in `assets_index.json`.
   - Remove `{"group": "DOCUMENT_PAGES", "id": "burial_ledger"}` reuse from `sprites/items/mill/ledger_page.png` so `burial_ledger` resolves exclusively to `sprites/items/documents/burial_ledger_page.png`.
5. **Sync & Verify**:
   - Run `uv run --project engine-backend python scripts/sync_assets.py --write` followed by `scripts/validate_assets.py`, `scripts/verify.py`, and live Playwright visual checks of combat projectiles, HUD icons, inventory items, and document viewer modal.
