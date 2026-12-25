# Blackmarsh — Ostrobard Heartland & Dragonbane — Editorial & Continuity Review

Date: 2026-12-25  
Catalogs: `content/text/blackmarsh_ostrobard_slice1.yaml`, `content/text/blackmarsh_ostrobard_slice2.yaml`  
Author & Reviewer: Primary agent (dedicated writing pass followed by separate continuity and read-aloud editorial pass; same-agent review disclosed per `.agents/skills/text-authoring/SKILL.md`).

## 1. Scene Briefs & Voice Constraints

- **Tone & viewpoint:** Concrete, restrained low fantasy in present tense (`docs/writing/guide.md`). Describe observable river currents, stockyard mud, autumn rednuts, iron-mine smoke, and charred feathers without dictating player emotions or revealing hidden outcomes early.
- **Speaker differentiation:**
  - **Duke Caedwine (`1305`, Ftr4, L):** Boisterous, generous, insistent host; presses every newcomer for tales at his autumn banquet while relying on blunt stewards to dismiss the false Grand Tourney rumor (`rumor.bm.20`).
  - **Lord Octa (`1002`, Ftr5, L):** Practical cattle-lord; terse about salt barrels, headcounts, and getting his herds back to the pens alive.
  - **Farmer Egbert (`1503`):** Plainspoken, tear-streaked smallholder watching his pigs and chickens torn apart two miles from the Rednut banks.
  - **Lord Varxis (`1302`, Ftr8, L):** Overstretched iron-hill commander; measured, soldierly, focused on mine adit defense and cold-iron supply.
  - **Lord Ingwold (`1506`, Ftr6, L):** Steady veteran leader of the twenty-man Dragonbane Company; pragmatic about Dragonbone Peaks hazards, signal volleys, and respecting the deadly reach of both Rocs and Red Dragons.
- **Knowledge & lore locks checked:**
  - `rumor.bm.05` (Duke's wild parties) is **True** and verified only after attending Muncaester's hall.
  - `rumor.bm.15` (Ostrobard hippogriff trouble) is **True** and verified upon observing `1503`.
  - `rumor.bm.20` (Duke's grand tourney) is **False** and never validated as true.
  - `1706` identifies four living Rocs feasting on a fallen sub-adult red dragon and a charred fifth Roc 300 yards east, noting the tie to `1309` (The Mountain That Fell) and `2105` (Scytheback's brood) strictly as field intelligence without spawning Scytheback.
  - Canonical spelling `Duke Caedwine` per `SOURCE_REVIEW.md` L72.

## 2. Read-Aloud Editorial & Continuity Pass

- Checked every location description (`bmo1.loc.*`, `bmo2.loc.*`), dialogue/outcome line, and site label aloud for crisp cadence (25–60 words per scene beat, zero adjective stacks, zero invented mechanics not implemented in `ostrobard_operations.py`).
- Verified every numeric reference (Pop 895/255/214/145, 16 centaurs, 9 hippogriffs, 20 Dragonbane men, 4 feeding Rocs, 300 yards to the charred 5th Roc) matches `docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt` verbatim.
- All review SHA-256 digests were generated via `scripts/text_assets.py --inspect` after final copy review and verified with `scripts/text_assets.py`.
