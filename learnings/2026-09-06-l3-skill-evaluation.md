# Level-3 ability-creation evaluation

Status: spell-access foundation and skill improvements implemented and checked.
The complete nine-class ability/resolver/art batch remains unfinished.

## Evidence gathered

Read the skill and reference checklist. Re-extracted the class sections directly
from rules/SRD_CC_v5.2.pdf using tmp/dump_srd_sections.py. The source pin remains
unchanged. The runtime is ahead of the skill's capability snapshot: slots, saves,
Bonus Actions, Opportunity Attack reactions, timed effects, character persistence,
and rest resource ownership already exist.

Initial findings: CharacterDraft had cantrips/prepared, but CharacterCreator had
no spell step. CharacterRecord stored flattened granted_abilities rather than a
separate spellbook and prepared selection. Validation permitted direct grants,
cross-class picks and duplicates. Leveling granted the whole L2 catalog.
The new spell-access module and creator/rest/level-up controls address those
access problems separately from implementing subclass combat effects.

## Level-3 rules inventory

All entries cite Classes, the named class/subclass, in rules/SRD_CC_v5.2.pdf.
This is an inventory, not a completed ability contract.

| Class | Required level-3 additions |
| --- | --- |
| Fighter / Champion | Improved Critical; Remarkable Athlete, including optional movement after a critical hit |
| Rogue / Thief | Steady Aim; 2d6 Sneak Attack; Fast Hands; Second-Story Work |
| Wizard / Evoker | Evocation Savant spellbook choices; Potent Cantrip; spellbook/preparation progression |
| Cleric / Life Domain | Disciple of Life; domain spells; Preserve Life with player allocation |
| Bard / College of Lore | Three bonus skill proficiencies; optional Cutting Words Reaction |
| Sorcerer / Draconic Sorcery | Draconic Resilience; Draconic Spells; resource progression |
| Paladin / Oath of Devotion | Channel Divinity/Divine Sense; oath spells; Sacred Weapon attack integration |
| Druid / Circle of the Land | Land choice and land spells; Land's Aid area damage plus chosen healing |
| Ranger / Hunter | Hunter's Lore; player choice of Colossus Slayer or Horde Breaker |

## What the skill does well

- The pinned PDF catches level/version errors: Evoker gains Potent Cantrip at
  level 3; Sculpt Spells is level 6 in this source.
- Separating resolution, targeting, and art prevents calling disabled catalog
  entries implemented spells.
- Backend ownership, cancellation without spending, and screenshot inspection
  provide useful acceptance constraints.

## Improvement suggestions

1. Replace the static live/not-live inventory with a dated code audit and links
   to maintained tests. The current snapshot encourages duplicate primitives.
2. Add a batch entry point: establish character versus spell level, classes,
   selection policy, dependencies, and a per-ability completion matrix first.
3. Make spell access a contract section: class membership, cantrips, spellbook,
   preparation limits, always-prepared grants, replacement timing, progression,
   demos, legacy characters, and checkpoints. A flat granted list is insufficient.
4. Cover passive features and optional Reactions. Not every ability belongs on
   a cast button or needs active VFX; passive effects need observable trigger
   evidence and appropriate character-sheet presentation.
5. Replace the blocking stdin grill tool with a structured question interface.
   This session has no tactical_skills server; chat is the documented fallback.
6. Reconcile .agents and .cursor skill paths and document the maintained source.
7. Update verification for disposable data and isolated API/UI ports; never
   reset the player's live session for an ability demonstration.

## Implemented skill changes and observed results

All seven revisions above are now incorporated in the canonical
`.cursor/skills/ability-creation/` instructions and the `.agents` mirror.
`batch-and-access.md` holds the shared access, passive, Reaction, and allocation
contracts; `reference.md` routes capability questions to current code and tests.
Reaction guidance is an authoring contract, not a shipped Reaction UI.

The access contract exposed two bugs during implementation: flattening grants
could restore the demo catalog to saved heroes, and processing a jump from
level 1 directly to 3 could allow earlier book additions to become level-2
spells retroactively. Explicit selection state and sequential pending levels
fix these; maintained regression tests cover both. Rest preparation never
teaches book spells or refunds slots. A native modal keeps keyboard focus inside
the chooser, and Escape closes it without submitting changes.

Verification: 362 backend tests passed before the final sequential-choice
refinement; the 19 spell-access tests passed after it. Full TypeScript and
targeted changed-file ESLint passed. Isolated Playwright exercised a browser-
created Wizard, custom creator picks, level 2 then 3, custom Misty Step and
Scorching Ray book additions, rest-only preparation, locked book choices at
rest, Escape cancellation, and persisted Scorching Ray preparation. Inspected
screenshots: `tmp/visual-checks/l3-spell-creator.png`,
`l3-level-choices.png`, and `l3-spell-rest-final.png` (scratch evidence).
Fixture: disposable Drowned Mill session, 1400×900 viewport, exploration HUD;
ports 3043/8043 and 3045/8045. No live player session was reset.

Still unverified: how the revised art and optional-Reaction sections perform
when authoring the outstanding level-3 mechanics. Do not infer resolver/art
completion from the improved workflow or selectable disabled spell entries.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
