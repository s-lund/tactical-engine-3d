# Integrate the approved battlefield sizes for maps 1–21

Use 24×24 as the starting point for new encounters. Follow the [story sources and measurements](../docs/scenery-placement-alignment.md#size-review-for-maps-121). Preserve the flooded mill cellar and the other confined spaces. Extend roads, trenches and shores along their main axis. Keep the existing model scale.

Use the regional campaign formation and static obstacle setup from maps 19–21. Apply the approved changes to maps 7–14 and 16–18 only. Key the Godot banks to the encounter and dimensions from the server. Keep the last 14×12 formation and obstacles for comparison in disposable games. Use the existing models. Leave campaign saves and unrelated edits untouched.

With the normal Godot models imported, run these from the repository root in PowerShell.

```powershell
uv run --project engine-backend --locked python game-godot/tools/scenery/encounters.py
& $env:GODOT --headless --path game-godot res://scenes/placements.tscn -- --check
& $env:GODOT --windowed --resolution 1280x720 --path game-godot res://scenes/placements.tscn -- --resized --views 2 --shots pictures/liveSizes
uv run --project engine-backend --locked python game-godot/tools/scenery/sizes.py
& $env:GODOT --headless --path game-godot res://scenes/size_review.tscn -- --check
uv run --project engine-backend --locked python scripts/verify.py --scope backend --backend-paths tests/test_ridge_creek_marsh_scenery.py tests/test_scenery_placement.py tests/test_shire_castle_scenery.py tests/test_smoking_bay_scenery.py tests/test_wagons_cove_warrens_scenery.py tests/test_farm_mines_forge_scenery.py
game-godot\placements.cmd -- --map 7
```

Open every capture. Inspect the orchard gap, ford, reef channels, queen’s passage and any tile where an object looks walkable. Compare each opening with **Tab** at the same camera angle. Check **F** for routes, bases, facing and cover, **B** for the [story notes](../docs/writing/scenery-size-review.md), **Q / E** for quarter turns, drag orbit, zoom, group focus and hiding figures. Use `game-godot\size-review.cmd -- --map 7` for the size decisions on all 21 maps.

Compare shortest hero approaches, both flanks, full footprints, sight and cover in both directions. Check deployment on the last row, checkpoint restore, the first round, victory and campaign save/load. Run the full repository verification before closeout.

For an upgrade check, use a separate disposable store for each site. Enable combat autosave and start the encounter with the previous formation and obstacles. Verify that the deployment checkpoint resumes with that setup. Load the same store using the new layout. Expect the previous combat replay to fail verification. Recover the precombat state on that disposable store and restart the encounter. Check the dimensions, then test a new checkpoint. Leave player saves alone.
