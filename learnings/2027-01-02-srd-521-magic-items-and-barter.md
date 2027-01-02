# SRD 5.2.1 Cutover, Magic-Item Registry, Staged Barter & BG3-Style Trade/Inventory UI (2 January 2027)

## Summary

Upgraded the canonical rules baseline from SRD 5.2 to **SRD 5.2.1** (`rules/SRD_CC_v5.2.1.pdf`, diffed in [docs/srd-5.2.1-migration.md](../docs/srd-5.2.1-migration.md)), built a single data-driven item registry ([content/items/registry.json](../content/items/registry.json), 243 catalog items + dynamic L0–L9 `spell_scroll:*`), migrated campaign persistence to **Schema 15** and **Combat Rules Version 4**, implemented full SRD 5.2.1 magic-item rules (attunement, charges & dawn recharge, Thief L13 Use Magic Device, identification, elemental/slayer/vicious weapons, armor/ring/wondrous passives, 42 item abilities), built the tiered **Staged Barter Cart** merchant economy (finite purses, limited Rare+ stock, 50% resale & buyback queues, campaign-day restock, Blackmarsh boss loot & relic promotion), generated **311** transparent 2D item icons (`assets/sprites/items/catalog/` + Godot `.webp`), wired layered 3D Helmet/Cloak/Weapon/Held-Light rendering with metallic-masked runtime shaders in Godot 4.7.2, and delivered matching BG3-style icon-grid Trade & Equipment/Inventory UIs in both Next.js/R3F (`map-visualizer/`) and Godot 4.7.2 (`game-godot/` with live 3D `HeroStand` try-on).

## Non-Trivial Root Causes Caught & Resolved

1. **SRD Pin Check in `adventure/loader.py:99` (`verify_pinned_rules`):**
   - *Symptom:* After updating `rules/README.md` from `SRD_CC_v5.2.pdf` to `SRD_CC_v5.2.1.pdf`, 140 adventure/spell/session tests and the standalone `AdventureIR` contract check failed with `Canonical rules pin mismatch in rules/README.md (expected rules/SRD_CC_v5.2.pdf)`.
   - *Fix:* Updated `PINNED_RULES_PDF` and the `rules/README.md` check in `engine-backend/adventure/loader.py` to `rules/SRD_CC_v5.2.1.pdf` while preserving `PINNED_RULESET = "srd_5_2"` so existing authored YAML adventures load cleanly.

2. **Schema 15 + `COMBAT_RULES_VERSION = 4` Replay Alignment:**
   - *Symptom:* Bumping `CURRENT_SCHEMA` from `14 → 15` (adding `merchants`, `next_acquired_seq`, and `SCHEMA15_ITEM_STACK_DEFAULTS`) caused historical Schema-8 mock builders (`test_bm29_native_scene_elapsed.py`), `_legacy_shape` in `campaign_manual_saves.py`, and `scripts/check_combat_rules_replay.py` (which compared v14 `record_sha256` against upgraded v15 records) to fail.
   - *Fix:* Updated historical test fixture strippers and `_legacy_shape`, bumped `COMBAT_RULES_VERSION = 4` in `engine-backend/combat_rules_version.py`, and recorded frozen `engine-backend/tests/fixtures/combat_rules_v4/` (verifying `v4` replays cleanly while `v1`–`v3` fail closed without mutating SQLite bytes).

3. **4-Tier Healing Potions in Out-of-Combat `CampaignView.services` (`Heal.ability`):**
   - *Symptom:* Live campaign playtesting with an injured hero carrying `potion_greater_healing` hit a Pydantic `ValidationError` because `campaign_api_models.Heal.ability` only whitelisted `'potion_healing'`, and `campaign_player.py` / `map-visualizer/lib/campaign.ts` checked exact equality instead of `healing.POTION_ITEM_IDS`.
   - *Fix:* Extended `Heal.ability` to all 4 SRD 5.2.1 Healing Potion tiers, synced `map-visualizer/lib/generated-api.ts`, and added a regression test in `engine-backend/tests/test_barter_merchants.py`.

4. **Item Abilities Spending Cast Resources in `GameSession._cast`:**
   - *Symptom:* Non-heal item abilities (`Flame Tongue Toggle`, `Potion of Speed`, `Wand of Fireballs`) executed effects without decrementing Action/Bonus Action or charges because `game_ability_dispatch.py` expects each resolver to call `session._spend_cast(caster, ability)`.
   - *Fix:* Wired `session._spend_cast(caster, ability)` in `engine-backend/srd/item_abilities.py:resolve_item_ability` after heal-delegation branches.

5. **Blank Mundane Tiles & Vertical Dialog Layout Jump Caught by Live Browser Playwright Inspection:**
   - *Symptom (visual QA):* Inspecting `02`–`05` Browser screenshots exposed (a) 5 blank dark tiles in Alden's starting pack (`dungeoneers_pack`, `arrows`, `quiver`, `gaming_set`, `travelers_clothes` — 43 legacy mundane IDs outside `registry.json` returned 404 PNG URLs and `onError` hid `<img>`), and (b) hovering an item inside the vertically centered `CampaignPanel` dialog expanded `<ItemTooltip>` from 1 line to a comparison card, shifting the grid upward under the pointer so clicking `Flame Tongue` missed `Identify (Spell)`.
   - *Fix:* Added `_ICON_ALIASES` + category fallbacks in `engine-backend/adventure/merchants.py:_icon_url()` (shared by both Browser and Godot; guarded by `test_all_gear_and_registry_items_resolve_to_existing_catalog_icons`), added safe `brokenIcons` glyph fallbacks and `onMouseLeave` hover reset in `ItemGrid.tsx`, locked wide `CampaignPanel` height (`h-[min(92dvh,780px)]`), reserved `<ItemTooltip>` min-height, and tightened `BarterModal` grid height so tooltips never clip at 1366×820. Re-captured all 6 PNGs with 0 console errors, 0 failed asset requests, and 0 blank tiles.

6. **Avoiding In-Place Mutation of `gear_pool.EXTRA_*` Constants & `iron_spikes` SRD Weight:**
   - *Symptom:* `install_registry_hooks()` mutated `gear_pool.EXTRA_ARMOR` / `EXTRA_ITEM_NAMES`, breaking `test_gear_pool.py::test_catalog_counts_and_blackmarsh_coverage`; also adding SRD `iron_spikes` (`0.5 lb`) to `gear.WEIGHTS` made `gear.weight()` match `devices.carried_weight()` directly, outdating an old `before - 10 + 5` delta assertion in `test_undercastle_devices.py`.
   - *Fix:* Registered registry weapons/armor into `gear.*` and `gp.ALL_*` without mutating `gp.EXTRA_*`, and updated `test_bundles_and_weights` to assert exact SRD 5.2.1 `10.0 lb` bundle delta and `carried_weight == gear.weight`.

7. **Metallic-Masked Runtime Shaders & Background `HeroStand` Rebuild Timing in Godot 4.7.2:**
   - *Lesson:* Masking magic tint & Fresnel glow in `game-godot/shaders/figure.gdshaderinc` by `metal > 0.5` keeps leather grips/wood shafts natural while letting `+1/+2/+3` gold/silver and elemental fire/cold/radiant glows read crisply on blades/steel without duplicating `.glb`/`.bin` meshes. Because `HeroStand` bakes updated body/head/cloak meshes on a worker thread, automated visual checks must wait for `not stand.busy()` plus post-draw Vulkan frames before capturing screenshots.

## Open Follow-Up

- `rules/SRD_CC_v5.2.pdf` was removed after re-extracting `srd/spell_matrix/facts.json` from `rules/SRD_CC_v5.2.1.pdf`, updating all non-frozen legal notices/spell strings/active docs, and verifying zero breakage without the old PDF on disk.
- [docs/gear-parity.md](../docs/gear-parity.md) tracks every item's `model_status` (`dedicated`, `retextured_standin`, `standin`, `icon_only`) for future 3D asset waves.
