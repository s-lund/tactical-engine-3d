# C1 Art-Free Closure: Magic Initiate, Wizard L1–L4, Barbarian L1–L4, Live Weapons/Mastery

Date: 2026-11-25 – 2026-11-26  
Rules source: `rules/SRD_CC_v5.2.pdf` (Feats → Magic Initiate p.87; Classes → Wizard / Evoker pp.77–82; Classes → Barbarian / Path of the Berserker pp.28–30; Equipment → Weapons p.91).

## User-Approved Grill Decisions (25 November 2026)

1. **Spell overlap:** Forbid choosing a Magic Initiate spell already known or prepared by the character's class (or by another Magic Initiate grant), and vice-versa when selecting class spells.
2. **Free-cast vs spell-slot priority:** Spend the 1/Long Rest Magic Initiate free cast first at level 1 (matching Hunter's Mark and Divine Smite), while explicitly choosing a level 2+ slot spends that higher slot and preserves the free cast.
3. **Legacy Acolyte/Sage saves & Spell Change:** Existing Acolyte/Sage saves lacking choices receive a nonblocking pending choice in Character Choices review (never mutating spells or refunding spent resources silently), and gaining a level offers an optional Spell Change choice inside the Level-Up panel (unchecked by default).

## Player-Facing Copy Review

Writer and editorial reviewer: Antigravity primary agent (same-agent review; no independent reviewer claimed). New player-facing labels, tooltips, advancement summaries, and refusal messages live in currently non-catalog Python/UI consumers (`srd/magic_initiate.py`, `srd/abilities.py`, `adventure/advancement.py`, `CharacterCreator.tsx`, `CharacterSummary.tsx`, `LevelUpPanel.tsx`, `SpellPicker.tsx`):

- Concise, direct rules-grounded wording with no D&D/Wizards trademarks and no implied unsupported mechanics.
- Accurate pluralization polished during visual review (`"1 use left"` vs `"2 uses left"` for Rage).
- Clear refusal reasons (`"Free Magic Initiate cast used (recharges on Long Rest)."`, `"Magic Initiate spells cannot duplicate spells already known or prepared by this character."`, `"Magic Initiate can only be taken again with a different spell list."`).

## Verification Summary

- Unit/API tests: `test_c1_magic_initiate.py`, `test_c1_wizard.py`, `test_c1_barbarian.py`, plus full existing C1/persistence/spell suites.
- Frontend checks: `npx tsc --noEmit` and `npm run lint` (0 errors, 0 warnings).
- Live Playwright playtest (`scratch/playtest_c1_artfree.py`, isolated ports `3046`/`8046`, `1440×900`, 0 console/network errors): created Sage Fighter Tamsin with Magic Initiate (Wizard, Charisma) via Creator UI, verified combat Spells panel (`1 free (Long Rest)`) and free cast spend, activated Barbarian Rage on Bram, leveled Tamsin L3→L4 with repeatable Magic Initiate (Druid) while Wizard was excluded, and leveled Criminal Wizard Lyra L2→L3 Evoker. All 6 PNG screenshots were personally inspected.
- Full root `scripts/verify.py` and exact-commit hosted GitHub Actions `Verify` run reported in commit handoff.
