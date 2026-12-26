# Blackmarsh Borders Slice 1 — Scene Briefs & Editorial Review

10 December 2026. Scope: `content/text/blackmarsh_borders.yaml` catalog (Slice 1: `0407` Blackoak Castle, `0702` Ruined Muncaester Caravan, `0912` Fishing Island & Signal Towers, `1113` Inuacus Keep & Sir Causari), [`SLICE1_MANUSCRIPT.md`](../adventures/blackmarsh/borders/SLICE1_MANUSCRIPT.md), and [`SLICE1_CONTRACTS.md`](../adventures/blackmarsh/borders/SLICE1_CONTRACTS.md).

**Actual writer:** Antigravity primary agent (dedicated scene-brief and writing pass).
**Actual reviewer:** Antigravity primary agent (separate subsequent continuity, rules-accuracy, and read-aloud editorial pass). No independent second model, audio synthesis, or localization ran.

---

## 1. Scene Briefs

| Scene / Group | Purpose & Voice | Canonical Facts & Forbidden Revelations | Length Target |
| --- | --- | --- | --- |
| `0912` Fishing Island & Watch-Captain Halvor | Salty, plainspoken coastal watchman keeping his bargain with Castle Blackmarsh | 100 fishermen hold the island in exchange for watching against Vasan raiders; 20' wooden tower at south end relays fire signals to Castle Blackmarsh. Never invent naval combat or Vasan fleet stats beyond bounded shore scouts. | 25–55 words narration; 15–45 dialogue |
| `1113` Inuacus Keep & Sir Causari | Disciplined frontier knight; frank political disagreement without treason | Outpost of Castle Blackmarsh protecting farms from Black Marshes and Jorvik; 50 men; Sir Causari wants lawful return to human rule. **Rumor 10 (armed coup) is strictly FALSE.** Never conflate Causari with Maracan or mention the absent *Ruins of Ramat* (`1213`) as playable. | 25–55 words narration; 15–50 dialogue |
| `0407` Blackoak Castle, High Captain Sinerian & Quartermaster Doran | Sinerian: century-seasoned elven Ranger captain, crisp and practical; Doran: blunt quartermaster counting packs and flasks | Multiracial Ranger HQ founded by Geran Blackoak; Clerics of Silvanus provide aid; practical magic school; Rumor 9 (recruiting) is true. Clearly warn that fire or acid stops troll regeneration; never claim all 170 Rangers march off-map to solve the caravan. | 25–55 words narration; 15–50 dialogue |
| `0702` Ruined Muncaester Caravan | Terse wilderness observation; concrete sensory cues | Six trolls feast on a slain **Muncaester** caravan (never "Englafeld"); cooking smoke visible 2 miles off. Separate ridge scouting from wagon clearance and carrion hollow; never reveal hidden strongbox before Perception roll succeeds. | 25–55 words narration; 10–35 messages |
| Endings, labels & warnings | Concrete consequence previews matching exact gp/XP/standing rules | Choice labels match real cost, irreversibility, and standing effects; no invented spells, guaranteed survival, or false Atacyl resurrection. | 8–20 labels; 25–65 endings |

---

## 2. Character Profiles

- **`narrator`**: Exact shared canonical profile matching `blackmarsh_opening` and `blackmarsh_botanical` (required by `speaker_profile_issues`).
- **`actor.bmb1.sinerian`** (High Captain Sinerian, `0407`): Over a century commanding the Blackmarsh Rangers. Measures risks in miles, rations, and fire-oil; respects reliable witnesses over boasts. Distinct from Castle Blackmarsh's Greywood political stewards.
- **`actor.bmb1.doran`** (Quartermaster Doran, `0407`, authored): Veteran Ranger storeskeeper. Speaks in weights, prices, and dry weather reminders; applies Ranger standing discounts openly without flattery.
- **`actor.bmb1.halvor`** (Watch-Captain Halvor, `0912`, authored): Head fisherman keeping the south headland tower watch. Blunt, weather-eyed, protective of the hundred families on the island.
- **`actor.bmb1.causari`** (Sir Causari, `1113`): Sworn commander of Inuacus Keep's fifty men. Formal, soldierly, resentful of baseless coup gossip; openly favors lawful human governance in Castle Blackmarsh while holding his post against marshes and Jorvik.

---

## 3. Separate Continuity & Editorial Review Pass

Completed after full draft generation and before approving SHA-256 digests:

1. **Source fidelity & anti-conflation audit:**
   - Verified Muncaester spelling throughout `0702` copy (zero "Englafeld" leakage).
   - Verified canonical `Inuacus Keep` and `Sir Causari` spelling everywhere (`SOURCE_REVIEW.md` L71).
   - Verified `rumor.bm.10` is framed strictly as hearsay when heard and explicitly refuted by muster rolls + Causari's testimony — never presented as a true plot.
   - Verified zero promises of *The Ruins of Ramat* (`1213`) or a living Atacyl Oathbinder (`rumor.bm.13`).
   - Verified Sinerian's Rangers, Governor Tyrilas's Greywood Court, Sir Causari's outpost, and Lord Maracan's Jorvik remain unmistakably separate interests.
2. **State-variant & revisit check:**
   - Split `signal_tower` (`unlit` vs. `relayed`), `caravan_wagons` (`occupied` vs. `cleared`), and `caravan_hollow` (`occupied` vs. `cleared`) so revisits never claim extinguished pyres are still waiting or slain trolls still gnaw at the carts.
   - Kept hidden strongbox discovery (`bmb1.cache.strongbox_found`) strictly separate from static wagon prose.
3. **Mechanical accuracy & numbers check:**
   - Checked exact figures against `SLICE1_CONTRACTS.md`: 5 gp coastal charter (`0913`→`0912`), 2-mile smoke visibility (`0702`), 180/130/75 gp caravan settlement, 120/60 gp signal watch settlement, 100/80/40 gp Causari inquiry settlement, DC 14 scouting & hidden cache, and Fire/Acid troll regeneration warning (matching `rules/SRD_CC_v5.2.pdf` p. 330).
4. **Read-aloud cadence pass:**
   - Tightened Halvor's and Doran's sentences to keep distinct registers (Halvor: sea-watch brevity; Doran: quartermaster ledger crispness; Sinerian: calm commander's precision; Causari: clipped knightly formality).
   - Removed repeated dark/dread adjectives and checked every choice label for clear cost/reversibility signaling.

Editorial status: **Approved v1** after `scripts/text_assets.py --inspect blackmarsh_borders` fingerprint binding and whole-catalog verification.

### Revision Pass (26 December 2026 — B3 Harbor Naming)

Added dedicated label (`bmb1.name.harbor`) and narration (`bmb1.harbor.description`) assets for `loc.bm.harbor` so Borders Slice 1 no longer reuses the region title or Fishing Island copy for Castle Blackmarsh Harbor. Authored and continuity-reviewed in a separate read-aloud check by the same agent (no independent second model or external reviewer claimed). Re-inspected via `scripts/text_assets.py --inspect blackmarsh_borders`.

---

Adapted Blackmarsh: Robert S. Conley (2011), Bat in the Attic Games, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); new dialogue, contacts, interiors and consequences authored here.
SRD-derived mechanics retain the repository [NOTICE](../../NOTICE).
