# TKT-111 · Wall of Ice

Implement Spell Descriptions → Wall of Ice, rules/SRD_CC_v5.2.pdf pp. 172–173.
Use the [confirmed grid decisions](../learnings/2026-12-21-wall-of-ice.md).
Verify level-up access, cancellation, individual pushes, section attacks,
movement through a breach, concentration cleanup and post-fight reload.

## Image generation

Generate two square images separately and downsample each to 256 × 256.

- HUD icon. A massive rectangular barrier of blue glacial ice seen in a 40°
  elevated isometric view. Dark petrol-blue translucent facets split by a bold
  white fracture, frosted foot, jagged pale crest. Hand-painted grimdark CRPG
  art with a strong silhouette at 36 px. Pure black void, no glow or frame.
- Wall surface. Orthographic front view of uneven vertical pillars of rough
  faceted glacial ice. Frost across the top quarter, deep navy shadows below,
  sparse sharp white fractures. Hand-painted horizontally repeating material
  with broad brush planes. Fill all four edges. No scenery, text or grid.

## Playwright reproduction

Use a disposable local API and visualizer. In the QA process only, populate
the demo GameSession from encounter() in tests/test_c5_wall_of_ice.py.
This levels a Wizard to 11 through real spell selections, enters the grain
store with seed 0, and uses FixedRandom(1) for the saves. At 1280 × 720,
open Spells → L6 → Wall of Ice. Select (4, 4), confirm the area, choose
east–west and push the dog north. Inspect the log, slot and concentration,
then rotate E three times. For the next-turn view, use the same encounter,
drain the same cast with ew and north, call start_turn for the Wizard and
use FixedRandom(16). Open Abilities → Attack ice, choose (2, 4), confirm
and use Fire Bolt on the ground section. Inspect the two frost markers
and restored sight through the gap.
