# Level 5 spell closeout (TKT-115)

All 38 level 5 spells were compared with the class lists printed in Spell
Descriptions (`rules/SRD_CC_v5.2.pdf`), chosen in a real level-up, cast from that
selection, and reloaded. The class table had no differences. As at level 4, rows
marked implemented still hid paths that were wrong or unreachable.

## Root causes

- **Geas was a combat action.** Its casting time is 1 minute (p. 135). It is now
  refused in combat and cast in exploration on a person present or on a creature
  of an encounter the party has not started. The command comes from a fixed menu.
  The effect travels into the fight, and attacking the caster's side costs 5d10
  Psychic damage once a day. Remove Curse did not recognise Geas; it does now.
- **Contact Other Plane had no risk.** It gave fixed flavour text. It now offers
  patron, paid and Ritual modes, rolls the DC 15 save, applies 6d6 Psychic damage
  and Incapacitated until a Long Rest or Greater Restoration, and answers from
  adventure data (p. 119).
- **Winning with an Arcane Hand crashed the fight.** The victory code removed the
  hand from the roster while iterating over it.
- **Choices were made for the player.** Conjure Elemental was always Fire (p. 118),
  and Arcane Hand always interposed, because placing it on a tile names no
  creature (p. 110). Both now ask, and Skip spends nothing. Both also left their
  targeting strip open after the cast. Only a screenshot showed that.
- **Target lists were too wide or too narrow.** Dominate Person offered creatures
  that are not Humanoids, Modify Memory offered its own caster, and Hold Monster's
  picker ignored higher slots (p. 141).
- **Raise Dead, Legend Lore, Hallow and Passwall skipped the clock.** They added
  rounds directly, so running effects did not age. They now use
  `WorldSession._elapse`.
- **Internal ids reached the player** in Hallow, Passwall and Scrying text. Modify
  Memory spent a slot on a successful save without saying so.

## What to keep

`tests/test_spell_closeout_l5.py` walks each exploration menu and rejects internal
ids in any label or log line, and checks that no spell stays armed after a cast.
TKT-116 can reuse both checks.

## Recorded limits

- Geas and Contact Other Plane use fixed menus, as decided in
  `docs/c5-l4-l6-spell-adaptations.md` (A2). No command is suicidal, so the
  spell's early-end clause cannot arise.
- The Geas penalty follows attacks and targeted hostile casts. No enemy with an
  area ability can currently be commanded.
- Heroes' Feast (level 6) still adds rounds directly. TKT-116 owns it.
- Paladins and Rangers gain level 5 slots at class level 17, above the supported
  cap of 12.
