# Playing on a Grid + Wood Elf Rogue

## Playing on a Grid (next PLAN item)

Cite Playing the Game → Playing on a Grid and Movement and Position → Moving around Other Creatures in `rules/SRD_CC_v5.2.pdf`. Legal: repo-root `NOTICE`.

Shipped:

- Entering an orthogonal **or** diagonal neighbor costs **1** square (`engine-backend/grid.py`).
- Difficult Terrain costs **2**. Sandbox map flags live on `GameSession.difficult_terrain` (empty). Enemy creature spaces also count as Difficult Terrain.
- Allies may be passed (cost 1). You cannot willingly **end** stacked. Scenery stays impassable and still corner-clips diagonals.
- Tiny / Incapacitated / two-size-apart pass-through exceptions are **not** modeled.

Visualizer hop timing: every grid step is **180 ms** (dropped the 270 ms diagonal leftover).

## Elf race / Rogue class

Cite Character Origins → Character Species → Elf (Wood Elf lineage Speed 35), Classes → Rogue, Character Creation → Standard Array by Class, Character Backgrounds → Criminal, Equipment → Leather Armor and Dagger.

Sandbox sheet `elf_rogue`:

- Array 12/15/13/14/10/8 + Criminal DEX+2 CON+1 → 12/17/14/14/10/8
- Leather 11+DEX = 14 AC; Dagger +5 / 1d4+3 piercing; HP 8+CON = 10; Speed 35 ft = **7** squares
- Packages: `engine-backend/srd/species.py` (`ELF_WOOD`), `engine-backend/srd/classes.py` (`ROGUE`)

Not wired: Darkvision, Fey Ancestry, Keen Senses, Trance, Druidcraft, Expertise, Sneak Attack, Thieves’ Cant, Weapon Mastery, Cunning Action, Light extra attack / Nick, Two-Weapon Fighting feat.

HUD shows the unit name **Elf Rogue** (existing Selected label). No new frontend rules surface.

## Dual daggers

Sprites show two daggers. Mechanically this is still **one Attack action** (same as the rest of the sandbox). Dual-wield is a visual/loadout stand-in.

## Roster / deployment

4th player-side hero. Kind `elf_rogue` (species_loadout). Default attacking-from-south:

- fighter `(6,12)` → mage `(7,12)` → cleric `(8,12)` west-to-east on the inward rank, facing `N`
- rogue `(7,13)` centered on the next rank behind the mage

Same order north-to-south on a column approach; defended uses the middle rank facing `S` with the rogue on the north rank behind them.

## Assets

Stem `elf_rogue`, bucket `characters/player`. Idle + attack + defend + hit 8-dir sheets. Pixel-check PASS. Battle-map check PASS (zoomed crops: dual daggers, feet on tile, no grid-through-body; combat poses still this character). Paths under `assets/sprites/characters/player/elf_rogue/` and the public copy. Both `assets_index.json` files merged (rich metadata kept).
