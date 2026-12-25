# Prompt log: Dwarven cleric 8-dir sprites

## Intent
Use the asset-creation skill to add a player cleric next to the mage and fighter.

## Locked identity
- Stem `cleric`, bucket `characters/player`.
- Male dwarf, shorter and stockier than the fighter, unhelmeted (beard must read at billboard size).
- Thick dark-brown beard, short receding hair, dull dented iron plate (not shiny gold paladin, no glow).
- Warhammer in the **right** hand, round wooden iron-rimmed shield on the **left**. Small dull bronze holy mark on the shield is OK.
- Same grimdark world as fighter/mage. Same MP 5. Facing `"S"`. Spawn `(8,7)` east of the mage.

## Generation notes
- Canonical South first, then orbit from this dwarf only. Do not use mage/fighter three-quarter frames as pose refs.
- SW must say **look LEFT / nose points left**. First SW came back looking right (SE); regenerated from S+W only.
- Stitch with `.cursor/skills/asset-creation/scripts/build_sheet.py`; pixel-check with `check_sheet.py` (PASS); map-check with `screenshot_map.py` (four yaws).
