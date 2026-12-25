# Prompts — Combat arena ground textures

Date: 2026-08-22

Implement PLAN.md **Combat arena tiles** (Adventure presentation, all fixtures).

Grilled (do not re-ask):

1. Palette: room still when present, else locale palette.
2. One small repeating ground tile color-matched from the still, tiled on world XZ. Not a stretched still, not screen-space. 90° yaw needs no second mapping.
3. No still (default sandbox): keep gray checkerboard. Do not use mill art in sandbox-only.
4. Overlays stay translucent fills/rims on top of the texture. No extra water texture.

Visualizer paints. Do not invent engine-owned tile art. Backend cells stay 1. Occupancy/reach lists stay backend-owned. `TILE_SIZE` 1.5, `SPRITE_PLANE_SIZE` 2.4, default ortho zoom 24, foot pivot locked, hover/deploy overlays locked.

Visual check: Playwright MCP missing this session → `screenshot_hud.py` via `mcp-skills` uv. Probe :3000/:8000. Sandbox gray; Grain Store textured at yaw 0 and 90; cyan/amber rims on top.
