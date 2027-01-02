# Faults that already cost a round

## Shape

| You see | Cause | Do |
|---|---|---|
| A pile of boulders instead of muscles | blending radius too small, random flat planes over everything | larger radius on the trunk (`soft`), planes longer along the muscle than across, none in folds |
| Nobody recognises the face from the game camera | face looks at the floor | tilt the head back 10-20°, longer chin, larger features than in reality |
| Flat or upright like a post from the side | everything was built on one vertical line | bend the finished clay forward, the more the higher up |
| Row of white teeth at rest | mouth cut through to the lips | end the cuts 25 mm behind the lips, rotate the jaw shut by 4-5°, only the drawn tusks outside |
| Tail ends blunt | it points at the camera | let it curl sideways, last thickness under 6 mm |
| Dark patches or stripes on wing skin | the two sides of the sheet cross after shrinking | `--thin membrane` (.15 mm) |
| Folded feathers look like a wall | all feathers in one plane | layer them, overlap half, vary the angle by a few degrees |

## Paint

| You see | Cause | Do |
|---|---|---|
| Dalmatian: black blots in the folds | ink only at the deepest spots; curvature taken from the reduced mesh | broad soft shade plus faint line, both from the fine clay |
| Jagged dark spots | value of the nearest clay point | average ten points with a soft weight |
| Everything pale | neutral light while painting | `look`, then `m.tone` with its factors |
| Glow turns brown | tone applied to it as well | `keep` |
| Dark base on every spine | dark part of the gradient too long | 2-20 % of the length |
| One piece of cloth shines like new linen beside the next one with the same paint | a round shoulder or a smooth cape counts as one big raised fold and gets the lightest tone | its own paint key with a small `fold` and a darker factor (`shirt`, `cape` in `gear/marcher.py`) |
| Gear turns dark on a figure with a strong `m.tone` | the tone is made for its skin or coat and hits the gear as well | raise the gear again in the builder's own painter, never in the store's paint |
| A coat looks pale although its average color is right | too little depth: compare the 10 % darkest and 10 % lightest points with the drawing, not only the mean | stronger shading from normals and bends, same color |
| Ribs or flutes turn into light and dark squares after shrinking | four points for each rib are too few to keep a round one | seven points for each rib |
| Metal and leather turn gray when the skin is made darker | one brightness factor for the whole model (`tone`) | let gear keep a share of its own brightness (`toned(..., keep=)` in `monsters/black_dragon/winged_kit.py`) |
| Dark triangles on cloth, mostly beside hems and cords | points that lie buried under another piece are black, and shrinking stretches the triangle out into the light | `gear_shapes.even_shade(parts)` after the bake, and a floor for the stored shade (0.25) |
| A seam between two skins at the neck although paint and shape agree | each skin stored its own shade there (0.36 and 0.60) | give both the same shade along the edge (`bake` in `monsters/flesh_golem/build.py`) |
| Inside of an open mouth is blue-gray | almost black paint mirrors the sky | brighter, redder paint; the shade makes it dark |

## People, hair and cloth

| You see | Cause | Do |
|---|---|---|
| One eye is a dark hole | both eyeballs in one part; baking keeps the largest piece only | `m.eyes(H)`: one part for each ball |
| Beard or brows look like dots or white flecks | short hairs with a light streak each, or a shared strip of a few pixels whose neighbors bleed in | longer hairs that lie flat, one even tone (`beard`, `brow`), `dens` 7 |
| Single chips on the cheek | islands left over when the beard was cut out of the skin | drop pieces below 40 points |
| Front pattern shows on the back of a sheet | both faces share a place in the texture | separate places, no faces at the rim |
| Colors twice as dark or pale as mixed | light is mixed linear, hair tones are screen values | `screen=True` for tones read off the drawing |
| Hem or cloak dips below the floor when the figure crouches or falls | cloth bones follow the hip only | `keep_above`, `keep_cloak`; one guard point on each strip |
| Figure floats in mid-fall | the root sinks slower than the body turns | lower the root until the lowest point touches |
| Stray patches of the layer below on other bodies | the two faces of a sheet, or two layers, took different ways | `fit` moves free cloth by a wide neighborhood and pushes both faces alike |
| Hem hangs at the shins of tall people | hem bound to extra bones, so it followed the nearest foot | long cloth keeps its height above the ground (`gear.extra`, `gear.collapse`) |
| Shoes show toes | closed shoe followed every toe | slot `feet`: followed as a whole, skin inside hidden |

| Dark patches on a mantle | lining drawn double-sided, or the layer below comes through after shrinking | single-sided closed sheets; cut away what is always covered |
| Bare thigh in front of a long skirt | the leg steps wider than the cloth of the store swings | `store.py` hides the legs under a closed skirt that ends below 400 mm |
| A mantle opens like a fan in the attack | cloak thrown back by 30 degrees and more while the trunk already bends | 10 to 20 degrees at the blow, back to 5 within a quarter of a second |
| A crown sinks into a bald head | made on a head with hair | `store.py` widens rings for every skull |
| One side of a robe whips out and back within two or three frames, also in the resting pose | `Skirts.follow` takes hold of the tip of a boot for a moment; `check` does not see it | `calm` in `library/people/cultist_fanatic/moves.py`: median over 0.3 s, then soft. Measure how far one frame stands out from its neighbors: above 15 degrees it shows |
| The lower half of a robe stands up to the hip and bares a leg for half a second | `Skirts.follow` measures a boot that is higher than the hinge at the knee, and the angle points upwards (up to 168 degrees) | leave out angles above about 58 degrees in the lower bones (`skirt_?2`) and bridge the gap (`calm`, same file). List the largest angle of every cloth bone for each movement, and look at every attack from both sides: `check` and a test for boots showing through stay silent |
| A boot heel comes out through the back of a robe in a lunge | the cloth follows the legs along four directions only; a heel between two of them is missed | `room_for_boots` in the same file measures the finished shapes. Measure against the outermost layer: under a coat the inner robe may be pierced, nobody sees it |
| Robe swings through the ground when its owner falls on his back or gets up, or he floats 30 cm high | the back of the robe is thrown behind him, and `keep_above` lifts the whole figure for it | route over a squat and sitting, and `drawn_along` (same file): the back stays on the ground and is drawn along |
| Ragged flaps at the shoulder when both arms go up | coat, front panel and robe follow chest and arm in different shares | all layers of the chest take the same weights from the nearest skin; what the coat hides anyway moves 1 cm inwards |
| Torn knees look into black on other bodies | the store hides the skin that lies under cloth, also behind a hole | `gear.bare = 70.0`: the skin stays up to that height above the knee (mm) |

## Mesh and file

| You see | Cause | Do |
|---|---|---|
| Hair, fur or leaves vanish after shrinking | allowed error larger than the strand is thick | handled by `slim_glb`; if it warns, `--err` smaller |
| Hairline gaps between two materials | both were reduced separately | borders are locked in `slim_glb`; weld them in the builder |
| Skin stretches like chewing gum | parts touching at rest were melted into one | space between them in the rest pose |
| "seams not linked" | points doubled along texture seams without a link | pieces by number and by place must be equal; weld by place before binding |
| Inside-out parts | mirrored without turning the triangles round | `mirrored()` of the kit |

| "floats" in `check` | a part of a dressed figure is farther than 12 mm (in motion 40 mm) from everything that leads to the body | bind it to what carries it; people need not be one piece, creatures do |
| "whirls" in `check`, or a weapon deep in the floor for one picture | between two poses the forearm turns past 180 degrees, and the wrist takes the long way round. Films with five pictures a second do not show it. | look at the twist of the forearm in both poses; choose elbow and hand direction so that it stays below 90 degrees; lead the weapon through three or four poses in between |
| A cloak tip dips into the floor between two pictures | fall and rise turn fast | `fps=60` for `down` and `rise` |
| The fist spins once around the shaft between two poses, or ends a whole turn off | the twist of the forearm jumped past half a turn. Turning the fist on the shaft does not change that twist, only the place of fist and elbow does | keep each arm on the side it has at rest (thumb toward the point: right arm positive, left arm negative) and never mix both sides within a movement |
| An overhead stab looks broken whatever you try | thumb toward the point needs half a turn of the forearm up there; no real arm can do it | another blow: rear or step up with the point high, then drive down with the weight of the body |
| Folded legs are pressed into the trunk in `down` | the pose starts too low, and the rule that keeps the feet above the floor squeezes the legs | start the kneeling pose higher and let it down |
| A fallen figure hovers although `check` says "on the ground" | it lies on one heel and one finger: the lowest point is at 0, the trunk 20 cm above. The shadow in `film_down.png` is apart from the body, and the movement test of the game says `end +6!` | measure the lowest point of trunk, arms and legs one by one and turn arms and hips until they touch together |
| `through` says the hand goes through the chest, but the hand is far away | it names bones, not pieces: a weapon hangs on the hand bone, and cloak, quiver and slung bow on the chest bone. Here it was the back end of the spear in the bow | find the nearest piece at the reported moment first, then turn the weapon or move the hand |
| `through` reports 20 mm where soft cloth only touches an arm | it judges by the three nearest points, and on thin, coarse pieces that reads too deep | count exactly (winding number against the closed pieces), and still give the pose more room, so that the check is clean |
| Arm or hand vanishes for two or three pictures between good poses | the straight way between the poses leads through armor or neck | way points for the fist, placed from the shoulder, and a second pass over single pictures (`lead`, `between` in `monsters/centaur_trooper/build.py`) |
| A forearm snaps round by up to 200 degrees within one picture, but the weapon stays still and `check` is silent | the share of the twist that the forearm takes over is counted from -180 to 180 and wraps; the wrist jumps back by the same amount. Another path for the hand only moves the jump to another moment | spread the turn over several pictures: `Act.unwound` in `monsters/shape_folk/folk.py`. Measure the turn of every arm bone per 1/60 s, not only what the hand holds |
| In a two-handed thrust the left forearm goes through the own chest | the left hand grips the shaft behind the right one | left hand 300-480 mm ahead, trunk turned, elbow forward; try 50 grips by calculation instead of one by eye |
| The butt of a spear or harpoon goes through the chest at the end of a thrust | the fist ends in front of the chest and the shaft runs straight back | keep the fist outside the shoulder line and let the shaft point slightly inward, so that the butt passes the ribs |
| Weapons are turned away from a body they never touch | "which side of the nearest skin point" is no test for inside; near openings and far away it gives depths of 60 to 1,200 mm | winding number against the closed hull; with `numba` 18 s instead of 65 s for all movements |
| Shoulder guards hang in front of the chest, the shoulder is bare | the elbows stand out almost level at rest, or the guard is bound to the upper arm alone | lower the elbows as in the drawing; share the guard between collar bone and arm; close its top row, because the game looks from above |
| Limbs that move next to each other share the same space, and every test has passed | nobody asked for that pair | `through` for every neighboring pair (claw leg and jaw, claw leg and walking leg, wing and thigh), not only for weapons |

## Godot

| You see | Cause | Do |
|---|---|---|
| Model is null in the game although the import said 0 | pictures of the model are missing, or the file is unchanged in size and time and was not read in again | `A deliver` forces a fresh import and counts the pictures. Never move pictures out of `models/` by hand without it. |
| Old pictures pile up beside the model | Godot takes pictures out of the file at every version and never removes old ones | `A deliver` moves them to a dated folder in the temporary directory |
| `valid=false` stays although the file is good now | note of an earlier failed import | `A deliver` removes the line |
| "Can't find file uid" once after delivery | moved pictures had their own number | harmless, gone at the next start |
| Test hangs | a model is null and the test waits for it | every call has a time limit; look for SCRIPT ERROR in the log |
| `deliver` says `only 0 of 2 pictures were read in`, and the import log says `Unrecognized UID` | Godot still remembered the pictures that were moved aside and left notes (`*.webp.import`, `valid=false`) without a picture | deliver once more: it moves such notes aside now. The demonstrations stay good meanwhile, because the picture inside the model is used, uncompressed |

## Working

- The finished file is scaled to the height on its card, the builder works in its own millimetres. Compare the two only after dividing by that scale.
- "Goes through: yes" says nothing without the depth. A fist on a chin is fine, an arm in a jaw is not.
- Exit code 0 is not proof. Look at the pictures.
- A build takes 35-60 s, `look` 30-60 s (less with `--clips none`), `deliver` about 90 s. Collect faults and fix them together.
- Recursive text search over the whole folder takes minutes (models, pictures): use `git grep` or name the folder.
- `through` names bones, not pieces: cloak, cuirass and quiver all count as "chest". Look up the places at rest before you move an arm.
- A solid body for the solver must be closed, and nested bodies must be measured one by one: the inside of one hides the outside of the other. Give it the thickness of the armor, not of the skin.
- Run two or three jobs side by side with `OMP_NUM_THREADS=2`; without the limit each takes all cores and all of them get slower.
- Put gear into the store before the last build of the figure. Seven bodies show faults that its owner hides.
- `store.py put <kind>` rewrites the set file of that kind (`gear/store/<kind>.json`). If an older set of the same kind is to stay, copy that file to `<set>.json` first.
- `through` judges by the three nearest points and can be wrong both ways on thin cloth and between two hands (it said 35 mm where nothing touched). Before you move an arm, and once at the end for hands against all cloth (`skirt_*`, not only the front), run the exact test: `python scripts/cuts.py KIND "hand_*" "skirt_*,pelvis"`. A hand that rested in the side of a coat through the whole resting pose was found only this way.
- The build report line "lifted out of the ground" is a fault, not a repair: the whole figure rises by what one part dips. Measure the height of every part at the end of `down`, and of the feet or the base in every attack. Then move the part that dips (a shin, a hem, a flame), not the body (`spread_out` in `gear/hulk.py` turns up hems under a lying body).
- The leg solver turns the knee down when the foot is higher than the hip. Lying figures: foot flat on the ground, knee up.
- A two-handed weapon reaches behind the fists. Keep the fists that far from the trunk and the head in every pose, also halfway between two poses.
- Arms that flip between two poses got opposite wrist directions. Take the direction of the forearm, made square to the shaft.
- Before delivery run `cuts.py` for all hands, forearms, weapons and the tail against the whole body, in all movements, not only for the attacks. Guard, getting up and walking hide the most contacts. If a run ends without lines, it was cut short: repeat it in parts.
- A flame column, a robe or a root that leans needs its lowest hand's breadth bound to the base.
- Shade is baked with hanging arms: the dark armpit looks like a bruise on a raised arm. Brighten it where the arm opens (`airy` in `gear/hulk.py`).
