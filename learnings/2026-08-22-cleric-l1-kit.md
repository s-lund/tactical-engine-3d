# Level 1 Cleric kit — primitives that actually shipped

Contract: `learnings/2026-08-22-cleric-l1-kit-contract.md`. Canonical PDF: `rules/SRD_CC_v5.2.pdf`.

## What landed

- Spell slots: L1 Cleric and L1 Wizard have 2 first-level slots. Remnant is `CombatActionView.detail`.
- Saves: Sacred Flame is DEX vs DC `8+PB+WIS` (sandbox 13). Never vs AC. Cover +2 is still not faked.
- Concentration: Bless (10 rounds), Guidance (10, unused), Shield of Faith (100). Tick at the start of the caster’s side. A new Concentration spell drops the previous.
- Bonus Action: Shield of Faith spends `bonus_available`. Action spells still need Action.
- Heal cap: Cure Wounds `min(rolled, hp_max - hp)`. Full HP refuses before spend.
- Guiding Bolt Advantage: `guiding_bolt_advantage_sides = 2`, decrement on player End Turn; any attacker against that target.
- Fire Bolt regroup: mage Attack group is empty; `group: "spell"` / `type: "cast"`. Shaman Starry Wisp stays on the AI attack resolver.
- REST: `arm` (targeting, cancel = no spend) and `cast`. Bless toggle then `confirm: true`.
- HUD: Spells / Abilities with dedicated icons. Persist gold (Bless) / silver (Shield of Faith) rims from unit `conditions`.

## Bugs hit while wiring

- Mage Fire Bolt used to populate `attackable_unit_ids` on select. After regroup, lists fill only when that ability is armed. Tests that expected empty LOS lists had to Arm Fire Bolt; `_arm` must not refuse when there are zero legal targets (that is a cast-time no-op, not an arm-time one).
- Guiding Bolt is a ranged spell attack: parking the goblin adjacent to the cleric applied Disadvantage and turned a scripted hit into a miss.
- Buff casts enqueue combat playback. Follow-up casts in the same test must `settle_combat` or `_require_no_pending` raises.
- Cure Wounds demo originally parked the cleric onto the mage’s tile, so the injured fighter was two squares away (Touch fails). Park the fighter adjacent after leaving the mage’s cell.

## Still not this kit

Initiative, Cover math, death saves, Life Domain, Channel Divinity, Magic Initiate, Second Wind, area playback (Fog Cloud).
