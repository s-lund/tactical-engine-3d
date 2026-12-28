# Third scenery collection · 28 December 2026

Add one new model of each scenery kind from [Round 1](2026-12-28-scenery.md) and [Round 2](2026-12-28-scenery-round-2.md). Fit them to the same nine map environments. Keep snow off the forest trees, stagger the joints in the ruined wall and allow rotation around each model.

## Review

Open `game-godot/scenery.cmd`. The latest complete round opens first. Tab advances to the next round at the same site, and the number keys select sites. R1 and R2 beside a model identify older props included for context. Click a name or model to isolate it and Escape to restore the map. Left-drag to turn and tilt, right-drag to pan and scroll to zoom. Space toggles continuous orbit. Q and E turn the camera by 90 degrees.

| Map | New pieces | Design |
| --- | --- | --- |
| 1 · Strangeholms | Lancet wall, fractured pillar | Paired window openings, a circular eye, alternating stone joints and a broken column with a fallen fluted drum. |
| 2 · Hollowbeck cemetery | Shrine headstone, briar arch, boxwood, shrine post | The old sun carving sits in a small roofed niche. A thorn arch and a clipped shrub flank the path. |
| 3 · Burial vault | Archive shelves, pilgrim lantern | Bound ledgers and three bays of rolled deeds. A bronze lantern with a loop handle repeats the cage on the cemetery post. |
| 4 · Mine entrance | Vault door, quartz spoil | A radial iron locking mechanism and pale crystals beside a hand sieve. |
| 5 · Drowned Mill | Corded crate, sack cart | Striped canvas, rope lashings and loaded wooden wheels. |
| 6 · Greywoods | Hollow oak, umbrella pine, fallen birch, basalt boulder, bound menhir | A hollow trunk lined with bark, high spreading needles, a splintered stump, a weathered basalt outcrop and bronze staples across a fractured stone. |
| 7 · Tave Marshes | Marsh irises, bent scrub, fern cobble | Purple flowers and sword-shaped leaves above the shallows, wind-bent branches and fronds on a mossy stone. |
| 8 · Smoking Bay | Brain coral | Ochre and turquoise colonies with winding, raised ridges. |
| 9 · Frozen coast | Calving shelf | A stepped lip above an undercut waterline with icicles of different lengths. |

These arrangements are art tests in the offline viewer. They use the same site references, lighting, scale and terrain as the first two rounds. No adventure, save, game rule or live encounter changes are required.

## Rebuild

Use the local workshop, existing game assets, NumPy, Pillow, SciPy, Blender for previews and Godot 4.7.2 as in the first round. Run the following from the root with the first two collections installed. Omit `--third` to rebuild all three.

```powershell
python game-godot/tools/scenery/build.py --third --previews
godot --headless --path game-godot --import
python game-godot/tools/scenery/package.py
godot --headless --path game-godot res://scenes/scenery.tscn -- --check
godot --path game-godot --windowed --resolution 1280x720 res://scenes/scenery.tscn -- --round 3 --shots pictures/scenery-round-3
```

The check cycles all rounds, isolates and rotates every model, restores each arrangement, and verifies that the additions cover the same 22 kinds. The packager validates mesh attributes, dimensions, archive contents, previews, model copies and wall joints. It retains the earlier package names and writes `game-godot/build/scenery-round-3.zip` for the latest 22 and `game-godot/build/scenery-86.zip` for the complete review set. Each model folder has the GLB, workshop card and preview. Godot cards, generated models, review images and packages remain local.
