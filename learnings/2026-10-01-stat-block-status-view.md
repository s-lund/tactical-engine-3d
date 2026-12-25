# A Ghoul's Claw crashed the combat view

Date: 1 October 2026 (found in BM20, latent since BM12).

## Symptom

A real seeded castellan fight in the level-two development fixture raised
`KeyError: 'block_claw'` from `srd/effects.py` `collect_unit_effects` while the
engine built the next combat view. Any hero who failed the Ghoul's Claw save
(Monsters → Ghoul, `rules/SRD_CC_v5.2.pdf`) would have done the same in play.

## Root cause

`game_monsters._block_on_hit` records the Paralyzed rider as a status source
named `block_<attack id>` through `_add_status`. Status sources were otherwise
always spells, so `collect_unit_effects` looked every source up in the spell
catalog (`ABILITIES[spell]`). The BM12 seeded pens fight passed because no hero
failed a Claw save in that seed, and BM15 journeys happened not to either.

## Fix

`collect_unit_effects` shows a `block_*` source as its condition (for example
"Paralyzed") with the attack name and "until the end of this creature's next
turn", without a catalog lookup. The status lifetime itself was already correct.

## Lesson

A new kind of status source needs every reader of `status_sources` checked, not
only the code that applies and ends it. Real seeded fights should include a
seed in which each rider actually lands.
