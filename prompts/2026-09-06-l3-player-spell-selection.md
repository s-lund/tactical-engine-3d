# Character level 3 and player spell selection

Use ability-creation to implement spells, actions, abilities, and required art
for character level 3 across all nine playable class kits. Track the skill's
effectiveness and recommend improvements.

Confirmed by the user:
- Character level 3, not spell level 3.
- Fighter, Wizard, Cleric, Rogue, Bard, Sorcerer, Paladin, Druid, Ranger.
- Saved characters use player-selected spell lists under the pinned class rules.
- Keep full spell catalogs available in demos for testing.
- Wizard learning from scrolls is future work in PLAN.md.

Canonical mechanics: rules/README.md pins rules/SRD_CC_v5.2.pdf. Read Classes,
the nine subclass entries, and each affected Spell Description before resolving.
Do not infer completion from an AbilityDef or an icon: some existing entries
are explicitly disabled.

User accepted the suggestions: creator/level-up/rest choice flow, optional
Reaction pause with Use/Skip, and editable recommended defaults for subclass
choices and healing allocation. Do not ask these questions again.

Implemented in this pass: player spell selection at creation, sequential level
gains, and eligible rests; persistent spellbooks/preparation and backend access
validation; skill workflow improvements. The Reaction runtime, subclass choices,
healing allocation, and complete nine-class level-3 resolver/art batch remain
separate unfinished work. Scroll transcription remains explicitly deferred.

Preserve existing working-tree changes. This prompt log does not claim completion.
