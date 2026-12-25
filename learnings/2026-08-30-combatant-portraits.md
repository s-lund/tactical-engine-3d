# Combatant portraits (HUD busts)

Date: 2026-08-30

## What shipped

Painted 3:4 HUD busts for every unique combatant `kind` that has a model: `fighter`, `mage`, `cleric`, `elf_rogue`, `skeleton`, `goblin_shaman`, `goblin_spear`, `goblin_club_shield`, `scavenger_dog`, `bandit_short_sword`.

Path: `assets/sprites/portraits/<kind>/{kind}_portrait.png` (`384×512`, `role: "portrait"`). Visualizer: `portraitForKind` in `map-visualizer/lib/assets.ts`. Backend: `GameState.party` (`PartyMemberView`) so explore still has a roster after `clear_arena()`.

## Why not crop the isometric sheet

Classic CRPG party bars (BG / Pathfinder) are painted head-and-shoulders, not an isometric South cell. Cropping the billboard sheet reads as a tiny full-body sprite in a tall frame. Busts are generated from idle South as identity reference, then checked on the live HUD.

## Stand-ins / still unbuilt

- `river_bandit` reuses the `goblin_spear` bust (same as its idle sheet).
- `kessel` reuses the `fighter` bust (same as its idle sheet).
- Wren (`asset.char.wren`, mill `outputs: [portrait, world_model]`) has no `kind` and no bust yet.

## HUD

Left stack, gold frame when selected, HP pip, grayscale when downed. Click → `select` in sandbox/combat. Explore is display-only (no grid units). Inspected AI units use the same `kind` map.
