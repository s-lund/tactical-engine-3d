# Prompt log: Goblin warband 8-dir sprites

## Intent
Use the asset-creation skill to add three goblin enemy variants, replace the sandbox skeleton spawn, and lock an enemy-folder convention for similar kinds.

## Locked identity (same tribe)
- Hunched classic goblins, shorter than the mage (stitch `--target-height 168`).
- Warty mud-green skin, yellow-amber eyes (no glow), dirty ochre hide, bare clawed feet, **no helmets**.
- Grimdark PBR, same world as mage/fighter/cleric. Isolated black `#000000` void, isometric ~40° down.
- **Shaman** (`goblin_shaman`): ragged hide robes, skull fetishes, gnarled skull-topped staff in the **right** hand. No shield, no spear.
- **Spear** (`goblin_spear`): loincloth + baldric, crude wooden spear with dull iron head in the **right** hand. **No shield**.
- **Club+shield** (`goblin_club_shield`): spiked wooden club in the **right** hand, small round wooden iron-rimmed shield on the **left**.

## Storage
- `assets/sprites/enemies/<species>/<loadout>/` with stem and `UnitKind` `{species}_{loadout}`.
- Species `catalog.json` lists variants. Skeleton `kind: skeleton` is grandfathered.

## Spawn
- Replace skeleton. 3×2 one rank north of the default south party: back `spear / shaman / spear`, front `club / spear / club` at `(6..8, 10..11)`, facing `"S"`.
- Enemy units occupy tiles (not scenery). All AI chase on End Turn.

## Generation notes
- Canonical South first per variant, then W/E/N, then three-quarters from S+W or S+E only.
- Club SW first came back looking right; regenerated from S+W with “NOSE POINTS LEFT.”
- `build_sheet.py --target-height 168 --luma-floor 40`; `check_sheet.py` PASS; map-check four yaws next to the party.
