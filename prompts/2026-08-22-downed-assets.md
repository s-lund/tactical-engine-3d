# Prompt log: Downed / dead assets

## Intent
Show 0 HP units as corpses instead of despawning or standing idle.

## Locked
- Monsters: shared omnidirectional **bone pile** (duplicate one South frame across the 8-dir sheet).
- Heroes (fighter, mage, cleric, elf rogue): unique crumpled heaps, not bones.
- Generic NPC: `humanoid_downed` if there is no unique idle.
- Backend keeps the unit at 0 HP with condition `downed`. Visualizer pose is `downed` when `hp <= 0`.
- `?check=downed` for map verification.
