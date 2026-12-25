# Human female Cleric art

Request: create a full human female Cleric set with chain armor, flail, and
shield. The set includes idle, attack, defend, hit, and downed views, and a
384×512 party portrait. The asset kind is `human_female_cleric`.

## ImageGen prompts

- **Idle South.** Adult human woman, tied-back chestnut braid, freckles, weathered
  iron ring-mail hauberk over charcoal padding, pale linen stole and small bronze
  sun clasp. Short wooden-handled flail with one linked chain and round iron ball
  in her anatomical right hand. Round wood and iron shield on her left arm.
  Neutral planted boots, orthographic camera elevated about 40 degrees, full body
  centered on pure black without a floor or cast shadow. The crown, shoulder,
  belt, and sole were approximately 3%, 18%, 44%, and 96% down the South source.
- **Turnaround.** Orbit this identity through S, SW, W, NW, N, NE, E, and SE.
  West points left, east points right, and the rear faces away. Keep the same
  hand ownership and allow gear to be hidden by the body. The separate front
  diagonals guided the side and rear idle views. Split the turnarounds into
  per-direction source PNGs before stitching.
- **Attack, defend, and hit.** Use the idle identity and one South pose reference
  per action. Attack is a compact flail strike with the chain taut and boots
  under the hips. Defend raises the shield over the sternum with the flail low.
  Hit arches the shoulders back with knees flexed and both weapons retained.
- **Downed.** Rotate the same supine body on an implied ground plane. The face and
  chest point upward, the crown points in the named direction, and the shield
  and flail lie beside the appropriate hands. Work against pure black.
- **Portrait.** Paint the same face and chest armor in a vertical 3:4 bust
  against a subdued blue-charcoal backdrop. Keep the stole and clasp visible.

Generated with the built-in ImageGen tool. The source renders and packed frames
are kept alongside the sheets under `assets/sprites/characters/player/human_female_cleric/`.
