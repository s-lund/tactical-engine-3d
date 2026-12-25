# Blackmarsh — Raven Pressure & Resistance (L6–10): Contracts & Schema-13 Specs

Version: `1.0` (11 December 2026)  
Companion Manuscript: [`MANUSCRIPT.md`](MANUSCRIPT.md)  
Approved Grill Locks: [`GRILL_DECISIONS.md`](GRILL_DECISIONS.md)  
Schema-13 Baseline Reference: [`../borders/SCHEMA_13_INTEGRATION_SPEC.md`](../borders/SCHEMA_13_INTEGRATION_SPEC.md) (read-only)  
Reward Review Standard: [`../../../equipment-rewards.md`](../../../equipment-rewards.md)

---

## 1. Package Identity, Entry Policy & Level Band

| Property | Slice 1 Value | Slice 2 Value |
| --- | --- | --- |
| **Package ID** | `blackmarsh_raven_slice1` | `blackmarsh_raven_slice2` |
| **Package Version** | `1` | `1` |
| **Campaign** | `blackmarsh` | `blackmarsh` |
| **Text Catalog** | `blackmarsh_raven` (`content/text/blackmarsh_raven.yaml`) | `blackmarsh_raven` (shared catalog) |
| **Entry Location** | `loc.bmr.wessex_keep` (`1602`, via `loc.bm.harbor` / optional portal) | `loc.bmr.wessex_keep` (continuation via `from_slice1_snapshot()` OR L8+ direct entry) |
| **Prerequisite Lock** | **None.** Strictly optional alongside Botanical (`0814`), Borders (`0407+`), and Atacyl's Legacy (`0918`/`1214`). | Optional direct L8+ entry OR Slice 1 handoff (`from_slice1_snapshot()`). |
| **Target Level Band** | **L6–L8** (`14,000 -> 34,000` XP/hero baseline) | **L8–L10** (`34,000 -> 64,000` XP/hero baseline) |
| **Rules Authority** | `rules/SRD_CC_v5.2.pdf` exclusively (`Hydra` p. 297; `Elf`/`Orc` pp. 85–86; Humanoids; Gear pp. 94–100) | `rules/SRD_CC_v5.2.pdf` exclusively |

---

## 2. World Graph & K3 Measured Travel Legs

All travel advances **committed round clocks only** (`ROUNDS_PER_HOUR = 600`, `ROUNDS_PER_LONG_REST = 4,800`, `ROUNDS_PER_DAY = 14,400`).

| Leg ID | Origin ↔ Destination | Distance / Mode | Duration (Rounds) | Gate / Safety Guarantee |
| --- | --- | --- | ---: | --- |
| `leg.bmr.0913_to_1602` | `loc.bm.harbor` ↔ `loc.bmr.wessex_keep` | ~4 hexes / Wessex coastal longship charter (`15 gp` free once commission active) | `4,800` (8 hr) | Open from start (`L6+` advised, never blocked) |
| `leg.bmr.1602_to_1905` | `loc.bmr.wessex_keep` ↔ `loc.bmr.rinisar_ridge` | ~3 hexes (15 mi) / coastal scrub trail | `3,600` (6 hr) | Requires `quest.bmr.hydra_crisis` active (briefed by Bedewald) |
| `leg.bmr.1905_ridge_to_camp` | `loc.bmr.rinisar_ridge` ↔ `loc.bmr.rinisar_camp` | Local stealth/ravine descent | `20` (2 min) | Safe ridge observation before descent |
| `leg.bmr.1602_to_1701` | `loc.bmr.wessex_keep` ↔ `loc.bmr.hydra_approach` | ~1–2 hexes north coast / rocky strand | `1,800` (3 hr) | Requires `quest.bmr.hydra_crisis` active |
| `leg.bmr.1905_to_1701` | `loc.bmr.rinisar_ridge` ↔ `loc.bmr.hydra_approach` | ~2–3 hexes / bluff trail | `3,000` (5 hr) | Cross-links camp recon directly to tide-cave shelf |
| `leg.bmr.1701_shelf_to_cave` | `loc.bmr.hydra_approach` ↔ `loc.bmr.hydra_cave` | Local descent beneath basalt arch | `10` (1 min) | Safe **1-round Retreat** edge back to `loc.bmr.hydra_approach` |
| `leg.bmr.1602_to_1911` | `loc.bmr.wessex_keep` ↔ `loc.bmr.bateater_hollow` | ~6 hexes SE ridge trail | `14,400` (1 day) | Unlocks when Slice 2 active (`quest.bmr.raven_resistance`) |
| `leg.bmr.1911_to_2109` | `loc.bmr.bateater_hollow` ↔ `loc.bmr.tribute_gate` | ~2 hexes / stone-heap causeway | `2,400` (4 hr) | Unlocks in Slice 2 |
| `leg.bmr.2109_gate_to_hall` | `loc.bmr.tribute_gate` ↔ `loc.bmr.tribute_hall` | Interior mound yard | `10` (1 min) | Gate pass / deception / bribery / force |
| `leg.bmr.2109_to_2207` | `loc.bmr.tribute_gate` ↔ `loc.bmr.bloodcrusher_ledge` | ~2 hexes north / hill cleft | `2,400` (4 hr) | Unlocks in Slice 2 |
| `leg.bmr.2207_to_2306` | `loc.bmr.bloodcrusher_ledge` ↔ `loc.bmr.taldane_ridge` | ~1 hex east / hill spur | `1,200` (2 hr) | Optional regional observation (`Taldane` context only) |
| `leg.bmr.1905_to_1807` | `loc.bmr.rinisar_ridge` ↔ `loc.bmr.raven_ravines` | ~2 hexes east / tangled woodland | `3,000` (5 hr) | Unlocks in Slice 2 (requires Raven resistance active or trail intel) |
| `leg.bmr.2109_to_1807` | `loc.bmr.tribute_gate` ↔ `loc.bmr.raven_ravines` | ~3 hexes NW / tribute wagon track | `3,600` (6 hr) | Direct approach with tribute pass / captured wagons |
| `leg.bmr.1807_local` | `loc.bmr.raven_ravines` ↔ `loc.bmr.raven_stockade` ↔ `loc.bmr.elana_sanctum` | Local compound edges | `20` (2 min) | Interior stockade/sanctum forbid rests |

### Rest Boundary Rules (Deterministic)
- **Wessex Keep (`loc.bmr.wessex_keep`):** **Short Rest** always allowed (`0 gp`); **Long Rest** allowed for `10 gp` garrison hospitality levy (`0 gp` once `quest.bmr.hydra_crisis == "full"`).
- **Exterior Overlooks (`loc.bmr.rinisar_ridge`, `loc.bmr.hydra_approach`, `loc.bmr.bateater_hollow`, `loc.bmr.taldane_ridge`):** **Short Rest** allowed (`600` rounds) when that site is not actively alerted; **Long Rest strictly refused** (`long_rest_requires_sanctuary`).
- **Tribute Gate / Bloodcrusher Ledge (`loc.bmr.tribute_gate`, `loc.bmr.bloodcrusher_ledge`):** Short Rest permitted **only** after Kinkaris is neutralized/extorted or Suduk is allied/broken (`no_short_rest_while_hostile`).
- **All Interior & Active Threat Locations (`loc.bmr.hydra_cave`, `loc.bmr.tribute_hall`, `loc.bmr.raven_stockade`, `loc.bmr.elana_sanctum`, alerted `loc.bmr.rinisar_camp` / `loc.bmr.raven_ravines`):** Both Short and Long Rest strictly refused.

---

## 3. Hook-Triggered Clocks & Large-Force / 3-Lever Model

### 3.1 `clock.bmr.hydra_drive` (Slice 1 — `hook_triggered`)
- **Initial State:** `dormant` (never advances while in harbor/prior to accepting `quest.bmr.hydra_crisis`!).
- **Activation Trigger:** `hook_triggered` when `accept_slice1_commission()` succeeds AND hero enters `1905`/`1701` field theater (or ticks only while `quest.bmr.hydra_crisis == "active"` and `1905` & `1701` are both unresolved).
- **Deadline:** `57,600` rounds (`4` days). If reached unresolved, Rinisar drives the Hydra toward coastal farms (`stage = escalated`, reducing commission gold bonus slightly by `-50 gp` / raising camp alert unless sabotaged, while still keeping `1701`/`1602` fully completable). Resolved cleanly the moment `1905` drive is broken OR Hydra is defeated/repelled.

### 3.2 `large_force` & `3-Lever HQ Isolation Model` (Slice 2 — Grill Q3)
Instead of spawning whole armies (`158` Elves, `200` Slaves, `105` Bateaters, `243` Bloodcrushers):
- **Large Force States (`k3_travel.LargeForceState` compatible):**
  - `force.bmr.bateaters_1911`: `105` Orcs -> `tribute_paying` → `truce_refusing` / `coward_pacified`.
  - `force.bmr.bloodcrushers_2207`: `243` Orcs -> `sullen_tributary` → `allied_disrupting` / `leaderless_disrupted`.
  - `force.bmr.raven_1807`: `158` Elves -> `coherent` → `stretched` → `isolated` (based on Lever Count `0..3`).
  - `force.bmr.slaves_1807`: `200` Mostly-Orc Captives -> `tier_0_caged` → `tier_1_armed` → `tier_2_keys_held` → `tier_3_uprising_ready`.
- **Three Independent Levers Governing `1807` Elana Climax Encounter Selection:**
  1. `lever_tribute_disrupted`: `true` when `2109` Kinkaris is neutralized/blackmailed AND (`1911` Bateaters halted OR `2207` Bloodcrushers halted/broken).
  2. `lever_slave_revolt`: `true` when `slave_revolt_tier >= 3` (`arm_stockade`, `cut_overseer_locks`, `rig_muster_bell`).
  3. `lever_council_split`: `true` when `fact.bmr.raven_council_split == true` (`Shadow-Wing` vs. `Ash-Spear` division provoked at `1807` Ravines).
- **Boss Encounter Mapping (`encounter_key`):**
  - `0` or `1` levers pulled -> **`raven_hq_unweakened`** (`Autarch Elana + Shadow Infiltrator + Raven Arcanist + 2 Raven Blades` = `12,600 XP`, 0% L8 survival in X2).
  - `2` levers pulled -> **`raven_hq_two_lever`** (`Autarch Elana + 2 Raven Blades` = `6,400 XP`).
  - `3` levers pulled -> **`raven_hq_three_lever`** (`Autarch Elana + 1 Raven Blade` = `5,700 XP`), OR noncombat coerced ceasefire **`elana_forced_truce`** (`5,200 XP`) whenever `>= 2` levers are pulled!

---

## 4. Authoritative Once-Only XP & Gold Budget (Zero Double-Dipping)

### Slice 1 (*Hydra Crisis*, L6–8) — Full Route Target: **18,000 Party XP**, **550 gp** (+ Caches)

| Milestone ID | Condition / Lock Rule | Party XP | Noncombat XP (% Parity) | Party GP |
| --- | --- | ---: | ---: | ---: |
| `reward.bmr.s1_scout_intel` | First safe recon observation at `1701` Approach or stealth recon at `1905` Ridge (`once`) | 900 | 900 (100.0%) | 0 |
| `reward.bmr.1905_camp` | **Mutually exclusive (`1905`):** Alerted combat (`3,500`) / Split sabotage (`900`) + combat (`2,600` = `3,500`) / Pure sabotage rout (`3,200`) | 3,500 | 3,200 (91.4%) | 0 |
| `reward.bmr.1701_hydra` | **Mutually exclusive (`1701`):** Slay exact SRD 5.2 Hydra (`3,900`) / Fire-assisted chimney seal after drive broken (`3,400`) | 3,900 | 3,400 (87.2%) | 0 |
| `reward.bmr.s1_dispatch_delivery` | Recover `item.bmr.rinisar_dispatch` (`1 lb`) & deliver to Bedewald at `1602` (`once`, verifies `rumor.bm.12 = true`) | 1,700 | 1,700 (100.0%) | 100 |
| `reward.bmr.s1_commission` | Settle `quest.bmr.hydra_crisis` (`once` ceiling): Partial (`3,500` XP, `200` gp) upgradeable cleanly by delta to Full (`8,000` XP, `450` gp total) | 8,000 | 8,000 (100.0%) | 450 |
| **Slice 1 Full Route Total** | *(Canonical combat `18,000` / Full noncombat sabotage `17,200`)* | **18,000** | **17,200 (95.6%)** | **550** |

### Slice 2 (*Tribute Network & Raven HQ*, L8–10) — Canonical 3-Lever Target: **30,000 Party XP**, **850 gp** (+ Caches)

| Milestone ID | Condition / Lock Rule | Party XP | Noncombat XP (% Parity) | Party GP |
| --- | --- | ---: | ---: | ---: |
| `reward.bmr.1911_bateaters` | **Mutually exclusive (`1911`):** Bounded border skirmish (`3,000`) / Elder Grak tribute truce (`2,800`) | 3,000 | 2,800 (93.3%) | 0 |
| `reward.bmr.2109_tribute_place` | **Mutually exclusive (`2109`, Grill Q2):** Direct fight (`3,900`) / Guard-split (`800` + `3,100` = `3,900`) / Ledger blackmail rout (`3,500`) | 3,900 | 3,500 (89.7%) | 0 |
| `reward.bmr.2207_bloodcrushers` | **Mutually exclusive (`2207`):** Hostile throne (`6,100`) / King Suduk & G'mung anti-Raven pact (`5,500`) | 6,100 | 5,500 (90.2%) | 0 |
| `reward.bmr.1807_slave_uprising` | Complete Tier 3 slave revolt preparations at `loc.bmr.raven_stockade` (`once`) | 3,500 | 3,500 (100.0%) | 0 |
| `reward.bmr.1807_rival_split` | Exploit Elana's weak coalition (`Shadow-Wing` vs. `Ash-Spear`) at `loc.bmr.raven_ravines` (`once`) | 3,000 | 3,000 (100.0%) | 0 |
| `reward.bmr.1807_elana_climax` | **Mutually exclusive (`1807`):** 3-lever fight (`5,700`) / Coerced truce (`5,200`) *(2-lever `6,400` / unweakened `12,600` grant exact SRD combat XP if won directly)* | 5,700 | 5,200 (91.2%) | 0 |
| `reward.bmr.s2_scytheback_delivery` | Deliver `item.bmr.scytheback_cipher` (`1 lb`) to Bedewald/Castle Blackmarsh (`once`, background `2105` intelligence) | 1,800 | 1,800 (100.0%) | 200 |
| `reward.bmr.s2_commission` | Settle `quest.bmr.raven_resistance` (`once` ceiling): Partial (`1,500` XP, `250` gp) -> Full (`3,000` XP, `650` gp total) | 3,000 | 3,000 (100.0%) | 650 |
| **Slice 2 Full Route Total** | *(Canonical 3-lever `30,000` / Full diplomatic noncombat `28,300`)* | **30,000** | **28,300 (94.3%)** | **850** |
| **Combined Slices 1 + 2 Total** | *(Full campaign arc carrying party cleanly across `L6 → L10`)* | **48,000** | **45,500 (94.8%)** | **1,400** |

---

## 5. Equipment, Shop & Reward Review (`docs/equipment-rewards.md` Audit)

- **Wessex Keep Quartermaster (`shop.bmr.wessex`, exact SRD 5.2 pp. 94–100):**
  - `alchemists_fire` (`50 gp`, `1 lb`, stock `6`, Burning hazard `1d4 Fire`/turn suppresses Hydra regrowth)
  - `oil_bundle_10` (`1 gp` for 10 flasks at `1 sp` each, `10 lb`, stock `4` bundles)
  - `torch_bundle_10` (`1 gp` for 10 torches at `1 sp` each, `10 lb`, stock `4` bundles)
  - `lantern_hooded` (`5 gp`, `2 lb`, stock `4`)
  - `potion_of_healing` (`50 gp`, `0.5 lb`, stock `6`)
  - `potion_of_greater_healing` (`250 gp`, `0.5 lb`, stock `3`)
  - *Standing Price Modifier (`k1_factions` compatible):* `allied` `0.85×`, `cordial` `0.90×`, `neutral` `1.00×`, `wary` `1.15×`, `hostile` `1.30×` (floor `1 gp`).
- **Slain Enemy Recoverable Gear (Combat defeat ONLY — living/parleyed enemies retain their gear):**
  - Hydra (`1701`): Beast/Monstrosity -> **zero manufactured gear** (`lootable_gear: []`).
  - Rinisar, Raven Scouts, Raven Blades, Arcanists, Shadow Infiltrators, Kinkaris, Suduk, G'mung, Orc guards, Elana: exact SRD `gear` tuple from `srd/creatures_raven.py` (`chain_shirt`, `splint`, `plate` none on foes except Knight ally; `half_plate` in `2109` strongbox; `longsword`, `greatsword`, `longbow`, `heavy_crossbow`, `shortsword`, `light_crossbow`, `greataxe`, `javelin`, `arcane_focus`).
- **Guaranteed Plot Documents (NEVER gated behind one-shot Perception rolls):**
  - `item.bmr.rinisar_dispatch` (`1 lb`), `item.bmr.kinkaris_double_ledger` (`2 lb`), `item.bmr.scytheback_cipher` (`1 lb`).
- **Four Optional Hidden Caches (`1` Perception roll / hero attempt per visit rule, honored carry weight):**
  - `cache.bmr.hydra_bank_salvage` (`loc.bmr.hydra_cave`, `DC 14`, post-Hydra): `65 gp`, `chain_shirt`, `oil_flask` ×2, `potion_of_healing`.
  - `cache.bmr.rinisar_quarter_chest` (`loc.bmr.rinisar_camp`, `DC 14`, post-camp): `110 gp`, `breastplate`, `longbow`, `alchemists_fire`, `potion_of_greater_healing`.
  - `cache.bmr.tribute_strongbox` (`loc.bmr.tribute_hall`, `DC 15`, post-2109): `240 gp`, `half_plate`, `potion_of_greater_healing`, `scroll_fireball`.
  - `cache.bmr.elana_armory_coffer` (`loc.bmr.elana_sanctum`, `DC 15`, post-1807): `320 gp`, `plate`, `potion_of_superior_healing`, `scroll_wall_of_fire`.

---

## 6. Standalone Schema-13 Faction, Knowledge & Witness Hooks

Zero runtime imports from `k1_factions.py` / `k3_travel.py` required to boot, while emitting 100% Schema-13-compatible descriptors for sequential merge:
- **New Faction Descriptors:**
  - `faction.bm.raven` (*Brotherhood of the Raven*, HQ `1807`, default standing `-60` hostile, supremacist elven band + `rumor.bm.12`).
  - `faction.bm.ostrobards` (*Ostrobard Marches / Wessex Keep*, HQ `1602`, default standing `+25` cordial, Bedewald the Atheling).
- **Epistemic Knowledge & Rumor Boundaries:**
  - `rumor.bm.12` (*"Beware of those who march underneath the Raven's wings"*): promoted `rumor_heard -> verified_true` upon collecting/delivering `item.bmr.rinisar_dispatch` (`1905`).
  - `rumor.bm.13`: **Never touched, remains `false`.**
  - `fact.bm.1905.hydra_plot_broken`, `fact.bm.1701.hydra_neutralized`, `fact.bm.2109.kinkaris_skimming`, `fact.bm.1807.slaves_freed`, `fact.bm.1807.scytheback_cipher`.
- **Witness Reports (`witness_reports` dict, max 1 standing credit per target):**
  - `report.bmr.hydra_plot_bedewald`: reports Rinisar's `1905` drive + `1701` Hydra victory to Bedewald (`faction.bm.ostrobards` `+25`, `faction.bm.rangers` `+10`, `faction.bm.raven` `-15`).
  - `report.bmr.raven_hq_broken`: reports `1807` revolt/withdrawal + `2105` Scytheback cipher to Castle Blackmarsh & Wessex Keep (`faction.bm.ostrobards` `+30`, `faction.bm.castle_blackmarsh` `+20`, `faction.bm.rangers` `+15`, `faction.bm.greywood_court` `+10` — explicitly confirming Greywood vs. Raven distinction).
