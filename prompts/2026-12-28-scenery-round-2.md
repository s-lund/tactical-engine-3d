# Second scenery collection · 28 December 2026

Add one new 3D model for each of the 22 scenery kinds represented in the [original collection](2026-12-28-scenery.md). Give each a distinct silhouette and use materials and details that fit its environment. Place every new model on a rotatable review map with some of its neighbours.

## Review

Run `game-godot/scenery.cmd`. The latest collection opens first. Press Tab or use the Round buttons to compare arrangements at the same site. The R1 suffix identifies models from the first collection. Click a prop or its name to isolate it, then use Escape for the whole map. Drag to turn and tilt, scroll to zoom, or use Space for automatic orbit. The number keys select the nine maps.

| Map | New work | Design cues |
| --- | --- | --- |
| 1 · Strangeholms | Loophole wall, twist pillar, wild rose | A recessed arrow slit, a spiral shaft with bronze bands and late blooms among fallen blocks. |
| 2 · Hollowbeck cemetery | Wheel headstone, laid hedge, toadstool cobble | The earlier sun mark becomes a pierced wheel. The woven hedge and mushroom colony frame the row. |
| 3 · Burial vault | Reliquary shelves, votive lantern | Wax seals, two arched niches, candle stubs and a small bronze cage. |
| 4 · Mine entrance | Tool crate, cart spoil, wayside post | A pick and sledge, a broken wheel among shale and copper, and a chain-hung light. |
| 5 · Drowned Mill | Mill door, harvest sacks | The wheel splits where the doors meet. A wooden measure rests in the grain. |
| 6 · Greywoods | Copper oak, river birch, forest pine, balanced boulder, eye menhir | Forked autumn crown, drooping branches, tiers of green needles, a weathered cap rock and a pierced standing stone. |
| 7 · Tave Marshes | Cotton reeds, drowned scrub | White seed heads and an exposed root system on the waterline. |
| 8 · Smoking Bay | Scroll coral | Scalloped plates with light rims among the older coral colonies. |
| 9 · Frozen coast | Ice bridge | A blue ice arch with an open span and tapering icicles. |

These are offline visual examples. They add no encounters, map blockers, movement rules or saved state. Keep and forest designs follow the Greywoods catalogs. The Hollowbeck locations follow `engine-backend/adventure/fixtures/hollowbeck.yaml`, and the reef follows the coral garden in `content/text/blackmarsh_smoking_bay_slice2.yaml`. The coast is an original ice study.

## Reproduction

Use the workshop and Godot setup from the first collection. For a clean rebuild, omit `--second`. The optional flag assumes the first 42 models and previews are installed.

```powershell
python game-godot/tools/scenery/build.py --second --previews
godot --headless --path game-godot --import
python game-godot/tools/scenery/package.py
godot --headless --path game-godot res://scenes/scenery.tscn -- --check
godot --path game-godot --windowed --resolution 1280x720 res://scenes/scenery.tscn -- --round 2 --shots pictures/scenery-round-2
```

The package check verifies one addition for each kind, distinct geometry, dimensions, indices, vertex attributes, library and game copies, and previews. It writes `scenery-42.zip`, `scenery-22.zip` and `scenery-64.zip` under `game-godot/build`. Each folder in an archive has a GLB, workshop card and preview. Godot-specific model cards are generated separately by the builder with the meshes in `game-godot/models`. Generated files stay local as in round one.

Review revisions cover both sets. Remove snow from the Greywoods pine to match the neighbouring oak and birch. Alternate the direction of the corner stones at Strangeholms so the courses overlap on both faces. To update a previously built collection, run `python game-godot/tools/scenery/build.py --previews keep_corner snow_pine` before the import. The forest pine keeps its original ID for existing maps.

The scene check switches rounds, isolates and turns each model, then restores its layout. Visual checks cover four directions on every map, with additional turns around the lamp post, scroll coral and first-round iron door at three window sizes. The local review controls use plain labels and share no campaign text slots.
