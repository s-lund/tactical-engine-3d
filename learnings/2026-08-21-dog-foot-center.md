# Dog paws were bbox-centered, not foot-centered

Date: 2026-08-21

## Player report

Grain Store occupied tiles painted, but scavenger dogs sat on the tile edge. Worst on dogs; lock in `SpriteBillboard` (`gridToWorld` + `FOOT_CENTER_V = 15/256`) was not the bug.

## Root cause

The stitcher scaled the silhouette and pasted at `(256 - width) // 2`. That centers the **bbox**, not the paws. Humanoids are close enough. Profile dogs are long: W/E/NE/NW foot centroids were 20–33px off x=128 while the foot **pad** was the correct 15px. The visualizer pins `(0.5, 15/256)` to the occupied-tile center, so the paws sat on a diamond edge. `punchBlackToAlpha` did not crop the cell.

## Fix

`build_sheet.py` plants **foot contact x** at 128 (lowest opaque rows), still 15px foot gap. Restitched scavenger_dog idle/attack/defend/hit (`--target-height 140`). `check_sheet.py` now asserts foot x; bbox center may drift on long animals. No per-kind world offset.
