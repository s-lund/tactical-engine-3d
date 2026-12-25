# Blackmarsh Borders — Slice 2 Contracts (`blackmarsh_borders_slice2`)

**Fixture path:** `engine-backend/adventure/fixtures/development/blackmarsh_borders_slice2.yaml`  
**Text catalog:** `content/text/blackmarsh_borders_slice2.yaml` (`id: blackmarsh_borders_slice2`)  
**Runtime module:** `engine-backend/adventure/borders_operations.py` (`BordersSlice2Session`)  
**Entry policy:** Optional L6–7 continuation from Slice 1 (can import a finished Slice 1 K1/K3 snapshot OR start standalone from Blackoak Castle / Castle Blackmarsh for isolated L6 testing).

---

## 1. Sites & Locations

| Site ID | Hex | Fortified Rest | Location IDs | Local Exits |
| --- | --- | --- | --- | --- |
| `site.bmb2.hub` | `0407`/`0913` | `true` | `loc.bmb1.blackoak_gate`, `loc.bmb1.blackoak_hall`, `loc.bm.harbor` | `blackoak_gate <-> blackoak_hall`; regional travel to all 3 Slice 2 sites |
| `site.bmb2.ooze_keep` | `0309` | `false` | `loc.bmb2.keep_portico`, `loc.bmb2.keep_alembic_wing`, `loc.bmb2.keep_great_hall` | `portico <-> alembic_wing <-> great_hall` |
| `site.bmb2.sigrun_march` | `0107` | `false` | `loc.bmb2.march_ridge`, `loc.bmb2.march_baggage`, `loc.bmb2.march_command` | `march_ridge <-> march_baggage <-> march_command` |
| `site.bmb2.jorvik` | `1316` | `true` | `loc.bmb2.jorvik_gate`, `loc.bmb2.jorvik_market`, `loc.bmb2.jorvik_manor` | `jorvik_gate <-> jorvik_market <-> jorvik_manor` |

---

## 2. Regional Travel Legs (`k3_travel.BLACKMARSH_BORDERS_SLICE2_LEGS`)

| Leg ID | Origin → Destination | Hexes | Duration | Mode | Special Hook |
| --- | --- | --- | --- | --- | --- |
| `leg.bm.0407_to_0309` | `loc.bmb1.blackoak_gate` → `loc.bmb2.keep_portico` | 2 | 2,400 rounds (4 hr) | `overland_wilderness` | Distant acrid mist warning |
| `leg.bm.0407_to_0107` | `loc.bmb1.blackoak_gate` → `loc.bmb2.march_ridge` | 3 | 3,600 rounds (6 hr) | `overland_wilderness` | Distant wagon-rut & pine smoke warning |
| `leg.bm.0913_to_1316` | `loc.bm.harbor` → `loc.bmb2.jorvik_gate` | 5 | 14,400 rounds (1 day) | `overland_road` | 10% road interrupt chance |
| `leg.bm.1113_to_1316` | `loc.bmb1.inuacus_gate` → `loc.bmb2.jorvik_gate` | 3 | 3,600 rounds (6 hr) | `overland_road` | 10% road interrupt chance |

---

## 3. Exact SRD 5.2 Encounter Roster (`srd/creatures_borders.py`)

| Encounter ID | Location | Combatants (SRD 5.2 Exact) | Base Combat XP | Special SRD Mechanics Exercised |
| --- | --- | --- | --- | --- |
| `encounter.bmb2.ochre_jellies` | `loc.bmb2.keep_alembic_wing` | 2 × `Ochre Jelly` (CR 2, p. 309) | 900 XP | Split on Bloodied or Slashing/Lightning (10+ HP, Large→2 Medium) |
| `encounter.bmb2.black_pudding` | `loc.bmb2.keep_great_hall` | 1 × `Black Pudding` (CR 4, pp. 262–263) | 1,100 XP | Split + Corrosive Form (`-1` weapon, destroyed at `-5`) + Dissolving Pseudopod (`-1` armor, destroyed at AC 10) + `Mending` repair |
| `encounter.bm.0107.vanguard` | `loc.bmb2.march_ridge` | 1 × `Bandit Captain` (450) + 2 × `Scout` (200) + 2 × `Bandit` (50) | 700 XP | Parry (+2 AC), Ranger `cordial+` opening ambush (`enemy_surprised`) |
| `encounter.bm.0107.supply_train` | `loc.bmb2.march_baggage` | 1 × `Warrior Veteran` (700) + 1 × `Bandit Captain` (450) + 2 × `Tough` (200) | 1,350 XP | Parry, Pack Tactics; bypassable via Stealth/oil sabotage for equal 3,500 XP stage credit |
| `encounter.bm.0107.sigrun_command` | `loc.bmb2.march_command` | 1 × `Gladiator` [Sigrun] (1,800) + 2 × `Warrior Veteran` [Captains] (1,400) | 3,200 XP | Shield Bash (DC 15 STR), Parry (+3/+2 AC); surrender/parley option once captains fall or Sigrun bloodied |
| `encounter.bmb2.maracan_court` | `loc.bmb2.jorvik_manor` | 1 × `Gladiator` [Maracan] (1,800) + 1 × `Knight` (700) + 2 × `Guard` (50) | 2,550 XP | Optional confrontation route if Jorvik diplomacy breaks down |

---

## 4. Once-Only Reward Ledger (Full Route Budget: 32,000 Party XP / 700 gp)

Every reward event is keyed once-only in `claimed_rewards: set[str]`. Repeat claims raise `ValueError("reward_already_claimed:...")`.

| Locale | Event ID | XP | GP | Trigger / Condition |
| --- | --- | --- | --- | --- |
| **`0309`** | `reward.bmb2.keep_plaque` | 1,000 | 0 | Inspect Bright Empire containment plaque (`fact.bm.0309.bright_empire_containment`) |
| **`0309`** | `reward.bmb2.ochre_jellies` | 2,400 | 50 | Clear `encounter.bmb2.ochre_jellies` (900 combat + 1,500 alembic wing salvage) |
| **`0309`** | `reward.bmb2.black_pudding` | 3,600 | 100 | Clear `encounter.bmb2.black_pudding` (1,100 combat + 2,500 great hall containment ledger) |
| **`0309`** | `reward.bmb2.ooze_bounty` | 2,000 | 150 | Deliver Bright Empire containment ledger to Sinerian at `0407` |
| **`0107`** | `reward.bmb2.sigrun_stage1` | 3,000 | 0 | Complete `stage.0107.vanguard_outriders` (700 combat + 2,300 objective) |
| **`0107`** | `reward.bmb2.sigrun_stage2` | 3,500 | 0 | Complete `stage.0107.supply_sabotage` via assault OR stealth/oil sabotage |
| **`0107`** | `reward.bmb2.sigrun_stage3` | 5,000 | 0 | Complete `stage.0107.command_tent` via combat OR Sigrun surrender/parley |
| **`0107`** | `reward.bmb2.sigrun_bounty` | 3,500 | 250 | Settle resolved `clock.bm.0107.sigrun_march` with Sinerian at `0407` *(or fail-forward `reward.bmb2.palisade_defense`: 5,000 XP / 150 gp if clock expired)* |
| **`1316`** | `reward.bmb2.jorvik_intel` | 1,500 | 0 | Verify `fact.bm.1316.maracan_propaganda` in Jorvik Market |
| **`1316`** | `reward.bmb2.jorvik_outcome` | 6,500 | 150 | Mutually exclusive Jorvik resolution: Evidence Counter-Briefing (6,500 XP / 150 gp), Manor Confrontation (6,500 XP / 150 gp), or Cold-Peace Trade Accord (5,000 XP / 150 gp) |
| **TOTAL** | **Full Slice 2 Route** | **32,000** | **700** | **Combined Slice 1 (20,000 XP / 400 gp) + Slice 2 (32,000 XP / 700 gp) = 52,000 Party XP / 1,100 gp (L5 → L7 earned pace)** |

---

## 5. Failure, Withdrawal & Epistemic Invariants

- **Clock Expiration (`clock.bm.0107.sigrun_march`):** Never deadlocks. If 3 committed days elapse after hook activation without finishing Stage 3, the clock transitions to `expired` and opens `resolve_blackoak_palisade_defense` at `loc.bmb1.blackoak_gate`.
- **Ooze Corrosion & `Mending`:** Corrosive Form / Dissolving Pseudopod penalties tracked durably on session gear ledger; `cast_mending_on_gear()` restores any non-destroyed corroded item (`-1..-4`), and explicitly refuses already-destroyed items (`-5` weapon or `AC 10` armor) per SRD 5.2 pp. 262–263.
- **Anti-Conflation & False Rumors:** `rumor.bm.10` and `rumor.bm.13` remain strictly non-verifiable even inside Jorvik (`1316`). Jorvik Market remains usable regardless of political standing (`faction.bm.jorvik` modulates price `0.80x`–`1.30x`, never hard-locks).
- **Schema-13 Snapshot Persistence:** `to_snapshot_json()` / `from_snapshot_json()` round-trips `k1_factions`, `k3_travel`, large-force stages, corroded gear ledger, and Slice 2 flags without loss.
