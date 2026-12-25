# Word of Recall · TKT-113

## Contract recorded before implementation

- **PDF** Spell Descriptions → Word of Recall, rules/SRD_CC_v5.2.pdf p. 175.
  Cleric prepared spell, level 6 Conjuration, Action, V, instantaneous, no
  Concentration or ritual. Spend one slot per committed cast, including a
  return without a sanctuary. No separate rest uses or upcast benefit.
- **PDF** Designate the current spot or return to the last designation.
  Include the caster and up to five willing creatures within 5 feet (one
  square from any occupied cell). Use nearest open spaces. No sight
  requirement stated. No area, attack, save, DC, crit, cover adjustment,
  damage, healing, temporary HP, immunity, condition, forced movement or
  terrain change. Existing Concentration continues. No overlapping effect.
- **User** A1 in docs/c5-l4-l6-spell-adaptations.md and session confirmation.
  Active companions travel together and count as willing and nearby in
  exploration. Cross-location travel requires the entire party to qualify.
  Use individual choices on the grid. Never award victory for leaving.
- **Common sense** Backend self action and choice list for adjacent conscious
  player allies. Exclude hostiles, scenery and downed units. No enemy AI.
  Cancel spends nothing. Use the expedition entry point at abstract locations.
  Store the anchor per caster. Present immediate relocation and log feedback,
  with no projectile or persistent effect. New HUD key and ID `word_of_recall`.
  Keep labels short and distinguish replacing the sanctuary from returning
  without one. Explain blocked travel before spending.

## Integration and copy review

The arrival path must confirm deployment after placing the party. Clearing the
deployment flag alone bypasses the initiative roll. The live-encounter regression
test checks both. An escape uses combat cleanup without salvage or victory effects.
The sanctuary stays in the caster's durable spell modifiers. Abstract locations
use (4, 4) as the expedition's arrival spot, while combat uses the designated cell.

Same-agent editorial review (GPT-6) checked the prepared spell description,
choice prompts, resource errors and results against the PDF and the approved
party rule. The current Python action and log consumers use inline labels.
Revised solo return text to omit the empty companion count. Inspected designation
and return in the HUD at 1280×720 and the returned unit at four camera yaws.
