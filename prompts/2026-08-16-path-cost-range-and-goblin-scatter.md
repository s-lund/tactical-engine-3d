# Prompt log: path-cost range and goblin scatter (2026-08-16)

## Intent
Backend-only. Movement and attack range must be path cost on the walkability graph, not a circle through walls. Goblins must scatter on the opposite half of the map from the heroes.

## Locked
- Range is path cost through walkable tiles (8-dir, ortho 1.0 / diagonal 1.5 — match existing movement; do not switch topology).
- Blocked tiles cut the flood fill; range wraps around obstacles. Occupied tiles stay unstandable; enemy tiles remain valid melee destinations.
- No line of sight (not in the engine yet).
- Hero 3×3 deployment zone unchanged. Sandbox default `encounter=attacking`, `approach=S` → `(6..8, 12..14)`.
- Exclusion is init-only. Opposite half generalizes from encounter+approach, not south-only forever.
- Scatter across that half (not a packed 3×2, not one far-edge clump). Visualizer still paints backend lists only.

## Out of scope
Visualizer/camera, second uvicorn/Next process, git commit.
