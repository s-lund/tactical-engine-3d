# Gear: what one figure wears, everybody can wear

Helmets, armour, clothes, belts, boots, crowns, weapons and shields that have to be made for a figure anyway go into the shared store, so that every character and NPC can choose them. Read this when the audit (step 3) finds something in the drawing that could be taken off.

## Two things change at once: body and gear

Gear that is fitted to a model breaks as soon as the model is improved. So nothing is ever fitted to a model. Both, the body and the gear, are fitted to a third thing that never changes:

1. **The shared skin.** All 27 bodies (`workshop-3d/bodies`: male, female, dwarf; three heights, three builds) have the same 13,380 numbered skin points and the same 53 bones. A spot on the shoulder has the same number on all of them.
2. **A piece remembers the body it was made on.** `gear_kit.fit(piece, body)` carries it over by the skin points below it: to other people, and to its own owner after that one got broader shoulders. Change the body first or the gear first; the order does not matter.
3. **Every layer has its height above the skin** (`gear_kit.BAND`, mm: shirt 6, mail 9, cloth 14, plate 19, belt 33, cloak 42). Pieces of different figures that keep to their band lie on each other without having met before.

`fit` gives every layer the same extra room, because that room belongs to the spot on the skin and not to the piece: where a chest is broader, shirt, mail and breastplate all move out by the same amount and never cross.

So: change dials, face, hands and movements of a figure as often as you like. Never move the points of a piece to make it sit on one model; change its band, its cut or its `kind`, and everybody gets it.

## What is gear?

| In the drawing | Goes to |
|---|---|
| anything that could be taken off: helmet, crown, collar, breastplate, spaulders, bracers, belt, skirt of plates, boots, robe, cloak | the store, one piece for each thing that somebody could want alone |
| weapon, staff, shield, lantern | the store, as a thing for the hands |
| horns, fins, wings, fur, scales that grow | the figure. Not gear. |
| dirt, blood, glow, a tattoo of this one figure | the paint of the figure. The piece in the store stays clean and neutral. |
| an emblem, a crest of one faction | the piece, if the faction has more members; else the paint of the figure |

Creatures that are no people (a guardian of light, a skeleton knight, an armoured demon) are a good source too, if they have the build of a person: build their gear on the nearest of the 27 bodies and put it on the creature from there.

Look into the store first: `python workshop-3d/gear/store.py list` and `bodies/out/gear.json`. A piece that exists and comes close is used, not made again. Never overwrite a piece of somebody else; a better version gets a name of its own.

## Make it

Kit: `workshop-3d/gear/`. Examples: `sea_king.py` (plates, scales, mail, torn cloth, trident, shield), `shore_seer.py` (dress, over-gown, mantle, belt, circlet, staff).

- One module for each source figure: `make(body) -> {name: Gear}` plus functions for head pieces and things for the hands, and `paint(key, T)`.
- `Gear.add(name, part, paint key, bones, surface, kind)`. The kind decides how it travels: `soft` follows the skin (cloth, mail, leather), `plate` is stretched as a whole, `rigid` only grows or shrinks (buckles, gems), `held` never changes.
- Names say what it is and where the look comes from: `cuirass_sea_scale`, not `azure_king_armor_2`.
- Long cloth swings on bones of its own (`Skirts`, strips of `cloak_<strip><row>`). `gear.collapse` says which shared bones carry it on a figure without them. Needed for every extra bone.
- Build the pieces on the dials of the source figure, where they can be compared with the drawing. Then the figure `wear`s them: build and store use the same geometry.
- Cloth is one closed sheet with a face on each side, drawn single-sided. Drawn double-sided, the lining shines through as dark patches.
- Leave out cloth that is always covered (a second layer under a cape): after shrinking it comes through the upper one, and it costs a fifth of the triangles.
- Shade: cloth under a cloak comes out darker on the figure. Brighten it there with `paint(key, T, light={...})`, not in the piece.

## Put it into the store

`library/people/<kind>/build.py` gets a function `store()`: name of the set, the pieces from the inside out, the things for the hands each with a similar thing whose grip they take over, painter, looks, tone, head. Then:

```
python workshop-3d/gear/store.py put <kind> [piece ...]
python workshop-3d/gear/store.py index       # after bodies/tools/pack.py made gear.json anew
```

Several figures may be `put` side by side; run `index` once afterwards. One piece takes seconds, a whole set one to five minutes; an interrupted run is continued by the same command.

It paints every piece once alone, shrinks it, fits it to all 27 bodies and writes one file for each type with its sizes inside, the skin that it hides (a long closed skirt hides the legs, a boot the toes), a card and a picture, and the entry in `bodies/out/gear.json`.

## Try it on, always

```
python workshop-3d/gear/try_on.py OUT.png <set>                                  # seven very different bodies
python workshop-3d/gear/try_on.py OUT.png robe_a,cuirass_b,cloak_c female:0:0    # a mix across sets
```

Open the picture. Look at: the smallest, the broadest and the dwarf; collar against chin; armpits; belt on the belly; hem against feet; pink spots (underclothes that show). Crowns and circlets are widened around any skull by themselves; look at a bald one. Then mix it with at least one piece from another figure.

Last, dress one or two finished characters, a man and a woman with other hair, in motion and with the new weapon in the hand:

```
python workshop-3d/gear/dress.py <kind> changes.json FOLDER attack:0.6 defend:0.4
```

`changes.json` holds the recipe keys for this trial only (see "Use it"). The character itself stays as it is. What no stand shows, a wide step does: a thigh through the skirt, an elbow through the sleeve, a braid through the collar.

## Use it

A recipe (`library/people/<kind>/recipe.json`) takes a whole set with `"outfit": "<set>"`, single pieces with `"gear": [...]` or `"add"` and `"drop"`, and a thing for the hands with `"weapons": "<loadout>"` and `"held_swap": {"<thing of the loadout>": "<new thing>"}`; grip and movements stay those of the loadout. Pieces that the recipe adds by itself stay: `"add": null` in a trial takes a second belt away. A builder takes the piece itself: `m.wear(SK.make(Body(...))["cuirass"])`.

Player heroes get an outfit only through `game-godot/tools/import_bodies.py` (`ARMORS`, `EXTRA_ARMORS`) and an item in the rules. That is a decision of the user, not a part of the extraction; offer it.
