# Enemy sheets: species / loadout folders

## Why
Player heroes were one folder per class. Enemies need many loadouts of the same body. A flat `enemies/goblin_spear/` next to `enemies/skeletons/` does not scale.

## Convention
`assets/sprites/enemies/<species>/<loadout>/{species}_{loadout}_spritesheet_2048x256.png`

- `UnitKind` and stitcher `--stem` match `{species}_{loadout}` (example `goblin_shaman`).
- Each species folder has `catalog.json` listing `kind`, `loadout`, `stem`, `sheet`.
- Skeleton stays `enemies/skeletons/no_armor_sword/` with grandfathered `kind: skeleton`.
- Copy the sheet into `map-visualizer/public/assets/` with the same relative path; bump `?v=` in `assets.ts`.
- Index metadata: `category`, `species`, `loadout`, `kind`.

## Goblin map check
Pixel check PASS at height 168 (shorter than mage 210, taller than bushes 148). Dark green skin needed `--luma-floor 40` so it does not ghost on gray/occupied brown.

Default attacking-from-south: pack at `(6..8, 10..11)` so goblins sit one rank in front of the party for scale comparison. Four yaws: shaman staff, spear (no shield), club+shield stay distinct; feet on occupied tiles; no grid through torsos.

## SW look-left (again)
Club `1_SW` first faced right. Default SE camera + unit facing `S` displays SW, so that is the load pose. Regen from S+W only.

## Screenshot script
Playwright `networkidle` never fires on Next.js HMR. `screenshot_map.py` waits for `load` instead.
