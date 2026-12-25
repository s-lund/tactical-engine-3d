# Prompt log: three terrain trees + zoom LOD

## Intent
Use the asset-creation skill to add three different trees. Zoomed in they show trunks only; zoomed out they look like proper trees.

## Locked after grill
- Trio: oak (broad canopy) + birch (pale bark, thin crown) + pine (tall cone).
- Block movement only (occupied tiles). No LOS flag. Not selectable. `controller="scenery"`.
- Hard swap at default ortho zoom 36: `zoom > 36` trunk, `zoom <= 36` full canopy. No fade.
- Zoomed-in canopy fully hidden so adjacent units stay visible.
- Thin trees (`birch_tree`, `pine_tree`) occupy **1 tile**; the oak occupies **2×2**. Pivot is tile center vs the four-tile junction (`gridToWorld` + `(w-1)/2`).
- `fit_tree_trunk.py` measures wood width from the canopy foot, then keeps a vertical column (no twig crown). Recenter the bole so bbox x is 128. Strip leftover green so a zoomed-in oak is not a clipped canopy.
- Camera zoom is local presentation; backend owns occupancy.

## Locked identity
- Bucket `terrain/trees`. Stems `oak_tree`, `birch_tree`, `pine_tree`.
- Idle canopy sheet `{stem}_spritesheet_2048x256.png`. Trunk LOD `{stem}_trunk_spritesheet_2048x256.png`.
- Stitch canopy `--luma-floor 52`. Trunk `--pose trunk --match-scale-stem {stem}` then clip the upper crown so the zoomed-in sheet is a bole, not a winter tree.
- Grimdark muted earth, same world as the mage. No glow.

### oak_tree
Mature oak: thick gnarled dark-brown/charcoal trunk, broad muddy-olive canopy, mossy root flare. Full 8-dir orbit.

### birch_tree
Slim pale grey-white bark with dark lenticels, thin muted olive crown. Full 8-dir orbit.

### pine_tree
Tall conical dark desaturated needle-green, straight brown trunk in the lower third. Full 8-dir orbit.

## Generation notes
- South first with mage + bush as camera/style refs only (~40° isometric, not bird's-eye).
- Other seven dirs: orbit THIS tree from South. Trees have no face; SW/W/NW vs SE/E/NE is camera orbit.
- Trunk South from that tree's canopy: same camera/scale/position, foliage removed. Remaining trunk dirs from trunk South + that dir's canopy.
- Map-check pins: oak `(7,10)` 2×2, birch `(4,10)` 1×1, pine `(10,10)` 1×1.
- Screenshot: default zoom for canopy; `?zoom=88` for trunks.
