# Blackmarsh — Northeast Wilds & Crimson Hills — Editorial & Continuity Review

Date: 2026-12-28  
Catalogs: `content/text/blackmarsh_northeast_wilds_slice1.yaml`, `content/text/blackmarsh_northeast_wilds_slice2.yaml`  
Author & Reviewer: Primary agent (dedicated scene-writing pass followed by separate continuity and read-aloud editorial pass; same-agent review disclosed per `.agents/skills/text-authoring/SKILL.md`).

## 1. Scene Briefs & Voice Constraints

- **Tone & viewpoint:** Concrete, weathered low fantasy in present tense (`docs/writing/guide.md`). Ground every location in physical details — red shale dust rising between twin ravines where fifteen Castle Taldane berserkers lock round shields against thirty encircling Bloodcrusher orcs, sunlight winking off miniature plank platforms and rope-bridges suspended among mossy northeastern oak boughs where eighty-five pixies giggle over pine-pitch snares, wind whistling across a ruined castle of star-fallen black stone strewn with twisted skeletal remains and century-rotted Raven pennants, silver Full-Moon glare waking ghostly pale-violet curse fire along the curtain wall, and a half-mile river valley honeycombed with giant red-earthed ant mounds converging on a subterranean Queen's Chamber wrapped around an unopened ten-foot cubical black artifact ringed by luminescent Viz-infused eggs. Zero raw four-digit hex codes or planning jargon appear in player-facing copy.
- **Speaker differentiation:**
  - **Skald-Captain Halvdan (Castle Taldane Berserkers, Crimson Hills):** Hoarse, iron-humored Vasan warrior holding a narrow red-rock spur with fourteen bruised brothers; pragmatic about surviving the encirclement and grimly amused by tavern rumors of orc spectres.
  - **Ravine Warchief Grokk (Bloodcrusher Siege-Captain):** Gravel-voiced orc war-leader pressing the ravine saddle; respects hard steel and King Suduk's oaths above all else, and mocks soft southern talk of ghosts haunting the Crimson Hills.
  - **Thistlewink (Pixie Canopy Spokesperson):** Quicksilver, rhyming-edged forest trickster perched on an oak platform forty feet up; gleefully teases heavily armored intruders with riddles and pine-cone pranks, yet remembers the century-old night when the Brotherhood of the Raven perished under the Full Moon in the black-stone ruins to the north.
  - **Castellan's Shade (Century-Dead Brotherhood of the Raven):** Hollow, frost-edged elven echo lingering inside the black-stone bailey; speaks in clipped fragments of the ill-fated Raven reoccupation a hundred years ago and the bone-twisting lunar wrath that struck after the Full Moon.
- **Knowledge & cross-arc continuity locks verified:**
  - Crimson Hills Ravine (`2306`) depicts fifteen berserkers from Castle Taldane (`2505`) surrounded between two ravines by thirty Bloodcrusher orcs (`2207`), explicitly refuting `rumor.bm.18` (FALSE: orc spectres haunting the Crimson Hills) as wind and living war-horns in iron-red gullies.
  - Pixie Village (`2203`) depicts eighty-five pixies living on miniature wooden tree platforms who gleefully torment intruders, providing strong Fey social/trickery contrast beside the undead castle and insectoid warrens.
  - Cursed Black-Stone Castle (`2201`) depicts the ruined black-stone keep strewn with twisted skeletal remains where every reoccupation—most recently the Brotherhood of the Raven a century ago—perished after the Full Moon, linked directly to the 28-day Lunar Calendar (`lunar_calendar.py`), Raven (`1807`), and star-fallen black stone (`1309`/`1709`).
  - Giant Ant Warrens (`2401`) depicts the half-mile river valley of three hundred giant ants whose Queen's Chamber encloses a buried ten-foot-by-ten-foot-by-ten-foot cubical artifact with one unopened door, with exactly one in twenty ant eggs yielding a single Viz (`60` eggs → `+3` Shared Viz). Preserves the deeper cosmic purpose of the cube as an open setting mystery per `SOURCE_REVIEW.md` L78.
  - `1213` Witch Hill & Ramat is never reconstructed or claimed as playable.

## 2. Read-Aloud Editorial & Continuity Pass

- Read every site description, live variant plate narration (Relieved Crimson Ridge, Full-Moon Black-Stone Castle, Queen's Chamber & Buried Cube), dialogue speech, and chronicle ending aloud to verify rhythm, clarity, concrete imagery, zero raw hex codes, zero Wizards trademarks, and strict mechanical accuracy.
- Computed and locked SHA-256 digests via `scripts/text_assets.py --inspect` after completing review and verified `scripts/text_assets.py` passes cleanly.
