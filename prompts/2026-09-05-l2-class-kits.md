# Level 2 class kits prompt

- Implement the attached plan “Level 2 abilities, spells, styles” (do not edit the plan file).
- Canonical: Classes + Spell Descriptions + Fighting Style Feats in `rules/SRD_CC_v5.2.pdf`. Pipeline: ability-creation then asset-creation. Visual checks: visualizer-playwright.
- Locks: nine combat kits only; L1 sandbox bars unchanged; Hollowbeck / `?check=` get L2; Wild Shape Wolf only; Hide stays disabled; OA auto-resolve (no mid-path dialog); teleport/forced move do not provoke.
- PDF slot fact: nobody has 2nd-level slots at class 2. Full casters get 2× L2 slots at level 3. L2 spells sit on the bar at class 2 with `Need a 2nd-level slot`.
- Primitives: OA + Disengage, `spell_slots_2`, Undead type, Light extra attack, Frightened / Incapacitated / Paralyzed as needed.
- Art: HUD icon per new id; wolf combatant idle/attack/defend/hit/downed + 3:4 portrait (`kind: wild_shape_wolf`); Misty Step blink; rays reuse fire_bolt/mage_bolt; Spiritual Weapon persist billboard; Channel spark column.
- Tests: pytest for OA / Disengage / Misty Step / Channel / Font / Smite / Wild Shape / styles / catalog ids. Playwright HUD for L2 cleric Channel Divinity, L2 wizard greyed L2 spells then L3 Misty Step, wolf on the map, OA playback.
