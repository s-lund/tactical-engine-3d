# Prompts — Drowned Mill remaining env stills + site map

Date: 2026-08-21

## Task

Finish the unfinished mill/story slice from PLAN.md. Do not start the parser. Do not fill Part 5 at runtime.

## Assets

Commission remaining `asset.env.*` stills through the same mill_floor style contract (wet stone grey, rot black, rust brown, tallow yellow; low single damp source; no glow/runes/crystal/ornate armour/heroic scale). Honor `reuse_key` (dry kit for loft + miller’s room). State variants: sluice open/closed, undercroft knee/waist, wheel jammed/turning. Do not commission `mill_floor_aftermath`. Loft stays empty.

## Site map

Generate from the IR location graph, not a drawing. Backend emits node col/row + water + blocked edges. Visualizer paints a compact HUD schematic. Combat hides it.

## Check

Playwright MCP missing in this session → `screenshot_hud.py` via `mcp-skills` uv. Probe :3000/:8000. Read the PNGs. Grain Store combat must hide mill art and show scavenger dogs, not skeletons.
