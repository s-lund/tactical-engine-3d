# Prompt log: three terrain bushes

## Intent
Use the asset-creation skill to add 3 different bushes that can be placed on the battle map. New category: scenery, not characters.

## Locked identity
- Bucket `terrain/bushes` (new). Stems `round_shrub`, `thorny_hedge`, `dead_scrub`.
- Chest-high vs the mage (stitch `--target-height 148`, not 210).
- Block **movement only** (occupied tiles). Do not block LOS. Not selectable. `controller="scenery"`.
- Grimdark muted earth, same world as the mage. No glow, no flowers, no berries.

### round_shrub
Dense spherical muddy-olive mound, wider than tall. Rotation-invariant: South duplicated into all eight cells after W/E confirmed the same silhouette.

### thorny_hedge
Compact single-tile hawthorn/bramble, angular/spiky, grey-brown thorns, sparse olive leaves. Full 8-dir orbit. Not a long hedge row, not a top-down wreath.

### dead_scrub
Sparse dead scrub: low woody cluster, twisted grey-brown stems, a few dry leaves. Full 8-dir. Not a sapling tree.

## Generation notes
- South first with mage frame as camera/style ref only (~40° isometric, not bird's-eye, not studio side portrait).
- First thorny South came back as a top-down nest; regenerated to match the mage camera (front face + canopy top).
- Dead East first came back as a trunked sapling; regenerated from South only ("fan of stems, no single trunk").
- Stitch: `build_sheet.py --target-height 148 --luma-floor 52`. Pixel-check PASS. Map-check: four yaws; luma 32 crushed the round shrub into occupied brown tiles.
