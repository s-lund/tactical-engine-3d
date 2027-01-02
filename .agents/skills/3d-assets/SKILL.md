---
name: 3d-assets
description: >-
  Creates, rebuilds, and improves the 3D models of the Godot version
  (monsters, people, animals, props, scenery) from their 2D sprites, from the
  first gap audit to the finished model in the game: sculpt and paint close to
  the drawing, choreograph movements and attacks, shrink the file without a
  visible difference, check, deliver, and present drawing beside model.
  Helmets, armor, clothes, weapons, and shields made on the way are extracted
  as gear that every character and NPC can wear. Use
  when the user asks for new 3d assets or 3d models, says a model looks bad,
  flat, unlike its sprite, or too large in MB, wants a better or a missing
  attack animation, pose, face, hands, wings, or texture, wants gear taken
  from a figure or new 3D gear for characters, or names asset kinds
  and says "improve this one", for example "create 3d assets for X, Y and Z
  and particularly improve C". Not for 2D sprites (asset-creation).
---

# 3D assets

One sentence from the user is enough to run all of this. The goal is always the same: **the model looks like its drawing, in the light and from the camera of the game, standing and in motion.** What the user names on top ("improve C") gets the most work, never instead of the likeness.

`A` stands for `python .agents/skills/3d-assets/scripts/a3d.py`. It prints results and faults only; full logs are in `tmp/a3d/`.

## 1. Read the request

| The user says | It means |
|---|---|
| "create X, Y, Z" | New models. If one exists already, treat it as an improvement and say so. |
| "improve C", "C looks bad" | Rebuild what is weak, keep what is good. Without details: the whole model, worst gap first. |
| "the attack is missing / boring / muted", "more expressive" | Movements first ([references/animation.md](references/animation.md)), and still fix what the audit shows. |
| "smaller" | Step 6 only, for existing good models: `A slim`. |
| "take the armor of X for everybody" | Gear only ([references/gear.md](references/gear.md)). X itself is rebuilt only if it is weak. |

Gear is extracted without being asked for: whatever a figure wears or carries that others could use goes into the store (step 3, 4 and 7).

Run `A doctor`, then `A status X Y Z`. Look up in the output: drawings, builder, size, movements, `to look at`.

- **No drawing:** there is nothing to measure against. Make the sprite first with [asset-creation](../asset-creation/SKILL.md), or ask for a picture.
- Otherwise do not ask; choose, go on, and name the choice at the end. Ask only before downloading something or if two wishes contradict each other.
- `workshop-3d/` is local and not in Git. Read `workshop-3d/WISHES.md` (what the user wants to see) before the first model of a session. The kits marked read-only in [references/builders.md](references/builders.md) stay as they are: put new shared code into a new file.

Work through several kinds side by side where it costs nothing (`A build X Y Z`), but look at every one by itself.

## 2. Keep the old state

`A start X Y Z`, before the first change. It keeps model, card and builder; all later pictures show "before" beside "now", and `A restore X` is the way back.

## 3. Gap audit, before any code

Open the large views in `source_renders` and the attack, defend and hit sheets. Then `A look X` for the model that exists. Write down, part by part, what the drawing shows and the model does not:

silhouette and posture · head, brow, eyes, mouth, ears, horns · shoulders, arms, **hands** · trunk, hips, legs, feet · wings, tail, fins · clothes and gear · material and line work · colours and brightness · each drawn pose against the movement · what floats, clips or is torn

**List the gear in the same go:** everything in the drawing that could be taken off and that a character or NPC could use, piece by piece, with what the store already has (`python workshop-3d/gear/store.py list`). What grows on the body stays with the figure. [references/gear.md](references/gear.md) draws the line and explains why improving a body later does not break the gear. Nothing that can be taken off? Say so in one line and go on.

Measure instead of guessing: one pixel of the large render is a fixed number of millimetres (height of the figure divided by its pixels). Read joints, widths and lengths off the front and side view. Order the list by how much it hurts from the camera of the game. Typical for a first version: thin arms, weak hands, head too large, a body that is a smooth sausage, paint twice as pale as the drawing, an attack that is one small nod.

## 4. Build

Choose the nearest builder in [references/builders.md](references/builders.md) and write `workshop-3d/monsters/<kind>/build.py` (people, props and scenery: see there). If the old model has the wrong anatomy, rebuild it; do not patch.

Listed gear is built **as gear from the start**, each piece by itself on the shared skin, and then worn by the figure. Cutting armor out of a finished model afterwards costs more and fits nobody.

Build it **great first**. Sculpt fine, paint large, no thought of megabytes, except for three things that no shrinking repairs later:

1. one atlas for the whole figure (colour and relief), not one picture per part;
2. hair, fur and feathers as few hundred strong strands or cards, not tens of thousands;
3. closed bodies with linked seams; thin things (wing skin, cloth) as one sealed sheet.

`A build X` runs the builder. End it with `slim_glb.finish()` (the winged kit does), so that every build is already the small file and the full-size master stays in `work/`.

Movements: idle, walk, attack, attack_2 (if the rules give it a second way to hurt), defend, hit, down, rise. Rules in [references/animation.md](references/animation.md).

## 5. Look and fix, at least three rounds

```
A build X
A check X            # holes, loose or floating parts, inside-out skin, torn skin, ground contact, whirling weapons, size
A look X             # pictures in game light; prints brightness and covered area against the drawing
```

`check` looks at every movement sixty times a second, so also between two stored pictures, for weapons that whirl because a wrist takes the long way round and for anything that dips more than 6 cm into the floor. No film shows these. Parts of dressed people that float are looked for at rest and at three moments of every movement; creatures have to be one piece. A larger, faster attack is where such faults appear: run `check` after every change of a movement.

`check` and `look` do not disturb each other: run them at the same time. Then **open every picture that `look` names**:

| Picture | Look for |
|---|---|
| `3_straight_on` | drawing and model from the same side, upright: proportions, face, posture. Start here. |
| `1_beside_the_drawing` | the same through the camera of the game, and each drawn pose beside the movement at its blow |
| `2_close` | before and now at the closest zoom: paint, seams, hands |
| `film_<movement>` | twelve moments from two sides: wind-up, blow, follow-through, wings and tail |

After each round write the three to six worst faults with their cause, fix them all in one go, build again. A round that only confirms is allowed from the third on. Useful:

- Brightness within 10 and area within about 10 % are the target. `look` prints the factors for the paint (`m.tone`).
- `--clips none` while only the shape changes (half the time), `--clips attack` for one movement, `--face .80` if the face sits elsewhere.
- `A through X "hand*,fore*" "head,jaw"` says whether and how deep one part goes through another in any movement. Run it for arms against arms, arms against head, head against wings, tail against legs. 15 mm and more is a fault.
- `scripts/poses.py` tries poses on the finished skin in seconds and searches for one in which nothing cuts.
- Known faults and their causes: [references/pitfalls.md](references/pitfalls.md). Read it before round one; it saves rounds.

## 6. Shrink, last

Builders that end in `slim_glb.finish()` are done. For others: `A slim X` (`--err 1.0` for finer, `--thin membrane,cloth` for sheets seen from both sides). Typical result: a third of the size, no point more than 1.5 mm off, which is less than a pixel at the closest zoom. It refuses to write a file that lost a part. Afterwards `A check X` and look once at `2_close`.

The size of pictures in the running game is a separate question; do not reduce it here.

## 7. Deliver

`A deliver X Y Z` copies to the game and to the sandbox, clears old extracted pictures away, lets Godot read the model in, makes sure that all pictures are there, and runs the movement test and all demonstrations. All lines must be good. New kinds also need their entry in `game-godot/PARITY.md` and, for the first 23 kinds, in `game-godot/tools/import_models.py`.

**Gear:** `python workshop-3d/gear/store.py put X`, then `python workshop-3d/gear/try_on.py OUT.png <set>` on the seven test bodies, a mix with pieces of another set, and `dress.py` on one or two finished characters in motion. Open all pictures. It is delivered when it sits on the smallest, the broadest and the dwarf, not when the file exists.

**Gear parity & player-gear wave handoff:** Right after `store.py put X`, run `uv run --project engine-backend --locked python scripts/gear_parity.py` to flag newly extracted outfits or held meshes that are not yet wired into `content/items/registry.json`. If the task includes wiring player-wearable gear into the game (shops, inventory, icons, Godot), add declarative SRD 5.2.1 entries under `content/items/waves/` (e.g. a new `wave_NN_*.json` with `mesh_ref.keep_head` / `hide_hair` / `non_metallic`, `pools`, `merchant_tags`, `theme_tags`, and `srd_base_weapon` / `srd_base_armor`) and run the single sync command `uv run --project engine-backend --locked python scripts/sync_gear_wave.py` (no edits to merchant, mastery, or Godot loader code). If the extracted piece is monster-only or an animation sub-part, record it in the exclusion maps of `scripts/gear_parity.py` and refresh `docs/gear-parity.md`.

## 8. Present

`A present X Y Z` makes the sheets, the viewer page and the QA pictures and prints the table. Open them all once more with fresh eyes; a fault found here goes back to step 4. Viewer off? Start `python workshop-3d/library/compare/serve_viewer.py 8155` in the background. A new kind needs its line in `GROUPS` of `workshop-3d/library/compare/build_viewer.py`.

Final message, in the language of the user:

1. one sentence on what is different now, then the table;
2. for each kind: `1_beside_the_drawing` or `3_straight_on` and the film of the main attack, as files the user can see, and the link to the viewer;
3. the gear that is new in the store: names, the try-on picture, who can wear it, and that player outfits are a separate decision;
4. **what still differs from the drawing**, honestly, worst first;
5. what was checked, and that nothing was committed (unless it was).

## 9. Close

- `PLAN.md`: entry with numbers; leave the entries of others as they are. Root causes that cost a round: `learnings/`.
- A fault that is not yet in [references/pitfalls.md](references/pitfalls.md), a trick that worked, a tool that failed: put it into this skill now. The next chat knows only what is written here.
- `python scripts/check_invariants.py` (and if gear was extracted or wired, `uv run --project engine-backend --locked python scripts/gear_parity.py --check`). Commit and push only when asked. Models, sprites and `workshop-3d/` are not in Git.

## Rules that always hold

- Sprites are only read. The drawing is right, also where anatomy disagrees; where it leaves something open, choose the heavier, older, historically plausible reading.
- This skill folder is public: no names, no paths of a person, no trademarks.
- Only stop programs you started. Never use port 8000 or the saved games.
- Long steps side by side, each with a time limit; no check is left out to save time.
