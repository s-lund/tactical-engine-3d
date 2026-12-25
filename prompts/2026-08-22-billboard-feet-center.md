# Prompt log: feet at resting-area center

## Intent
Figures and scenery still sit too high: the bottom of each asset should be at the center of its resting area (one tile, or four tiles for 2×2). Bottoms were on the far/top vertex at every camera yaw. Green lines on the user’s screenshot marked that center line.

Playwright is headless Chromium in this environment (no window on the user’s machine). Dismiss the Credits modal before shooting the map.

## Locked after implementation
- Vertical yaw-only mesh, not `THREE.Sprite` and not `camera.quaternion`.
- Foot line `15/256` at local y=0; `position.y` stays 0.
- 1×1 = tile center; 2×2 = four-tile junction.
- Files: `SpriteBillboard.tsx`, `OcclusionSystem.tsx`, `AGENTS.md` figure-placement lock. Learning: `learnings/2026-08-22-billboard-feet-center.md`.
