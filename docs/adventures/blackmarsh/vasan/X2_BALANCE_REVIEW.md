# Blackmarsh — Vasan Succession & Coastal Conflict: X2 Balance Review

Date: 11 December 2026

Harness: [`engine-backend/adventure/vasan_balance.py`](../../../../engine-backend/adventure/vasan_balance.py)

Verification Suite: [`engine-backend/tests/test_vasan_x2_balance.py`](../../../../engine-backend/tests/test_vasan_x2_balance.py)

Scope: **8,800 deterministic seeded combat & duel trials** (100 seeds × 88 scenarios across 4 L6–L10 party builds × 6 Vasan encounters × 3–4 tactical regimes).

Rules baseline: `rules/SRD_CC_v5.2.pdf` exclusively (no downscaling of `King Ragnar` `Ftr9`, `Chief Yngvar` `Ftr12`, `Egil Longhair` `Ftr8`, or `Giant Crab` 3d8).

---

## 1. Party Compositions Tested (L6–L10)

| Comp ID | Roster | Healing / Ward / Support Access |
| --- | --- | --- |
| `canonical_quartet` | Champion Fighter (`ada`), Draconic Sorcerer (`ember`), Life Cleric (`dawn`), Thief Rogue (`shade`) | Full Life Cleric healing & buff support |
| `no_cleric_vanguard` | Berserker Barbarian (`tor`), Evoker Wizard (`lyra`), Hunter Ranger (`kestrel`), Open Hand Monk (`shen`) | **Zero Cleric / Zero Paladin** — tests non-healer survival via sabotage, holmgang yield, and Tavis (`1515`) restoration |
| `radiant_oath` | Devotion Paladin (`valen`), Lore Bard (`mira`), Fiend Warlock (`vex`), Land Druid (`rowan`) | Paladin save aura + Bard/Druid healing |
| `coastal_skirmishers` | Champion Fighter (`bren`), Thief Rogue (`finn`), Life Cleric (`sola`), Hunter Ranger (`aryn`) | High-mobility skirmish + Life Cleric support |

---

## 2. Quantitative 8,800-Trial Results (`seeds=100`)

### A. Slice 1 Coastal Encounters (L6–L7)

| Encounter (Target Level) | Regime | Win / Yield / Retreat / TPK (Range Across 4 Builds) | Mean Rounds | Key Tactical Telemetry |
| --- | --- | --- | --- | --- |
| **`supply_cove_2015`** (L6) — `1 Berserker` + `4 Warrior Infantry` | `unprepared_direct` | `1.00 / 0.00 / 0.00 / 0.00` | `2.1–2.6` | `Bloodied Frenzy` fires `0.25–0.48`/fight; HP left `94%–96%` |
| | `tactical_prepared` | `1.00 / 0.00 / 0.00 / 0.00` | `1.0–1.1` | Sabotaged/ambushed lookout (`3 Warrior Infantry`); `100%` HP left |
| | `scouting_withdrawal` | `0.00 / 0.00 / 1.00 / 0.00` | `2.0` | Clean coastal retreat (`97%–98%` HP left) |
| **`crab_shoals_2706`** (L6) — `1 Reef Crab Matriarch` + `4 Giant Crabs` | `unprepared_direct` | `1.00 / 0.00 / 0.00 / 0.00` | `2.9–4.0` | `1.06–1.74` grappled turns; `0.20–0.47` downs; `78%–87%` HP left |
| | `tactical_prepared` | `1.00 / 0.00 / 0.00 / 0.00` | `2.8–3.3` | Active grapple escape drops downs to `0.00–0.01`; `88%–93%` HP left |
| | `scouting_withdrawal` | `0.00 / 0.00 / 1.00 / 0.00` | `2.0` | Clean withdrawal to longboat (`93%–95%` HP left) |
| **`egil_beachhead_1406`** (L7) — `Egil Longhair` (`Ftr8`) + vanguard | `unprepared_direct` | `0.01–0.08 / 0.00 / 0.00 / 0.92–0.99` | `7.7–8.6` | **Unweakened 5-raider beachhead rush causes 92%–99% TPK** |
| | `tactical_prepared` | `0.96–1.00 / 0.00 / 0.00 / 0.00–0.04` | `5.2–5.8` | **`2015` sabotage + `1515`/`2707` warning cuts vanguard → 96%–100% win** (`no_cleric_vanguard` `0.04` TPK / `49%` HP left; healer comps `81%–83%` HP left) |
| | `holmgang_yield` | `0.00–0.01 / 0.99–1.00 / 0.00 / 0.00` | `2.1–2.5` | Honorable duel challenge ends raid without TPK (`86%–89%` HP left) |
| | `scouting_withdrawal` | `0.00 / 0.00 / 1.00 / 0.00` | `2.0` | Safe coastal disengagement (`82%–85%` HP left) |

### B. Slice 2 Succession Encounters (L8–L10)

| Encounter (Target Level) | Regime | Win / Yield / Retreat / TPK (Range Across 4 Builds) | Mean Rounds | Key Tactical Telemetry |
| --- | --- | --- | --- | --- |
| **`daretop_skirmish_2704`** (L8) — `Hamdir` (`Ftr7`) + `2 Berserkers` | `unprepared_direct` | `1.00 / 0.00 / 0.00 / 0.00` | `3.8–4.4` | `0.31–0.48` downs; `77%–81%` HP left |
| | `tactical_prepared` | `1.00 / 0.00 / 0.00 / 0.00` | `3.7–4.0` | `0.00–0.03` downs; `83%–91%` HP left |
| | `holmgang_yield` | `0.01–0.14 / 0.86–0.99 / 0.00 / 0.00` | `1.6–1.9` | Quick non-lethal submission (`96%–97%` HP left) |
| | `scouting_withdrawal` | `0.00 / 0.00 / 1.00 / 0.00` | `2.0` | Safe Daretop exit (`93%–95%` HP left) |
| **`taldane_ragnar_2505`** (L9) — `King Ragnar` (`Ftr9`) + Huscarls | `unprepared_direct` | `0.89–1.00 / 0.00 / 0.00 / 0.00–0.11` | `5.8–8.2` | `1.16–2.03` downs; `41%–60%` HP left |
| | `tactical_prepared` | `1.00 / 0.00 / 0.00 / 0.00` | `4.0–4.5` | `0.02–0.14` downs; `78%–89%` HP left |
| | `holmgang_yield` | `0.00–0.04 / 0.96–1.00 / 0.00 / 0.00` | `2.2–2.6` | Honor duel yields cleanly (`91%–92%` HP left) |
| | `scouting_withdrawal` | `0.00 / 0.00 / 1.00 / 0.00` | `2.0` | Safe withdrawal (`88%–90%` HP left) |
| **`gamla_yngvar_2509`** (L10) — `Chief Yngvar` (`Ftr12`) + Huscarls | `unprepared_direct` | `0.10–0.49 / 0.00 / 0.00 / 0.51–0.90` | `8.9–10.1` | **Unprepared Thingstead brawl vs Ftr12 warlord causes 51%–90% TPK** |
| | `tactical_prepared` | `0.99–1.00 / 0.00 / 0.00 / 0.00–0.01` | `4.7–5.1` | Flanking/sabotage/Daretop isolation → `99%–100%` win (`58%–82%` HP left) |
| | `holmgang_yield` | `0.00–0.01 / 0.99–1.00 / 0.00 / 0.00` | `2.7–3.1` | Formal holmgang ends on Yngvar's yield at `<= 42 HP` (`82%–84%` HP left) |
| | `scouting_withdrawal` | `0.00 / 0.00 / 1.00 / 0.00` | `2.0` | Clean Thingstead retreat (`84%–87%` HP left) |

---

## 3. Design & Mitigation Conclusions (Applied Directly in Phase V4)

1. **`2015` Sabotage & `1515`/`2707` Warnings Are Mechanically Meaningful (Not Flavor Text):** Charging `1406` blindly against unweakened raiders (`92%–99%` TPK) vs. breaking `2015` supply guards/provisions and warning Ysby/Tavis (`96%–100%` win) makes reconnaissance and supply disruption decisive without nerfing Egil Longhair (`Ftr8`).
2. **`Chief Yngvar` (`Ftr12`, CR 9) Stays Appropriately Formidable:** Unprepared direct brawls against Yngvar and his full Gamla guard cause `51%–90%` TPK even at L10, validating **Grill Q3**: Daretop political isolation (`2704`), **Honor Holmgang** (`<= 25% HP` yield), Thingstead accord mediation, and safe withdrawal give every party build (including `no_cleric_vanguard`) clear counterplay.
3. **No-Cleric Parity:** `Tavis` (`1515`, `Clr8`) supplies shrine healing, `Lesser Restoration`, and coastal scroll access (`Daylight`, `Revivify`, `Lesser Restoration`), offsetting the `4%` unprepared/prepared wear seen on `no_cleric_vanguard`.
4. **Giant Crab Grapple Identity (`2706`):** Exact `Giant Crab` (`3d8`, Claw Grapple DC 11) + `Reef Crab Matriarch` (`DC 14`) creates `1.06–1.74` grappled hero-turns per bout while staying `0% TPK` as an L6 sporting/renown encounter.

---

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
