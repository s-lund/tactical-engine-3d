# Handoff: feet still on the far vertex of every tile

Repo: `C:\Users\big10\projects\tactical-engine`

## Success criterion (the player’s eye, not world-space theory)

On the isometric battle map, the **bottom of each asset** (feet, trunk, rock base) must sit on the **horizontal midline of that asset’s resting diamond** — the widest left–right line through the occupied tile(s).

- 1×1: midline of that one diamond.
- 2×2 (boulder, oak): midline of the combined 4-tile diamond, i.e. the four-tile junction.

Today every asset’s base sits on the **far / top vertex** of that diamond (the corner furthest from the camera, highest on the screen). The empty near half of the diamond is in front of the feet. This is true at every 90° yaw (Q/E). The offset is about **half the screen-vertical height of the resting diamond**.

The user annotated this: orange/yellow horizontal lines through the diamond centers (desired feet), red circles on current feet at the top vertex. Treat those drawings as ground truth.

**Do not ship** until a screenshot you Read yourself shows feet on those midlines for: a 1×1 hero, a 1×1 enemy/scenery, and a 2×2 boulder or oak, at yaw 0° **and** yaw 90°.

## Why previous agents failed (do not repeat)

1. **`AGENTS.md` “figure placement locked”** currently claims a vertical yaw-only mesh already plants feet on the diamond center. **That claim is false.** The user opened `http://localhost:3000` after those changes and saw **no visual difference**. Update the lock **after** the screenshot matches, not before.
2. Agents treated “`gridToWorld` returns tile center” as “feet look centered.” World XZ center ≠ the screen position of the visible base. Occupied-tile meshes and billboards can share the same `gridToWorld` point and still *look* like the far vertex.
3. **`THREE.Sprite` / spherical billboards** and **copying `camera.quaternion`** pitch the quad; isometric camera-up has an XZ component toward the far vertex. A world-Y lift (`y = 0.85`) overshoots to the **near** vertex. Both were tried historically (`learnings/2026-08-15-figure-tile-centering.md`, `learnings/2026-08-22-billboard-feet-center.md`).
4. The last session switched `SpriteBillboard` to a vertical `THREE.Mesh` with yaw-only `atan2` and `FOOT_CENTER_V` geometry translate (`mesh.position.y = 0`). Then it **declared victory from overlay math and a biased image caption**. Magenta ground discs were added at `gridToWorld`; pixel-picking suggested feet near those discs, but **the user still sees feet on the far vertex**. Either the discs were also on the far vertex (misidentified as “center”), or the live tab was stale. **Do not trust that measurement.** Re-prove with a debug disc **and** a drawn horizontal midline on the occupied diamond in the same PNG.
5. First Playwright loads hit the **Credits** modal (`StartupCredits`, Continue), not the map. `screenshot_map.py` now clicks Continue if present. Overlaying `tile_to_screen` on a **full 1400×900 page** is wrong if the WebGL canvas is not the full page — pick the canvas bounding box.
6. Image-caption tools in this environment **repeat the user’s bug description** even after a fix. Verify with **your own pixel checks** (occupied-diamond vertices vs foot texels) and by looking at crops. Pytest is not a visual check.

## Current code (starting point)

- `map-visualizer/components/SpriteBillboard.tsx` — vertical `THREE.Mesh` plane, `yawTowardCamera`, geometry `translate(0, 0.5 - FOOT_CENTER_V, 0)`, `FOOT_CENTER_V` from `lib/occlusion.ts` (15/256). `SPRITE_PLANE_SIZE = 2.4`.
- `map-visualizer/components/GridTiles.tsx` — `TILE_SIZE = 1.5` (already shipped; do not revert). `gridToWorld` = `(x - (width-1)/2) * TILE_SIZE` on XZ, y=0. Occupied fill is the light tile under the unit.
- `map-visualizer/components/BattleScene.tsx` — footprint center: `gridToWorld(unit.position.x + (w-1)/2, unit.position.y + (h-1)/2, …)`.
- `map-visualizer/components/IsometricCamera.tsx` — ortho, `DEFAULT_ORTHO_ZOOM = 24`, eye `(sin(yaw)*22, 18, cos(yaw)*22)`, `lookAt(0,0,0)`, yaw `rotationSteps * π/2 + π/4`.
- Sheets: 2048×256, 8 frames; fighter opaque rows ~31..240 of 256 (≈15px foot gap). Pipeline: `punchBlackToAlpha`, `alphaTest={0.15}`, `depthTest={false}`.

**Out of scope unless it blocks this:** tile textures (already in for mill; sandbox gray is intended), growing `TILE_SIZE` further, SRD rules.

## How to debug (required)

1. Probe `http://localhost:3000` and `http://127.0.0.1:8000/game/state` (5s). One Next on 3000, one uvicorn on 8000. Never `cursor-ide-browser`. Playwright MCP `server: "playwright"` if present; else `.cursor/skills/asset-creation/scripts/screenshot_map.py` (Credits Continue) or `screenshot_hud.py --click Continue`.
2. Hard-refresh / cache-bust `?v=` so you are not looking at a Fast Refresh failure. A JSX typo in `BattleScene.tsx` already blanked the map once this thread.
3. Draw on the PNG: for one occupied 1×1 diamond, mark **far vertex, near vertex, left/right vertices**. The desired foot line is **left–right through the intersection of the diagonals** (the orange lines in the user’s shot). Current feet should sit on the far vertex; after the fix they sit on that midline.
4. Temporarily parent a **tiny ground disc** to the billboard’s standing point **and** a second disc at the geometric center of the occupied tile mesh. If both discs sit on the far vertex, `gridToWorld` / tile mesh / camera projection is the bug. If discs sit on the midline but art feet do not, UV / `FOOT_CENTER_V` / quad orientation is the bug. If discs sit on the midline and art feet sit on the far vertex, the visible base is not at `position` (billboard tilt or texture).
5. Fix **one shared path** in `SpriteBillboard` / `gridToWorld` / footprint center. Do not per-asset nudges. Overlays (reach cyan, deploy amber) stay on world XZ; do not remap tiles in screen space. A yaw-dependent **sprite-only** XZ nudge toward the camera is allowed **only if** you prove the standing point must move with the camera to keep feet on the diamond center at every 90° step — and you screenshot all four yaws.
6. After the fix: remove debug discs. Screenshot yaw 0 and 90. Read the PNGs. Update `AGENTS.md` figure-placement lock, `PLAN.md` snapshot, and a short `learnings/YYYY-MM-DD-….md` with the **actual** cause (not the previous Sprite story if that was wrong). Do not commit unless asked.

## Visualizer rules

Follow `.cursor/skills/visualizer-playwright/SKILL.md`. Canvas sprites are not in the a11y tree. Do not start a second Next.

## Links

- Sandbox: `http://localhost:3000` (Credits → Continue).
- Mill combat textures: `http://localhost:3000/?adventure=drowned_mill` then Grain Store. Placement must be correct in **both**.
