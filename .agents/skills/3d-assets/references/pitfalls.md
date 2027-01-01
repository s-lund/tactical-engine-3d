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

## Godot

| You see | Cause | Do |
|---|---|---|
| Model is null in the game although the import said 0 | pictures of the model are missing, or the file is unchanged in size and time and was not read in again | `A deliver` forces a fresh import and counts the pictures. Never move pictures out of `models/` by hand without it. |
| Old pictures pile up beside the model | Godot takes pictures out of the file at every version and never removes old ones | `A deliver` moves them to a dated folder in the temporary directory |
| `valid=false` stays although the file is good now | note of an earlier failed import | `A deliver` removes the line |
| "Can't find file uid" once after delivery | moved pictures had their own number | harmless, gone at the next start |
| Test hangs | a model is null and the test waits for it | every call has a time limit; look for SCRIPT ERROR in the log |

## Working

- The finished file is scaled to the height on its card, the builder works in its own millimetres. Compare the two only after dividing by that scale.
- "Goes through: yes" says nothing without the depth. A fist on a chin is fine, an arm in a jaw is not.
- Exit code 0 is not proof. Look at the pictures.
- A build takes 35-60 s, `look` 30-60 s (less with `--clips none`), `deliver` about 90 s. Collect faults and fix them together.
- Recursive text search over the whole folder takes minutes (models, pictures): use `git grep` or name the folder.
