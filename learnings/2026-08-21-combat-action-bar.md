# Combat presentation: tile select + action bar

Date: 2026-08-21

## Player report

Selection was a yellow fill + dashed orange on the figure; leftover cyan walk rim; no Attack control besides “click an in-range enemy.” Combat math was live. UX was not. Needed on mill arenas and the goblin sandbox.

## Root cause

Sprites stole clicks (`onClick` + raycast on a 2.4-wide billboard). Selected tiles used a yellow fill and a sprite tint. `attackable_unit_ids` painted as soon as a hero was selected, and clicking that tile POSTed `attack`. No Attack arming step, no inspect-only, no deselect, no bottom action groups.

## Fix

Ground-plane pick for hover **and** click (same Y=0 as move hover). Selection is one gold rim on the occupied cell. Backend `combat_actions` / `move_info` / `deselect`. Visualizer: Move is informational; arm a weapon then click the target tile; unarmed enemy click inspects; own tile deselects; Esc / empty ground cancel targeting without spending Action. Cyan walk rims hide while targeting. Same chrome for every adventure.
