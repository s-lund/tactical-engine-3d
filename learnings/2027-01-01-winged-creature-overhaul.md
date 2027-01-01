# Winged creatures: faults that the checks did not see

Batch 8 was rebuilt in `workshop-3d/monsters/black_dragon/winged_kit.py`. The mesh
checks passed early. These faults showed only in pictures or in Godot.

## Models far paler than their drawings

The colors were picked from the sprites, yet in the game's dusk light every model was
about twice as bright as its drawing. A drawing has its shade painted in. A model gets
its light from the game, so the same color comes out brighter.

Compare both in the game, not in the workshop viewer. Render drawing and model next to
each other, mask out the ground, and compare the brightness at the 25th, 50th and 75th
percentile. `Model.tone` then holds a gain per color channel and a contrast. Two rounds
were enough. The viewer lights its drawings brighter, so there the models look darker.

## Flecks on a wing membrane

They looked like shadow faults. In fact the grid rows near the forearm were squeezed so
tightly in the rest pose that single triangles turned over when the wing opened. Compare
the normals of the triangles, not of the vertices: skinned vertex normals hide the flip.
Blending the bone weights more slowly where the rows are tight solved it.

## A lying body that floats

Ground mode lifts the whole figure until its lowest point touches the floor. One lock of
the mane below the chin was enough to lift the chimera and the manticore by 5 cm. The
neck guards now use the hull of all hair that is fixed to the skull.

## Side heads through the wings

The goat and dragon heads of the chimera passed through the wings in the big strokes.
No check looks for that. Test the edges of each head against the triangles of the wings
for every frame; the chimera has its own wing poses that go around the heads.

## Folded feathers that stand up like walls

The game looks down at about 39 degrees. Whatever lies far behind the head moves up in the
picture. Long flight feathers that were level from the side stood behind the head as two
walls from the front. They now slope down along the croup.

## Smaller files: what may go and what may not

The six files went from 56.3 MB to 17.8 MB (`.agents/skills/3d-assets/scripts/slim_glb.py`).
Godot 4.7.2 reads neither Draco nor meshopt files, so only plain glTF means are left: fewer
triangles, short numbers, no tangents, WebP pictures. Ten times smaller was built and compared
too; it needs 9,000 to 14,000 triangles and 1,024-pixel pictures, and then scales blur and
feathers turn into splinters at the closest zoom.

- **Thin wings need their own limit.** The two sides of a membrane lie closer together than
  the allowed error of 1.5 mm, so they cut through each other and showed bright patches.
- **A simplifier drops triangles without area.** They were the links across texture seams, and
  the checkers count pieces by shared numbers. There was no open edge, but 20 to 45 pieces were
  reported as inside out. The links are now made again.
- **Small parts lose their hold.** Teeth and single locks sat only a few millimeters deep. What
  would come loose is found with the crossing test and kept in full.
- **Godot does not try a broken model again.** After one failed import the `.import` file says
  `valid=false`, and a corrected file is then ignored until that line is removed.
- **The file is not the size in the game.** Godot stores each 2,048-pixel picture as 2.8 MB for
  the graphics card, whatever the file holds. Only the mesh part gets smaller there.
