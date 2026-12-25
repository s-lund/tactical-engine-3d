# Drowned Mill explore UI — description vs log, leftover 8×8

Date: 2026-08-21

## Player report

After talking to Wren the right panel was a gray blob: here-and-now mixed with history. Explore also left a dead 8×8 isometric diamond (`WorldSession` called `reset_arena(8, 8)` on init and after combat).

## Root cause

- `world.description` and `world.log` were both dumped into one HUD stack. Talking logged Wren’s presence line (`_INTENT_LINE`) so the same room-moment text appeared twice, then her facts piled into the same unlabelled block.
- Explore had no map, but the visualizer always rendered `BattleScene`. An empty 8×8 was leftover arena, not the mill.

## Fix

- Description = this room, this moment (seed + water + Wren presence while she is on Mill Floor). Log = quest hook, travel crumbs, learned facts. Dialogue answers go to log only; presence stays in description until you leave.
- `world.location_art` is a backend key (`mill_floor`, `loft`, …). Visualizer maps `mill_floor` to one still. Combat hides it. `mill_floor_aftermath` is reserved; no second painting yet.
- `GameSession.clear_arena()` → 0×0. Explore does not paint `BattleScene`. Combat still uses encounter spec sizes.

## Aftermath hook

Backend `_location_art_key()` can later return `mill_floor_aftermath` when fixture copy needs battle signs. Add a PNG + `LOCATION_ART` entry. Do not commission that variant until the text clearly asks for it.
