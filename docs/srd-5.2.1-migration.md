# SRD 5.2 → SRD 5.2.1 Migration Audit

**Date:** 2027-01-02  
**Old canonical PDF:** `rules/SRD_CC_v5.2.pdf` (361 pages; removed after migration audit sign-off)  
**New canonical PDF:** `rules/SRD_CC_v5.2.1.pdf` (364 pages)

## 1. Automated Full-PDF Diff Summary

### Pages 5–208 (Playing the Game, Classes, Origins, Feats, Equipment, Spells, Rules Glossary, Gameplay Toolbox, Magic Items Intro)
- **Zero mechanical errata or rule changes.**
- Every section stays on its exact page number (`Classes` p. 28, `Character Origins` p. 83, `Feats` p. 87, `Equipment` p. 89, `Spells` p. 104, `Rules Glossary` p. 176, `Gameplay Toolbox` p. 192, `Magic Items` p. 204, `Magic Items A–Z` starts p. 209).
- Only 1 typography-only diff found on p. 24 (`Bonus Feats at LeveL 20` → `Bonus FEats at lEvEl 20`).
- **Impact on shipped engine abilities & 486 backend test suites:** None. All existing combat, progression, feat, and L0–L9 spell math remains 100% compliant.

### Pages 209–253 (Magic Items A–Z)
- Expanded by **+3 pages** (`pp. 209–250` → `pp. 209–253`).
- **15 newly added magic items** (zero removed or renamed):
  1. *Bead of Nourishment* (Wondrous Item, Common)
  2. *Cloak of Invisibility* (Wondrous Item, Legendary, Attunement)
  3. *Elixir of Health* (Potion, Rare)
  4. *Energy Bow* (Weapon — Longbow or Shortbow, Very Rare, Attunement)
  5. *Gloves of Thievery* (Wondrous Item, Uncommon)
  6. *Hat of Many Spells* (Wondrous Item, Very Rare, Attunement by a Wizard)
  7. *Potion of Invulnerability* (Potion, Rare)
  8. *Potion of Longevity* (Potion, Very Rare)
  9. *Potion of Vitality* (Potion, Very Rare)
  10. *Quarterstaff of the Acrobat* (Weapon — Quarterstaff, Very Rare, Attunement)
  11. *Rod of Resurrection* (Rod, Legendary, Attunement)
  12. *Sending Stones* (Wondrous Item, Uncommon)
  13. *Sentinel Shield* (Armor — Shield, Uncommon)
  14. *Shield of the Cavalier* (Armor — Shield, Very Rare, Attunement)
  15. *Thunderous Greatclub* (Weapon — Greatclub, Very Rare, Attunement)

### Pages 254–364 (Monsters & Animals)
- Shifted by **+3 pages** due to Magic Items A–Z expansion (`Monsters` p. 251 → p. 254, `Monsters A–Z` p. 255 → p. 258, `Animals` p. 341 → p. 344).
- **Monster changes:**
  - *Knight* heading typo fixed (`Iron Golem` → `Knight`).
  - *Ankheg* added to index (`p. 259`).
  - *Octopus* (Small Beast, CR 0) stat block added.
- **Zero existing shipped monster stat blocks changed.**

## 2. Lock-Step Attribution & Pin Updates Applied

- `NOTICE` — updated verbatim CC-BY-4.0 notice to System Reference Document 5.2.1 (“SRD 5.2.1”).
- `map-visualizer/components/StartupCredits.tsx` — updated `REQUIRED_NOTICE` verbatim.
- `game-godot/scripts/menus.gd` — updated `const NOTICE` verbatim (verified by `same_heroes.mjs`).
- `scripts/check_invariants.py` — updated `REQUIRED_NOTICE` and error copy to SRD 5.2.1 (retaining `5.2` prefix tolerance in `SRD_CONTEXT_RE` for historical frozen-file citations).
- `rules/README.md`, `rules/engine-mapping.md`, `AGENTS.md`, `engine-backend/AGENTS.md`, `.agents/rules/ability-creation.md`, `.agents/skills/ability-creation/{SKILL.md,reference.md}` — retargeted canonical pin to `rules/SRD_CC_v5.2.1.pdf`.

## 3. T2.0 3D Workshop Gear Audit Findings

- **Standalone Head & Cloak pieces:** All **20** `head` pieces, **1** `head_under` piece (`coif_mail`), and **13** `cloak` pieces in `workshop-3d/bodies/out/gear.json` have complete `male`/`female`/`dwarf` shape-key meshes and existing `thumbs/*.webp` renders.
- **Held Meshes (89 total):** Almost all melee/ranged weapons already separate metallic surfaces (`edge`, `steel`, `iron`, `bronze`, `gold`) from organic handles (`ash`, `oak`, `wood`, `leather`, `cord`), and single-material weapons (`sword_arming`, `dagger_long`, `axe_two_handed`) include ORM textures encoding per-pixel metalness in the blue channel — enabling crisp metallic-masked runtime magic/elemental shaders in Godot with zero geometry rework.
- **Held Lights:** `torch`, `lantern_hooded`, and `lamp_oil` already have full multi-material 3D meshes including `flame_core` and `flame_outer` surfaces.
