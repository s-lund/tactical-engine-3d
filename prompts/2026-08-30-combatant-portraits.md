# Prompt log — Combatant portraits

Date: 2026-08-30

## Intent

Create portraits for all character models and include them in the UI, similar to classics like BG 1, 2 and 3 or the Pathfinder series. Mention them in important `.md` files so other agents know they exist.

## Locked

- Unique combatant kinds with sheets get a 3:4 painted bust (not an 8-dir sheet, not a grid plant).
- Party bar on the left. Click = backend `select`. Inspected enemies share `portraitForKind`.
- Backend owns `GameState.party`. Explore HP comes from the world party bag.
- `river_bandit` / `kessel` reuse spear / fighter. Wren still unbuilt.
- Document in `AGENTS.md` (locked), `PLAN.md`, asset-creation skill + `reference.md`, `rules/engine-mapping.md`.

## Identity refs

Idle South cell of each spritesheet. Grimdark painted bust, dark interior background, no glow, same person as the sprite.
