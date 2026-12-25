# Prompt log: mouse-wheel map zoom

## Intent
Add mouse-wheel zoom in/out on the battle map without breaking the locked isometric camera.

## Constraints
- Frontend only (`map-visualizer/`). Zoom is local presentation, not backend game state.
- Keep 90° yaw steps, world-XZ overlays, locked figure placement, move glow, and deployment tint.
- Match camera type: orthographic → change `camera.zoom`, not orbit distance.
- Sensible min/max clamps. Preserve Q/E rotate. Do not remap the grid to screen space.
- Visual check via `screenshot_map.py` / Playwright wheel, not the Cursor IDE browser.
