# Text Authoring Record — Blackmarsh Borders Slice 2 (`blackmarsh_borders_slice2`)

**Catalog:** `content/text/blackmarsh_borders_slice2.yaml`  
**Authoring Basis:** `docs/adventures/blackmarsh/borders/SLICE2_MANUSCRIPT.md`, `SLICE2_CONTRACTS.md`, `Blackmarsh_Ver_11.rtf.txt` (`0309`, `0107`, `1316`, `0407`).  
**Rules Authority:** `rules/SRD_CC_v5.2.pdf` (`Ochre Jelly` p. 309, `Black Pudding` pp. 262–263, `Mending` p. 146, humanoid templates); attribution in `NOTICE`.

---

## 1. Scene Briefs

| Scene / Asset Group | Player Knowledge Entering | Concrete Sensory Anchor | Mechanics / Disclosures Owned by Backend |
| --- | --- | --- | --- |
| `0309` Bright Empire Portico & Keep | Sinerian's warning of western oozes | Collapsed pale stone arches, vinegar-sharp air, pitted flagstones, shattered glass alembics | `inspect_keep_plaque` verifies `fact.bm.0309.bright_empire_containment`; Split/Corrosive Form/Mending mechanics handled by `srd/creatures_borders.py` |
| `0107` Sigrun's March Ridge, Baggage & Command Tent | Dispatch from Blackoak or scouted tracks | Deep wheel ruts in wet pine needles, smoke behind ridge, supply wagons, wolf-fur mantle & battle-scarred armor | `clock.bm.0107.sigrun_march` & `SIGRUN_THREE_STAGE_FORCE` own timing, Ranger flank bonus, sabotage bypass, surrender parley, and palisade fail-forward |
| `1316` Jorvik Palisade, Market & Manor | Bay road arrival; rumors of Maracan's ambitions | Timber-on-stone palisade, damp cobbled market stalls, iron lanterns, crimson-draped manor hall | Anti-conflation K1 facts (`fact.bm.0407.rangers_multiracial_accord`, `fact.bm.1316.maracan_propaganda`); mutual exclusion of Jorvik endings; non-blocking market multiplier |

---

## 2. Character Profiles

- **`narrator`**: Present-tense concrete observer; never dictates player emotions or presents unverified rumors as fact.
- **`actor.bmb1.sinerian`** (High Captain Sinerian, Elf, `0407`): Calm, precise frontier commander leading elves, humans, dwarves, and halflings alike. Wastes no rhetoric when Blackoak is threatened.
- **`actor.bmb2.sigrun`** (Sigrun the Boneless, `0107`): Cold, clipped veteran brigand warleader fueled by an old blood grudge against the Rangers; respects steel and accepts honorable surrender terms only when outmaneuvered.
- **`actor.bmb2.maracan`** (Lord Maracan, `1316`): Smooth, calculating lord of fortified Jorvik; speaks with courtly courtesy while baiting Grand Kingdom scouts into resenting elves and Rangers as one bloc.
- **`actor.bmb2.corin`** (Master Corin, Grand Kingdom Envoy at `1316`): Methodical crown surveyor taking inked notes; distrusts hearsay and moves only on documented evidence and signed tallies.
- **`actor.bmb2.greta`** (Bailiff Greta, Jorvik Market at `1316`): Practical market weigh-master who cares about coin weight, dry barrels, and open coastal roads more than manor schemes.

---

## 3. Separate Editorial & Continuity Review Pass (10 December 2026)

Performed as a dedicated review pass after drafting all 36 Slice 2 text assets:

1. **Source Fidelity & Anti-Conflation Check:**
   - Verified `0309` cites the thousand-year **Bright Empire**, **Ochre Jellies**, and one very large **Black Pudding** in the old great hall without fabricating ungrounded lore.
   - Verified `0107` names **Sigrun the Boneless**, two captains, three lieutenants, and 115 brigands marching on Blackoak, while text explicitly explains the Rangers pinning the main body off-grid during Stage 3.
   - Verified `1316` preserves Jorvik's history (former Castle Blackmarsh ally, Atacyl's old supporters, tribute after `0712`, Maracan's propaganda against elves and Rangers) and strictly distinguishes **Blackoak's multiracial Rangers**, **Greywood Elves**, **Sir Causari**, **Grand Kingdom scouts**, and **Jorvik**.
2. **Agency & Epistemic Discipline Check:**
   - Zero sentences telling the player how they feel ("you feel uneasy", "you realize Maracan is lying"). All discoveries state observable physical or spoken evidence.
   - Neither `rumor.bm.10` nor `rumor.bm.13` is ever endorsed as true in narration.
3. **SRD 5.2 & Legal Compliance Check:**
   - Zero banned trademarks ("D&D" / "Dungeons & Dragons"); only SRD 5.2 spell/trait terms (`Mending`, Slashing, Lightning, Acid) appear in player-facing copy.
   - Read-aloud pass tightened two over-long manor sentences (`bmb2.maracan.pitch`, `bmb2.corin.verdict`) for brisk CRPG dialogue cadence.

**Status:** All 36 text assets in `content/text/blackmarsh_borders_slice2.yaml` **approved** with exact SHA-256 digests verified by `scripts/text_assets.py`.

### Revision Pass (26 December 2026 — B3 Location Naming)

Added dedicated labels and narrations for `loc.bmb1.blackoak_gate`, `loc.bmb1.blackoak_hall`, and `loc.bm.harbor` (`bmb2.name.*`, `bmb2.*.description`) so Borders Slice 2 never displays the region title in place of location names or exit destinations. Authored and continuity-reviewed in a separate read-aloud check by the same agent (no independent second model or external reviewer claimed). Re-inspected via `scripts/text_assets.py --inspect blackmarsh_borders_slice2`.
