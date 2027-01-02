# Which builder for what

All builders are in `workshop-3d/` (local). Each needs only Python with numpy, scipy, Pillow, numba and scikit-image; `a3d.py` finds it. Shared kits are **read-only**, because many models depend on them: `monsters/shared/*`, `burial_skeleton/group_b_kit.py`, `giant_crab/c2_kit.py`, `scavenger_dog_lean/quadruped_kit.py`, `draconic_spirit/build.py`. `black_dragon/winged_kit.py` may grow, if the seven models on it stay the same: rebuild one and compare its bytes.

| Wanted | Start from | Notes |
|---|---|---|
| Winged, two or four legs; also wingless beasts and brutes of the highest quality | `monsters/black_dragon/winged_kit.py` | The best kit. Sculpt, atlas paint with relief, bat and feather wings, manes, feet on the ground, shrinking at the end. |
| ... stone, demon, upright with arms | `monsters/gargoyle/build.py` | chiselled planes, glowing cracks, horns, arm poses, `rig()` for `poses.py` |
| ... dragon, four legs and wings | `monsters/black_dragon`, `red_dragon`, `wyvern` | |
| ... lion, goat, bird, horse parts, fur and feathers | `monsters/chimera`, `manticore`, `hippogriff` | |
| Dogs, boars, hoofed animals | `scavenger_dog_lean/quadruped_kit.py` | fur as shells and strands |
| Crabs, insects, shells | `giant_crab/c2_kit.py` | |
| Snakes, snake bodies with arms, upright lizard people | `monsters/shape_folk/` (`folk.py` arms, grips and blows, `serpent.py` coils, `drake.py` and `fishhead.py` heads, `muscle.py`); examples `giant_constrictor_snake`, `merrow`, `salamander`, `kobold_warrior`, `shelleater_chief` | keeps weapon and forearms out of the body by itself |
| Skeletons, undead | `burial_skeleton/group_b_kit.py` | |
| Bare giant of sewn skin | `monsters/flesh_golem` (`anatomy.py` shapes the muscles on a shared body, gear from `gear/golem_bonds.py`) | |
| Spirits, elementals, slime | `monsters/spell_summons`, `shared/sdf_kit.py` | |
| People that must look like their drawing | `library/people/<kind>/build.py` on `gear/gear_kit.py`; examples `naomi` (robes, long hair, staff), `cultist_fanatic` (open coat over a robe, falls and gets up in it, two hands on a dagger), `azure_king` (plates, scales, cloak, beard, trident and shield) | one skin from the 27 shared bodies, own face, own clothes with swinging bones, own movements; clothes and arms are gear ([gear.md](gear.md)) |
| People, quick, from the store | `library/people/<kind>/recipe.json` with `assemble.py`; batches: `build_fey_batch.py`, `build_orc_leaders.py` | body, face, hair and gear as modules; the workshop's own skills `sprite-to-3d`, `fit-to-bodies`, `weapon-holds` |
| Gear alone | `gear/sea_king.py`, `gear/shore_seer.py` with `gear/store.py` and `gear/try_on.py` | [gear.md](gear.md) |
| Props | `library/props/<kind>` | |
| Trees, buildings, terrain pieces | `game-godot/tools/scenery/craft.py`, `workshop-3d/battle-map/tools/scenery/kit.py` | no skeleton: `check` skips the movement part |

Where files go: builder `monsters/<kind>/build.py` → full-size master `monsters/<kind>/work/<kind>_full.glb` → small file and card `library/monsters/<kind>/game/<kind>.{glb,json}` → `deliver` → `game-godot/models/<kind>/`.

## How a figure on the winged kit is made

1. **Constants in millimetres**, read off the drawing: line of the spine with thicknesses, shoulder, elbow, wrist, hip, knee, heel, ball, wing joints and finger lines. One side only; the other is mirrored.
2. **Clay** (`Sculpt`, 4-5 mm): `chain` for the trunk, `limb` for bones, `muscle` and `ball` for flesh, `cut=True` for grooves. Small blending radius = muscle with an edge, large = soft transition. Head as its own piece in head space (origin where the neck meets the skull), jaw as its own piece with its hinge.
3. **Hard parts** (`tube`, `spike`, `teeth`, `almond_eye`, `crest`): horns, claws, spines, teeth, eyes.
4. **Skeleton** (`m.bone`) and soft binding by capsules (`skin_bind`); hard parts rigid to one bone.
5. `m.bake(); m.skin(); m._measure(); m.unwrap(); m.paint(painter)`. The painter gets for every spot place, normal, hollowness, shade and the coordinates of the part, and returns colour and relief.
6. Movements, `m.write(...)`, which ends in `slim_glb.finish()`.

Split the builder into `body()`, `rig(m, D)`, `movements(m, D)` and `build()`. Then `poses.py` can use it.

## How a person on the gear kit is made

1. **Body**: type and the two dials (height, build), then the face from the marks of the drawing. `gear_kit.Body` is the skin everything else refers to.
2. **Gear** from a module of its own (`make(body)`), put on with `m.wear(...)`. Skin below it that never shows is left out.
3. **Hair** (`hair_kit`): a close cap first, then locks grown along a flow; beard and brows the same way, shorter.
4. **Hands** (`hand_kit`) closed round the real shaft; the grip decides where the weapon is, not the other way round.
5. **Paint** through one painter for each module; movements with arms solved to the grip; `keep_above` and `keep_cloak` at the end hold hems and cloaks above the floor.

`library/people/<kind>/build.py` has `store()` beside `build()`; figure and store share the same pieces.

## Paint that looks like the drawing

- Work out four tones from the drawing first: ink, shade, base, light. Mix between them; no free colours.
- Light from above is painted in (`T.N[:, 1]`), plus worn bright edges and a soft shade in the valleys.
- **Lines**: a thin faint line in the bottom of a fold on top of a *broad soft* shade. Take both from the fine clay (height below its own surroundings after 5 and after 40 smoothing rounds), not from the reduced mesh.
- `m.tone = ((r, g, b), contrast)` at the very end, with the factors `look` prints. Game light is warm and dim; paint that looks right in a neutral viewer is usually twice too pale.
- Glowing things (eyes, cracks, embers) return `keep`, so that the tone does not darken them.
