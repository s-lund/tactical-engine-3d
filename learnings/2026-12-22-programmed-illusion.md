# Programmed Illusion · TKT-109

PDF — Spell Descriptions, Programmed Illusion and Dispel Magic, rules/SRD_CC_v5.2.pdf. Bard/Wizard level 6 Illusion, Action, 120 ft, V/S and reusable 25 GP jade dust. Until dispelled, no concentration, attack, save, damage, scaling or projectile. Investigation against the original spell DC or interaction reveals the image individually.

Common-sense — Prepare dust in exploration. Set a five-foot performance at the party position or caster's combat tile. Choose a signal and script via the exploration menu. In battle the default is a sentinel triggered by footsteps within 30 feet. Use a one-minute script and ten-minute dormancy on absolute rounds. Each caster can program one performance per location. Test phase boundaries, contact, Study, material rejection, combat, reload and dispelling.

## QA rework

- Dispel Magic only searched status sources, conditions, Concentration and areas. The image lives in `spell_modifiers`, so a combat casting on the owner spent the slot and left it running. Combat now offers "Dispel the image" within 120 feet of it, with the slot choice and the same check as exploration (level 6 ends it, otherwise DC 16). Aiming Dispel Magic at the owner first asks which magic is meant. Both can be cancelled free of charge.
- While the image plays, each creature that can see it and has not seen through it gets "Study the image". This costs an Action and is an Investigation check against the spell save DC. Nothing is offered while the image is hidden or dormant.
- These controls depend on the scene, so they come from `_available_ability_ids` and not from the acting unit's record.
- `has_los` is false from a tile to itself. A creature standing in the image needs its own case.
