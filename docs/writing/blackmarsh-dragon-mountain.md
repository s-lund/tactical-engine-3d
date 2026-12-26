# Blackmarsh — Dragon Alliances and the Mountain — Editorial & Continuity Review

Date: 2026-12-25  
Catalogs: `content/text/blackmarsh_dragon_mountain_slice1.yaml`, `content/text/blackmarsh_dragon_mountain_slice2.yaml`  
Author & Reviewer: Primary agent (dedicated writing pass followed by separate continuity and read-aloud editorial pass; same-agent review disclosed per `.agents/skills/text-authoring/SKILL.md`).

## 1. Scene Briefs & Voice Constraints

- **Tone & viewpoint:** Concrete, restrained low fantasy in present tense (`docs/writing/guide.md`). Describe basalt cliffs, vitrified timber, silver slag, sulfurous vents, salt spray, and brass clockwork without dictating player emotions or promising safe victory over ancient threats.
- **Speaker differentiation:**
  - **Lord Ingwold (`1506`, Ftr6, L):** Steady veteran captain of the twenty-man Dragonbane Company; blunt about dragon fire, ridge flares, and bringing expeditions home alive.
  - **Scytheback (`2105`, Ancient Red Dragon, CR 24):** Imperious, ancient survivor of the Bright Empire's fall; speaks in cold amusement, treating the Brotherhood of the Raven (`1807`) as expendable western pawns and weighing tributes or proof of her slain sub-adult (`1706`) with razor-edged pride.
  - **Sorceress Naomi (`1307`, Mu9):** Guarded, barbed mistress of an unspoiled Smoking Bay sanctuary; remembers being spurned centuries ago by the Wizard of the Isle (`1309`) with crisp dignity and little patience for trespassers.
  - **Wizard of the Isle (`1309`, Mu18 / Archmage CR 12):** Remote, dryly authoritative guardian of The Mountain That Fell; wastes no words on games or riddles, warning survivors away from the unstable viz-laden crater-peak.
  - **Cee-Three (`1309`, golden mechanical Shield Guardian):** Polite, formal, unflappably calm brass-and-gold construct escorting apprehended explorers back to their skiff while explaining why meddling with The Mountain That Fell is deeply inadvisable.
- **Knowledge & lore locks checked:**
  - `rumor.bm.06` (*"The Wizard of the Isle will allow any who tells him a riddle he can't solve to stay on The Mountain That Fell"*) is **False** (RTF L132) and is explicitly refuted at `1309`.
  - `1902` points strictly to `2105` (Scytheback's lair) per `SOURCE_REVIEW.md` L67, never `2015`.
  - `2105` names Scytheback (very old red dragon from the fall of the Bright Empire), Dakack (adult mate of twenty years), and three sub-adult young with one missing (`1706`).
  - `1309` names the beachless steep viz-rich island, slope flyers (gargoyles, wyverns, griffons, hippogriffs, pegasi, chimerae, manticores, summit rocs), the smaller southwest Wizard's Isle, and Cee-Three's calm escort protocol (RTF L312–317).
  - Cross-arc references to `1807` Raven HQ (`fact.bm.1807.scytheback_cipher`), `1706` fallen sub-adult (`fact.bmo.1706_dragon_carcass`), and `2416` Sapphire Enchantress (`fact.bmsb.sapphire_wizard_bond`) stay truthful and conditional on actual player knowledge.

## 2. Read-Aloud Editorial & Continuity Pass

- Read every site description, dialogue beat, and ending paragraph aloud for natural cadence (25–65 words per beat, zero stacked modifiers, zero unsupported mechanics implied in prose).
- Verified all SHA-256 digests with `scripts/text_assets.py --inspect` after completing editorial edits and passed `scripts/text_assets.py`.
- **Revision Pass (26 December 2026 — B3 Diegetic Place Names):** Replaced raw hex numbers (`1902`, `2105`, `1309`) in `bmdm1.loc.ethanfeld_1506`, `bmdm1.dlg.ingwold_brief`, `bmdm1.ending.slice1_complete`, `bmdm2.dlg.naomi_greet`, and `bmdm2.ending.arc_complete` with in-world landmarks (`the ruined silver settlement`, `the Dragonbone Peaks`, `The Mountain That Fell`, `Smoking Bay`). Same-agent edit and read-aloud continuity review disclosed; digests refreshed via `scripts/text_assets.py --inspect`.
