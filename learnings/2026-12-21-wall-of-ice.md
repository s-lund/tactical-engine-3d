# TKT-111 · Wall of Ice

## Contract before implementation

- **PDF** Spell Descriptions → Wall of Ice, rules/SRD_CC_v5.2.pdf pp. 172–173.
  Wizard prepared level 6 Evocation. Action, one level 6 slot, Concentration
  up to 100 rounds. V, S, M (quartz), no ritual or separate rest charge.
  Solid surface within 120 feet (24 squares), no explicit sight requirement.
  One foot thick, ten contiguous ten-foot square panels or a dome or globe
  of radius up to ten feet. Each intersected creature (including allies and
  caster) is pushed to a chosen side and saves Dexterity for half of 10d6
  Cold. AC 12 and 30 HP per ten feet, immune to Cold, Poison and Psychic,
  vulnerable to Fire. At zero HP leave frigid air, first passage per turn
  saves Constitution for half of 5d6 Cold. Higher slots add 2d6 and 1d6
  respectively (current cap 6). Use spell DC (8 + proficiency + casting
  modifier), normal resistances and concentration checks. No attack,
  critical, ranged penalty, healing, temporary HP, condition, tag, or
  cover modifier on the saves.
- **User** Use 5 or 10 foot rings on the ground plane for both round forms.
  Straight cardinal panels may stack on short maps. Offer a separate side
  choice for each intersecting creature. Offer section attacks with equipped
  weapons and object spells such as Fire Bolt.
- **Common-sense** Combat grid only. Check full footprints once, including
  downed creatures still present. Reject scenery, voids, overlapping solid
  barriers and impossible pushes before spend. Empty legal walls can block
  travel. Other areas coexist. Replace concentration only on legal cast.
  No AI casting. Backend previews and choices, Skip cancels. Spell group,
  wall_of_ice ID and dedicated icon. Reuse attack pose and area impact,
  persistent world-space ice and breach markers, no projectile on creation.
  Keep dynamic prompts concise, identify creature and destination or section
  HP before committing. No adventure prose.

## Resolution and review

- **PDF** Playing the Game → Cover, Spell Descriptions → Fire Bolt and
  Wall of Ice, rules/SRD_CC_v5.2.pdf. Intact ground sections participate in
  the existing grid cover calculation. The attack menu lists the equipped
  weapon and Fire Bolt when legal. Each section owns 30 HP and an elevation.
  Upper sections are selectable at range. Their loss leaves ground travel
  and cover unchanged. The grid depicts the ground plane only.
- **Common-sense** A suspended texture load briefly blanked the WebGL scene
  during development. A local Suspense boundary keeps the shared map mounted.
  Checked the painted face and crest at four yaws, then the open passage.
  The adventure fixture permits saving after combat only. Check the prepared
  spell and slot then, and check the ongoing effect in combat.
- **Writing and review** Same-agent writing and continuity pass by
  gpt-6.3-astra. Dynamic combat controls use the existing Python consumer.
  Replaced a misleading free-action label with Action, named the target and
  direction in displacement choices, and added heights and HP to distinguish
  attacks. Read the choices and combat log at 1280 × 720. No catalog dialogue.
- **Verification finding** The level 5 Blackmarsh Bard journey reproduced a
  Cutting Words failure outside the spell tests. Its test driver settled a
  private rewound walk before answering the suspended roll. Read playback
  and decisions from GameState, which already hides the interrupted walk.
  No change to combat resolution or the journey assertions.
