# Blackmarsh — Northeast Wilds & Crimson Hills (L7–11) — X2 Monte Carlo Balance Review

Date: 2026-12-28  
Harness: [`engine-backend/adventure/northeast_wilds_balance.py`](../../../../engine-backend/adventure/northeast_wilds_balance.py)  
Test: [`engine-backend/tests/test_northeast_wilds_x2_balance.py`](../../../../engine-backend/tests/test_northeast_wilds_x2_balance.py)  
Authority: Verbatim unmodified SRD 5.2 stat blocks from `rules/SRD_CC_v5.2.pdf` (`Sprite` p. 326, `Treant` p. 330, `Ghost` pp. 284–285, `Ankheg` p. 256, `Giant Scorpion` p. 350, `Stone Golem` p. 327, plus reused `Gladiator` p. 286, `Tough Boss` p. 329, `Berserker` p. 260, `Wraith` pp. 339–340, `Wight` p. 338) and one transparent X1 adaptation (`Giant Ant Queen`, CR 6). Zero downscaling of printed SRD statistics.

## 3,200-Trial Seeded Results (`seed=2306`, `100` Trials × `8` Scenarios × `4` Party Compositions)

| Scenario | Party Archetype | Level | Tactical Prep | Win Rate | Mean Rounds | Mean Downs |
| --- | --- | :---: | :---: | :---: | :---: | :---: |
| `2306_crimson_ravine_l7` | Canonical Quartet | L7 | No | 100.0% | 6.31 | 3.66 |
| `2306_crimson_ravine_l7` | No-Cleric Rangers | L7 | No | 100.0% | 5.08 | 2.58 |
| `2306_crimson_ravine_l7` | Paladin & Druid | L7 | No | 100.0% | 5.62 | 2.83 |
| `2306_crimson_ravine_l7` | Taldane Strike Force | L7 | No | 100.0% | 5.13 | 1.90 |
| `2203_pixie_canopy_unprep_l8` | Canonical Quartet | L8 | No | 100.0% | 4.25 | 1.48 |
| `2203_pixie_canopy_unprep_l8` | No-Cleric Rangers | L8 | No | 100.0% | 3.79 | 1.24 |
| `2203_pixie_canopy_unprep_l8` | Paladin & Druid | L8 | No | 100.0% | 3.67 | 0.84 |
| `2203_pixie_canopy_unprep_l8` | Taldane Strike Force | L8 | No | 100.0% | 4.25 | 1.01 |
| `2203_pixie_canopy_prep_l8` | Canonical Quartet | L8 | Yes (Honey-Bells + Pitch Brand) | 100.0% | 3.74 | 1.00 |
| `2203_pixie_canopy_prep_l8` | No-Cleric Rangers | L8 | Yes (Honey-Bells + Pitch Brand) | 100.0% | 3.61 | 0.99 |
| `2203_pixie_canopy_prep_l8` | Paladin & Druid | L8 | Yes (Honey-Bells + Pitch Brand) | 100.0% | 3.49 | 0.57 |
| `2203_pixie_canopy_prep_l8` | Taldane Strike Force | L8 | Yes (Honey-Bells + Pitch Brand) | 100.0% | 3.62 | 0.53 |
| `2201_cursed_castle_unprep_l9` | Canonical Quartet | L9 | No | 100.0% | 4.43 | 1.08 |
| `2201_cursed_castle_unprep_l9` | No-Cleric Rangers | L9 | No | 100.0% | 3.95 | 0.81 |
| `2201_cursed_castle_unprep_l9` | Paladin & Druid | L9 | No | 100.0% | 4.05 | 0.58 |
| `2201_cursed_castle_unprep_l9` | Taldane Strike Force | L9 | No | 100.0% | 4.34 | 0.59 |
| `2201_cursed_castle_salts_l9` | Canonical Quartet | L9 | Yes (Moon-Ward Salts) | 100.0% | 4.13 | 0.35 |
| `2201_cursed_castle_salts_l9` | No-Cleric Rangers | L9 | Yes (Moon-Ward Salts) | 100.0% | 3.60 | 0.19 |
| `2201_cursed_castle_salts_l9` | Paladin & Druid | L9 | Yes (Moon-Ward Salts) | 100.0% | 3.89 | 0.16 |
| `2201_cursed_castle_salts_l9` | Taldane Strike Force | L9 | Yes (Moon-Ward Salts) | 100.0% | 3.70 | 0.04 |
| `2401_ant_queen_unprep_l10` | Canonical Quartet | L10 | No | 100.0% | 4.48 | 1.82 |
| `2401_ant_queen_unprep_l10` | No-Cleric Rangers | L10 | No | 100.0% | 3.93 | 0.75 |
| `2401_ant_queen_unprep_l10` | Paladin & Druid | L10 | No | 100.0% | 4.15 | 1.20 |
| `2401_ant_queen_unprep_l10` | Taldane Strike Force | L10 | No | 100.0% | 4.05 | 0.49 |
| `2401_ant_queen_balm_l10` | Canonical Quartet | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 3.78 | 0.98 |
| `2401_ant_queen_balm_l10` | No-Cleric Rangers | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 3.30 | 0.35 |
| `2401_ant_queen_balm_l10` | Paladin & Druid | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 3.65 | 0.39 |
| `2401_ant_queen_balm_l10` | Taldane Strike Force | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 3.47 | 0.15 |
| `2401_cube_sentinel_prep_l10` | Canonical Quartet | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 2.69 | 0.53 |
| `2401_cube_sentinel_prep_l10` | No-Cleric Rangers | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 2.31 | 0.30 |
| `2401_cube_sentinel_prep_l10` | Paladin & Druid | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 2.49 | 0.27 |
| `2401_cube_sentinel_prep_l10` | Taldane Strike Force | L10 | Yes (Formic Balm + Pitch Brand) | 100.0% | 2.44 | 0.15 |

## Balance Observations & Tuning Applied

- **Tuning `2306` Ravine Flank Encirclement:** An initial trial with two `Orc Tough Boss` warriors alongside the `Orc Gladiator` Warchief and two `Orc Berserkers` pushed unprepared L7 canonical-quartet TPK risk to `18%` (`6.68` mean downs). Tuning the bounded encirclement flank to `1× Orc Ravine Warchief` (CR 5) + `1× Orc Tough Boss` (CR 4) + `2× Orc Berserkers` (CR 2) kept the battle intense (`5–6` rounds, `1.9–3.7` downs) while eliminating unfair L7 TPK spikes (`100%` survival across all four party builds).
- **Preparation Value Verified:** Consecrated Moon-Ward Salts reduces hero downs by `~68–93%` against `2201`'s Full-Moon Undead Host (`Wraith + 2× Ghost + 2× Wight`); Formic-Proof Chalk & Lye Balm + Pitch Brand halves hero downs in `2401`'s Queen's Chamber; and Pitch-Soaked Torch Brand + Honey-Bells materially trims rounds and downs against `2203`'s Fire-vulnerable `Treant` and `4× Sprites`.
- **Noncombat Parity:** Every site retains an equal-XP noncombat social, stealth, ritual, or parley resolution route (`100%` XP parity across the full `248,000` party XP L7→L11 arc).
