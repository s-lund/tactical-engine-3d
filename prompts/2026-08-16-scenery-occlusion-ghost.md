# Prompt log: scenery ghosting when it hides units

## Intent
Objects should look semi-transparent when they block the view of a monster, NPC, or hero.

## Locked after grill
- All scenery (trees, buildings, bushes, props). Never other units.
- Soft ghost: ~40% opacity, fade in/out over ~150ms, restore when no longer blocking.
- Presentation only. Do not add backend LOS.
- Screen test (view-space body AABB + closer-than depth), not a grid “in front” heuristic, so 90° yaw and slide/lunge stay correct.
- Keep `depthTest={false}` and painter order. Do not raise unit renderOrder.
