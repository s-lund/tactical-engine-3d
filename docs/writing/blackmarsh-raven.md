# Blackmarsh — Raven Pressure & Resistance: Writing & Editorial Review Record

Review Catalog ID: `blackmarsh_raven` (`content/text/blackmarsh_raven.yaml`)  
Companion Contracts: [`../adventures/blackmarsh/raven/MANUSCRIPT.md`](../adventures/blackmarsh/raven/MANUSCRIPT.md), [`../adventures/blackmarsh/raven/CONTRACTS.md`](../adventures/blackmarsh/raven/CONTRACTS.md)  
Authority: `.agents/rules/text-authoring.md`, `.agents/skills/text-authoring/SKILL.md`, `docs/writing/guide.md`, `rules/SRD_CC_v5.2.pdf`

---

## 1. Style, Worldview & Rules Guardrails

- **Voice & Tone:** Plain, concrete low-fantasy prose anchored in wind, salt marsh, soot, hammered iron, and pine needle smoke. Never read the player's mind ("you feel afraid", "you realize") and never add modern slang or Wizards/D&D trademarks.
- **Source Continuity (`Blackmarsh_Ver_11.rtf.txt` L138, L139, L340–383):**
  - **Greywood ≠ Raven:** Greywood Court (`0804`/`0913`) and Castle Blackmarsh Rangers (`0407`) are utterly distinct from the supremacist **Brotherhood of the Raven** (`1807`/`1905`).
  - **Rumor 12 & Rumor 13:** Rumor 12 (*"Beware of those who march underneath the Raven's wings"*) confirms `true` against the Brotherhood; Rumor 13 never turns true in any line of Raven copy.
  - **Bedewald's Timeline:** Bedewald's fifteen-year-old son **Eadric** stands alive beside him at Wessex Keep (`1602`); copy never jumps two years ahead to future battle spoilers.
  - **Kinkaris Dual Reputation (`2109`, Grill Q2):** Gatehouse copy presents his Lawful Raven collector seal (`L371`); interior/ledger copy exposes his Chaotic extortion and skimming (`L372`).
  - **Scytheback (`2105`):** Appears strictly inside recovered intelligence (`item.bmr.scytheback_cipher`) and cautious strategic warnings — never promises a L6–10 dragon encounter.
- **Tactical Clarity Without Spoiler Prose:**
  - Bedewald and his Wessex quartermaster clearly state the Hydra's Fire regrowth rule and non-spell equipment counterplay (*Oil*, *Torches*, *Alchemist's Fire*) in grounded patrol veterans' language (`X2_BALANCE_REVIEW.md` Finding #2).
  - Never invent giant 158-vs-200 horde scenes that imply fighting 100+ tokens on the tactical grid; emphasize fractured Ravine patrols, stockade breakout cells, and King Suduk's supply blockade.

---

## 2. Speaker Profiles

| ID | Role | Characterization & Voice |
| --- | --- | --- |
| `narrator` | `narrator` | Concrete present-tense observer. Orients the physical ground first, then the active threat, exit, or clue. Never assumes hero emotions or validates unverified rumors. |
| `actor.bmr.bedewald` | `character` | Bedewald the Atheling, human border lord (`LN`) of Wessex Keep (`1602`). Guarded by 50 sworn spears and accompanied by young Eadric; terse, salt-weathered, exact on gold, supplies, and coast patrol losses. |
| `actor.bmr.rinisar` | `character` | Rinisar Anothil (`1905` camp commander), elven Raven supremacist (`Ftr 2/Mu 2`). Crisp, condescending, treats human coastal homesteads as brush to be cleared by beast fire. |
| `actor.bmr.kinkaris` | `character` | Kinkaris (`2109` warlord), Chaotic Orc warlord cloaked in a Lawful Raven commission (`Grill Q2`). Stiff stolen legalisms at the gate that crack into loud bullying and fast bargaining once his secret ledger surfaces. |
| `actor.bmr.bateater_elder` | `character` | Elder Grak (`1911` Bateater spokesman). Gravel-voiced, stingy with clan blood, speaks in headcounts of cattle, iron spearheads, and winter rations. |
| `actor.bmr.suduk` | `character` | King Suduk (`2207` Bloodcrusher `Ftr 8`). Blunt, chest-deep arrogance tempered by hatred for Kinkaris and cold respect for proof carried in hand. |
| `actor.bmr.gmung` | `character` | Shaman G'mung (`2207` Bloodcrusher `Mu6`). Quiet, sharp-eyed advisor to Suduk; weighs steel, spells, and Raven omens in measured two-clause verdicts. |
| `actor.bmr.tarn` | `character` | Tarn, enslaved orc smith inside `1807` stockades. Speaks in hushed workshop counts—lock pins, hammer shifts, gate bells, and bolt-cutters. |
| `actor.bmr.elana` | `character` | Autarch Elana (`1807` Raven `Ftr4/Mu8`). Tired aristocrat holding rival commanders together by paperwork; detached, precise, measures defeat strictly in surviving spears. |

---

## 3. Scene & Asset Briefs

- **Map & Location Labels (`2–5w`):** Clean geographical anchors (`Wessex Keep`, `Pine Ridge Overlook`, `Hydra Tide-Cave`, etc.).
- **Location Descriptions (`25–60w`):** Dynamic selection pairs guarded/uncut rooms cleanly against `split`, `allied`, `uprising`, `sealed`, and `cleared` aftermath descriptions.
- **Speaker Lines (`10–45w`):** Strictly tied to quest state (`offered`, `active`, `partial`, `full`, `dispatch`, `truce`) and player inventory/evidence state.
- **Documents (`40–100w`):** Diegetic parchment/ledger voices (`Rinisar's Drive Dispatch`, `Kinkaris's Dual Ledger`, `Scytheback Alliance Cipher`).
- **Endings (`30–70w`):** Distinct closure banners for Slice 1 coastal relief, Slice 2 Raven flight under coerced truce, Slice 2 Sanctum fall, and ordered retreat/defeat.

---

## 4. Editorial & Continuity Review Pass (Pre-Approval Checklist)

*Disclosure: Same-agent draft followed by an independent-criteria read-aloud & continuity pass on 11 December 2026.*

- [x] Read aloud every description, speaker line, document, and ending for rhythm, concrete sensory grounding, and exact length-band discipline (`25–60w` rooms, `10–45w` dialogue, `40–100w` documents, `30–70w` endings).
- [x] Verified **zero** confusion between Greywood Court / Blackmarsh Rangers and Brotherhood of the Raven.
- [x] Verified `rumor.bm.12` resolves truthfully strictly from `1905` evidence and `rumor.bm.13` never appears.
- [x] Verified `1602` Bedewald explicitly communicates non-spell Fire gear counters (`Alchemist's Fire`, `Oil`, `Torch`) without immersion-breaking game jargon.
- [x] Verified `2109` Kinkaris copy preserves both his public `L371` collector cover and `L372` Chaotic reality cleanly.
- [x] Verified `2105` Scytheback appears exclusively inside intelligence text (`bmr.doc.scytheback_cipher`, post-cipher turn-in), never promising a dragon boss encounter.
- [x] Verified zero Wizards trademarks (`D&D`, `Dungeons & Dragons`, `5e` product marks) and zero unprinted rule assertions.
- [x] **Inspection & Approval Pass Complete:** Inspected all SHA-256 fingerprints via `scripts/text_assets.py --inspect blackmarsh_raven`, recorded exact digests in `content/text/blackmarsh_raven.yaml`, and passed `scripts/text_assets.py` + `scripts/check_invariants.py`.
- [x] **Revision Pass (26 December 2026 — B3 Diegetic Place Names):** Replaced raw 4-digit hex numbers (`1602`, `1701`, `1807`, `1905`, `2105`, `2109`) across 22 player-facing labels, summaries, dialogues, documents, messages, and endings with natural place names (`Wessex Keep`, `the coastal tide-cave`, `the Raven ravines`, `Rinisar's camp`, `the Dragonbone Caverns`, `the Tribute Place`). Same-agent edit followed by a read-aloud continuity check (no independent second model claimed); digests refreshed via `scripts/text_assets.py --inspect blackmarsh_raven`.
