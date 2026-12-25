# Grain Store combat: occupancy without SpriteBillboards

Date: 2026-08-21

## Player report

`?adventure=%3DDrowned_mill` (value `=Drowned_mill`). Grain Store combat showed cyan water tiles and occupied pads, but no hero or dog billboards.

## Root cause

Two stacked failures:

1. **Next on :3000 was hung.** `GET /` and sprite-sheet HEADs timed out (5s). `GridTiles` occupancy is geometry, so it still painted. Every `SpriteBillboard` uses `useLoader`; they sat in one shared `<Suspense fallback={null}>`, so **no unit drew**.
2. **Broken adventure query.** `?adventure=%3DDrowned_mill` is `adventure==Drowned_mill`. The visualizer forwarded `=Drowned_mill`; the backend only matched exact `drowned_mill` and would init the goblin sandbox. The attached HUD was already mill (units existed on `/game/state`); the missing art was (1).

Figure placement (`center = (0.5, 15/256)`, no world-Y lift) was not the bug.

## Fix

- Restart the one Next bound to :3000 (do not start a second).
- Per-unit `Suspense` in `BattleScene` so one hung sheet cannot blank the whole roster.
- Normalize mill aliases (`=Drowned_mill`, `drowned-mill`, encoded `=`) in `adventureIdFromSearch` and `normalize_adventure`.

## Verify

`mcp-skills/drowned_mill_dogs.png` (+ crop): four party billboards on the south rank, three scavenger dogs on the sacking heap. Alias init: `mode=explore`, `location_art=mill_floor`.
