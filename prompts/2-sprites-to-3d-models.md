# Make 3D models from the remaining sprites

Work in `C:\Users\big10\projects\tactical-engine-3d`, in its folder `workshop-3d/`: the skills, tools and the library are there, or you bring them there first (see below). **Paths in this prompt start in `workshop-3d/`**, except `assets/`, `engine-backend/`, `game-godot/` and `prompts/`, which start in the project itself. Outside `workshop-3d/` you only deliver finished models to `game-godot/models/`.

## What I want

The game `tactical-engine-3d` becomes one Godot game that people can install, and its battle map shows a 3D model wherever one exists. 80 kinds of figures and scenery have sprites. 23 of them are finished in 3D. Make the other 57 with the approach of our 3D workshop.

**So far the sprites look better than our 3D models.** So they stay for good, as the reference for this job and for every later round of improvement. A model does not replace its sprite; it is measured against it.

Follow "Order of work" below. **Stop after the overview, after the trial and after every group, and show me the result.**

## What the first job has already built

The job "Move the game to Godot" runs in the same project at the same time. As of 25 December 2026, 11:00, its steps 1 to 3 are done: the workshop has moved in, the 23 finished models stand in the game, and a whole fight can be played. It goes on with controls, menus and story. **Read first:** `workshop-3d/MOVED.md`, `workshop-3d/WISHES.md` (what I like and have decided), `game-godot/PROGRESS.md` (where things are, how to test, known faults). They are newer than this prompt: where they differ about what exists, they are right.

| What you find there | What it means for you |
|---|---|
| `game-godot/tools/import_models.py` | Only for the 23 finished kinds. It leaves models from others alone. You deliver yours yourself, in the form described under "Delivering" |
| `game-godot/tools/moves.py` | Already turns standing and walking of our figures into the clips `idle` and `walk`. Use it for people, do not write it again |
| `game-godot/scenes/compare.tscn` with `scripts/compare.gd` | The comparison of sprite and model, in all directions and poses. The pictures for the 23 are in `game-godot/pictures/compare` |
| `game-godot/tools/kinds.py` | The heights at which the sprites of all kinds stand on the map. Those of your 57 kinds are estimates |
| `game-godot/scripts/kinds.gd` | Finds models by their folders. A new model needs no change to the code |
| Known faults in `PROGRESS.md` | Faults of finished models that were found in the game, such as hems that go through the ground when a figure lies. Do not mend them unasked, but avoid them in new models |

**Two jobs in one folder.** Both work on the same files, so:

- **Try things in a copy.** Copy `game-godot/` to a folder outside the project and test your models there. The first job tests every model it finds in `game-godot/models/`, so half-finished ones there would disturb it.
- **Deliver only what I have approved** at a stop. Afterwards Godot has to read it in once (`godot --headless --path game-godot --import`), and only while no other Godot has that project open.
- You write in `workshop-3d/` and in `game-godot/models/<your kind>/`, nowhere else. The first job writes in the rest of `game-godot/`. If something has to change there, for example a height in `kinds.py`, tell me at the stop, and I pass it on.
- Commit only when I say so, and then only your own files by name, never everything at once. Do not switch branches, undo or put aside changes: they may belong to the first job. Models and workshop are left out of Git, so they exist only on this computer.
- This text is newer than the copy in `prompts/` of the project. Replace that copy with it first.

## Before anything else: the 3D workshop moves in

Our 3D bodies, gear, movements, tools and skills were made in another project, `C:\Users\big10\projects\3d-test`. **When both jobs are done, `tactical-engine-3d` needs nothing from there any more:** not for playing, not for building the game, and not for improving models or making new ones.

So the workshop moves to `workshop-3d/` in this project first. This section is the same in both prompts, and whichever job starts first does it:

- `workshop-3d/MOVED.md` exists: done, go on with your job.
- `workshop-3d/` exists without that file: the other job is still at it. Do not touch it, and tell me.
- Neither exists: do it now, as follows. Paths in this section start in `3d-test`, and after copying in `workshop-3d/`.

| What | How |
|---|---|
| Copy, do not move | `3d-test` stays untouched. After this step nobody reads from it again |
| Same layout | The same folders inside `workshop-3d/` as in `3d-test`, `.claude/skills` included. The tools find each other that way. All of it is 28 GB, about 4 GB of that caches and logs. Leave out only what nobody needs, and list it. `bodies/work/*/body.npz` **is** needed |
| Drawings | `battle-map/tools/sprites.py`, `battle-map/tools/scenery/kit.py` and `monsters/wolf/views.py` (with a copy in `library/monsters/wild_shape_wolf/source`) read the drawings of an older project, `tactical-engine`. Let them read `assets/sprites` of this one. The drawings are the same in both, all 5,965 files |
| Names | `patterns/dnd` gets another name, and so does everything that refers to it. The name also stands in some READMEs, skills and JSON files. It is not allowed in this project |
| My wishes | Claude's notes on what I like and what I decided lie in `C:\Users\big10\.claude\projects\C--Users-big10-projects-3d-test\memory`. A session in this project does not see them. Put what matters for further work into `workshop-3d/WISHES.md`, and read that file before you make anything |
| These prompts | Copy both into `prompts/` of this project |
| Git | **The repository is public.** Put `workshop-3d/` into `.gitignore` as a whole. Then propose what goes in later (code, skills and recipes have only about 6 MB) and where the large files are kept safe, and wait for my yes. Mind that `.gitignore` leaves out every folder called `out/`, so also `bodies/out`. The photos in `reference/photos` and `patterns/photos` belong to shops: never into the repository, never into the game |

### What is finished is copied, never made again

These exist, are finished, and are used as they are:

| What | How many |
|---|---|
| Figures | 6 heroes, 6 monsters, 12 pieces of scenery |
| Single pieces: clothes, armour, belts, weapons, shields, hair | 136, and 19 whole outfits fitted to all bodies |
| Bodies and heads | 27 bodies; 3 faces with their sliders, hair and beards |
| Holds and fight movements | for 29 sets of weapons on all bodies, and the monsters' own movements |
| For the map | light copies of all figures and scenery, and cut sheets of their 23 sprites, in `battle-map/assets` |

- **Copy the files themselves.** Do not run the tools to make them again, even where that would be possible. Some were corrected by hand afterwards, and that would be lost. After copying, compare all files with the originals by checksum, apart from those changed on purpose.
- **Before you make anything, search** `library/catalogue.json`, `library/loadouts.json` and `bodies/out/gear.json`. New is only what is not there. If something is nearly right, take it and adapt a copy under a new name.
- **Converting is allowed**, for example packing movements into a GLB for Godot, as long as the original stays as it is.
- **Improving a finished asset** happens only when I say so, as a new version beside the old one.

### Check the move

With recorded file access: cut one sprite sheet, build one piece of gear, put together one person, build one monster, open the viewers. This only shows that the tools work, so **everything it makes goes into a temporary folder and is thrown away**; no finished file may change. Nothing may open a file in `3d-test` or in `tactical-engine`. Then write `MOVED.md`: what came along, what did not, which programs are needed (Blender 5.2 with the extension MPFB, Python with its packages, Godot 4.7.2), and how to repeat the check.

## The main rule

| What it is | How it is built |
|---|---|
| **Humanoid** | Never as one object. It is a body from `bodies/`, a head from `heads/`, and clothes, armour and weapons from the library, each a piece of its own. The enemy itself is only a recipe: which body, which head, which pieces, which colours. If a piece is missing, make that piece, not a new figure |
| **Humanoid with a shape of its own** (skeleton, ghoul, ghost) | The human body, reshaped on the same 53 bones, as with goblins, orc and troll. Clothes and weapons are again pieces of their own |
| **Animal or monster** | One object with its own skeleton, like the wolf |
| **Thing** | One object without a skeleton, like boulder and sacks |

Before you make anything, look for what is there. A bandit's sword is already in the library. For each new figure first list which finished pieces it uses and which are really missing, and show me that list at the stop.

## The sprite is the reference

The full drawings lie in `source_renders` beside each sprite: up to eight views each for standing, `attack`, `defend`, `hit` and `downed`, most of them 1024 pixels large. Only `spiritual_weapon` has none. Only read them, never change, move or delete them.

| Follow the sprite in | Do not follow it in |
|---|---|
| Colours, contrast, light and dark, dirt and wear | Gear nobody could have worn, oversized pieces |
| Posture, expression, what makes the figure this figure | Helmets and hoods too small for a real head |
| Every piece it wears and carries | Size: all sprites are drawn almost equally tall |
| How clearly it reads from the map's camera | Views that contradict each other: the front view decides |

**For every model a comparison sheet**, in `library/compare/<kind>/v1.png`: sprite and model side by side, equally tall, same direction, same pose, same light, once large and once at the size it has on the map. Use the comparison scene of the game, and add what it lacks, such as the figure large beside its sprite.

**Beside it `notes.md`:** what the sprite still does better, part by part, the most visible point first. Be honest here. This list is where the next round begins.

**A later round** makes `v2.png` with sprite, old model and new model, raises `version` on the card, and keeps the light GLB of the old version in the same folder. If the new one is not clearly closer to the sprite, the old one stays.

**The 23 finished models** get their sheet and notes too, before the trial. Do not improve them in this job. Tell me which of them fall furthest behind their sprites, and what most of them have in common. A weakness they all share, for example in skin, cloth or light, is worth solving once for all before 57 more are made with it.

## What exists

| What | Where |
|---|---|
| Skills. If they are not offered to you, read the `SKILL.md` in their folders | `sprite-to-3d` (figures from drawings), `photos-to-assets` (single pieces), `fit-to-bodies` (one piece for other bodies), `weapon-holds` (who holds what, how) in `.claude/skills` |
| 27 bodies | `bodies/README.md`: male, female, dwarf, each small to tall and thin to strong |
| Heads | `heads/README.md`: 3 faces with 25 sliders, 13 hair styles, 8 beards, any colour |
| Gear | `library/README.md` and `library/catalogue.html`; 19 outfits in `bodies/out/gear.json`, 29 sets of weapons in `library/loadouts.json` |
| Fight movements | `attacks/README.md`: attack, guard, hit, fall and getting up for all 29 sets on all bodies |
| Putting a person together | `character-creator/README.md`: body, head, colours, outfit and weapon as a recipe, saved as JSON and GLB |
| Creatures | `monsters/README.md` and `sprite-to-3d/references/creatures.md`: goblins, orc, troll, wolf |
| Things | `battle-map/README.md`, "Scenery in 3D" |

Read these before the first model. They also list what went wrong before and how it was mended.

**Finished:** `fighter`, `barbarian`, `cleric`, `ranger`, `mage`, `elf_rogue`, `goblin_spear`, `goblin_club_shield`, `goblin_shaman`, `orc_warrior`, `troll`, `wild_shape_wolf`, and the scenery `oak_tree`, `birch_tree`, `pine_tree`, `round_shrub`, `thorny_hedge`, `dead_scrub`, `huge_boulder`, `mossy_cobble`, `cracked_menhir`, `grain_sacks`, `hanging_lantern`. Leave them as they are.

## What to make

The notes come from the front drawing only. They are a first guess, and all eight views decide.

### Group A: people, 30 figures

| Kind | Body | Close to what exists | Probably new |
|---|---|---|---|
| `bandit_short_sword` | male | trousers, boots, short sword | torn leather vest over a shirt, rope belt |
| `river_bandit` | male | as above, crossbow | nothing further |
| `kessel` | male | as above, hand axe | pendant |
| `cultist` | male | boots, dagger | torn brown robe with hood |
| `cultist_fanatic` | male | boots, dagger | plain dark robe |
| `coven_warlock` | female, old | staff | ragged hooded cape, robe, bones on belt and staff |
| `vasan_berserker` | male, strong | almost everything of the barbarian | red tunic, fur at the belt |
| `vasan_huscarl` | male, strong | mail, nasal helm, hand axe, round shield | mail collar, yellow and black shield, javelin on the back |
| `wight` | male | studded jerkin, long sword | red sash, bow and quiver on the back, grey skin |
| `zombie` | male | nothing | torn long shirt, rotting skin and face |
| `darkheart_wraith` | male | full harness, greatsword | pointed helmet with visor, torn surcoat and cloak |
| `autarch_elana` | female, elf | scale shirt, shoulder plates, sword | long split coat, crystal in the left hand |
| `azure_king` | male, strong | scale shirt, plates, trident, round shield | blue skin, fins, crown |
| `sapphire_enchantress` | female, elf | boots, belt | blue skin, robe with metal collar, crystal staff |
| `king_suduk` | the orc's body | his axe, bracers | mail shirt, bone collar, headband |
| `kinkaris` | the orc's body | bracers, boots | mail shirt, hooded cape, broad blade, key ring |
| `human_male_fighter_two_handed_sword` | male | everything of the fighter, greatsword | nothing |
| `dwarf_paladin` | dwarf | mail, shoulder plates, hammer, heater shield | surcoat in two colours, sun on the shield |
| `human_female_cleric` | female | mail, flail, round shield | light stole |
| `elf_mage` | male, elf | robe, belt | open blue coat, forked staff |
| `bard` | female | trousers, high boots, pouches | beret with feather, short cape, doublet, lute on the back |
| `monk` | male, strong | spear, shaved head | orange wrapped robe, wound cloth on arms and legs, beads |
| `sorcerer` | male | boots, belt | coat with high collar, medallion; no weapon |
| `woodland_druid` | smaller than all our bodies | leather jerkin, pouches | green cloak, staff with antlers, and a small body: suggest how |
| `wren` | female, thin | nothing | torn dress, knife |
| `npc_hessian`, `npc_ned`, `npc_sela`, `npc_tam` | two men, a girl, a man | trousers and boots for two of them | worn plain clothes, collar, bound hands: a way of standing without a weapon |
| `miller_corpse` | male | trousers, boots | torn work clothes; only lies there |

### Group B: humanoids with a shape of their own, 9 figures

| Kinds | Notes |
|---|---|
| `skeleton`, `burial_skeleton` | One skeleton for both. One is bare with a sword, the other in a torn shroud with a rusty knife |
| `ghoul` | Thin, bent, long arms, loincloth |
| `specter`, `wraith`, `unseen_servant` | Ghosts in cloth, partly see-through, no feet that touch the ground |
| `crystalline_skeleton` | Huge, with crystals; its own shape |
| `water_elemental` | Upper body of water that ends in a whirl. Needs a moving material |
| `awakened_tree_natural` | A tree that walks. Bark and leaves can come from the oak |

### Group C: animals and monsters, 17 figures

| Kinds | Notes |
|---|---|
| `scavenger_dog`, `scavenger_dog_lean`, `scavenger_dog_brindle` | One dog with three builds and coats, from the wolf's tools |
| `wild_shape_black_bear`, `otherworldly_steed` | Four legs, also from the wolf's tools |
| `wild_shape_rat`, `rat_swarm` | One rat; the swarm is many of it |
| `giant_crab`, `reef_crab_matriarch` | One crab, the second larger and overgrown |
| `giant_spider_natural` | Eight legs |
| `giant_sea_serpent`, `hydra` | Perhaps shared: neck, head and scales |
| `dragon_turtle`, `draconic_spirit`, `familiar_owl` | Each its own. The owl flies |
| `ochre_jelly`, `black_pudding` | Shapeless. Perhaps one moving mass with two materials |

### Group D: things

- `spiritual_weapon`: the sprite is only a placeholder. Suggest a shape.
- Arrow and crossbow bolt exist (`bodies/out/held`). Deliver them as `arrow` and `crossbow_bolt`.

**Not part of this:** icons, portraits, pictures of places, ground surfaces, and the balls of light and fire of spells. Godot makes those itself or keeps them as pictures.

## Movements

- **Every figure that fights:** standing, walking, attack, guard, hit, fall, getting up. People get attack to getting up from `attacks/` through their set of weapons. Monsters get their own, as goblins and wolf did. The sprites `attack`, `defend`, `hit` and `downed` are the model where they exist.
- **Standing and walking** come from `game-godot/tools/moves.py`, which works them out for our figures as clips. Animals and monsters need their own, as before.
- **Casting a spell** is missing altogether. Make one movement for a free hand and one with a staff.
- **Ways to hold that are missing** among the 29 sets, as far as I see: one short sword, dagger or hand axe alone; trident with round shield; flail with round shield; no weapon at all; hands bound. `scimitar` already shows one weapon with an empty left hand.

## Sizes

All sprites are drawn to nearly the same height, so they say nothing about size. Take `size` and the footprint from the server's creature files (`monsters*.py` and `creatures_*.py` in `engine-backend/srd`). A tile is 1.5 m wide. A large creature fills 2 × 2 tiles (troll, black pudding), a huge one 3 × 3 (hydra, sea serpent, crystal skeleton), the dragon turtle 4 × 4. The giant crab is only medium, 1 × 1. Write down the height you chose for each. Where it differs from the one in `game-godot/tools/kinds.py`, tell me, because sprite and model have to be equally tall.

## Delivering

**In the workshop:** monsters go to `library/monsters/<kind>/` like the existing ones. People go to a new folder `library/people/<kind>/` with recipe, preview and finished GLB. New clothes, armour and weapons go to `library/items/` if a hero could wear them, fitted to the bodies as described in `bodies/README.md`, "New gear for bodies that are already finished". Rags that only one creature wears stay with that creature.

**For the game:** `game-godot/models/<kind>/`, named exactly as in `UnitKind` in `engine-backend/models.py`:

| File | Contents |
|---|---|
| `<kind>.glb` | Light figure in metres, y up, origin on the ground between the feet, front towards +z. Movements inside: `idle`, `walk`, `attack` (more: `attack_2`, ...), `cast`, `defend`, `hit`, `down`, `rise`. What does not exist is left out |
| `<kind>.json` | Card, see below |

```json
{
  "kind": "troll", "title": "Troll", "height_m": 2.53, "footprint": [2, 2], "triangles": 123630,
  "version": 1, "source": "workshop-3d/library/monsters/troll",
  "sprite": "enemies/troll/troll", "show": "3d",
  "animations": {"attack": {"title": "Claws", "seconds": 2.05, "hit": [0.9]}, "down": {"seconds": 1.8, "lies": 1.5}},
  "points": {"shoot": {"bone": "hand_r", "at": [0, 0, 0.1]}},
  "vertex_shade": true
}
```

`hit` says when a blow lands, `lies` from when on a fallen figure lies still, `points` where an arrow, spell or flame begins. `version` goes up with every improved model, `sprite` is the folder of its reference in `assets/sprites`, and `show` is `3d` or `sprite`. The numbers above are only an example.

A model appears on the map as soon as its folder exists; until then the sprite is shown. If I find the sprite better, `show` becomes `sprite`: the model stays there for the next round, and the map shows the drawing. Look at a finished one before the first delivery, for example `game-godot/models/troll/`. Its card has one more entry than shown above, `animations.walk.metres`: how far one round of the walk goes, so that feet do not slide. Yours need it too. Change nothing else in `game-godot/`.

People will download the game, so size counts. Light means about 50,000 to 200,000 triangles; `battle-map/tools/figures.py` makes such copies.

## Order of work

1. **Overview.** First the comparison sheets and notes for the 23 finished models, from the pictures that exist already. Then go through all eight views of the 57 kinds and correct the tables above. Name the pieces that several figures share, and make those first. **Stop and show me** the sheets, and the list if something important changed.
2. **Trial, one of each way:** `bandit_short_sword` (put together from pieces), `skeleton` (reshaped human), `scavenger_dog` (one object). Take them all the way, including movements and a look at them on the map. **Stop and show me.**
3. **Group A**, those with the most existing gear first. After the bandits, cultists and Vasan warriors show me a first part.
4. **Group B, C and D**, each with a stop at the end. Within C begin with the dogs, bear and rat.

## What counts as good

I compare part by part, so check this before you show me something:

- **Arms, hands and wrists:** strong enough, not bent wrong, fingers round the handle.
- **Heads:** rather too small than too large. The map looks down at 39 degrees and makes heads look bigger. Measure them in the side view.
- **In motion and close up:** clothes in a step from the side and from behind, armpits with raised arms, skin between hand and hip. For creatures run `torn()` in `battle-map/monsters.html`. Contact sheets have hidden such faults before.
- **Real gear:** armour and clothes that could have been worn, belts at the waist, nothing oversized, even where a drawing exaggerates. For helmets and hoods the real head counts, not the drawing.
- **Hidden hair is left out**, not squeezed under a hood or helmet.
- **Close to the sprite:** on the comparison sheet and on the map, in the map's light. I decide for each kind whether the game shows model or sprite.
- **Independent:** no recipe, card or tool points to a file in `3d-test` or to a fixed path on my computer. Every new model can be built again from what lies in this project. At the end repeat the check from the section on moving in.
- **Loaded in Godot 4.7.2** once from the delivered folder, with every movement played.

## Rules

- The game will be given to other people. Use only what may be passed on, and write down where every picture, texture and base shape comes from.
- Do not use "Dungeons & Dragons", "D&D" or `dnd` anywhere, also not in file names or cards.
- Do not change finished figures, `bodies/work/*/body.npz` or holds that were corrected by hand (`handaxes` of cleric and mage; `pick_buckler` and `axe_shield` of the cleric). Other things depend on them.
- If you learn something new, add it to the skill it belongs to, as a check rather than advice where possible.
- Commit and push only when I say so.
- At each stop tell me in plain words what is finished, what the sprite still does better, what differs on purpose, and what you decided without me.

## Progress & lessons from Steps 1–6 (Trial, Group A Parts 1–3, Group B, Group D)

### Status
- **Step 1 (Overview): DONE.** All 23 finished comparison sheets and notes are in `library/compare/`; all 57 remaining kinds were audited across their 8 views.
- **Step 2 (Trial): DONE & DELIVERED.** All three Trial models are approved and delivered to `game-godot/models/`:
  - `bandit_short_sword` (`1.78 m`, `164,611` tris, `v1`) — assembled from modular gear via `library/people/assemble.py` with shared `shirt_bandit`, `vest_bandit`, `belt_rope` (fitted across all 27 bodies) and steep `sword_short` hold (`hang_steep`).
  - `skeleton` (`1.75 m`, `103,704` tris, `v2` — alt-trial mesh paired with our v1 animations; v1 archived in `library/monsters/skeleton/v1/`).
  - `scavenger_dog` (`0.78 m`, `176,568` tris, `v2` — alt-trial mesh paired with our v1 animations; v1 archived in `library/monsters/scavenger_dog/v1/`).
- **Step 3, Part 1 (Group A — Bandits, Cultists, Vasan Warriors): DONE, APPROVED & DELIVERED.** All 7 models passed `game-godot/tests/movements.gd` (`all fine`), 3.5×–5.8× close-up live viewer inspection, and are delivered to `game-godot/models/`:
  - `river_bandit` (`1.78 m`, `140,556` tris, 7 moves) — shared bandit gear + `crossbow_light` (+ spanning props `bolt`, `goat_lever`, `goat_claw`).
  - `kessel` (`1.80 m`, `163,780` tris, 7 moves) — shared bandit gear + new `pendant_kessel` + new 1.80× fighting hand-axe `axe_kessel` (`single_hew`).
  - `cultist` (`1.76 m`, `163,102` tris, 8 moves) — new `robe_cultist` (hood worn down), `belt_rope_cultist`, shared `dagger` hold (`single_thrust`, `slash`).
  - `cultist_fanatic` (`1.80 m`, `147,524` tris, 9 moves) — new `robe_fanatic`, `sash_narrow`, shared `dagger` hold + new `cast_free` animation (`cast`, `points.shoot` on `hand_l`).
  - `coven_warlock` (`1.68 m`, `152,419` tris, 9 moves) — new `robe_warlock`, gravity-draped wool `capelet_hooded_warlock`, `belt_bones`, `staff_bones` (`staff_bones` hold) + new `cast_staff` animation (`cast`, `points.shoot` on `hand_l`).
  - `vasan_berserker` (`1.88 m`, `193,227` tris, 7 moves) — reused `mantle_fur`, `boots_fur`, `trousers_wide`, `belt_wide`, `axe_two_handed` + new eyelet-laced `tunic_berserker` and 3D fur `skirt_fur_belt`.
  - `vasan_huscarl` (`1.90 m`, `180,117` tris, 7 moves) — reused `tunic_wool` (desaturated charcoal), `mail_riveted`, `coif_mail`, `helm_nasal`, `axe_bearded` + new `javelin_back` and `shield_round_vasan` (`axe_round_shield` hold).
- **Step 3, Part 2 (Group A — Undead Humanoids, Elves & Sea Nobles, Orc Leaders): DONE, APPROVED & DELIVERED.** All 8 models passed `tests/movements.gd` (`all fine`), 3.2×–5.2× close-up visual inspection, and are delivered to `game-godot/models/` (`bodies/out/gear.json`: 142 pieces; `library/catalogue.json`: 171 items):
  - `wight` (`1.85 m`, `184,550` tris, 7 moves) — reused `jerkin_studded`, `tunic_wool`, `belt_studded`, `trousers_dark`, `boots_laced`, `quiver_arrows` (`quiver_drop_strap`), `sword_long` + new `sash_crimson_wight` & trunk-fitted `bow_stowed_back`.
  - `zombie` (`1.75 m`, `115,334` tris, 7 moves) — gaunt/slouched emaciated necrotic sculpt (`build = -1.0`, `gaunt = 1.0`, `skin_decay = 1.0`, `slouch = [6, 9, 4]`) + new reusable `shift_burial_torn` (shared base for Group B `specter`) + new `unarmed_slam` hold & unarmed combat moves across all 9 height bodies.
  - `darkheart_wraith` (`2.25 m`, `194,926` tris, 8 moves) — reused full Gothic plate harness, `belt_narrow`, `sword_great` + new `helm_armet_pointed`, `surcoat_tattered_crimson`, `cloak_tattered_dark`.
  - `autarch_elana` (`1.78 m`, `159,500` tris, 9 moves incl. `cast`) — reused `shirt_scale`, articulated symmetrical `spaulders_half`, `arms_gothic`, `boots_tall`, `sword_arming`, `cast_free` + smooth natural living elf skin (`skin_natural = true`) + new `hair_bun_high`, `coat_split_elana`, `crystal_focus`, and waist-height `sword_crystal` hold.
  - `azure_king` (`2.05 m`, `196,852` tris, 7 moves) — reused `shirt_scale`, `spaulders_half`, `belt_scale`, `boots_tall`, `trident` (`weapon_shift: +0.085`) + new `crown_azure`, `fins_azure`, `skirt_tattered_sea`, `cloak_tattered_sea`, `shield_round_azure` (`>= 10 cm` forearm clearance), and `trident_shield` hold.
  - `sapphire_enchantress` (`1.90 m`, `159,845` tris, 9 moves incl. `cast`) — reused `boots_tall`, `belt_narrow`, `cast_staff`, `staff_strike` + new open-front `robe_enchantress`, matte embroidered fabric standing-collar + brocade shoulder yoke/lappets `collar_enchantress` (`metal = 0.0`), `staff_sapphire` (`weapon_shift: +0.075`), and `staff_sapphire` hold.
  - `king_suduk` (`2.00 m`, `159,250` tris, 7 moves) — built on 53-bone `orc_warrior` body (`build_orc_leaders.py`) with fierce heavy-browed face sculpt, shared `mail_shirt_orc`, low bronze-studded headband, 8 back braids, 3-tail braided beard, trophy bone/fang collar, and forward-clear solid notched greataxe (`STANCE_SUDUK`).
  - `kinkaris` (`1.90 m`, `156,488` tris, 7 moves) — built on 53-bone `orc_warrior` body with fierce scarred face sculpt, shared `mail_shirt_orc`, ragged hooded dark capelet (hood down + iron ring brooch + `cloak_back` bone), baldric & unobstructed front-left 4-key iron ring, broad one-handed cleaver, and dedicated single-handed orc cleaver moves (`KinkarisHuman`).
- **Step 3, Part 3 (Group A — 8 Class & Hero Variants): DONE, APPROVED & DELIVERED.** All 8 models passed `qa_check.py` + 5× hardware WebGL close-up inspection and live `game-godot` `--import` + `tests/movements.gd`, and are delivered to `game-godot/models/` (`bodies/out/gear.json`: 159 pieces; `library/catalogue.json`: 195 items):
  - `human_male_fighter_two_handed_sword` (`1.84 m`, `237,426` tris, 8 moves) — zero new gear (reused `fighter` kit + `sword_great`), vertical shoulder-guard stance (`greatsword_guard`).
  - `dwarf_paladin` (`1.42 m`, `269,340` tris, 7 moves) — dwarf body + forked braided beard, `mail_hauberk`, articulated `spaulders_half`, `hammer_war`, bronze-sun `shield_heater_paladin`, new blue-and-cream `surcoat_quartered`, and `hammer_heater` hold/moves.
  - `human_female_cleric` (`1.68 m`, `213,164` tris, 7 moves) — female body + `braid_single`, `mail_hauberk`, `belt_waist_fitted`, `shield_round`, new off-white `stole_clerical`, loose gravity-hanging `flail` (`loose` morph + gravity-driven `flail_ball`), and `flail_round_shield` hold/moves.
  - `elf_mage` (`1.92 m`, `148,551` tris, 9 moves incl. `cast`) — tall slim male elf (`ear_point`, `clear_elf_ears`, `skin_natural`), blue-tinted `robe_inner`, outer-envelope `belt_waist_fitted`, `cast_staff`, plus new open dark-blue `coat_wizard_open_blue` (topologically split sleeves/skirt) and `staff_forked`.
  - `bard` (`1.74 m`, `153,827` tris, 8 moves incl. `cast`) — slim female (`skin_natural`), ringlet-curled auburn hair (`hair_curl`), `trousers_olive`, `belt_waist_fitted`, seated `belt_pouches_rogue`, `cast_free`, plus new `beret_feathered`, measured undecimated `capelet_short_burgundy`, straight-hem `doublet_laced_teal`, trunk-fitted `lute_back`, and shared `unarmed_cast` hold/moves.
  - `monk` (`1.72 m`, `130,574` tris, 8 moves) — lean athletic male (`calf_slim: 1.12`), shaved head, `spear_winged`, cinched `trousers_wide`, trimmed low-ankle `shoes_ankle`, plus new saffron-orange `robe_wrapped_saffron`, bare-skin tight `wraps_forearm_shin`, `beads_prayer`, and `spear_palm` hold/moves (heel-palm strike).
  - `sorcerer` (`1.78 m`, `183,922` tris, 8 moves incl. `cast`) — lean tanned male, curly white hair + trimmed beard, `trousers_dark`, `belt_waist_fitted`, bronze `bracers_studded`, shared relaxed-finger `unarmed_cast` + forward-casting `cast_free`, plus new sleeveless `coat_sleeveless_high_collar` and gravity-hanging `medallion_gold`.
  - `woodland_druid` (`1.30 m`, `145,610` tris, 8 moves incl. `cast`) — dedicated slim non-dwarf halfling body preset via `BODY["reshape"]` (`1.30 m`, ~1.08× head ratio), `jerkin_laced`, `tunic_wool`, `cast_staff`, plus new measured `cloak_green_hood_down` and `staff_antler`.
- **Step 4 (Group B — Humanoids with a Shape of Their Own, all 9 finished): DONE, APPROVED & DELIVERED.** All 8 remaining Group B models (`skeleton` was already delivered in Step 2) passed `check_creature.py --joins` (`islands=1`, `PASS`), side-by-side 4×–6× close-up viewer QA, and `game-godot/tests/movements.gd` (`all fine`), and are delivered to `game-godot/models/` (all heights already match `game-godot/tools/kinds.py`; no `kinds.py` changes needed):
  - `burial_skeleton` (`1.70 m`, 1×1, `112,802` tris, `6.62 MB`, 8 moves) — reuses `alt-trial/skeleton.py` bone base + torn shroud mantle/waist wrap + rusty knife with retargeted workshop knife combat clips.
  - `ghoul` (`1.68 m`, 1×1, `89,294` tris, `5.91 MB`, 8 moves) — gaunt hunched SDF anatomy (prominent ribs, sunken skull/jaws, long clawed arms, tattered loincloth) with 3D capsule-surface arm-vs-trunk partitioning and forward-bending claw/bite combat clips.
  - `specter` (`1.85 m`, 1×1, `60,280` tris, `4.46 MB`, 7 moves) — translucent hovering cloth wraith (`alphaMode: BLEND`, `alpha = 0.44`) with hunched rounded shoulders, sunken shadowed eyes, zero visible internal skeleton tubes (`alpha = 0.0` zero-AO bridges), soft rear mist, and floating hover/drain animations.
  - `wraith` (`1.95 m`, 1×1, `58,810` tris, `4.43 MB`, 7 moves) — continuous single-shell rounded-dome hooded mantle (`make_hooded_mantle`, ragged brow, sweeping U-fold cowl, empty dark interior, seamless planar-blended UVs) flowing into tattered hovering tails.
  - `unseen_servant` (`1.70 m`, 1×1, `63,000` tris, `3.85 MB`, 2 moves: `idle`, `walk`) — translucent (`alpha = 0.43–0.45`) continuous rounded-dome hooded cloak, dome-sealed swirling helical mist torso, and unified single-sided 1.9 mm SDF sleeves/wrists/relaxed clasped hands.
  - `crystalline_skeleton` (`4.60 m`, Huge 3×3, `105,651` tris, `6.08 MB`, 8 moves) — hulking stone/crystal skeletal colossus with chiseled angular fists, faceted quartz clusters, and right-arm overhead smash (`attack`) + two-handed slam (`attack_2`).
  - `water_elemental` (`2.90 m`, Large 2×2, `57,512` tris, `3.29 MB`, 8 moves) — broad watery upper torso tapering into a churning spiral whirlpool base with articulated wave-arms, foam crests, and churning/surging/whelm clips (Godot-side animated UV-scroll/fresnel water shader recommended later).
  - `awakened_tree_natural` (`4.60 m`, Huge 3×3, `70,390` tris, `4.65 MB`, 8 moves) — gnarled ancient walking oak with furrowed bark matching `oak_tree`, layered foliage canopy crowns, sculpted gnarled wooden knees/ankles, spreading root-pad feet, and articulated root-stride `walk` + timber-slam combat clips.
- **Step 6 (Group D — Things & Projectiles, all 3 finished): DONE, APPROVED & DELIVERED.** All 3 props passed automated geometry/join verification, Playwright close-up visual QA, and live `game-godot` `--import` + `tests/movements.gd` (`all fine`), and are delivered to `game-godot/models/` (no `kinds.py` edits needed):
  - `spiritual_weapon` (`1.15 m`, Medium 1×1, `43,908` tris, `1.71 MB`, 3 moves: `idle`, `walk`, `attack`) — clean forged golden-amber medieval warhammer with chamfered twin striking polls, sunburst medallion, inlaid glowing honey-amber crystal panels, cathedral crown spire, riveted langets, full-length octagonal shaft + spiral-corded grip, faceted pommel, and 2-bone rig (`islands=1`, zero detached frames, no trailing filaments per user review).
  - `arrow` (`0.806 m` L × `0.040 m` W × `0.034 m` H, `144` tris, `9.1 KB`, static) — direct reuse of `bodies/out/held/arrow.glb` reoriented via `Rz(180°) @ Rx(+90°)` to `+Z` forward (tip at `+0.403 m`, nock at `-0.403 m`, horizontal broadhead, cock feather `+Y` up, `min_y = +0.001 m`, 8 degenerate nock tris stripped, `points.{axis,nock,tip}` on card).
  - `crossbow_bolt` (`0.300 m` L × `0.032 m` W × `0.014 m` H, `180` tris, `8.7 KB`, static) — direct reuse of `bodies/out/held/bolt.glb` on the exact same `+Z` forward / `z = 0` center-of-mass / `+Y` upward-vane contract (repaired inverted source end-cap and left-vane triangle windings).
- **Step 5 (Group C — Animals & Monsters) approved and delivered on 27 December 2026.** The final 16 models use [the reviewed Workshop exports](../scripts/monster_studies/README.md). Pass 3 was selected for `scavenger_dog_lean`, `scavenger_dog_brindle`, `wild_shape_black_bear` and `otherworldly_steed`. The other 12 use pass 2. All 120 movements passed both isolated and live Godot checks. The previously delivered `scavenger_dog` is unchanged.
- **Step 3, Part 4 (Group A — final 6 Townsfolk & Captive NPCs): DONE, APPROVED & DELIVERED.** All 6 models passed isolated and live `game-godot` `--import` + `tests/movements.gd` (`all fine`), Godot dusk `v1.png` renders, and Pre-Show Visual QA close-ups, and are delivered to `game-godot/models/` (completing **all 57 models across Groups A, B, C, and D**; `bodies/out/gear.json`: 173 pieces; `library/catalogue.json`: 205 items):
  - `wren` (`1.66 m`, `136,994` tris, 8 moves) — frail barefoot female, tousled ash-brown shoulder hair, new `dress_peasant_ragged`, `ankle_wrap_left` (dark muddy linen rag), `knife_utility` + `knife_utility` hold/moves.
  - `npc_hessian` (`1.78 m`, `149,587` tris, 6 moves) — lean older grey-haired male, reused `shirt_olive`, `trousers_ragged`, `boots_laced`, plus new `coat_worn_plain`, `collar_iron`, `shackles_wrist`, `bound_hands` hold/moves, and iron wrist connecting/dangling chains (`bound_bridge: "chain"`).
  - `npc_ned` (`1.74 m`, `174,909` tris, 6 moves) — **full medieval 2D artwork redo** (replaced Victorian flat cap/sack jacket/cravat across all 8 idle views + `ned_portrait.png`, `check_sheet.py` PASS, synced via `scripts/sync_assets.py`) + matching medieval 3D model: bareheaded older drifter with thinning salt-and-pepper hair & short beard, matte brown `jerkin_laced`, oatmeal-linen `tunic_wool`, snug `belt_rope_over_shirt_bandit`, `trousers_ragged`, `boots_folded`, `collar_iron`, `binds_rope_wrist`, `bound_hands` + hemp rope bind (`bound_bridge: "rope"`).
  - `npc_sela` (`1.48 m`, `139,540` tris, 6 moves) — dedicated **14-year-old adolescent girl body preset** (`npc_sela/work/adolescent` via `make_adolescent.py`, MPFB2 `age=0.39, cupsize=0.04`, flat chest, narrow hips/shoulders, youthful `0.128` head ratio), refitted loose A-line `dress_peasant_simple`, measured `collar_iron` & `binds_rope_wrist`, barefoot, `bound_hands` + hemp rope bind.
  - `npc_tam` (`1.78 m`, `138,246` tris, 6 moves) — rugged barefoot male, cropped frayed `trousers_ragged` (`crop_trousers_barefoot`), new `tunic_ragged_peasant`, `collar_iron`, `binds_rope_wrist`, `bound_hands` + hemp rope bind.
  - `miller_corpse` (`0.64 m` vertical lying height, `113,612` tris, 0 moves / static scenery) — zero new patterns; reuses `shirt_olive`, `apron_leather`, `trousers_ragged`, `boots_laced`, `eyes_closed: true`, posed and statically LBS-baked on his right side via `lying_corpse` in `assemble.py`.
- **Next:**
  - **All 57 models (Groups A, B, C, D) are delivered to `game-godot/models/`.**
  - **Godot-side follow-ups (optional, in the Godot job):** update `game-godot/tools/kinds.py` heights listed below, enable alpha-blended rendering & material `emission` in `figure.gdshader` (`specter`, `unseen_servant`, `spiritual_weapon` crystal inlays), add a UV-scrolling/fresnel water surface shader for `water_elemental`, and switch `game-godot/scripts/bolt.gd` from 2D missile quads to `res://models/{arrow,crossbow_bolt}/{arrow,crossbow_bolt}.glb` aimed with `look_at(next_pos, Vector3.UP, true)`.

### Decisions already locked
- Apply multiplicative Cycles crease AO + dusk `GRADE` + subtle upward gaze on new Group A figures so they read clearly from the 39° map camera.
- `woodland_druid`: build a dedicated slim non-dwarf halfling body preset (not a scaled-down dwarf).
- `npc_sela`: build a dedicated 14-year-old adolescent girl body preset (`1.48 m`, not an adult female body).
- `npc_ned`: redo 2D sprites + 3:4 portrait + 3D model into grimdark late-medieval drifter attire (zero Victorian elements).
- `spiritual_weapon`: floating glowing golden-amber warhammer (Group D).
- Height adjustments to pass on to the Godot job (do not edit `game-godot/tools/kinds.py` directly): `monk` (`1.72 m`), `npc_sela` (`1.48 m`, 14-year-old adolescent), `miller_corpse` (`0.64 m` lying static), and `rat_swarm` (`~0.40 m`).

### Learned in Steps 2–3 (Parts 1–3) — apply from Step 3 Part 4 onward
- **Animations stay ours:** Our workshop animations (`attacks/`, `game-godot/tools/moves.py`, `monsters/shared/moves_engine.py`) were clearly superior and remain the single motion authority for all figures and monsters.
- **Humanoids (Group A — `library/people/assemble.py`):**
  - Never run Blender `DECIMATE` on alpha hair/beard/eyebrow/braid cards (`Hair`, `Beard`, `Eyebrows`, `Head`, `*braid*`) — decimation stretches alpha cards into sharp spikes. Keep them undecimated (`keep_full`), keep `mail|coif|capelet|hood` at `>= 0.65`, and trim triangles from opaque cloth/body instead. Always pass `--python-exit-code 1` to Blender and delete stale `*_baked.glb` before baking so a Blender script failure can never silently reuse an old bake.
  - **Pattern rebuild path & cache rule:** `bodies/work/wardrobe.json` reads `"work": "patterns/work"`. Always run `make.py patterns\work patterns\added\<id>`, store via `fit-to-bodies/scripts/store.py --single`, sync to `bodies/work/library/items/`, and delete stale `bodies/work/vary/{male,female,dwarf}/<piece_key>` folders before `dress.py` -> `vary.py` -> `pack.py`.
  - **Natural shoulders & symmetrical pauldrons (`shoulder_drop`, `pauldron_articulate`):** MPFB male rest clavicles sit flat (`shoulder_drop` `7°–9.5°` for men, `0°` for naturally sloped female shoulders). When a figure wears `spaulders_half` with asymmetric arm holds, enable `pauldron_articulate = true` so the upper shoulder cop follows `clavicle_l/r` + `spine_03` rather than prying upward unevenly.
  - **Skin finishes (`skin_natural`, `skin_desat`, `skin_cool`, `skin_decay`):** Use `skin_natural = true` (`skin_rough ~0.58`, zero monochrome grit) on clean living nobles/elves; use matte weathered skin (`rough >= 0.84`) on rugged fighters/sea-folk; use `skin_decay = 1.0` + `gaunt = 1.0` + `slouch` on rotting undead (normalize decay maps by 85th percentile, never median, so dark rot never brightens clean skin into pale spots).
  - **Straps & back gear (`back_gear`, `quiver_drop_strap`):** Bind only back-stowed vertices (`z < -0.055`) to `back_gear` so front/shoulder chest straps stay skinned to the clavicles/spine and never float away under `shoulder_drop`. Strip pre-fitted ranger quiver straps when pairing `quiver_arrows` with a fitted baldric (`bow_stowed_back`).
  - **Cloth cuts, fabric collars & ground contact:** Avoid `shirt.shirt()` `opening` and `slits` on custom-carved open-front robes/shifts (use lowered `neckline` and direct face cuts to prevent rectangular chest windows or protruding ankle flaps). Verify whether a sprite's ornate shoulder collar is embroidered fabric (`metal = 0.0`, quilted matte brocade + standing cloth collar) before sculpting metallic armor. `assemble.py` provides analytical per-frame floor clamping (`_clamp_aux_floor`) on `cloak_back` (with `-56°` forward-fall drape), `back_gear`, `skirt_front_l/r`, and `sleeve_l/r`, plus `weapon_shift` for polearm butt clearance.
  - **Armor & hood hair/beard clipping:** Enable `clip_beard_to_armor` under `coif_mail`/gorgets, `braid_inside_hood` under raised hoods, `clear_elf_ears` for long hair around pointed ears/fins, and `hair_drop_tail` under sculpted high buns; omit hair/beard under closed helms.
  - **Shield forearm clearance & real lacing:** Give center-grip round shields `>= 10 cm` grip-to-board standoff so forearms never poke through the shield face; punch real grommet eyelets onto measured slit borders (`s.on("front")`) and thread cords eyelet-to-eyelet.
  - **Head variety & proportions:** Vary hairstyle, beard, face bone sliders, age, and skin tone across humanoids; add subtle brow/lip/freckle/cheek contrast on pale living faces so they never read flat or mask-like; use `calf_slim` (`< 1.0` to slim, `> 1.0` to thicken legs together with wraps); avoid `"parted"` wig hair on short-haired men.
  - **Part 3 gear, fit & animation lessons (`assemble.py` & patterns):**
    - **Outer-envelope waist belts (`belt_waist_fitted`):** Scan the 94th-percentile outer garment silhouette radius across azimuth bins (not mean of inner+outer layers) so belts land dead-center inside coat/robe waist grooves, and un-shear front metal buckles in `assemble.py` after `vary.py` carry onto tall/thin frames.
    - **Straight tailored hems & undecimated structured borders:** Never use per-triangle `regions` on unstructured Delaunay shirt/doublet meshes for straight trim — snap cut boundary vertices onto exact lines, use smooth `FT.strap` / `on="hem"` ribbons, and keep structured-row bordered garments (e.g. `capelet_short_burgundy*`) undecimated in `keep_cards` so Blender's `DECIMATE` never scrambles the color seam.
    - **Bare-skin tight wraps & low shoes (`wraps_forearm_shin`):** Measure shin/forearm bandages strictly against bare `body` (never over baggy `trousers_wide`), cinch trouser cuffs into the bandage tops (`cinch_trousers_to_wraps`), and trim/tuck high ankle boots (`trim_shoes_under_wraps`) under the bandage bottom rim.
    - **Gravity-driven loose chains & relaxed caster hands:** Activate `flail.glb`'s `"loose"` morph in `assemble.py` and drive `flail_ball` vertically under gravity in `idle`/`walk` (and re-run `attacks/tools/{bow,crossbow,flail}.py` after `arm.py pack` so `flail.glb`'s `"loose"` morph stays intact). In `holds.py`, keep `stance == "caster"` fingers softly cupped (`curl=(-5, -3, -2)`) rather than flattened (`-24`), and make `own()` return `False` whenever `hold_name`/`stance` is set or `items` is empty.
    - **Sleeve/skirt rigging & non-dwarf halflings:** On open-front wide-sleeved coats (`coat_wizard_open_blue`), separate sleeves from coat skirt by topological `connected_components` below the armhole so arm raises never stretch coat triangles. For small slim humanoids (`woodland_druid`, `1.30 m`), use a dedicated `BODY["reshape"]` halfling body preset rather than scaling down a dwarf.
    - **Pre-Show Visual QA Gate (`library/compare/qa_check.py` + Godot dusk `v1.png`):** Always run `qa_check.py <kinds>` + Godot dusk `v1.png` comparison sheets and read every PNG yourself before presenting models to the user.
  - **Part 4 captive, adolescent & static corpse lessons:**
    - **Captive `bound_hands` & upright posture:** Keep elbows bent comfortably (~50°) beside the ribs with wrists bound in front (`palms` inward-down, never flipped up) and drop zombie `slouch` on living captives so shoulders never hunch above the ears under the 39.3° map camera. Attach exact inverse-bound `bound_bridge` (`chain`/`rope`) geometry to `lowerarm_l/r` (zero LBS shrink), darken rope bridge linear albedo to `[0.095, 0.068, 0.038]` to match `binds_rope_wrist`, and clamp face/wrists above `y = 0` in `down`/`rise`.
    - **Adolescent body preset (`npc_sela/make_adolescent.py`):** Use MPFB2 `age=0.39, cupsize=0.04` + flattened lumbar/hip targets (`butt-scale-depth-decr`, `pelvis-scale-depth-decr`) + relaxed A-line shift dress drape and `f"{typ}_normal_normal"` rest-frame alignment in `assemble.py` (`custom_dir`) so teenage NPCs read genuinely adolescent rather than scaled-down adults.
    - **Static curled corpse bake (`lying_corpse`):** Use world-space `p_lie.aim()` for arms (immune to MPFB A-pose), positive `+X` roll after `+88° Z` right-side lay (or `-4° X` for flat side collapse), shrink hidden clothed `Body` and lower `Head` collar skirt vertices inward along `-normal`, and remember `IM.Glb.read()` already returns normalized `0..1` floats for `uint16` `COLOR_0`.
  - **Orc rig (`library/people/build_orc_leaders.py`):** Always enforce outward normals on procedural tubes (`add_tube` `flip=True`) and right-handed prisms (`add_box_prism`); sculpt angry hooded V-brows, darkened bloodshot sclera, and UV orbital shadows on `orc_warrior_body.glb` rather than leaving wide yellow cartoon eyes; verify weapon shaft Z clearance against expanded mail+belt (`z >= 0.27 m`); and enforce outward elbow clearance (`E_r.x <= -0.36 m`) + gentle forearm twist split (`share = 0.38`) in custom single-handed IK (`KinkarisHuman`).
  - Note: whenever running Blender scripts that require MPFB (e.g. `arm.py solve`), set `BLENDER_USER_RESOURCES` to `$env:LOCALAPPDATA\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Blender Foundation\Blender\5.2`.
- **Creatures & reshaped humanoids (Groups B, C, D — `monsters/shared/sdf_kit.py` & `bake_crevice_ao.py`):**
  - For skeletal/organic anatomy and beasts where warping human/wolf meshes or projecting 2D sprite RGB produces blobby heads, floating joints, or blurry faces, sculpt directly in millimetres with `sdf_kit.py`:
    1. **High-res SDF + superquadrics (`Field`):** Polynomial smooth-union / smooth-cut (`1.0–2.6 mm` grids for skulls/heads/noses, `4–5 mm` for trunks) with superquadric `power > 2` for crisp anatomical planes, followed by curvature-preserving adaptive `DECIMATE` + 2 gentle `SMOOTH` steps.
    2. **Short-range Cycles crevice AO (`bake_crevice_ao.py`):** `0.085 m` distance, 12 AO samples, raised to `ao**2..2.95`, SHA-256 cached in `work/ao.npz` so look-dev (`recoat`) iterates in seconds.
    3. **Structure-tensor micro-texture (`structure_tensor_detail`) instead of RGB projection:** Extract only local strand growth direction and high-pass contrast from the front sprite luminance (masking out drawn eyes/nose/silhouette) into a sharp LIC tile, while vertex colors supply markings and shading. Use `patina_tile` for bone, chitin, bark, and stone.
    4. **Dedicated facial parts + seam normal blending:** Sculpt recessed almond eyes tucked behind upper/lower lid rolls, 1 mm noses/nostrils, lofted asymmetric spline ears, and teeth/whiskers; blend normals across overlapping head/neck seams via `blend_seam_normals`.
    5. **Skin-normal fur/feather blades (`generate_fur_strands`):** 1-triangle blades rooted `-0.45 * n` inside the skin copying smooth underlying normals; keep final GLB file size lean (~5–15 MB; `scavenger_dog` v2 is 19.5 MB, so trim fur/tile resolution slightly on future beasts).
    6. **World-space relative-rotation retargeting (`SourceMotion`):** Transfer our canonical workshop animations by world-space deltas aligned to actual limb vectors (`align_vectors`), then clamp exact skinned lowest vertices to `0.0 mm` floor contact on every keyframe.
    7. **Arm-vs-trunk skin partitioning (`partition_arm_weights`):** Never rely on raw bone-segment distance alone when arms hang close to a torso, hips, or vortex (`ghoul`, `awakened_tree_natural`, `water_elemental`) — partition limb vs. trunk vertices by true 3D capsule-surface distance so raising an arm never tears thigh or hip mesh.
    8. **Continuous draped hoods & translucent ghosts (`make_hooded_mantle`, zero-AO bridges, single-sided solid SDF):** Sculpt hooded robes as one continuous rounded-dome shell flowing into the cowl/shoulders with welded closed-row UV/vertex seams (never stacked rings, neck cones, or floating inner spheres). For `alphaMode: BLEND` ghosts (`specter`, `unseen_servant`), omit or mark internal structural bridges `alpha = 0.0` (excluded from Cycles AO occluders), avoid capped overlapping tube cuffs inside translucent wrists, and keep closed solid SDF hands single-sided (`double_sided=False`) with no internal air pockets so dark backfaces never bleed through.
    9. **Anatomical joints & limb-bend checks:** Give large walking creatures explicit knee/ankle anatomy and flexion (`awakened_tree_natural`), keep arm swings bending forward along real elbow/shoulder axes, and avoid sausage-tube fingers on hands/claws.
  - Reuse `alt-trial/skeleton.py` as the starting base for `burial_skeleton` (and reference for `crystalline_skeleton`), and `alt-trial/dog.py` + `hound.py` + `pelt.py` for `scavenger_dog_lean` and `scavenger_dog_brindle`.
- **Mandatory checks & live presentation before every stop:**
  1. Run `python workshop-3d/monsters/shared/check_creature.py <glb> --joins` on every creature/monster GLB (enforces finite accessors, unit weights, triangle budget, per-frame skinned ground contact, `BVHTree` single-island bind connectivity, and dynamic rigid-joint contact).
  2. Test every new model in an isolated copy of `game-godot/` (`tests/movements.gd` -> `all fine`); never touch `game-godot/models/` until approved at a stop.
  3. **Mandatory side-by-side 3D-vs-sprite close-up QA gate:** Capture side-by-side screenshots showing BOTH the 3D pane and the Drawing pane at matched zoom (`1.6×` full, `4×–6×` close-ups of heads/hoods/hands/seams, plus action frames `attack`/`walk`/`down`) in `library/compare/viewer.html` (`build_viewer.py` + `serve_viewer.py 8155`) and read every PNG yourself — fix every visible defect before asking the user to review.

