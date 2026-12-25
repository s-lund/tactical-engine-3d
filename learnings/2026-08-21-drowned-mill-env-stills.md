# Drowned Mill environment stills and site map

Date: 2026-08-21

## What shipped

Remaining explore stills for fixture 001 (loft, grain store, sluice closed/open, miller’s room, undercroft knee/waist, wheel jammed/turning) plus a site map derived from the IR exit graph.

## Root cause / design notes

- **`location_art` variants are backend-owned.** `_location_art_key()` returns `sluice_closed`/`sluice_open`, `undercroft_knee`/`undercroft_waist`, `wheel_jammed`/`wheel_turning` from open obstacles / flags. The visualizer only maps keys to PNGs.
- **Reuse.** Loft and miller’s room share `mill_interior_dry` with mill floor (same timber kit, different dressing). Grain store is `mill_interior_wet`. Loft stays empty.
- **Site map is not a painting.** `adventure/site_map.py` places nodes from `via` deltas (`stair_down`, `ladder`, `passage_west`, …). Visualizer paints `world.site_map`. Combat hides it with the stills.
- **Compact HUD.** A tall schematic pushed Talk to Wren below the fold; keep the SVG `max-h-28`.

## Verify

`uv run pytest tests/test_drowned_mill_site_map.py` (and the other drowned-mill tests) in `engine-backend`. Screenshots: `mcp-skills/drowned_mill_floor.png`, `drowned_mill_loft.png`, `drowned_mill_dogs.png`.
