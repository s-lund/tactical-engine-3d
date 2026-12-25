# Prompt log: Mage-first vertical slice

## Intent
Nail the mage (movement, map turning, stable 8-dir sprites) on a basic battle map before integrating other assets. Clear BE/FE split.

## Locked requirements
- Backend owns state; frontend visualizes and sends intents.
- Flat empty 15×15 grid; mage at center `(7,7)`; movement max/remaining `5`.
- Click mage → highlight reachable tiles; click highlighted tile → move.
- Multiple moves until MP exhausted; End Turn restores full movement.
- 8-directional movement: ortho cost `1.0`, diagonal `1.5` (float MP).
- Camera FE-only: Q = CCW 90°, E = CW 90°, plus HUD buttons.
- Out of scope: fighter, skeletons, terrain, attacks, multi-unit turns.

## Implementation notes captured in session
- FastAPI: `/game/init`, `/game/state`, `/game/action` with select/move/end_turn.
- Next.js R3F orthographic iso visualizer + billboard atlas frame selection from camera yaw vs unit facing.
- Sprite sheet black backgrounds keyed to alpha at load time.
