# C3 Wild Shape production notes

The user commissioned Wolf, Rat, and Bear. Use SRD 5.2 Black Bear for Bear and retain the existing Wolf art. Use the combat HUD to choose among learned forms. Give legacy Druids a Progression choice for missing forms.

## Art prompts

- **Rat** — A Norway rat with gray-brown fur, pale pink paws and ears, a close-curled bare tail, and black eyes.
- **Black Bear** — An American black bear with charcoal fur, rounded ears, a tawny muzzle, and sturdy forequarters.
- **Directional sheets** — Begin with the South identity render. Orbit it through S, SW, W, NW, N, NE, E and SE from about 40 degrees above the horizontal. Render full bodies on a pure black background with generous margins and no floor, text, equipment or ground shadows.
- **Held poses** — Rat commits an open bite and Black Bear commits a claw swipe. For defend, plant the paws and tuck the chin. For hit, snap the head upward in an upright recoil. Use the idle turntable for orientation and the South plate for the held pose.
- **Portraits** — Head and shoulders from the South identity, painted in a restrained low-fantasy style against a charcoal earth-toned background. Crop to 384 × 512.

The west-facing Black Bear attack profile was mirrored for east. The defend profiles use a regenerated side view and its mirror. The compact braced pose fits a 132 px height. Highlights and black levels follow the shared stitcher.

## Player-facing text review

Codex wrote and separately reviewed the existing Python UI strings for the known-form chooser, Progression, form effects, and Rend and Bite descriptions. The chooser says when the use and Bonus Action are spent. Progression names only forms available at each level, and the status line applies to all three forms. These Python strings use the existing HUD consumer.
