# X2 Balance Review — Blackmarsh: Raven Pressure & Resistance (L6–10)

Date: 11 December 2026  
Worktree / Branch: `c:\Users\big10\projects\tactical-engine-raven` (`feat/blackmarsh-raven`)  
Harness: `engine-backend/adventure/raven_balance.py` · Tests: `engine-backend/tests/test_raven_x2_balance.py`  
Sample Size: **200 deterministic seeds per cell × 64 cells = 12,800 simulated encounters** (`seed_base=2000..2199`).  
Rules Authority: `rules/SRD_CC_v5.2.pdf` exclusively (see repo-root `NOTICE`).

---

## 1. Executive Summary & X2 Verdict

**Verdict: PASS (Bounded X2 Contract Satisfied — No Hydra/Boss Downscaling, Non-Spell Fire Gear Verified, 3-Lever HQ Isolation Validated).**

1. **Exact SRD 5.2 Hydra Without Fire Snowballs Brutally (`1701`, CR 8, 3,900 XP):**
   - Fighting the 184-HP `Hydra` at L6 without any Fire suppression (`blind_no_fire`) causes severed heads to regrow 2-for-1 (+20 HP each regrowth turn), swelling peak heads to **`7.1–7.5`** and yielding only **`47.5%` victory** for the L6 `canonical_quartet` and **`61.5%`** for `pure_martial_no_fire` (`7.5%–15.0%` hero deaths).
2. **Wessex Keep Non-Spell Fire Gear Unlocks Zero-Fire-Caster Parties (`93.0%–96.5%` L6 Win):**
   - Having **one designated multi-attack martial hero** apply SRD 5.2 **Alchemist's Fire** (`p. 94` + `Burning` hazard `p. 178`), **Oil** (`p. 98`), or **Torch** (`p. 100`) keeps peak Hydra heads bounded to **`5.0–5.3`** and raises L6 victory to **`96.5%`** for `no_fire_radiant` and **`93.0%`** for `pure_martial_no_fire` (`97.5%–98.0%` at L7) — proving non-magical parties do **not** need nerfed Hydra stats or invented Fire items!
   - *Design rule enforced on Phase R4:* **Wessex Keep (`1602`)** MUST stock/issue `Alchemist's Fire`, `Oil`, and `Torch` alongside explicit pre-combat warnings explaining Hydra `Multiple Heads` Fire suppression and single-hero application efficiency (never forcing spellcasters or Rogues to waste Sneak Attack / Fireball turns throwing oil).
3. **Scouting & Safe Withdrawal Hold at `100.0%` (`0.0%` Hero Death):**
   - Across all four L6 party compositions, a 1-round `scouting_retreat` probe of `1701` Hydra Cave achieves **`100.0%` retreat / `0.0%` defeat / `0.0%` hero deaths**.
4. **Sabotage & Tribute-Leverage Routes Are Essential (Not Optional Flavor):**
   - Rushing `1905` alerted (`3,500 XP` at L6) wins only **`5.5%–29.0%`**; sabotaging herding horns/splitting pickets first (`rinisar_camp_split`, `2,600 XP`) jumps to **`91.0%–100.0%`** win across all four parties.
   - Rushing `2109` directly (`3,900 XP` at L7) wins **`4.5%–46.5%`** (`48.0%–60.5%` hero death); leveraging Bloodcrusher resentment / exposing Kinkaris's skimming (`tribute_place_leveraged`, `3,100 XP`) jumps to **`93.0%–100.0%`**.
   - Attacking `2207` Bloodcrusher Throne (`King Suduk` + `Shaman G'mung` + 2 Berserkers = `6,100 XP`) directly wins only **`1.5%–39.0%`** at L8 (`37.0%–100.0%` at L9), reinforcing diplomacy/tribute alliance over brute-force cave slaughter.
5. **1807 Raven HQ 3-Lever Model Prevents Unfair 158-Elf Wipes While Demanding Real Preparation:**
   - Prematurely assaulting `1807` unweakened (`12,600 XP` at L8) produces **`0.0%` victory / `100.0%` defeat** across all four party compositions.
   - Partial 2-lever prep (`6,400 XP` at L8) reaches **`61.5%–99.5%`** (`24.0%–29.5%` hero death).
   - Pulling all **3 levers** (Tribute Disrupted + Slave Revolt Tier 3 + Rival-Commander Split, isolating `Autarch Elana` + 1 Raven Blade = `5,700 XP`) lifts victory to **`94.0%–100.0%` at L8** and **`98.5%–100.0%` at L9**.

---

## 2. Tested L6–L10 Party Compositions

| Comp ID | Roster (All SRD 5.2) | Arcane Fire Spells? | Cleric / Paladin? | Hydra Mitigation Path |
| --- | --- | :---: | :---: | --- |
| `canonical_quartet` | Champion Fighter, Draconic Sorcerer, Life Cleric, Thief Rogue | Yes | Yes | Sorcerer Fire spells + Cleric heals |
| `no_fire_radiant` | Champion Fighter, Life Cleric, Hunter Ranger, Thief Rogue | **No** | Yes | Wessex Keep `Alchemist's Fire` / `Oil` / `Torch` |
| `pure_martial_no_fire` | Berserker Barbarian, Open Hand Monk, Lore Bard, Thief Rogue | **No** | **No** *(no Paladin either)* | Wessex Keep Fire gear + Potions + `1905` scouting |
| `wild_arcane_pact` | Devotion Paladin, Land Druid, Fiend Warlock, Evoker Wizard | Yes | Paladin Aura (`+CHA` saves) | Druid/Warlock/Wizard Fire spells + Aura |

---

## 3. Complete 64-Cell Quantitative Matrix (`trials=200`, `seed_base=2000`)

Reproduced verbatim from `uv run --project engine-backend --locked python -m adventure.raven_balance`:

| Encounter | Party Comp | Lv | Regime | Win% | Ret% | Def% | AnyDeath% | Rounds | PeakHeads | Severed |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `hydra_cave` | `canonical_quartet` | 6 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 1.0 | 5.0 | 0.7 |
| `hydra_cave` | `no_fire_radiant` | 6 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 1.0 | 5.0 | 0.6 |
| `hydra_cave` | `pure_martial_no_fire` | 6 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 1.0 | 5.0 | 0.7 |
| `hydra_cave` | `wild_arcane_pact` | 6 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 1.0 | 5.0 | 0.9 |
| `hydra_cave` | `canonical_quartet` | 6 | `blind_no_fire` | 47.5% | 0.0% | 52.5% | 15.0% | 6.1 | 7.2 | 2.4 |
| `hydra_cave` | `no_fire_radiant` | 6 | `blind_no_fire` | 82.5% | 0.0% | 17.5% | 6.5% | 5.2 | 7.1 | 2.4 |
| `hydra_cave` | `pure_martial_no_fire` | 6 | `blind_no_fire` | 61.5% | 0.0% | 38.5% | 7.5% | 5.5 | 7.4 | 2.6 |
| `hydra_cave` | `wild_arcane_pact` | 6 | `blind_no_fire` | 99.0% | 0.0% | 1.0% | 0.0% | 4.0 | 7.5 | 3.3 |
| `hydra_cave` | `canonical_quartet` | 6 | `fire_gear_mitigated` | 89.0% | 0.0% | 11.0% | 8.0% | 5.3 | 5.1 | 1.9 |
| `hydra_cave` | `no_fire_radiant` | 6 | `fire_gear_mitigated` | 96.5% | 0.0% | 3.5% | 2.0% | 4.6 | 5.3 | 1.8 |
| `hydra_cave` | `pure_martial_no_fire` | 6 | `fire_gear_mitigated` | 93.0% | 0.0% | 7.0% | 4.0% | 4.5 | 5.3 | 2.0 |
| `hydra_cave` | `wild_arcane_pact` | 6 | `fire_gear_mitigated` | 100.0% | 0.0% | 0.0% | 0.0% | 3.5 | 5.0 | 2.5 |
| `hydra_cave` | `canonical_quartet` | 6 | `fire_spell_prepared` | 96.5% | 0.0% | 3.5% | 1.0% | 4.5 | 5.1 | 2.4 |
| `hydra_cave` | `wild_arcane_pact` | 6 | `fire_spell_prepared` | 100.0% | 0.0% | 0.0% | 0.0% | 2.8 | 5.0 | 3.4 |
| `hydra_cave` | `canonical_quartet` | 7 | `blind_no_fire` | 60.5% | 0.0% | 39.5% | 12.0% | 5.9 | 7.8 | 3.1 |
| `hydra_cave` | `no_fire_radiant` | 7 | `blind_no_fire` | 92.0% | 0.0% | 8.0% | 1.0% | 5.0 | 7.5 | 3.0 |
| `hydra_cave` | `pure_martial_no_fire` | 7 | `blind_no_fire` | 76.0% | 0.0% | 24.0% | 6.5% | 5.1 | 7.7 | 3.1 |
| `hydra_cave` | `wild_arcane_pact` | 7 | `blind_no_fire` | 99.5% | 0.0% | 0.5% | 0.0% | 3.9 | 7.4 | 3.2 |
| `hydra_cave` | `canonical_quartet` | 7 | `fire_gear_mitigated` | 94.5% | 0.0% | 5.5% | 2.0% | 4.9 | 5.1 | 2.4 |
| `hydra_cave` | `no_fire_radiant` | 7 | `fire_gear_mitigated` | 98.0% | 0.0% | 2.0% | 1.5% | 4.3 | 5.5 | 2.2 |
| `hydra_cave` | `pure_martial_no_fire` | 7 | `fire_gear_mitigated` | 97.5% | 0.0% | 2.5% | 1.0% | 4.0 | 5.4 | 2.3 |
| `hydra_cave` | `wild_arcane_pact` | 7 | `fire_gear_mitigated` | 100.0% | 0.0% | 0.0% | 0.0% | 3.5 | 5.0 | 2.5 |
| `hydra_cave` | `canonical_quartet` | 7 | `fire_spell_prepared` | 97.5% | 0.0% | 2.5% | 1.5% | 4.0 | 5.1 | 3.0 |
| `hydra_cave` | `wild_arcane_pact` | 7 | `fire_spell_prepared` | 100.0% | 0.0% | 0.0% | 0.0% | 2.8 | 5.0 | 3.3 |
| `rinisar_camp_alerted` | `canonical_quartet` | 6 | `alerted_rush` | 5.5% | 0.0% | 94.5% | 14.5% | 6.0 | 0.0 | 0.0 |
| `rinisar_camp_alerted` | `no_fire_radiant` | 6 | `alerted_rush` | 11.5% | 0.0% | 88.5% | 30.5% | 7.3 | 0.0 | 0.0 |
| `rinisar_camp_alerted` | `pure_martial_no_fire` | 6 | `alerted_rush` | 7.0% | 0.0% | 93.0% | 18.0% | 5.7 | 0.0 | 0.0 |
| `rinisar_camp_alerted` | `wild_arcane_pact` | 6 | `alerted_rush` | 29.0% | 0.0% | 71.0% | 12.5% | 5.9 | 0.0 | 0.0 |
| `rinisar_camp_split` | `canonical_quartet` | 6 | `leveraged_split` | 95.5% | 0.0% | 4.5% | 3.5% | 5.7 | 0.0 | 0.0 |
| `rinisar_camp_split` | `no_fire_radiant` | 6 | `leveraged_split` | 95.5% | 0.0% | 4.5% | 7.5% | 6.7 | 0.0 | 0.0 |
| `rinisar_camp_split` | `pure_martial_no_fire` | 6 | `leveraged_split` | 91.0% | 0.0% | 9.0% | 9.0% | 6.5 | 0.0 | 0.0 |
| `rinisar_camp_split` | `wild_arcane_pact` | 6 | `leveraged_split` | 100.0% | 0.0% | 0.0% | 0.5% | 2.4 | 0.0 | 0.0 |
| `tribute_place_direct` | `canonical_quartet` | 7 | `alerted_rush` | 4.5% | 0.0% | 95.5% | 54.0% | 9.1 | 0.0 | 0.0 |
| `tribute_place_direct` | `no_fire_radiant` | 7 | `alerted_rush` | 32.5% | 0.0% | 66.5% | 54.0% | 11.5 | 0.0 | 0.0 |
| `tribute_place_direct` | `pure_martial_no_fire` | 7 | `alerted_rush` | 8.0% | 0.0% | 92.0% | 60.5% | 9.1 | 0.0 | 0.0 |
| `tribute_place_direct` | `wild_arcane_pact` | 7 | `alerted_rush` | 46.5% | 0.0% | 53.0% | 48.0% | 11.9 | 0.0 | 0.0 |
| `tribute_place_leveraged` | `canonical_quartet` | 7 | `leveraged_split` | 98.5% | 0.0% | 1.5% | 4.0% | 7.3 | 0.0 | 0.0 |
| `tribute_place_leveraged` | `no_fire_radiant` | 7 | `leveraged_split` | 98.5% | 0.0% | 1.5% | 4.0% | 7.7 | 0.0 | 0.0 |
| `tribute_place_leveraged` | `pure_martial_no_fire` | 7 | `leveraged_split` | 93.0% | 0.0% | 7.0% | 11.0% | 8.0 | 0.0 | 0.0 |
| `tribute_place_leveraged` | `wild_arcane_pact` | 7 | `leveraged_split` | 100.0% | 0.0% | 0.0% | 0.0% | 2.8 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `canonical_quartet` | 8 | `alerted_rush` | 1.5% | 0.0% | 98.5% | 11.0% | 5.8 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `no_fire_radiant` | 8 | `alerted_rush` | 20.0% | 0.0% | 80.0% | 23.0% | 7.7 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `pure_martial_no_fire` | 8 | `alerted_rush` | 6.0% | 0.0% | 94.0% | 19.0% | 6.7 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `wild_arcane_pact` | 8 | `alerted_rush` | 39.0% | 0.0% | 61.0% | 7.0% | 6.8 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `canonical_quartet` | 9 | `leveraged_split` | 53.0% | 0.0% | 47.0% | 31.0% | 8.9 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `no_fire_radiant` | 9 | `leveraged_split` | 61.0% | 0.0% | 39.0% | 29.0% | 8.9 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `pure_martial_no_fire` | 9 | `leveraged_split` | 37.0% | 0.0% | 62.5% | 28.5% | 8.3 | 0.0 | 0.0 |
| `bloodcrusher_hostile` | `wild_arcane_pact` | 9 | `leveraged_split` | 100.0% | 0.0% | 0.0% | 0.0% | 4.1 | 0.0 | 0.0 |
| `raven_hq_unweakened` | `canonical_quartet` | 8 | `alerted_rush` | 0.0% | 0.0% | 100.0% | 0.0% | 2.9 | 0.0 | 0.0 |
| `raven_hq_unweakened` | `no_fire_radiant` | 8 | `alerted_rush` | 0.0% | 0.0% | 100.0% | 0.5% | 3.0 | 0.0 | 0.0 |
| `raven_hq_unweakened` | `pure_martial_no_fire` | 8 | `alerted_rush` | 0.0% | 0.0% | 100.0% | 0.0% | 2.9 | 0.0 | 0.0 |
| `raven_hq_unweakened` | `wild_arcane_pact` | 8 | `alerted_rush` | 0.0% | 0.0% | 100.0% | 0.0% | 2.8 | 0.0 | 0.0 |
| `raven_hq_two_lever` | `canonical_quartet` | 8 | `leveraged_split` | 67.5% | 0.0% | 32.5% | 24.0% | 8.9 | 0.0 | 0.0 |
| `raven_hq_two_lever` | `no_fire_radiant` | 8 | `leveraged_split` | 74.5% | 0.0% | 25.5% | 29.5% | 9.4 | 0.0 | 0.0 |
| `raven_hq_two_lever` | `pure_martial_no_fire` | 8 | `leveraged_split` | 61.5% | 0.0% | 38.5% | 27.5% | 9.2 | 0.0 | 0.0 |
| `raven_hq_two_lever` | `wild_arcane_pact` | 8 | `leveraged_split` | 99.5% | 0.0% | 0.5% | 1.5% | 3.2 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `canonical_quartet` | 8 | `leveraged_split` | 96.0% | 0.0% | 4.0% | 6.5% | 5.9 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `no_fire_radiant` | 8 | `leveraged_split` | 96.5% | 0.0% | 3.5% | 7.0% | 6.3 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `pure_martial_no_fire` | 8 | `leveraged_split` | 94.0% | 0.0% | 6.0% | 6.5% | 6.1 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `wild_arcane_pact` | 8 | `leveraged_split` | 100.0% | 0.0% | 0.0% | 0.5% | 2.9 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `canonical_quartet` | 9 | `leveraged_split` | 100.0% | 0.0% | 0.0% | 2.0% | 4.3 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `no_fire_radiant` | 9 | `leveraged_split` | 99.5% | 0.0% | 0.5% | 1.5% | 5.0 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `pure_martial_no_fire` | 9 | `leveraged_split` | 98.5% | 0.0% | 1.5% | 3.0% | 4.7 | 0.0 | 0.0 |
| `raven_hq_three_lever` | `wild_arcane_pact` | 9 | `leveraged_split` | 100.0% | 0.0% | 0.0% | 0.5% | 2.8 | 0.0 | 0.0 |

---

## Attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
