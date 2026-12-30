# Smoking Bay tactical scenery

Prepare three regional encounters for orbit and alignment review. Use at most three new reusable models per encounter. Explain story details that imply who built a structure, where it leads or what it contains. Integrate the approved layouts and their central obstacles into the live campaign, using the backend's movement and cover rules.

| Map | Encounter | New model IDs |
| --- | --- | --- |
| 10 | [1112 · Sunken fleet](../content/text/blackmarsh_smoking_bay_slice1.yaml#L143) | `galley_bow`, `galley_frames`, `sealed_cargo` |
| 11 | [2416 · Azure King's trial](../content/text/blackmarsh_smoking_bay_slice2.yaml#L112) | `grotto_ledge`, `coral_bommie`, `sea_plumes` |
| 12 | [2714 · Crystalline skeleton](../content/text/blackmarsh_smoking_bay_slice2.yaml#L123) | `glass_ribs`, `crystal_spine`, `vent_field` |

See the [story and placement notes](../docs/scenery-placement-alignment.md#smoking-bay). The [generator](../game-godot/tools/scenery/bay_openings.py) starts each battle in a temporary game, captures the live projection and then removes the obstacle units for the previous layout. Keep the hero, destination and party deployment the same in both samples. Verify standing room and an unobstructed passage for each enemy footprint.

## Reproduce

From the repository root with the [workshop Python environment](2026-12-29-scenery-placement.md) and Godot 4.7.2, build and import the scenery. Use `--bay` to rebuild only the nine new models if previous scenery sets are already installed.

```powershell
python game-godot/tools/scenery/build.py --placement
godot --headless --path game-godot --import
game-godot\placements.cmd -- --map 10
```

Select a map or group in the sidebar and drag to orbit. Press B for the brief, F for the route and footprints and Tab to compare at the same angle. Press Escape to return to the whole map.

After generating the openings, run the checks and review images captured from a real window.

```powershell
godot --headless --path game-godot res://scenes/placements.tscn -- --check
godot --path game-godot --windowed --resolution 1440x810 res://scenes/placements.tscn -- --bay --views 4 --shots pictures/bay-review
godot --path game-godot --windowed --resolution 1440x810 res://scenes/placements.tscn -- --bay --details --shots pictures/bay-focus
```
