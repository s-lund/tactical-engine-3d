# Prompt log: combat presentation (centering, paths, select, action bar)

## Implementation prompt (core)

Fix four general combat-presentation problems for the sandbox goblin arena, mill arenas, and every future adventure. Do not mill-special-case. Grill already happened; do not re-grill; do not git commit.

1. Figures not centered (worst on dogs). Locked billboard math unless proven the bug. Diagnose sheets vs code.
2. Select by clicking the occupied tile (ground plane). Tile-based selection chrome. HUD: “Click a hero’s tile”. Enemy tile without Attack armed = inspect. No leftover cyan walk rim while targeting.
3. Equal-cost walks should be geometrically straight (fewest turns / along the line / cardinal bias). Backend Dijkstra owns the path. Tests: 8×8 and 15×15.
4. BG2-style action bar, all adventures: Move informational (click tile walks, no Move mode); Attack = SRD Attack with backend weapon buttons; hide empty groups; arm then click target tile; Esc / empty-ground / own-tile cancel/deselect as grilled.

Out of scope: mill stills, site map, log headings, explore copy, arena textures, parser, Part 5 lore, Wren/Kessel art, OA / Dash / Disengage / Dodge / spell slots / Initiative unless already shipped.

## Grill answers used

- Move on the bar = informational, not a targeting mode.
- Enemy tile with Attack not armed = inspect-only.
- Cancel: empty-ground cancels targeting (hero stays selected); reachable click while targeting does not walk; own tile deselects; Esc cancels targeting only.
- Attack group = SRD Attack; one button per backend attack; English labels.
- Hide empty Skills/Bonus Action groups.
