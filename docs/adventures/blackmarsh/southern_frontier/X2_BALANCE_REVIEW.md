# Blackmarsh — Southern Frontier & Swamp Monolith (L6–10) — X2 Balance Review

Date: 2026-12-27  
Harness: [`engine-backend/adventure/southern_frontier_balance.py`](../../../../engine-backend/adventure/southern_frontier_balance.py)  
Seed & Volume: `seed=1518`, `100` trials × `8` scenarios × `4` party compositions = **`3,200` deterministic trials**.  
Rules baseline: Verbatim unmodified SRD 5.2 stat blocks from `rules/SRD_CC_v5.2.pdf` (`Hill Giant` p. 295, `Weretiger` p. 336, `Chimera` p. 270, `Kobold Warrior` p. 299, `Pirate Captain` & `Pirate` p. 311, `Bandit Captain` pp. 258–259; attribution in `NOTICE`), plus transparent X1 adaptations (`shelleater_chief`, `shelleater_trapmaster`, `weretiger_rite_elder`).

---

## 1. Monte Carlo Results (`3,200` Trials)

| Scenario | Level | Prep | Canonical Quartet (Win / Downs / Rnds) | No-Cleric Rangers | Paladin Aura | Norbury Company |
| --- | --- | --- | --- | --- | --- | --- |
| `1217` 2× Huge Hill Giant (CR 5) | L6 | Standard | `99%` / `2.95` / `4.2` | `100%` / `1.80` / `3.2` | `100%` / `1.89` / `3.5` | `100%` / `1.61` / `3.4` |
| `1217` 2× Huge Hill Giant (CR 5) | L6 | Giant-Bane Kit | `99%` / `2.37` / `4.0` | `99%` / `1.90` / `3.4` | `100%` / `1.60` / `3.3` | `100%` / `1.53` / `3.4` |
| `1306` Smuggler Cove (`Pirate Captain` + `Bandit Captain` + `2× Pirate`) | L7 | Standard | `99%` / `3.24` / `5.2` | `99%` / `2.36` / `4.2` | `100%` / `2.24` / `4.3` | `100%` / `1.88` / `4.3` |
| `1014` 2× Chimera Pair (CR 6) | L8 | Unprepared | `86%` / `3.52` / `4.3` | `96%` / `1.45` / `3.3` | `100%` / `2.40` / `3.6` | `97%` / `2.46` / `3.7` |
| `1014` 2× Chimera Pair (CR 6) | L8 | **Fire-Ward Oil** | **`100%`** / `2.36` / `3.9` | **`100%`** / `0.95` / `3.1` | **`100%`** / `1.43` / `3.3` | **`100%`** / `0.91` / `3.4` |
| `1609` Shelleater 6-Foe Ambush Vanguard | L8 | Standard | `100%` / `0.94` / `3.6` | `100%` / `0.66` / `3.1` | `100%` / `0.42` / `3.3` | `100%` / `0.22` / `3.0` |
| `1709` Weretiger Monolith (`Rite-Elder` + `2× Weretiger`) | L9 | Standard | `100%` / `1.46` / `4.6` | `100%` / `0.93` / `3.9` | `100%` / `0.83` / `4.0` | `100%` / `0.71` / `4.1` |
| `1709` Weretiger Monolith (`Rite-Elder` + `2× Weretiger`) | L9 | **Silvered Moon-Oil** | `100%` / `1.41` / `4.5` | `100%` / `0.68` / `3.7` | `100%` / `0.65` / `3.9` | `100%` / `0.60` / `4.0` |

---

## 2. X2 Risk Findings & Mitigations

1. **Double Chimera `Fire Breath` Spike (`1014`):** Two unmodified CR 6 Chimerae opening with twin 15-ft Cone `7d8` Fire Breaths create a real `14%` TPK hazard for unprepared L8 parties (`3.52` mean downs). Norbury Castle (`1518`) sells `fire_ward_oil` (Fire Resistance) and `1014` recon explicitly previews the Fire Breath & `Ram`→`Bite` threat, lifting prepared win rates cleanly to `100%` across every party archetype while preserving a full-XP noncombat peat-smoke salvage path.
2. **Hill Giant `Tree Club` Prone Chain (`1217`):** Two unmodified Huge Hill Giants (`3d8+5` + Prone) deal heavy burst damage to L6 frontliners (`1.6–3.0` hero downs), matching the source threat of an 8-giant steading without spawning an unfair 8-giant TPK mob. Noncombat livestock stampede / causeway disruption maintains 100% XP parity.
3. **Weretiger Lycanthrope Curse (`1709`):** `Bite` DC 13/14 CON curse is tracked cleanly as a visible `weretiger_curse` condition (`srd/effects.py`) that can be cleansed via `Remove Curse` or Norbury / Castle Blackmarsh temple restoration, and the Full-Moon Monolith Lore Accord offers a full-XP noncombat resolution.
4. **Recovery & Withdrawal:** Every Southern Frontier tactical fight permits clean withdrawal back to the exploration workspace, and Norbury Castle (`1518`) offers fortified Long Rest recovery behind stone walls.
