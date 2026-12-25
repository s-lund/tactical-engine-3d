# Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10) — X2 Quantitative Balance Review

Date: 2026-12-25  
Harness: `engine-backend/adventure/ostrobard_balance.py` (`seed=1305`, `200` trials × `24` cells = **4,800** deterministic seeded trials)  
Rules authority: `rules/SRD_CC_v5.2.pdf` (`Centaur Trooper` p. 269, `Hippogriff` p. 295, `Griffon` p. 292, `Roc` CR 11 p. 317; verbatim attribution in `NOTICE`).

## 1. Zero-Downscaling Verification

All unmodified SRD 5.2 monsters preserve exact printed AC, HP, Speed/Fly, Attack bonuses, damage dice, and signature traits:
- **Centaur Trooper (CR 2, p. 269):** AC 16, HP 45, Multiattack 2× Pike (+6, 1d10+4) / Longbow (+4, 1d8+2), Bonus Action **Trampling Charge** (Recharge 5–6, DC 14 STR, 1d6+4 Bludgeoning + Prone, no OA).
- **Hippogriff (CR 1, p. 295):** AC 11, HP 26, Fly 60 ft, **Flyby** (no OA), Multiattack 2× Rend (+5, 1d8+3).
- **Griffon (CR 2, p. 292):** AC 12, HP 59, Fly 80 ft, Multiattack 2× Rend (+6, 1d8+4 Piercing + Medium/smaller Grappled escape DC 14).
- **Roc (CR 11, p. 317):** AC 15, HP 248, Fly 120 ft, Initiative +8, Multiattack Beak (+13, 3d12+9) + Talons (+13, 4d6+9 + Grappled/Restrained escape DC 19), Bonus Action **Swoop** (Recharge 5–6, lift & drop for falling damage + Prone, mitigated by `Feather Fall`).

## 2. Monte Carlo Matrix (4,800 Trials Across 4 Party Compositions)

| Scenario | Party Comp | Level | Win Rate | TPK Rate | Mean Rounds | Mean Hero Downs |
| --- | --- | --- | --- | --- | --- | --- |
| `1103_centaur_vanguard_l5` (Captain + 2 Troopers) | `canonical_quartet` | L5 | 97.5% | 2.5% | 5.3 | 0.95 |
| `1103_centaur_vanguard_l5` | `no_cleric_rangers` | L5 | 99.5% | 0.5% | 4.7 | 0.69 |
| `1103_centaur_vanguard_l5` | `paladin_skirmish` | L5 | 100.0% | 0.0% | 5.4 | 1.22 |
| `1103_centaur_vanguard_l5` | `dragonbane_ranged` | L5 | 100.0% | 0.0% | 5.1 | 0.55 |
| `1503_hippogriff_flock_l5` (4 Hippogriffs) | `canonical_quartet` | L5 | 100.0% | 0.0% | 2.7 | 0.01 |
| `1503_hippogriff_flock_l5` | `no_cleric_rangers` | L5 | 100.0% | 0.0% | 2.5 | 0.01 |
| `1503_hippogriff_flock_l5` | `paladin_skirmish` | L5 | 100.0% | 0.0% | 2.9 | 0.03 |
| `1503_hippogriff_flock_l5` | `dragonbane_ranged` | L5 | 100.0% | 0.0% | 2.7 | 0.00 |
| `1302_camden_mine_raiders_l7` (Boss + Raider + 2 Griffons) | `canonical_quartet` | L7 | 100.0% | 0.0% | 6.1 | 0.54 |
| `1302_camden_mine_raiders_l7` | `no_cleric_rangers` | L7 | 100.0% | 0.0% | 5.3 | 0.34 |
| `1302_camden_mine_raiders_l7` | `paladin_skirmish` | L7 | 100.0% | 0.0% | 6.0 | 0.60 |
| `1302_camden_mine_raiders_l7` | `dragonbane_ranged` | L7 | 100.0% | 0.0% | 5.9 | 0.26 |
| `1706_lone_roc_prepared_l9` (1 Roc + Dragonbane Prep) | `canonical_quartet` | L9 | 99.5% | 0.5% | 4.2 | 0.97 |
| `1706_lone_roc_prepared_l9` | `no_cleric_rangers` | L9 | 100.0% | 0.0% | 3.4 | 0.51 |
| `1706_lone_roc_prepared_l9` | `paladin_skirmish` | L9 | 100.0% | 0.0% | 4.1 | 0.81 |
| `1706_lone_roc_prepared_l9` | `dragonbane_ranged` | L9 | 100.0% | 0.0% | 4.1 | 1.07 |
| `1706_lone_roc_unprepared_l8` (1 Roc, Unprepared) | `canonical_quartet` | L8 | 92.0% | 8.0% | 5.3 | 2.17 |
| `1706_lone_roc_unprepared_l8` | `no_cleric_rangers` | L8 | 96.5% | 3.5% | 4.4 | 1.37 |
| `1706_lone_roc_unprepared_l8` | `paladin_skirmish` | L8 | 99.5% | 0.5% | 5.1 | 1.98 |
| `1706_lone_roc_unprepared_l8` | `dragonbane_ranged` | L8 | 97.5% | 2.5% | 5.2 | 2.22 |
| `1706_two_rocs_unprepared_l9` (2 Rocs — Lethality Proof) | `canonical_quartet` | L9 | 0.5% | 99.5% | 4.9 | 6.03 |
| `1706_two_rocs_unprepared_l9` | `no_cleric_rangers` | L9 | 5.0% | 95.0% | 5.2 | 5.62 |
| `1706_two_rocs_unprepared_l9` | `paladin_skirmish` | L9 | 11.0% | 89.0% | 6.2 | 8.02 |
| `1706_two_rocs_unprepared_l9` | `dragonbane_ranged` | L9 | 7.0% | 93.0% | 5.5 | 7.23 |

## 3. Balance Conclusions & Design Proof

1. **Slice 1 (`1103` & `1503`):** Bounded Centaur vanguard delivers real L5 martial tension (`0.55–1.22` hero downs, `97.5%–100%` win rate), while peaceful Sylvan/Elvish parley and cattle-scatter recovery offer full XP parity. Bounded 4-Hippogriff farm defense is a crisp L5 skirmish alongside the Rednut river-lure noncombat route.
2. **Slice 2 (`1302` & `1706`):** Camden mine defense (`Ironhills Raider Boss + Raider + 2 Griffons`) yields a durable 5–6 round L7 fight (`0.26–0.60` downs). At `1706`, **two simultaneous CR 11 Rocs cause 89%–99.5% TPK at L9**, proving why the 300-yard Charred Roc reconnaissance perimeter and Ethanfeld Dragonbane Ridge-Volley flare distraction (isolating **one** unmodified CR 11 Roc → `99.5%–100%` prepared L9 win rate, `0.51–1.07` downs) are essential to keep unmodified SRD 5.2 stats fair and lethal.
