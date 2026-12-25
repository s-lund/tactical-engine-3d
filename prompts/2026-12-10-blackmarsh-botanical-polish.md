# 2026-12-10 — Blackmarsh Botanical Dwellings (`0814`, `blackmarsh_botanical@1`) Polish

## Goal
Polish the registered **Botanical Dwellings (`0814`, `blackmarsh_botanical@1`)** district across art, gameplay completeness, live playtest coverage, and documentation — without breaking existing saves, package pins (`a64b7a1ce379db96cc5fa578c1a5598beb7e11b08018a5bd85c9820ae50e40f4`), or frozen contracts, and without running a v12 five-run source-only import cycle (`I3`) or triggering GitHub Actions.

## Deliverables & Approved Design Decisions

1. **Presentation-Only Supplemental Location Art & Annex Map Binding**
   - Preserved `docs/adventures/blackmarsh/imports/botanical-authored-v1/candidate.yaml` byte-identical; extended `engine-backend/campaign_presentation_botanical.py` to merge `supplemental_assets` alongside `assets` and `maps`.
   - Generated three `1536×1024` opaque RGB painterly CRPG scene backgrounds matching `assets/scenes/blackmarsh_botanical/`:
     - `assets/scenes/blackmarsh_botanical/path_fork-v1.png` (`asset.bmb.background.fork`): Raised mossy bog-stone junction at `loc.bmb.fork` where the broken/collapsed western causeway span branches toward the Herbarium and the narrow dry eastern stone walk skirts the reeds (no occupants, no loot, no Reserve Annex spoiler).
     - `assets/scenes/blackmarsh_botanical/path_fork-repaired-v1.png` (`asset.bmb.background.fork.repaired`): Identical junction framing with the western gap spanned by lashed timbers, rope, and iron spikes (`repaired_span: span.bmb.west`).
     - `assets/scenes/blackmarsh_botanical/east_walk-v1.png` (`asset.bmb.background.east_walk`): Narrow 5-foot dry bog-stone causeway skirting tall reeds along the eastern circuit toward the Glasshouse/Court edge without revealing the hidden Reserve Annex.
   - Bound `"image": "asset.bmb.background.annex"` onto `loc.bmb.annex` in `engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json` (preserving backend hidden/unknown disclosure until Warden Ilvaren offers the Reserve commission).

2. **Monster `downed` Pose Sheets (`asset-creation` skill)**
   - Generated 8-direction (`0_S` through `7_SE`) `2048×256` `downed` sprite sheets for both `0814` monsters using existing directional `idle` source renders as identity anchors, explicit void-seed cleanup (`source_renders/downed_void_seeds.json`), and `check_sheet.py --pose downed` validation:
     - `assets/sprites/enemies/giant_spider/natural/giant_spider_natural_downed_spritesheet_2048x256.png`: Defeated marsh spider collapsed belly-up with curled legs and amber/ochre markings matching `giant_spider_natural`.
     - `assets/sprites/enemies/awakened_tree/natural/awakened_tree_natural_downed_spritesheet_2048x256.png`: Felled mossy alder trunk fallen horizontal with fractured bark, sprawling root ball, and leafy canopy matching `awakened_tree_natural`.
   - Wired both sheets into species `catalog.json`, `assets_index.json`, `map-visualizer/public/assets/assets_index.json`, `map-visualizer/lib/generated-assets.ts`, and `scripts/audit_presentation.cjs` (25 directional identities).

3. **Temple of Thor `Revivify` Diamond Supply (Approved via Grill)**
   - **Architecture:** Campaign-level backend service (`engine-backend/adventure/district_temple_supply.py`) scoped strictly to `loc.bm.temple` (`category='temple_supply'`, intent `TempleSupply(type='temple_supply', item='diamond_300gp', hero=...)`). Zero save-schema bump (`CURRENT_SCHEMA = 12`), zero package-pin change, and zero edits to frozen `opening@1`, `undercastle@3`, `botanical@1`, or `srd/equipment.py`.
   - **UX & Economics:** Always visible in **Scene controls** at `loc.bm.temple` using the `Acting hero` selector (disabled with an explicit reason when party gold < 300 gp or recipient cannot carry). `diamond_300gp` has `0 lb` weight (`gear.py`), display name `Diamond (300 gp)`, transfers between heroes via **Equipment**, is not resellable at Wenna Dax, and persists atomically through CAS transactions.

## Same-Agent `text-authoring` Copy & Continuity Review

- **Scope & limitation (per `.agents/skills/text-authoring/SKILL.md`):** All newly added player-facing copy belongs to Python-generated service/refusal/log messages (`engine-backend/adventure/district_temple_supply.py`, `engine-backend/gear.py`) and one frontend section heading (`map-visualizer/components/CampaignHUD.tsx`), none of which are backed by a `content/text/` catalog consumer yet. No `content/text/` YAML catalog or `legacy-inline.json` entry was modified.
- **Reviewer disclosure:** Same-agent review by the implementing agent (no independent writing model claimed). Evaluated against `docs/writing/guide.md`, `rules/SRD_CC_v5.2.pdf` (`Revivify`, p. 159), and Blackmarsh location/tone continuity.
- **Reviewed strings & continuity check:**
  - Section heading (`CampaignHUD.tsx`): `"Temple supplies"` — concise, restrained, matches sibling `CampaignHUD` headings (`"Scene controls"`, `"Travel"`, `"Supplies & rest"`).
  - Item display name (`gear.py`): `"Diamond (300 gp)"` — unambiguous mechanical value matching SRD `Revivify` component requirement ("diamonds worth 300+ GP, which the spell consumes") and distinguishes from generic gems.
  - Action label (`district_temple_supply.py`): `"Acquire diamond for Revivify — 300 gp"` — clearly states effect, spell purpose, and exact cost (`300 gp`) with no quoted player speech and no promised unimplemented mechanics.
  - Confirmation log (`district_temple_supply.py`): `"{name} acquires a 300 gp diamond for Revivify (300 gp paid)."` — present tense, concrete, reports recipient and exact gold deducted, consistent with Blackmarsh temple/shop notes.
  - Refusal messages (`district_temple_supply.py`):
    - `"Temple supplies are only available while exploring."`
    - `"This clerical supply is only offered at the Temple of Thor."`
    - `"That clerical supply is not offered here."`
    - `"Choose a conscious hero to receive this diamond."`
    - `"A conscious hero is required."`
    - `"Party currency is inconsistent."`
    - `"Requires 300 gp (party has {currency_gp} gp)."`
    - `"{hero_name} cannot carry any more weight."`
  - **Aloud & in-context HUD check:** Inspected live at `1440×900` in `01_temple_diamond_before_1440.png` (enabled button + icon + `Acting hero`), `02_temple_diamond_after_1440.png` (confirmation note + disabled `"Requires 300 gp (party has 199 gp)."` reason with clean wrapping), and `03_dawn_equipment_diamond_1440.png` (`Diamond (300 gp)`, `0 lb`, transfer buttons). No clipping, overflow, or trademarked terms.

## Verification Pipeline (Final Local Results)
- Asset sync & validation: `scripts/sync_assets.py` (PASS), `scripts/validate_assets.py` (PASS), `node scripts/decode_assets.cjs` (`1340/1340` passed), `node scripts/audit_presentation.cjs` (`25` directional identities: PASS).
- Targeted backend pytest suites (after final edits):
  - `test_botanical_polish.py` (5), `test_bm28_revivify_production_hooks.py`, `test_bm28_revivify_quiet_scene.py` — **54 passed**.
  - `test_bm31_environment_binding.py`, `test_bm33_botanical_registry.py`, `test_bm17_upgrade.py`, `test_campaign_manual_saves.py`, `test_bm28_support_frame_observation.py`, `test_bm29_support_actions.py` — **113 passed**.
  - `test_bm31_battle_visibility_fog.py`, `test_bm29_foreign_fog_readers.py`, `test_bm29_measured_scene_declarations.py`, `test_bm29_detached_native_web_measured.py`, `test_bm29_native_scene_elapsed.py` — **274 passed** (run prior to the unrelated `game_c5_revivify.py` same-cell fix).
- Root static/asset/frontend verification: `uv run --project engine-backend --locked --group qa python scripts/verify.py --without-backend` — **Verification PASSED** (all 17 freezes / 127 files, 1,340/1,340 image decodes, 25 directional identities, reviewed text catalogs, strict TypeScript, zero-warning ESLint, all 15 frontend assertion suites including updated `campaign-api.test`, and project/legal/link invariants).
- Isolated live Playwright Chromium playtests (`127.0.0.1:3089` / `127.0.0.1:8089`, disposable `ENGINE_DATA_DIR` copies) with **27 captured PNGs visually inspected via `read_file`**, zero console/page/HTTP/image errors across Temple diamond purchase & Equipment, Fork/East Walk/Annex thumbnails at `1440×900` & `1366×768`, alternate loud cabinet-smashing Herbarium route + downed spider, 4-yaw Glasshouse & Root Court combat + downed tree, live combat & quiet `Revivify` + true backend/frontend restart (`Resume expedition` + named manual save load), and non-quartet L4→5 hero entry.
- Mid-combat 105-event Reserve Annex manual save (`Post-Revivify 0814`) also passed production `campaign_manual_saves.load_branch` SHA-256 digest replay (`631.7s` in Python; noted in `learnings/`).
- Hosted GitHub Actions CI not triggered per pre-2027-01-01 repository policy.
