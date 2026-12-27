# Blackmarsh — Western Wilds & Oldan Hold (L6–11) — X2 Balance Review

Date: 2026-12-27  
Harness: `engine-backend/adventure/western_wilds_balance.py` (seed `2170`, `100` trials per cell × `4` SRD 5.2 party compositions × `11` scenarios = **`4,400` deterministic trials**).  
Rules authority: `rules/SRD_CC_v5.2.pdf` exclusively (verbatim unmodified SRD stat blocks, zero creature downscaling; attribution in `NOTICE`).

## 1. Party Compositions Tested

1. `canonical_quartet` (Champion Fighter / Draconic Sorcerer / Life Cleric / Thief Rogue)
2. `no_cleric_rangers` (Barbarian / Ranger / Wizard / Monk — verifies zero mandatory-Cleric dependency)
3. `paladin_aura` (Paladin / Warlock / Bard / Druid)
4. `bolzak_company` (Fighter / Ranger / Cleric / Rogue outfitted with Bolzak/Oldan Hold martial kits)

## 2. Deterministic Monte Carlo Results (4,400 Trials)

| Scenario | Party Level | Tactical Prep | Mean Win Rate | Mean Rounds | Mean Hero Downs | Design Assessment |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| `0318_boar_valley_l6` (`Alpha Tusker` + `2× Giant Boar`) | L6 | Standard | `1.000` | `2.95` | `0.68` | Crisp opening clash; 20-ft Charge Gore & Bloodied Fury punish careless positioning. |
| `0413_cruk_kobolds_l6` (`High Chief Cruk` + `2× Sub-Chief` + `3× Kobold`) | L6 | Standard | `1.000` | `3.72` | `1.24` | Bounded grove vanguard (never 190 kobolds); Pack Tactics creates real pressure. |
| `0211_king_graptar_l7` (`King Graptar` + `2× Hobgoblin` + `2× Goblin Boss`) | L7 | Standard | `0.998` | `4.73` | `2.45` | Tense Slice 1 martial climax; Aura of Authority (+10 ft Adv) drives high-stakes attrition. |
| `0415_nixie_sisters_l7` (`3× Nixie Sister`) | L7 | Standard | `1.000` | `2.81` | `0.01` | Control-focused fey skirmish (Magic Resistance + Charm Monster DC 14 in live play). |
| `0515_lake_king_court_l8` (`Lake King` + `2× Nixie Sister`) | L8 | Standard | `1.000` | `3.59` | `0.39` | Fair optional fey ruler clash alongside the full noncombat daughter-reunion route. |
| `0105_daur_anthar_unprep_l9` (`Earth Guardian` + `Earth Elemental`) | L9 | Unprepared | `1.000` | `4.69` | `2.25` | Heavy basalt attritional siege (`336` combined HP, Rock Launch Prone). |
| `0105_daur_anthar_thunder_l9` (`Earth Guardian` + `Earth Elemental`) | L9 | Thunder-Chime Bomb | `1.000` | `3.38` | `1.04` | Exploiting SRD 5.2 Thunder Vulnerability (p. 279) cuts hero downs by `>50%` and trims `1.3` rounds. |
| `0616_ruchill_burn_l9` (`Earth Elemental` + `2× Gargoyle`) | L9 | Standard | `1.000` | `3.75` | `0.62` | Balanced gorge-bridge vault battle paired with the 50-ft gorge crossing hazard. |
| `0214_young_black_dragon_l10` (`Young Black Dragon`, CR 7) | L10 | Acid-Ward Elixir | `1.000` | `2.06` | `0.00` | Clean isolated child dragon skirmish after luring/separating it from the mother. |
| `0214_adult_black_dragon_prep_l11` (`Adult Black Dragon`, CR 14) | L11 | Acid-Ward Elixir | `0.982` | `3.12` | `1.36` | High-stakes climactic boss fight with live Acid Breath Line, Legendary Resistance, and Legendary Actions. |
| `0214_mother_and_child_lethal_l11` (`Adult` + `Young Black Dragon`) | L11 | Unprepared (Warned Apex) | `0.198` | `4.92` | `6.73` | Explicitly warned voluntary apex duel — never required for arc completion or XP parity. |

## 3. Noncombat & XP Parity Audit

Every hex provides a noncombat/diplomatic/engineering/stealth resolution earning identical XP to direct combat (`80,000` party XP across Slice 1 L6→L8; `204,000` party XP across Slice 2 L8→L11; `284,000` total), verified by `tests/test_western_wilds_operations.py` and `tests/test_western_wilds_x2_balance.py`.
