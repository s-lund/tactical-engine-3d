# Dwarven cleric sheet: SW look-left and rear hair

## SW still defaults to looking right
Same failure as the fighter. The first `cleric_1_SW` was a right-facing three-quarter (SE). On the default SE camera a unit facing `"S"` displays SW, so that pose is the one you see on load.

**Fix:** regenerate SW from S + W only. Prompt “look LEFT, nose points left,” forbid looking right / tall human / sword.

## Rear frames drift the haircut
South / SW / SE / E locked short receding hair. N came back with a tonsure; NW / NE grew braids. At billboard size on the map the silhouette still read as the same dwarf (plate, round shield, warhammer, shorter than the fighter), so the sheet shipped. For a closer camera, lock the haircut in every rear prompt: short receding hair, no braids, no tonsure.

## Map check
Pixel check PASS (mage cell + binary alpha). Spawn `(8,7)` next to mage `(7,7)` and fighter `(6,7)`. Four yaws: no ghosting through the plate, feet on the occupied tile, scale shorter than the humans, identity stable enough at current billboard size.
