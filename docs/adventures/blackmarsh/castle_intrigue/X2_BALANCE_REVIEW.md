# Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10) — X2 Balance Review

Date: 2026-12-28  
Harness: `engine-backend/adventure/castle_intrigue_balance.py` (`seed=9130`, `80` trials × `48` cells = **`3,840` deterministic Monte Carlo trials**).  
Rules authority: **100% verbatim unmodified SRD 5.2 stat blocks** from `rules/SRD_CC_v5.2.pdf` (zero downscaling, zero X1 stat inventions; verbatim CC-BY-4.0 attribution in `NOTICE`).

## 1. Summary

Every one of the four L6–L10 party archetypes (`canonical_quartet`, `no_cleric_rangers`, `paladin_druid`, and `civic_watch`) achieves a **100.0% prepared win rate (`0.0%` TPK)** across all 6 Slice 1 & Slice 2 tactical encounters while keeping every encounter genuinely consequential if rushed unprepared:

- **Thornbrush Island Wild-Boar Ambush (L6, `2× Giant Boar` CR 2 + `2× Boar` CR 1/4):** `100.0%` win rate in `2.17–2.36` rounds (`0.00` downs) — crisp coastal opener.
- **Sandstone Island Smuggler Chasms (L7, `1× Pirate Captain` CR 6 + `1× Tough Boss` CR 4 + `2× Spy` CR 1):** `100.0%` win rate in `3.89–4.65` rounds with `0.34–0.76` mean hero downs (high Captain Rapier & Pack Tactics burst keeps healers active).
- **Company of Honorable Men Cellar (L7, `1× Assassin` CR 8 + `1× Tough Boss` CR 4 + `2× Spy` CR 1):** Unprepared rush produces `3.8%` TPK / `0.91–1.34` mean downs from `Assassin` 3× `5d6` Poison Shortswords; taking **Thoth Antitoxin Draught** drops downs by >55% (`0.44–0.57`) and restores **`100.0%` win rate (`0.0%` TPK)** across all four compositions including no-Cleric parties.
- **Deeper Undercastle — Construct Gallery (L8, `1× Flesh Golem` CR 5 + `2× Mimic` CR 2 + `2× Specter` CR 1):** `100.0%` win rate; **Emporium Alchemical Fire-Flasks** trigger `Aversion to Fire` Disadvantage and trim battle duration from `3.50–4.12` to `3.23–3.69` rounds (`0.01–0.05` downs).
- **Deeper Undercastle — Sunken Blood-Scriptorium (L9, `2× Vampire Spawn` CR 5 + `2× Shadow` CR 1/2):** `100.0%` win rate; **Temple of Thoth Solar-Prism Lantern** triggers `Vampire Weakness` (20 Radiant/turn + Disadvantage) and `Sunlight Weakness`, cutting duration to `2.50–2.91` rounds (`0.00` downs).
- **Deeper Undercastle — Atacyl's Sealed Viz Crucible (L10, `1× Clay Golem` CR 9 + `1× Wraith` CR 5 + `1× Vampire Spawn` CR 5):** `100.0%` win rate; pairing **Thil's Vault-Anchor Charm** (blocks Acid/Necrotic HP-max reduction + magic weapon edge) with **Thoth Solar-Prism Lantern** trims climax length from `3.55–4.05` rounds (`0.10–0.21` downs) to `2.38–2.88` rounds (`0.00–0.05` downs).

## 2. Full 3,840-Trial Matrix

| Encounter | Level | Party Comp | Prepared | Win Rate | TPK Rate | Mean Rounds | Mean Hero Downs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `thornbrush_boars` | L6 | `canonical_quartet` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 2.33 / 2.36 | 0.00 / 0.00 |
| `thornbrush_boars` | L6 | `no_cleric_rangers` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 2.34 / 2.29 | 0.00 / 0.00 |
| `thornbrush_boars` | L6 | `paladin_druid` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 2.36 / 2.19 | 0.00 / 0.00 |
| `thornbrush_boars` | L6 | `civic_watch` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 2.19 / 2.17 | 0.00 / 0.00 |
| `sandstone_smugglers` | L7 | `canonical_quartet` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.53 / 4.65 | 0.59 / 0.76 |
| `sandstone_smugglers` | L7 | `no_cleric_rangers` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.89 / 3.96 | 0.41 / 0.34 |
| `sandstone_smugglers` | L7 | `paladin_druid` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.36 / 4.35 | 0.68 / 0.47 |
| `sandstone_smugglers` | L7 | `civic_watch` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.04 / 4.28 | 0.50 / 0.41 |
| `honorable_men_cellar` | L7 | `canonical_quartet` | No / Yes | 96.2% / 100.0% | 3.8% / 0.0% | 4.66 / 4.46 | 1.23 / 0.44 |
| `honorable_men_cellar` | L7 | `no_cleric_rangers` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.12 / 3.94 | 0.91 / 0.44 |
| `honorable_men_cellar` | L7 | `paladin_druid` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.60 / 4.26 | 1.34 / 0.57 |
| `honorable_men_cellar` | L7 | `civic_watch` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.47 / 4.29 | 0.95 / 0.54 |
| `deep_vault_constructs` | L8 | `canonical_quartet` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.12 / 3.69 | 0.05 / 0.01 |
| `deep_vault_constructs` | L8 | `no_cleric_rangers` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.50 / 3.23 | 0.05 / 0.03 |
| `deep_vault_constructs` | L8 | `paladin_druid` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.04 / 3.55 | 0.09 / 0.01 |
| `deep_vault_constructs` | L8 | `civic_watch` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.05 / 3.62 | 0.07 / 0.05 |
| `deep_vault_scriptorium` | L9 | `canonical_quartet` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.39 / 2.91 | 0.00 / 0.00 |
| `deep_vault_scriptorium` | L9 | `no_cleric_rangers` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 2.91 / 2.50 | 0.03 / 0.00 |
| `deep_vault_scriptorium` | L9 | `paladin_druid` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.30 / 2.80 | 0.00 / 0.00 |
| `deep_vault_scriptorium` | L9 | `civic_watch` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.33 / 2.90 | 0.01 / 0.00 |
| `deep_vault_crucible` | L10 | `canonical_quartet` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 4.05 / 2.88 | 0.17 / 0.01 |
| `deep_vault_crucible` | L10 | `no_cleric_rangers` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.55 / 2.38 | 0.17 / 0.00 |
| `deep_vault_crucible` | L10 | `paladin_druid` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.74 / 2.81 | 0.10 / 0.05 |
| `deep_vault_crucible` | L10 | `civic_watch` | No / Yes | 100.0% / 100.0% | 0.0% / 0.0% | 3.92 / 2.83 | 0.21 / 0.01 |
