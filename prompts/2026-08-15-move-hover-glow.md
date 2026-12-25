# Prompt log: movement hover glow

## Intent
When the mouse hovers over battle map fields, show a blue glow around valid movement fields so it is obvious where a hero will go on click.

## Locked behavior
- Glow is frontend-only; backend reachable tiles remain the source of truth.
- All currently reachable tiles get a cyan rim.
- The hovered reachable tile gets a stronger additive glow (click-target preview).
- No glow on invalid, occupied, or unselected tiles.
- Camera rotation: glow lives on the tile in world space (no extra yaw logic).
