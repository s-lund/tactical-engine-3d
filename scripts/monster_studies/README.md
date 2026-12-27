# Monster studies

Double-click [start.cmd](start.cmd) on the workshop computer. It opens [the local viewer](http://127.0.0.1:8166/) in a browser. Keep its console open while viewing. The same launcher is available beside the existing workshop viewer as `start_monster_studies.cmd`.

Use **← / →** or the thumbnails to step through the 16 models in the original sidebar order. **1** selects the shape study, **2** the finished study. Each GLB link downloads the version in that pane. The PNG link opens the original reference image.

Open [the four animal studies](http://127.0.0.1:8166/?group=animals#otherworldly_steed) for a shorter loop through the steed, brindle dog, lean dog and black bear. **3** opens the latest sculpt with the previous finish at left. **Show original** swaps the left model back to the untouched workshop export. **View all 16** returns to the complete set at the same animal.

Drag to orbit, Shift-drag to pan and scroll to zoom. Q and E snap to sprite directions. R resets the view. Choose a clip, then press Space to play or pause. Scrub to inspect contacts. Clay reveals silhouettes without the textures.

Both models share a camera angle, lighting, pixels per metre and clip phase. Each is centred in its pane. The drawing is fitted independently to show its silhouette clearly and stays unlit. Only the background connected to the outside of its image is hidden in the viewer. The nearest available drawing is a held pose. Walking uses idle, both attacks use attack, and falling and rising use downed when available. The label shows the actual frame. The owl has idle drawings only.

## Approved models

On 27 December 2026 the Celestial Steed, black bear and both scavenger dogs were approved at pass 3. The other 12 were approved at pass 2. The Workshop and Godot copies use those exact files.

Each folder under `workshop-3d/library/monsters/<kind>/` contains the first export in `studies/original/`, the review passes in `studies/passN/`, and the approved GLB and JSON in `game/`. The comparison viewer and builders read the archived original so the baseline stays the same. The local checksum list is `workshop-3d/check_move/monster-studies.json`.

To restore a missing Godot copy, copy the approved `<kind>.glb` and `<kind>.json` from `game/` into `game-godot/models/<kind>/`. With the editor closed, run `godot --headless --path game-godot --import` and then `godot --headless --path game-godot --script res://tests/movements.gd -- <kind>`. For a visual check use `godot --path game-godot res://scenes/compare.tscn -- --kind <kind> --shot <absolute-path>.jpg`.

## Rebuild on the workshop computer

This is a local review set. The untracked workshop library and the existing sprite renders are required. The server uses standard Python and the Three.js files already installed under `map-visualizer/node_modules`. The build uses the local workshop Python with NumPy, SciPy and Pillow. The join checks use Blender 5.2. Run these commands from the repository root in PowerShell.

```powershell
& "$HOME/anaconda3/python.exe" scripts/monster_studies/build.py --check
& "$HOME/anaconda3/python.exe" scripts/monster_studies/animals.py --check
.\engine-backend\.venv\Scripts\python.exe scripts/monster_studies/serve.py --open
```

To rebuild a subset append its kind names to the first command. The source list is the Workshop (monsters) group of `workshop-3d/library/compare/viewer_data/models.json`. Rebuilding replaces only study outputs. It leaves the archived originals and approved game copies intact.

The shape pass deforms the geometry and joint pivots together, transports normals and tangents, and refits the animated root to preserve floor contact and hover clearance. The finish pass adds the markings, material changes and skinned details in `finish.py`, `scales.py` and `detail.py`. The builder checks source clip parity and calls the workshop creature checker on each export. Logs go to `tmp/monster-study-checks/`.

The animal pass reads those four finished studies, refits the bodies and expressions, combs fur onto the revised skin triangles and builds new tack, toes and ear edges. It also adjusts the head carriage and attack poses while preserving the original clip lengths and hit times. Its outputs are in each animal's `studies/pass3/` folder. The surface grids and bone order are specific to these workshop exports. Rebuild before starting the server so its catalogue detects the additional files.

With the server running, use this command in a second console to capture and exercise each comparison with local Playwright.

```powershell
.\engine-backend\.venv\Scripts\python.exe scripts/monster_studies/review.py --extra --width 1152 --height 700
.\engine-backend\.venv\Scripts\python.exe scripts/monster_studies/review.py --stage 3 --animals --portraits --extra --width 1368 --height 830
```

Read the front, action, profile, fallen and detail captures under `tmp/visual-checks/`. The static join test for smooth skins does not prove that every frame is free of intersections. The viewers load the exported GLBs directly.
