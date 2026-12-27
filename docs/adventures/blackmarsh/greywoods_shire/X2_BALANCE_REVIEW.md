# Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9) — X2 Balance Review

Date: 2026-12-27  
Harness: [`engine-backend/adventure/greywoods_shire_balance.py`](../../../../engine-backend/adventure/greywoods_shire_balance.py)  
Seed & Volume: `seed=804`, `100` trials × `8` scenarios × `4` party compositions = **`3,200` deterministic trials**.  
Rules baseline: Verbatim unmodified SRD 5.2 stat blocks from `rules/SRD_CC_v5.2.pdf` (`Fire Elemental` pp. 281–282, `Salamander` p. 318, `Giant Constrictor Snake` p. 347, `Giant Venomous Snake` p. 351, `Swarm of Venomous Snakes` p. 359, plus reused `Ochre Jelly` p. 309, `Black Pudding` pp. 262–263, `Griffon` p. 292, `Bandit Captain` pp. 258–259, and `Pirate` p. 311; attribution in `NOTICE`).

---

## 1. Monte Carlo Results (`3,200` Trials)

| Scenario | Level | Prep | Canonical Quartet (Win / Downs / Rnds) | No-Cleric Rangers | Paladin & Druid | Ashdown Patrol |
| --- | --- | --- | --- | --- | --- | --- |
| `0610` Sack Market Extortion (`Bandit Captain` + `2× Pirate`) | L5 | Standard | `100%` / `0.21` / `3.2` | `100%` / `0.14` / `2.9` | `100%` / `0.09` / `3.0` | `100%` / `0.04` / `3.0` |
| `0409` Strangeholms Oozes (`2× Ochre Jelly` + `1× Black Pudding`) | L6 | Standard | `100%` / `0.25` / `3.1` | `100%` / `0.13` / `2.9` | `100%` / `0.13` / `3.0` | `100%` / `0.14` / `3.1` |
| `0409` Strangeholms Oozes (`2× Ochre Jelly` + `1× Black Pudding`) | L6 | Quicklime Kit | `100%` / `0.26` / `3.1` | `100%` / `0.29` / `2.9` | `100%` / `0.09` / `3.0` | `100%` / `0.11` / `3.0` |
| `0608` Ashdown Creek Snakes (`1× Giant Constrictor` + `2× Giant Venomous`) | L6 | Standard | `100%` / `0.07` / `2.3` | `100%` / `0.02` / `2.1` | `100%` / `0.06` / `2.2` | `100%` / `0.02` / `2.2` |
| `0302` Rednut River Snake Dens (`2× Giant Constrictor` + `2× Venomous Swarm` + `1× Griffon`) | L7 | Unprepared | `96%` / `5.36` / `7.2` | `97%` / `3.18` / `5.5` | `100%` / `3.01` / `5.2` | `100%` / `3.18` / `5.5` |
| `0302` Rednut River Snake Dens (`2× Giant Constrictor` + `2× Venomous Swarm` + `1× Griffon`) | L7 | **Ashdown Antivenom** | **`100%`** / `3.64` / `6.5` | **`100%`** / `2.52` / `5.3` | **`100%`** / `2.11` / `5.0` | **`100%`** / `2.18` / `5.5` |
| `0605` Planar Fire Breach (`2× Fire Elemental` + `1× Salamander`) | L8 | Unprepared | `90%` / `3.52` / `5.4` | `100%` / `1.61` / `4.3` | `100%` / `2.00` / `4.1` | `100%` / `1.68` / `4.6` |
| `0605` Planar Fire Breach (`2× Fire Elemental` + `1× Salamander`) | L8 | **Stardell Mist-Flask** | **`100%`** / `0.40` / `3.5` | **`100%`** / `0.11` / `3.1` | **`100%`** / `0.10` / `3.2` | **`100%`** / `0.02` / `3.2` |

---

## 2. X2 Risk Findings & Mitigations

1. **Planar Fire Breach `Fire Aura` + `Burn` Stack (`0605`):** Two verbatim CR 5 Fire Elementals (`10-ft 1d10 Fire Aura` + `burning` + B/P/S Resistance) paired with a CR 5 Salamander (`5-ft 2d6 Fire Aura` + `Constrict` DC 15 Grappled/Restrained) impose a real `10%` TPK threat on unprepared L8 parties (`3.52` mean downs for the Canonical Quartet). Arming **Stardell Waterfall Mist-Flask** (earned free via Zenith Blessing at the Rock-Carved Temple of Silvanus behind the falls or bought at Sack Market) grants Fire Resistance and splashes Cold water (`Water Susceptibility` p. 282 + Salamander Cold Vulnerability p. 318), lifting prepared survival cleanly to `100%` (`0.02–0.40` downs) while elven sluice-rune sealing maintains 100% noncombat XP parity.
2. **Rednut River Multi-Swarm Poison & Constrictor Attrition (`0302`):** Twin `Swarm of Venomous Snakes` (`3d6` Poison + B/P/S Resistance) plus twin Huge `Giant Constrictor Snakes` and a swooping `Griffon` create sustained L7 pressure (`3.01–5.36` downs unprepared). **Ashdown Snake-Bane Antivenom** (gifted by Councilor Neera Dane at Ashdown or bought at Sack Market) lifts every archetype cleanly to `100%` win rate, alongside full-XP noncombat burrow-smoking and raft convoy escort.
3. **Strangeholms Keep Ooze Split Hazard (`0409`):** Reuses exact Borders `Ochre Jelly` & `Black Pudding` Split/Corrosive Form mechanics; Holbein's **Quicklime Ooze-Kit** and prior `0309` containment notes explicitly warn against Slashing/Lightning splits and shield gear, while Holms Water quicklime ditch containment offers 100% noncombat XP parity.
4. **Recovery & Safe Fortified Rests:** Greenton (`0610`), Ashdown (`0608`), and Stardell Falls (`0804`) all provide fortified Long Rest hospitality, and every tactical encounter permits clean withdrawal back to exploration.
