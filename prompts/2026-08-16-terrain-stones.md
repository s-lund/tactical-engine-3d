# Prompt log: three terrain stones

## Intent
Use the asset-creation skill to add three different stones. One fills four tiles.

## Locked (grill)
- Looks: small mossy cobble (1 tile) + cracked standing menhir (1 tile) + huge 2×2 boulder.
- Blocking: movement only, like bushes. Not LOS. Not selectable. `controller="scenery"`.
- Footprint: one scenery object with a 2×2 occupancy (backend occupies four tiles; one billboard covering the square). Origin is min-x/min-y.
- Yaw: faceted. Full 8-dir, no frame reuse.

## Identities
Bucket `terrain/stones`. Idle only.

### mossy_cobble
Small low wet granite cobble, wider than tall. Muddy-olive moss on top and the south face. Pale dull quartz vein across the south face. Stitch `--target-height 128 --luma-floor 52`.

### cracked_menhir
Tall upright weathered grey granite, taller than wide, one-tile footprint. Lightning-shaped crack down the south face. Slight lean. Stitch `--target-height 210 --luma-floor 52`.

### huge_boulder
Massive irregular faceted granite covering a 2×2. Moss in crevices. Overhanging lip on the south-east corner. Stitch `--target-height 210 --luma-floor 52`. Billboard scale is milder than 2× `PLANE_SIZE` because the art already fills the cell.

## Generation notes
- South first, isometric ~40°, pure `#000000` void, mage frame as camera/style ref only.
- Orbit the same rock; SW/W/NW landmark face toward bottom-left; SE/E/NE toward bottom-right; N is the back.
- West boulder first failed pixel-check (`top 34`): too wide for the 256 cell, height shrank. Regenerated taller-than-wide, restitch PASS.
- Map-check: four yaws. Boulder must sit on the 2×2 center, not the origin tile.
