# Prompt log: figure center on battle-map fields

## Intent
The figures do not look centered on the battle map fields. Their center should be the center of the field they are placed on.

## Locked after implementation
- Standing point = occupied tile center (feet), not the torso.
- `gridToWorld` is ground-plane tile center (`y = 0`).
- `THREE.Sprite` pivot at the 256px cell foot line (`center.y = 15/256`).
- Do not plant feet with a world-Y lift (old `y = 0.85`); that parks them on the near diamond corner.
- Body taller than one tile may extend toward the far edge. Expected.
- Files: `map-visualizer/components/SpriteBillboard.tsx`, `gridToWorld` in `GridTiles.tsx`. Contract: `AGENTS.md` (Figure placement on tiles). Roadmap: `PLAN.md`.
