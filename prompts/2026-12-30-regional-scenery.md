# Regional scenery review

Prepare three more encounter openings for orbit and alignment review. Use up to three new reusable props per site. Integrate the approved layouts into live Godot battles and show those same battles in the viewer.

[Holms Ridge and Ashdown](../content/text/blackmarsh_greywoods_shire_slice1.yaml) supply the keep seepage, orchard, timber ford and Ranger references. The [Tave Marshes](../content/text/blackmarsh_southern_frontier_slice2.yaml) supply the black stone, full moon, claw tracks and tidal channels. The [opening generator](../game-godot/tools/scenery/encounters.py) uses a temporary campaign for each encounter, skipping travel via the regional test helpers and waiting for the full moon at 1709.

| Map | Encounter | New model IDs |
| --- | --- | --- |
| 7 | Greywoods 0409, Holms Ridge | `breached_drain`, `hazel_hurdle`, `orchard_baskets` |
| 8 | Greywoods 0608, Ashdown Creek | `corduroy_ford`, `ranger_blaze`, `timber_stack` |
| 9 | Southern Frontier 1709, Tave Marshes | `skyfall_monolith`, `claw_tracks`, `moon_lilies` |

For Holms Ridge, start with the intact structure. The keep needed a raised road, access from the fields and a culvert under the road. Build the stair and arch into one retaining wall. Stagger the masonry across the corners and carry the paving onto the bank. Let the east end fail, leaving fallen stones on the slope. Check the remains from both the orchard and the back of the bank.

## Reproduce

Use the [workshop Python environment](2026-12-29-scenery-placement.md) and Godot 4.7.2. Run from the repository root. Use `--crossings` instead of `--placement` to rebuild only the nine new models on an installation that already contains the earlier scenery.

```powershell
python game-godot/tools/scenery/build.py --placement
godot --headless --path game-godot --import
game-godot\placements.cmd
```

Select 7, 8 or 9. Choose a group in the sidebar to centre the camera. Drag to orbit, right-drag to pan and scroll to zoom. F shows bases, Tab swaps art, L cycles lighting and Escape restores the whole map.

To revisit the revised terrace alone, rebuild `breached_drain` with the same build script, run the Godot import again and open `game-godot\placements.cmd -- --map 7 --item 1`.

```powershell
uv run --project engine-backend --locked python game-godot/tools/scenery/encounters.py
godot --headless --path game-godot res://scenes/placements.tscn -- --check
godot --path game-godot --windowed --resolution 1440x810 res://scenes/placements.tscn -- --review --shots pictures/regional-turns
godot --path game-godot --windowed --resolution 1440x810 res://scenes/placements.tscn -- --review --details --shots pictures/regional-details
```

Inspect the four views of each site and the nine details. The checks cover live campaign selection, repeated updates, clearing scenery for unrelated encounters, unique groups, positions, rotation, standing clearance, the ford landings, lily placement, tile picking, camera stability and restoring the original opening. The ground marks under the paw prints are decorative. The ford, water and rocks confer no movement or combat effects.
