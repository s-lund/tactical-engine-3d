# Combat log ownership and Sneak Attack facing

Date: 2026-08-21

## Combat log

The visualizer must not reconstruct dice. `GameState.combat_log` is a structured list written on the same path that resolves attacks (`GameSession._try_resolve_combat`), plus End Turn and Undertow. Playback still carries `d20` for the combat beat; the Log panel reads `combat_log` so lines remain after `settle_combat`.

Entries use **display names** (`Unit.name`), never IR ids. Kinds: `attack`, `spell`, `damage`, `sneak`, `downed`, `end_turn`. Movement does not append. The list is unbounded during an encounter; `POST /game/init` (`reset`) and a new arena (`load_encounter`) clear it. `clear_arena` after a mill fight keeps the lines until the next encounter.

HUD: the existing story Log panel. Story/flavor is zinc; combat is amber. Newest at the bottom, auto-scroll. Sandbox (no `world`) shows the same panel on the right of `BattleHUD`.

## Sneak Attack

Read from SRD 5.2 Classes → Rogue → Level 1: Sneak Attack and the Rogue Features table (`rules/SRD_CC_v5.2.pdf`): once per turn, Finesse or a Ranged weapon, 1d6 at 1st then the odd-level column, crit also doubles those dice (Playing the Game → Damage and Healing → Critical Hits). Dagger is Finesse (Equipment → Weapons). Spell attacks are not weapons.

**User-locked deviation:** trigger is **flank or behind**, not Advantage or an ally within 5 feet. Uses the existing 8-dir facing (`grid.NEIGHBOR_STEPS` / `facing_toward`), evaluated on the **defender’s facing at the start of the strike** (before both figures turn toward each other).

Relative to facing, approach = direction from defender to attacker:

- Front (no sneak): facing and the two front diagonals
- Flank: the two side directions
- Behind: opposite facing and the two rear diagonals

Facing N: front N/NE/NW, flank E/W, behind S/SE/SW.

Sandbox rogue is level 1 Wood Elf (`elf_rogue`): 1d6.
