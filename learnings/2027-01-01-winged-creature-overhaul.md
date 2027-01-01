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
