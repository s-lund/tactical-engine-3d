# Prompt log: Playing on a Grid + Wood Elf Rogue

## Implementation prompt (core)

Add Elf as a race and Rogue as a class (SRD 5.2 only). Add assets for an elven rogue fighting with two daggers. Implement the next unchecked PLAN.md item (Playing on a Grid: diagonal cost 1; Difficult Terrain 2; ally pass-through / cannot end stacked). Document in learnings/prompts/PLAN. Do not git commit unless asked.

Defaults used without blocking:

- 4th sandbox hero (do not replace fighter/mage/cleric)
- Dual daggers visual-only unless TWF was the PLAN item (it was not)
- HUD: existing Selected name → `Elf Rogue`
- Formation: fighter → mage → cleric on the inward rank; rogue centered on the next rank
- Kind: `elf_rogue`

## Asset identity (South, kept stable)

Isolated full-body sprite, pure `#000000` void, elevated isometric ~40° down, grimdark PBR, muted charcoal / mud / dull steel. Lean female wood elf rogue, pointed ears, dark ash-brown short braid, weathered dark-brown leather jerkin and bracers, two short dull-steel daggers (one in each hand). Neutral planted idle. Combat: attack = both daggers committed; defend = crossed-dagger guard; hit = standing recoil.

Facing addenda: SW/W/NW nose left; SE/E/NE nose right; N back of head. Stitch with `build_sheet.py`; pixel-check `check_sheet.py`; map-check `screenshot_map.py` (never cursor-ide-browser).
