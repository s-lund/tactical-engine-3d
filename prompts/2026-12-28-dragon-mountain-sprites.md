# Dragon Mountain sprite suites

Complete the four remaining 8-direction sets for the wyvern, manticore, Naomi and grove dryad. Keep their painted HUD portraits. Reference the idle cardinal quads in the wyvern and dryad folders for silhouette and the mage's South frame for camera and scale.

## Art direction

Paint one orthographic tactical miniature from eight angles, looking down from about 35–40°. Use muted earth colors, natural overhead light, clear edge highlights and a solid black void. Leave empty margins all around the entire figure, including wings, tails and weapons. No floor, shadow catcher, glow, lettering or grid. Use the same frozen stance in all views, rotating head, torso, hips and feet together. For each pose lay out two rows of four isolated figures. The first row looks S, SW, W and NW. The second looks N, NE, E and SE. Keep the nose left for SW and right for SE. Show the back of the head in N.

| Combatant | Idle and identity | Attack | Defend | Hit |
| --- | --- | --- | --- | --- |
| Dragonbone wyvern | Bronze scales, ivory swept horns, amber eyes, pale segmented belly, russet bat wings, small clawed forelimbs and a coiled tail with olive venom barb | Thrust the neck forward, jaws wide open, claws reaching and wings up | Fold both wings forward around the lowered head and chest | Throw the head up and the claws apart, wings sagging |
| Ridge manticore | Tawny lion on all fours, humanlike face, fangs, auburn mane, umber bat wings and an arched segmented tail with a spiked tip | Rear and strike with both forepaws, hind legs bent and firmly planted apart | Crouch between folded wings with front paws together and tail cocked | Rock onto haunches, head back, mane thrown up and tail low |
| Sorceress Naomi | Middle-aged, silver-streaked auburn hair, brass shell circlet, embroidered teal cloak, green gown and leather boots. White birch staff with sea-green orb in her left hand | Cast with the empty right hand outstretched while retaining the staff | Grip the staff diagonally in both hands across the chest | Recoil with chin up and free arm out |
| Grove dryad | Pale birch bark, pointed ears, braided moss green hair with white flowers, oak leaves over bark and trailing roots, bare feet. Flowering branch in her right hand | Swing the branch down from over the shoulder in both hands | Bend the knees and brace the branch close to the chest | Clutch the chest with the free hand and arch back |

In the final South idle cells, soles or paws sit at y=240. Naomi's crown, shoulders and belt sit near y=31, 78 and 115. The dryad's sit near y=31, 75 and 118. The wyvern's horns reach y=31 with wing joints near y=37 and forelimbs starting near y=100. The manticore's spike reaches y=31, above wing joints near y=58 and mane near y=95.

## Rebuild and review

The approved individual source renders include the stance corrections. Use the reviewed seeds for enclosed gaps between limbs, wings, tails and staves. From the repository root with Pillow available, run the following for each kind and each of `idle`, `attack`, `defend` and `hit`.

```powershell
$dir = "assets/sprites/enemies/$kind"
python .agents/skills/asset-creation/scripts/build_sheet.py --asset-dir $dir --stem $kind --pose $pose --void-seeds "$dir/void_seeds.json" --no-public-copy
python .agents/skills/asset-creation/scripts/check_sheet.py --asset-dir $dir --stem $kind --pose $pose
```

Inspect the gray and checkerboard sheets, then run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`. Review the `?check=<kind>` demos at all four camera yaws, each `&pose=` at the default yaw, and each right-click inspector portrait. The source folders contain the individual frames. The browser uses the indexed sheets.
