# Figure center = tile center

Screen-aligned billboards used to sit at world `y = 0.85` with the quad’s geometric center as the pivot. That world-Y lift does not cancel the toward-camera part of screen-down, so feet parked on the near corner of the diamond.

`gridToWorld` now returns the ground-plane center of the tile. The billboard is a `THREE.Sprite` whose `center` is the cell’s foot line (`15/256`), so the figure stands on that point. Do not lift along world Y to plant feet.

The sprite is taller than one tile, so the body extends toward the far side of the diamond. The occupied field’s center is the standing point, not the torso.
