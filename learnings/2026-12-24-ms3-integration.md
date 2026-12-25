# MS-3 integrated check (TKT-132)

## Coverage

`engine-backend/tests/test_milestone_coverage.py` reads `rules/SRD_CC_v5.2.pdf` again
(Classes → Spell Lists, Spell Descriptions, Feats) and compares it with the project's
lists. Earlier low-level counts compared the project with itself.

- 286 spells of levels 0 to 6: 27, 57, 57, 42, 34, 38, 31. None missing, none extra.
  The older "139 of levels 0 to 2" leaves out two that only Paladins and Rangers get.
- Ten feats below level 19: 4 Origin, 2 General, 4 Fighting Style. The seven Epic Boon
  feats need level 19 and stay out of scope.

## Findings

- **The PDF contradicts itself twice.** Phantasmal Force (p. 151) is in no class table;
  the game uses the classes in its description. Mind Spike (p. 149) names Sorcerer, but
  the Sorcerer table (p. 69) leaves it out; the game follows the table. The test pins
  both, so a change of ruling has to be deliberate.
- **Records had drifted.** `CAPABILITIES.md`, the rules mapping and `PLAN.md` still said
  50 or 54 spells at levels 4 to 6. The generator now counts the catalog.
- **"Combat upcasting stays open" was out of date.** The combat screen has a slot picker.
- The first resume in a new backend loads every adventure package. On a fully loaded
  machine that took more than 30 seconds, so the browser script waits up to 3 minutes.

## Browser check

`scripts/qa_ms3_integrated.py` plays one expedition with the keyboard alone: switch
autosaving on, heal with a level 2 slot, aim and cancel, cast with a level 2 slot, lose
the backend process, resume, play on, lose it again, rewind. It compares Hit Points,
slots, clock, focus and the whole public state. Evidence: `docs/visual/ms3-integrated/`.

- **A green coverage gate is not full coverage.** It proves each level 4–6 spell works
  somewhere. It does not notice that Blackmarsh districts accept only 8 of 52 exploration
  spells, that two spells borrow icons, or that combat refuses two Actions. The first
  submission called coverage complete because an audit comment, added to the ticket while
  the work was under way, was not read. Reread the ticket's comments before submitting.

## Limits

- Three level 4–6 spell limits are open: `TKT-145`, `TKT-146`, `TKT-147`
  ([details](../docs/c5-l4-l6-spell-matrix.md#remaining-limitations)).

- Ada is wounded by the setup, not by play. The heal reached her maximum, so the browser
  check proves the slot and the cap; `test_bm18_exploration_healing.py` proves the dice.
- The integrated journey uses a district fight. The regional one is in
  `docs/visual/live-restart/`.
- Verification ran on Windows only; hosted CI was not run.
