# Accepted scope and reproducible asset prompts

User: create everything needed for character level four; cover the nine existing
classes plus Barbarian; include earlier-level prerequisites; support existing
characters. Story spells use authored requests and outcomes at supported locations.

Barbarian identity: muscular middle-aged human man, tied-back dark hair and short
beard, worn brown unarmored leather clothing with gray fur mantle, bare arms,
two-handed greataxe. Grimdark PBR, elevated 40-degree isometric camera, full body
and both boots visible, pure black void without floor, shadow, text or effects.

Directions: S, SW, W, NW, N, NE, E, SE. Each pose references the matching idle
direction and preserves facing/identity. Attack: compact forceful axe swing;
defend: two-handed guard; hit: recoil without blood. Keep weapon above boot level.
Portrait: same identity in a painted 3:4 head-and-shoulders CRPG bust.
Rage icon: crimson-aura clenched fist. Extend Rage: fist within amber flame arc.

Build using `.cursor/skills/asset-creation/scripts/build_sheet.py` for each pose,
inspect contact sheets, synchronize with `scripts/sync_assets.py --write`, then
run `scripts/qa.py --serve --case barbarian-level-four` on isolated ports and use
Playwright for four camera yaws, each combat pose and Rage activation.
