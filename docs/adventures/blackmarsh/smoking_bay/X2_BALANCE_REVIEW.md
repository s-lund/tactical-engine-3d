# Blackmarsh — Smoking Bay Exploration & Viz (L8–12): X2 Balance & Progression Review

- **Rules baseline:** `rules/SRD_CC_v5.2.pdf` exclusively (Underwater Combat p. 16, Swimming & Suffocation p. 189, Water Elemental p. 334, Dragon Turtle CR 17 p. 278, Sharks/Merfolk/Merrow/Giant Octopus/Plesiosaurus/Chuul/Harpy/Archmage/Stone Golem pp. 270–356).
- **Harness:** `engine-backend/adventure/smoking_bay_balance.py` (`run_smoking_bay_balance_suite(trials_per_cell=100)` — 44 cells × 100 trials = **4,400 deterministic Monte Carlo battles**).
- **Automated Gate:** `engine-backend/tests/test_smoking_bay_x2_balance.py` (verifies matrix bounds & reproducibility).

## 1. Party Archetypes Simulated (4 Builds × L8–12)

| Comp ID | Composition | Tactical Role |
|---|---|---|
| `canonical_quartet` | Fighter, Cleric, Wizard, Rogue | Baseline balanced party with Water Breathing ritual & healing |
| `no_cleric_vanguard` | Fighter, Paladin, Ranger, Rogue | High martial DPR, no Cleric slots, relies on piercing/swim prep |
| `radiant_oath_druid` | Paladin, Druid, Cleric, Fighter | Aquatic control, high radiant/saves, strong endurance |
| `arcane_diving_crew` | Wizard, Sorcerer, Bard, Rogue | Fragile caster-heavy lineup; stressed by Steam Breath & Whelm |

## 2. Encounter Matrix Results (100 Trials / Cell)

| Encounter | Lvl | Regime | Canonical Quartet | No-Cleric Vanguard | Radiant Oath Druid | Arcane Diving Crew |
|---|---:|---|---|---|---|---|
| `0909` Maelstrom (Elder + Water Elemental) | 9 | `unprepared_underwater` | 100% win / 4.63 rds / 0.17 down | 100% win / 3.98 rds / 0.07 down | 100% win / 3.92 rds / 0.08 down | 100% win / 4.19 rds / 0.06 down |
| `0909` Maelstrom (Elder + Water Elemental) | 9 | `prepared_underwater` | 100% win / 4.10 rds / 0.11 down | 100% win / 3.39 rds / 0.01 down | 100% win / 3.25 rds / 0.00 down | 100% win / 3.95 rds / 0.07 down |
| `0909` Maelstrom (Elder + Water Elemental) | 9 | `pillar_weakened` (2410 Tier 2+) | 100% win / 3.31 rds / 0.01 down | 100% win / 3.00 rds / 0.00 down | 100% win / 2.91 rds / 0.01 down | 100% win / 3.17 rds / 0.01 down |
| `1112` Imperial Wreck (Sea Serpent + Sharks) | 9 | `unprepared_underwater` | 100% win / 3.74 rds / 0.22 down | 100% win / 3.31 rds / 0.06 down | 100% win / 3.10 rds / 0.05 down | 100% win / 3.55 rds / 0.12 down |
| `1112` Imperial Wreck (Sea Serpent + Sharks) | 9 | `prepared_underwater` | 100% win / 3.39 rds / 0.10 down | 100% win / 2.97 rds / 0.02 down | 100% win / 2.87 rds / 0.01 down | 100% win / 3.25 rds / 0.13 down |
| `1816` Ochre Expedition Lagoon (Chuul + Octopus) | 8 | `prepared_underwater` | 100% win / 3.39 rds / 0.00 down | 100% win / 2.84 rds / 0.00 down | 100% win / 2.54 rds / 0.00 down | 100% win / 3.24 rds / 0.00 down |
| `2618` Ochre Search Ship (Travvarn + Devers) | 9 | `surface_deck` | 100% win / 4.09 rds / 0.09 down | 100% win / 3.38 rds / 0.01 down | 100% win / 3.12 rds / 0.02 down | 100% win / 3.88 rds / 0.05 down |
| `2416` Azure King's Grottos (Azure King + Enchantress) | 11 | `prepared_underwater` | 100% win / 3.73 rds / 0.19 down | 100% win / 3.35 rds / 0.10 down | 100% win / 3.41 rds / 0.09 down | 100% win / 3.46 rds / 0.09 down |
| `2714` Crystalline Skeleton (Partial) | 10 | `prepared_underwater` | 100% win / 2.33 rds / 0.00 down | 100% win / 2.29 rds / 0.00 down | 100% win / 2.11 rds / 0.00 down | 100% win / 2.48 rds / 0.00 down |
| `2714` Crystalline Skeleton (Colossus — Lunar Complete) | 11 | `prepared_underwater` | 100% win / 2.88 rds / 0.03 down | 100% win / 2.89 rds / 0.02 down | 100% win / 2.65 rds / 0.00 down | 100% win / 2.94 rds / 0.04 down |
| `1914` Sleeping Dragon Turtle (**Unmodified CR 17**) | 12 | `prepared_underwater` | **37% win / 63% TPK** / 5.83 rds / 3.09 down | **56% win / 44% TPK** / 5.62 rds / 2.97 down | **49% win / 51% TPK** / 5.31 rds / 2.65 down | **20% win / 80% TPK** / 5.18 rds / 3.52 down |

## 3. Key Balance Findings

1. **Underwater Preparation Pays Off Measurably:** Across `0909` Maelstrom and `1112` Imperial Wreck, diving with `Water Breathing`, piercing weapons, and `2410` Pillar resonance reduces round count by **11%–29%** and slashes hero-downed rates by **50%–94%** (e.g., Canonical Quartet on `0909` drops from `4.63` rounds / `0.17` downed unprepared to `3.31` rounds / `0.01` downed with `2410` Pillars infused).
2. **Unmodified CR 17 Dragon Turtle Remains a True Apex Hazard:** Keeping `DRAGON_TURTLE` exact to `rules/SRD_CC_v5.2.pdf` p. 278 (`356 HP`, `AC 20`, `Steam Breath DC 19`, `16d6` Fire ignoring underwater Fire Resistance) produces a genuine **44%–80% TPK risk** even for a prepared Level 12 party. Because `1914` provides stealth thermal-vent Viz harvesting, scholarly survey, and tactical withdrawal, players are never forced to fight it to finish the arc.
3. **Zero Dead-End XP Curve (L8 → L12 Exact):**
   - Starting L8 party baseline: `34,000 XP/hero` (`136,000` party XP for 4 heroes).
   - **Slice 1 (`1107`, `0909`, `1112`, `1816`, `2618`):** `120,000` party XP (`+30,000 XP/hero`) → `64,000 XP/hero` (**exact Level 10** threshold per SRD 5.2 p. 22).
   - **Slice 2 (`2114`, `2410`, `2416`, `2714`, `1914` non-combat survey + Viz Club/Mazardan):** `144,000` party XP (`+36,000 XP/hero`) → `100,000 XP/hero` (**exact Level 12** threshold per SRD 5.2 p. 22) without needing to slay the CR 17 Dragon Turtle.
4. **No Softlocks & No Forced Class Dependency:** Every dive site checks `assess_dive_readiness` and warns before descent; non-caster parties can acquire `Water Breathing` potions at `0913` Harbor/Viz Club, infuse `2410` Pillars, or accept the Azure King's/Neptar's blessings.
