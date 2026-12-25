# Fire Bolt projectile is flame, not a cyan orb

## Problem
Wizard Fire Bolt reused the shared `mage_bolt` sheet (cyan/teal/purple magic orb), so a fire cantrip read as the wrong school.

## Fix
- New 4-frame omnidirectional orb at `assets/sprites/projectiles/orb/fire_bolt/`.
- Wizard `projectile_asset="fire_bolt"`. Starry Wisp keeps `mage_bolt`.
- Visualizer `PROJECTILES.fire_bolt` plus both `assets_index.json` files.

## Map-check pitfall
`?check=projectile` can fire before billboards load (empty grid / "Unit must be selected"). Wait ~2s after init, then shoot. Oak at `(7,10)` blocks due-north shots; `projectile_demo` parks the spear at `(5,10)`.
