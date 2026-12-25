# W4 Batch E — Sensory & Illusion Utility (4 SRD 5.2 Spells)

Date: 5 December 2026
Rules source: `rules/SRD_CC_v5.2.pdf` (Spell Descriptions: Disguise Self p. 124, Elementalism p. 127, Minor Illusion pp. 149–150, Silent Image p. 162); attribution in [NOTICE](../NOTICE).

## Goal

Commit Batch D (`bd9d3ef`) and close the final 4-spell W4 Batch E (`elementalism`, `minor_illusion`, `disguise_self`, `silent_image`), bringing all **135 / 135** eligible L0–L2 SRD 5.2 spells across all ten C2 classes to enabled, art-complete, test-backed, and live-verified status.

## Implemented slices

1. **Elementalism (`elementalism`, p. 127):**
   - Cantrip (Druid, Sorcerer, Wizard; joins Druidic Warrior & Magic Initiate Druid/Wizard pools).
   - Combat: `Beckon Fire` lights unlit held torches within 30 ft (light only, never snuffs) via decision dialog with zero-spend Skip, synced to `w4_torch_events`; 1-click elemental display when no unlit torch is in range.
   - Exploration: `Light and supplies` drawer offers `Light <Name>'s Torch with Elementalism (Beckon Fire)` without a tinderbox (light only); `Utility spells` drawer opens sticky prompt for all 5 SRD modes (`Beckon Air`, `Beckon Earth`, `Beckon Fire`, `Beckon Water`, `Sculpt Element`), with 1-hr O(1) `Sculpt Element` radiating Transmutation to `Detect Magic` and persisting across `WorldSnapshot`.
2. **Minor Illusion (`minor_illusion`, pp. 149–150):**
   - Non-Verbal (`S, M`) Cantrip (Bard, Sorcerer, Wizard; joins Magic Initiate Wizard; works in `Silence`, preserves `Hidden`, no Concentration, 1 min / 10 rounds; recast replaces prior `Minor Illusion` without disturbing `Grease` or Concentration).
   - Combat: ground-targeted 30-ft 5-ft Cube (`AreaEffect`, 1 tile) choosing Image (opaque `obscured_cells` to non-caster/non-Truesight until physically stepped into/overlapped) or Sound distraction, with zero-spend Skip and procedural 3D illusion rendering.
   - Exploration: sticky prompt chooses Sound or Image (zero-spend Cancel), rolls NPC Study Investigation vs Spell Save DC, grants party Advantage on `stealth` (and `sleight_of_hand` for Sound) unless fully discerned, radiates Illusion to `Detect Magic`, persists across `WorldSnapshot`.
3. **Disguise Self (`disguise_self`, p. 124):**
   - L1 Illusion (Bard, Sorcerer, Wizard; supports Magic Initiate free cast; 1 hr / 600 rounds, no Concentration).
   - Combat: disabled truthfully (`Cast outside combat to disguise your appearance.`) per the No-effect hybrid rule.
   - Exploration: sticky prompt picks 1 of 4 curated humanoid disguises (±1 ft height, same limbs, Study Investigation DC), grants disguised hero Advantage on exploration `deception` & `performance` (with `_effective_skill_score` bias), radiates Illusion to `Detect Magic`, appears in `collect_unit_effects`, persists across `WorldSnapshot` and expires O(1) at 600 rounds.
4. **Silent Image (`silent_image`, p. 162) + `move_silent_image`:**
   - L1 Illusion (Bard, Sorcerer, Wizard; Concentration up to 10 min / 100 rounds; 60 ft; 15-ft Cube = 3×3 tiles).
   - Combat: ground-targeted 3×3 illusory cube choosing 1 of 3 visual forms (zero-spend Skip), adds tiles to `obscured_cells` for non-caster/non-Truesight until physical interaction (`_w4_illusion_walk_step` / overlap), dynamically grants slot-free Magic action `move_silent_image` (works in `Silence`), renders translucent 3D amethyst cube in `PersistentAreas.tsx`, clears cleanly when Concentration ends.
   - Exploration: sticky prompt picks 1 of 3 forms (zero-spend Cancel), grants `Move Silent Image` (no slot) & `End Silent Image`, grants party Advantage on exploration `stealth` & `deception` unless fully discerned, radiates Illusion to `Detect Magic`, persists across `WorldSnapshot`.

## Art & manifests

- Generated 4 hand-painted grimdark ~40° isometric 256×256 RGBA HUD icons (`elementalism.png`, `minor_illusion.png`, `disguise_self.png`, `silent_image.png`), verified cutouts visually, indexed in both `assets_index.json` manifests, regenerated `map-visualizer/lib/generated-assets.ts`, `CAPABILITIES.md`, `docs/c2-spell-inventory.md`, and `docs/import-capabilities.json`.

## Live playtest defect caught & fixed

- Isolated Playwright combat playtest (`3081`/`8081`) caught that `BattleHUD.tsx`'s `emptyAreaAllowed` array omitted `'minor_illusion'`, `'silent_image'`, and `'move_silent_image'`, leaving empty-ground area casts unable to enable `Confirm area`. Added all three IDs, re-verified TypeScript/ESLint, and re-ran live Playwright visual checks across exploration, combat HUD icons, and 3D illusions at yaw 0 and yaw 1.
