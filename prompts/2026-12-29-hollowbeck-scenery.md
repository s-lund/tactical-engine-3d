# Hollowbeck scenery in live encounters

Continue with the next three entries in the [scenery plan](../docs/scenery-placement-alignment.md). Use up to three new reusable objects for each room. Bring the approved layouts into live encounters, preserve the existing tactical state and keep all six layouts available in the viewer. Source descriptions are in [Hollowbeck](../story/fixture-hollowbeck.md).

## Scenes

- **4 · Dig floor**. Anchor a trestle bench to the workbench interaction at (2, 7). The tools and parcel sit above the rubble. Keep the jump and landing clear. Place three low shale cribs along the other cover cells. Five identical two-tile sections of plank ramp connect the existing lanterns. Use the existing boulders and spoil at the western cut.
- **5 · Pen guard**. Seat the existing iron door and two lengths of staggered masonry on the north perimeter, using the same continuous stone base as the crypt. Centre a shallow step at (4, 0) facing the guard at (4, 2). Keep the original cover square at (4, 1). Four straw pallets and a group of banded powder kegs recall the store's two uses. These pieces do not change movement or introduce a working door.
- **6 · Old crypt**. Fit four arched bays to the outer kerb. Combine two existing empty racks with one two-level rack of shrouded biers and a three-level rack with a lead coffer. Eight of the eleven levels are empty. The inspection party equips and lights a torch before entry using the engine's gear and light actions. The shelves introduce no cover.

## Reproduce

Use the workshop Python environment and Godot 4.7.2 from the [first review](2026-12-29-scenery-placement.md). Run from the repository root. The placement build includes the original review models. To rebuild just the nine new ones use `--hollowbeck`.

```powershell
python game-godot/tools/scenery/build.py --placement
godot --headless --path game-godot --import
game-godot\placements.cmd
```

The launcher prepares six disposable openings. The [viewer](../game-godot/scripts/placements.gd) uses the same server placements and [battle renderer](../game-godot/scripts/scenery_placement.gd) as live play. Only the inspection party automatically prepares a torch for the crypt. Select a model or assembly to focus. Drag to orbit, scroll to zoom, press F to inspect bases and cover, Tab to compare art and Escape to return to the whole map.

```powershell
uv run --project engine-backend --locked python game-godot/tools/scenery/encounters.py
godot --headless --path game-godot res://scenes/placements.tscn -- --check
godot --path game-godot --windowed --resolution 1280x720 res://scenes/placements.tscn -- --review --shots pictures/hollowbeck-review
```

The check compares each cover anchor with the engine, tests placement against all standing centres, checks the ramp supports and verifies that changing the art preserves the camera, picking and opening state. Inspect each quarter turn, including the back of the door and the side bay. The viewer controls and model names are developer labels. I reviewed those labels in the rendered window against the scene descriptions and the generated cards. This pass adds no adventure text.
