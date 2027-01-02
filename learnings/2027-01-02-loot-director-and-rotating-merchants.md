# Party-Fitted Major Loot Director, Rotating Merchants & Economy Tuning (2027-01-02)

## 1. Schema-15 `Snapshot.complete_snapshot` Constraint on `MerchantState`

- **Symptom / Risk:** `adventure/campaign_state.py`'s `Snapshot.complete_snapshot` asserts exact JSON key equality between persisted saves and `State.model_dump(mode="json")`. Adding any always-serialized field (e.g., `rotating_stock` or `refresh_epoch`) to `MerchantState` would reject existing Schema-15 campaign snapshots with `incomplete_campaign_snapshot`.
- **Solution:** Keep `MerchantState` byte-identical in Schema 15. `resolved_stock(profile, refresh_day=...)` deterministically selects the rotating curio window via SHA-256 of `(profile.shop_id, tier_bucket, refresh_day)` where `refresh_day` is already persisted as `MerchantState.last_refresh_day`. When campaign time crosses `TIER_REFRESH_DAYS`, `ensure_merchant_state()` updates `last_refresh_day`, re-seeds finite `stock` from `resolved_stock(..., refresh_day=current_day)`, refills `gold_gp`, and preserves `buyback` untouched.
- **Read-only projection:** Only `ShopOffer` (a transient view DTO in `adventure/district_state.py`) gains `rotating: bool = False` so Browser (`BarterModal.tsx`, `ItemGrid.tsx`, `ItemTooltip.tsx`) and Godot (`camp.gd`, `item_grid.gd`, `item_tip.gd`) display rotating curio badges without touching save schemas or frozen modules.

## 2. `RegistryItem.tier` vs. `shop_tier` Offset

- **Root Cause:** In `content/items/registry.json`, Wave 1–3 generated `item.tier` shifted by +1 for magic rarities (`uncommon=2, rare=3, very_rare=4, legendary=4`), whereas `adventure/merchants.py` maps campaign unlock tiers via `RARITY_SHOP_TIER` (`mundane/common/uncommon=1, rare=2, very_rare=3, legendary=4`) with optional explicit `item.shop_tier` overrides (e.g., `mithral_plate` and `adamantine_plate` = Tier 2).
- **Rule:** When querying `major_hoard` candidates for a campaign tier `T` in `adventure/loot_director.py`, query `max_tier=min(4, T + 1)` together with the spec's allowed `rarities` and explicitly honor `item.shop_tier <= T` overrides so Tier-1/Tier-2 hoards neither miss Uncommon/Rare items nor leak Tier-2 Mithral/Adamantine Plate into Tier-1 hoards.

## 3. Live Playtest Catch: Martial Quality Gate & Catalog-Size Spotlight Skew

- **Live Playtest Catch #1 (Martial Quality Gate):** During isolated campaign seeding, a Level-7 Champion Fighter (Dueling style; Longsword/Greatsword/Warhammer Mastery) received `+1 Quarterstaff` from the Planar Fire Breach because SRD 5.2.1 Fighters technically have Simple weapon proficiency (`rules/SRD_CC_v5.2.1.pdf`, p. 41). While rules-legal, awarding a plain `+1` Simple weapon to a martial warrior fails tabletop GM feel. Added a Martial Quality Gate in `can_hero_use_item()` suppressing plain enhancement-only Simple weapons (`+1/+2/+3` without unique special properties) for martial-trained STR/DEX warriors (`fighter`, `paladin`, `barbarian`, `ranger`) unless the hero explicitly mastered or equipped that base weapon.
- **Subtle Side Effect #2 (Catalog-Size Spotlight Skew):** After tightening martial weapon filters, flat weighted sampling across all `(item, hero)` pairs skewed 20-hoard spotlight distribution (`{'alden': 7, 'elara': 4, 'bram': 6, 'kira': 3}`) because martial heroes had ~3× as many candidate weapons/armor in the registry as arcane casters or rogues.
- **Fix (Two-Stage GM Spotlight Selection):** Split `_score_and_pick_pair()` into two explicit stages:
  1. **Stage 1 (Spotlight Hero):** Weight every eligible hero by `1 / (1 + 2.5 * deficit)^2` (plus mild mean-affinity tie-breaker), completely eliminating catalog-size bias.
  2. **Stage 2 (Best Item for Hero):** Sample among the chosen hero's valid items weighted by theme affinity, slot upgrade value, Weapon Mastery match, and Fighting Style match.

## 4. Deterministic RNG Ordering in `campaign_arcs.py`

- **Pitfall:** In `settle_active_arc_combat_if_done`, `_apply_resource_delta` installs `outcome.rng_state` onto `work.rng`. Calling `grant_encounter_magic_loot(..., rng=work.rng)` *before* `_apply_resource_delta` would advance the pre-combat RNG and then get overwritten, breaking replay determinism.
- **Fix:** Invoke `grant_encounter_magic_loot(st, ctx.encounter_id, rng=work.rng)` strictly *after* `_apply_resource_delta` so hoard selection consumes deterministic post-combat RNG state.

## 5. Isolated Live Playtest Notes (Browser + Godot)

- **Browser isolation:** `map-visualizer/lib/api.ts` reads `NEXT_PUBLIC_API_BASE` (not `NEXT_PUBLIC_API_URL`), and `engine-backend/main.py` checks `ENGINE_CORS_ORIGINS` for non-`:3000` origins. Avoid setting `NEXT_DIST_DIR` during `next dev` unless isolating `tsconfig.json` via `NEXT_TSCONFIG_PATH`, as Next.js auto-adds `<distDir>/types/**/*.ts` to `tsconfig.json`.
- **Campaign clock advancement:** `game_botanical_scene_elapsed.py` enforces `native_elapsed_exact_completed_clock_required` inside `_transaction`. Advance campaign days in QA via genuine SRD 5.2.1 `session.rest("long")` calls at `loc.bm.temple` / `loc.bm.inn` (24h per rest after the first, triggering `recharge_items_at_dawn()` and legitimate merchant restock rotation).
- **Godot 3D `HeroStand` try-on:** `Gear.preview_stand()` only renders live dressed 3D outfits + metallic Fresnel shader FX (`HeroGear.preview()`) when the hero record carries a valid `HeroLook` dict (`HeroLook.good(raw_look)`); without `look`, it falls back to static `show_kind()`. Live Godot QA scripts should seed valid `HeroLook` dicts and query `HeroGear.visual_of(item_id)` (from Godot's local `heroes/heroes.json`) when selecting 3D try-on showcase items.
