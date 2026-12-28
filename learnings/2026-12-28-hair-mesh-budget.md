# Plaits that vanish from a hairstyle

Two new cuts came out of the packer with holes. The cornrows had a bald front, and
the plait of the half crown showed only at its corners. The recipes were right:
the strands were in `work/<face>/strands/`, but not in the GLB.

`strands()` in `workshop-3d/heads/tools/pack.py` allows about 72,000 triangles for
hair, 86,000 with a plait, and 66,000 for a beard. Every ring costs eight. When a
style has more, the strands that are seen least are left out. A plait consists of
short pieces that hide each other, so it loses against long loose hair.

What helps:

- Compare "strands kept of" in the build output. A style near its limit is being cut.
- Use few, broad strands for a plait: four per rope at 4 mm, not seven at 2.5 mm.
- Add the plait's range to `s.plaits`. That raises its rank. It also makes the game
  move the range as one rope, which is harmless on the head but wrong for a plait
  that hangs beside others: give each of those its own range.
- Widen the loose hair by a fifth to make up for the strands that go.

A plait that lies on loose hair needs the height of that hair, not of the skull.
`on_top()` measures it. A fixed lift buried the plait at the sides and let it stand
off at the temples.

## A recipe that works on one face only

`ear_coils` built on the female and dwarf faces and crashed on the male one.
`s.f.on_skull()` looks along a ray and returns `None` where the ray meets a gap, here
beside the ear. For a point that only has to be close to the head, use `s.L.near()`,
which always finds one. Build every recipe on all its faces before judging it.

`s.back_y()` has the same weakness above the shoulders: a look from behind finds no
back there, and hair that hangs down kinked over the mantle. `down_back()` now never
goes further forward than the nape.
