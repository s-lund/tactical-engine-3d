# Blackmarsh — Western Wilds & Oldan Hold — Editorial & Continuity Review

Date: 2026-12-27  
Catalogs: `content/text/blackmarsh_western_wilds_slice1.yaml`, `content/text/blackmarsh_western_wilds_slice2.yaml`  
Author & Reviewer: Primary agent (dedicated scene-writing pass followed by separate continuity and read-aloud editorial pass; same-agent review disclosed per `.agents/skills/text-authoring/SKILL.md`).

## 1. Scene Briefs & Voice Constraints

- **Tone & viewpoint:** Concrete, restrained low fantasy in present tense (`docs/writing/guide.md`). Ground every scene in cold mountain slate, forge-ash, pig-churned timber slopes, mist-draped marsh reeds, cracked Bright Empire limestone spans, and acid-eaten bog turf without dictating player emotions or promising risk-free triumph. All player-facing narration and dialogue use diegetic landmarks (zero raw four-digit hex numbers).
- **Speaker differentiation:**
  - **Lord Mazardan (Oldan Hold, Ftr6, L, Dwarf):** Weathered Ironmaster-turned-High Captain of the Northern Company of Adventurers; frank about real Viz coin (200 gp, never tavern-rumored 1,000 gp), proud of Bolzak craft, generous host at the Annual Explorers' Banquet to those who earn a seat through genuine western deeds.
  - **King Graptar the Stupendous (Pendar Crags, Hobgoblin Warlord):** Pompous yet dangerously disciplined martial usurper; barks clipped orders over his twelve iron-helmed hobgoblin bodyguards while eyeing every shadow for mutiny.
  - **High Chief Cruk (Forest Grove, Kobold Chief):** Raspy, reverent, fiercely territorial keeper of the glowing Sword of Law; speaks in taut Draconic-cadenced warnings about the blade that struck down his ancestors a century ago.
  - **Nixie Sister (Three Sisters Islands):** Cool, teasing freshwater fey rivalling her two sisters over handsome mortal prizes; quick to barter her siblings' secrets for a slight advantage.
  - **The Lake King (Reed Court):** Ancient, measured sovereign of eighty nixies; exasperated by his quarreling daughters on the western islets and scrupulous about releasing captives once the three sisters are escorted home.
  - **Black Dragon Mother (Meadow Fen):** Cold, acid-dripping swamp predator crouched over slaughtered deer carcasses; treats mortals as either meager tribute-bearers or meat for her young.
- **Knowledge, rumor & source discrepancy locks verified:**
  - `rumor.bm.01` (*"In Strangeholm, the halflings have uncovered a powerful sword of law"*) is strictly **False** (RTF L127) and refuted at the kobold forest grove.
  - `rumor.bm.02` (*"Goblins roam the Pendar Mountains"*) is **True** (RTF L128) and verified at King Graptar's Pendar ridge.
  - `rumor.bm.11` (*"Three beautiful maidens dwell in the westernmost lake of the Blackmarshes, they will bestow their treasure on those who please them"*) is strictly **False** (RTF L137) and refuted at the Three Sisters islets.
  - `rumor.bm.16` (*"Lord Mazardan hosts a lavish banquet at Olden Hold every year. Only the most successful of explorers are invited."*) is **True** (RTF L142) and verified at Oldan Hold's Company Hall.
  - `rumor.bm.19` (*"Most of the magic-users from the time of the Bright Empire lived in conclaves south of the Black Marshes. Their ruined homes are dangerous but many are remain untouched"*) is **True** (RTF L145) and verified at Ruchill Burn Gorge.
  - `rumor.bm.07` (RTF L133, partially False): Lord Mazardan pays 200 gp per Viz, never 1,000 gp.
  - `0515` self-reference correction (`SOURCE_REVIEW.md` L73): Lake King's daughters dwell on the Three Sisters islets (`0415`), not inside his own court.
  - `0217` canonical settlement name: **Oldan Hold** (`SOURCE_REVIEW.md` L69).

## 2. Read-Aloud Editorial & Continuity Pass

- Read every site description, dialogue beat, and ending paragraph aloud to verify natural cadence (25–65 words per beat), clear sensory anchoring, zero raw hex codes in prose, zero Wizards trademarks, and zero unsupported mechanical claims.
- Computed and verified all SHA-256 digests with `scripts/text_assets.py --inspect` after editorial approval and confirmed `scripts/text_assets.py` passes cleanly.
