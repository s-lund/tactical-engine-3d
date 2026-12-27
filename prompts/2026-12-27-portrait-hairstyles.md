# Portrait hairstyles for the 3D creator

Compare the character and NPC portraits under `assets/sprites/portraits/`
with the workshop's existing 13 hairstyles and eight beards. Fill the gaps
with five men's cuts, five women's cuts and five beards. Where the portraits
leave room, choose a familiar medieval or fantasy style. Show the finished
models in a character creator.

## What to look for

| Choice | Reference or design |
|---|---|
| Windblown | Hamdir's swept brow with loose hair at the nape |
| Receding | Kellow's bare crown with hair around the sides |
| Tight curls | The sorcerer's short coils |
| Parted fringe | The short sword bandit and Kessel, hair falling over the brow |
| Temple braids | Egil Longhair, two narrow braids with the rest worn loose |
| Coiled bun | Autarch Elana's hair gathered high at the back |
| Wavy bob | The bard's short waves without the hat |
| Side braid | Sela's braid over one shoulder |
| Braided crown | Sigrun the Boneless, with the braid pinned up around the head |
| Long waves | The Smoking Bay mermaid's waves, shortened to fall on the shoulders |
| Horseshoe | Chief Kalfvald's moustache hanging below the mouth |
| Van Dyke | Lord Maracan's pointed chin and separate moustache |
| Side whiskers | A traditional cut with a bare chin and upper lip |
| Single plait | The dwarf paladin's central beard braid with a plain tie |
| Forked beard | A loose fork with two untied tips, distinct from the existing paired braids |

Use the existing face system. The first two groups of five are examples
in the fitting room. In Appearance, all ten cuts fit male, female and dwarf
faces. Beards fit male and dwarf faces. Keep the existing portraits and saves.

## Try it

Run `game-godot/hairstyles.cmd` to open a standalone fitting room. Select a
haircut, combine a men's cut with a beard and try a color. Drag to turn and
scroll to zoom. Closing this window leaves the roster alone. To make a hero,
use **Create character → Appearance → Hair** in the game.

## Rebuild

The large workshop, Godot imports and pictures are local. Start with the
existing workshop, built faces and Blender setup described in
`workshop-3d/heads/README.md`. Use a Python environment with NumPy, SciPy and
Pillow. Run from the repository root, replacing `G` with the Godot executable.
Use a window for the pictures. For an empty `heroes/` folder, run the first
import without `--only styles`.

```text
python scripts/hero_styles/build.py
python game-godot/tools/import_bodies.py --only styles
G --path game-godot --resolution 640x640 res://tests/hairstyles.tscn -- --cards
python workshop-3d/heads/tools/heads.py store
python game-godot/tools/import_bodies.py --only styles
```

The build copies `scripts/hero_styles/portrait_styles.py` into the local
workshop and registers its names and generators in `heads/recipes.py` and
`heads/tools/bl/styles.py`. Pass IDs such as `side_braid single_plait` to the
build script for a partial rebuild. The first import makes the new geometry
available to the card renderer. The second brings the 40 thumbnails back in.

## Check the result

```text
node game-godot/tests/same_body.mjs G --styles
G --path game-godot res://tests/menus.tscn -- --only look --size 1280x720 --out <absolute-folder>
G --path game-godot --resolution 1640x980 res://tests/hairstyles.tscn -- --shots <absolute-folder>
G --path game-godot --resolution 640x640 res://tests/hairstyles.tscn -- --review --out <absolute-folder>
```

Compare all supported styles against the workshop, including moved face
sliders. Inspect the dwarf's temple braids and beard together, the crown on
the female face and the three angles of each cut. Repeat the creator check
at 1920×1080 and 3440×1440.

## Wording review

Codex (GPT-6) wrote and reviewed these labels in separate passes as the
same agent. Inputs were the portrait silhouettes, the workshop names, the
writing guide and the rendered Appearance page. The labels describe visible
features. The fitting room uses the creator's turn and color controls and
calls the beard removal action “Clean-shaven”. The small card for “Loose,
shoulder-length” reads “Shoulder length” with the full tooltip retained.
These workshop and Godot labels have no adventure text catalog consumer.
