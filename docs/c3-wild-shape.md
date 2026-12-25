# C3 Druid Wild Shape through level four

| Contract | Resolution | Source |
|---|---|---|
| Identity and access | `wild_shape` and `wild_shape_end` are Druid class features gained at level 2. Wolf (CR 1/4) and Rat (CR 0) are eligible then. Black Bear (CR 1/2) becomes eligible at level 4. All three are nonflying. | PDF, Classes → Druid → Level 2: Wild Shape (pp. 42–43) and Animals → Black Bear, Rat, Wolf, `rules/SRD_CC_v5.2.pdf` |
| Known forms | The SRD limits are four at level 2 and six at level 4, with one replacement per Long Rest. The commissioned roster has fewer forms than either limit. New progression learns the eligible forms, so there is no replacement to offer. Wolf-only saves can learn the other eligible forms through Progression. | PDF for limits, user for the three-form catalog, existing advancement workflow for old saves |
| Economy | Spend a Bonus Action and one Wild Shape use on a confirmed form. Leave early with a Bonus Action. Two uses through L4, one recovered on a Short Rest, all on a Long Rest. Spell slots, rituals, components and new Concentration are inapplicable. | PDF |
| Targeting and cancel | Self only. The form chooser offers eligible known forms; Skip spends nothing. Range, radius, line of sight, friendly fire, cover, terrain effects and targeting overlays are inapplicable. | PDF and existing decision UI |
| Duration | Half Druid level in hours using the existing shared duration clock; ends on new Wild Shape, Incapacitated or death. | PDF |
| Statistics | Replace Strength, Dexterity, Constitution, Armor Class, movement, size, senses and actions. Retain HP, Hit Point Dice, creature type, mental scores, proficiencies, languages, class features, feats and existing Concentration. Gain Temporary HP equal to Druid level following the normal non-stacking rule. Beast skill bonuses serve as floors. | PDF |
| Form attacks | Rat: flat 1 Piercing Bite and Agile. Wolf: 1d6+2 Piercing Bite, Pack Tactics, and Prone on a hit against Medium or smaller. Black Bear: 1d6+2 Slashing Rend and two Rends for Multiattack. Individual attacks use the normal attack roll, critical hit and damage rules. The transformation itself uses no attack roll, save, healing or resistance check. | PDF |
| Interactions | A downed or Incapacitated Druid cannot transform. Equipment merges with the form. Activation is a player combat action, with the shared clock retaining the form in exploration. Existing Moonbeam restrictions apply. All three forms occupy one grid cell. | PDF for incapacity and Moonbeam; existing equipment and combat scope |
| Presentation | Reuse the Wild Shape/Leave Wild Shape icons and self playback. No projectile, area effect or persistent aura. Rat and Black Bear each require eight directions for idle, attack, defend and hit, and a 3:4 HUD portrait. | Existing presentation workflow and user |

SRD attribution and license are in [NOTICE](../NOTICE).

## Verification

- The focused backend run passed 67 tests covering existing Druid features, selection and cancellation, the three form attacks, movement traits, recovery, advancement, and save/reload into another adventure.
- The eight new sheets passed the binary-alpha and foot-placement checks. Rat and Black Bear have idle, attack, defend, and hit art. Incapacitation reverts to the Druid, which uses its usual downed art.
- On the isolated `?check=wild_shape_roster` map, Playwright checked Skip and both new form choices against the game response. Both transformed portraits, four idle camera yaws per form, and each combat pose were inspected beside the Mage. The chooser also rendered at 1366 × 768 and 3440 × 1440.
