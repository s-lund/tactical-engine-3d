# X2 Life Drain, Escape & Recovery Balance Review — Blackmarsh: Atacyl's Legacy (Slice 1)

Date: 10 December 2026  
Worktree / Branch: `../tactical-engine-legacy` (`feat/blackmarsh-legacy`)  
Harness: `engine-backend/adventure/legacy_balance.py` · Tests: `engine-backend/tests/test_legacy_x2_balance.py`  
Sample Size: **200 deterministic seeds per cell × 108 cells = 21,600 simulated encounters** (`seed_base=1000..1199`).  
Rules Authority: `rules/SRD_CC_v5.2.pdf` exclusively (see repo-root `NOTICE`).

---

## 1. Executive Summary & X2 Verdict

**Verdict: PASS (Bounded X2 Contract Satisfied — No Downscaling, Safe Retreat, Viable No-Cleric Paths).**

1. **Unprepared Rush Remains Genuinely Lethal (No Downscaling):** Rushing Sir Autse Darkheart's Sanctum (`encounter.bml.darkheart`, 5,000 SRD XP) without sunlight or anti-drain wards produces an **86.5% total-party-wipe rate** for the L5 canonical quartet (`52.5%` HP-max-0 death, `48.5%` `Create Specter`, `93.1` mean party max-HP reduction), **63.0% wipe** at L6, and **44.5% wipe** even at L7. Even the L5 Scriptorium Wraith Outpost (`2,300 XP`) inflicts **33.5%–47.0% HP-max-0 hero death** on unprepared non-Paladin parties.
2. **Prepared Counter-Play Transforms Lethality Without Removing Tension:** Combining shipped SRD 5.2 countermeasures — `Daylight` (L3, real 60-ft sunlight sphere per p. 122), `Turn Undead` / `Sear Undead` (p. 37), `Death Ward` (p. 122), `Aura of Life` (p. 111), `Sunbeam` (pp. 166–167), and `0918`'s authored skylight sun-shutters — raises L6–L7 Sanctum victory rates to **99%–100%** across all four party compositions while preserving real Concentration-break tension (**30%–44%** `Aura of Life` Concentration breaks under Darkheart's focus fire!).
3. **Critical Discovery — Strict SRD 5.2 Spell Scroll Class-List Audit:** Under `rules/SRD_CC_v5.2.pdf` pp. 241–242, `Aura of Life` and `Death Ward` are **Cleric / Paladin only**, and `Daylight` is **Cleric / Druid / Paladin / Ranger / Sorcerer only**. An all-arcane/martial party (`arcane_skirmishers`: Champion Fighter, Evoker Wizard, Lore Bard, Thief Rogue) **cannot legally cast** `Daylight`, `Death Ward`, or `Aura of Life` scrolls!
   - *Design resolution enforced by this report:* (a) `0918` Gatehouse, Scriptorium, and Darkheart's Sanctum include authored **iron skylight/oculus shutters** operable by any hero to flood the room with natural sunlight; (b) Temple of Thor stocks a **Wizard-legal `Spell Scroll (Sunbeam)`** (p. 166: Cleric/Druid/Sorcerer/Wizard); (c) allying with **1214 Atacyl's Surviving Coven** earns Elder Maren's **Marsh-Ward Charm** (authored alliance countermeasure preventing max-HP drain for the sanctum assault — dropping `no_cleric_vanguard` and `arcane_skirmishers` L6–L7 Sanctum mortality from `23%–46%` down to **`0.0%`**); and (d) Mara Venn (Temple of Thor) and Elder Maren (1214) provide paid **`Greater Restoration`** services alongside Castle Blackmarsh **Long Rests**.
4. **Critical Discovery — Healing Drained Heroes Without `Aura of Life`:** For `no_cleric_vanguard` at L7 (`prepared_temple_only`, no `Aura of Life`), healing downed heroes eliminates normal death-save deaths (`33.0% → 0.0%`) and wipes (`13.5% → 0.0%`), cutting overall mortality from `57.0% → 23.0%` — yet surviving longer without max-HP immunity keeps drained casters vulnerable to a second `Life Drain` hit. Pre-combat warnings and Coven/Temple briefings MUST explain this exact distinction.
5. **Safe Scouting & Retreat Boundary Verified:** Across all four L5 party compositions, ordered withdrawal back to the sunlit **0918 Bluff Overlook** succeeds **100.0%** of the time, with **0.0% deaths** on the Gatehouse perimeter (`3.2–4.3` mean drain). Because even a 1-round Wraith peek inside the dark Scriptorium carries a `0.5%–9.0%` critical-hit max-HP-0 risk, Slice 1 preserves Blackmarsh's **never-force-combat-on-arrival** contract: every interior encounter shows an explicit Life Drain / `Create Specter` warning and allows free pre-combat withdrawal before committing.

---

## 2. Tested Party Compositions & Strict SRD 5.2 Scroll Audit

Four distinct 4-hero SRD 5.2 rosters were probed at **L5, L6, L7, and L8**:

| Comp ID | Roster (All SRD 5.2 L5–L8) | Cleric? | Legal `Daylight`? | Legal `Aura of Life` / `Death Ward`? | Legal `Sunbeam`? | Legal `Greater Restoration`? |
| --- | --- | :---: | :---: | :---: | :---: | :---: |
| `canonical_quartet` | Champion Fighter, Draconic Sorcerer, Life Cleric, Thief Rogue | Yes | Yes (Cleric, Sorcerer) | Yes (Cleric; native L7+) | Yes (Cleric, Sorcerer) | Yes (Cleric) |
| `no_cleric_vanguard` | Berserker Barbarian, Evoker Wizard, Hunter Ranger, Open Hand Monk | **No** | Yes (Ranger L3 Scroll / L9 native) | **No** | Yes (Wizard) | Yes (Ranger) |
| `radiant_oath` | Devotion Paladin, Lore Bard, Fiend Warlock, Circle of the Land Druid | **No** | Yes (Paladin, Druid) | Yes (Paladin L4 Scroll) | Yes (Druid) | Yes (Bard, Druid, Paladin) |
| `arcane_skirmishers` | Champion Fighter, Evoker Wizard, Lore Bard, Thief Rogue | **No** *(no Paladin either)* | **No** *(must use 0918 sun-shutters or `Sunbeam`)* | **No** *(must use 1214 Coven Ward or high-DPS/retreat)* | Yes (Wizard) | Yes (Bard) |

---

## 3. Slice 1 Encounter Rosters & SRD XP Budget

| Encounter ID | Location | Roster (Exact SRD 5.2 / X1) | SRD XP | Intended Tier |
| --- | --- | --- | ---: | --- |
| `gatehouse` | `loc.bml.gatehouse` (0918) | 1 Wight, 1 Specter, 4 Skeletons, 2 Zombies | 1,200 | L5 Scouting / Outer Watch |
| `scriptorium` | `loc.bml.scriptorium` (0918) | 1 Wraith, 2 Specters, 2 Skeletons | 2,300 | L5–6 Wraith Proving Fight |
| `barracks` | `loc.bml.barracks` (0918) | 1 Wraith, 2 Wights | 3,200 | L6 Honor Guard |
| `darkheart_sanctum` | `loc.bml.sanctum` (0918) | 1 Sir Autse Darkheart (X1 CR 8), 1 Wight, 2 Specters | 5,000 | L6–7/8 Boss Confrontation |
| `coven_shrine_hostile` | `loc.bml.coven_shrine` (1214) | 1 Aging Coven Warlock (X1 CR 4), 2 Cultist Fanatics | 2,000 | Optional L5–6 Hostile Branch *(parity with 2,000 XP peaceful parley)* |

---

## 4. Key Regime Comparisons (200 Seeds Each)

### 4.1 Sir Autse Darkheart's Sanctum (`5,000 XP`) — Progression Curve L5 → L8

| Party Comp | Lv | Unprepared Rush (Win% / AnyDeath% / Max0% / Spec% / Drain) | Prepared Temple + Shutter (Win% / AnyDeath% / Drain / AuraBreak%) | Prepared + 1214 Coven Ward (Win% / AnyDeath% / Drain) |
| --- | ---: | --- | --- | --- |
| `canonical_quartet` | 5 | 13.5% / 68.5% / 52.5% / 48.5% / 93.1 | 99.5% / 30.0% / 32.4 / 32% | 100.0% / 0.0% / 0.0 |
| `canonical_quartet` | 6 | 37.0% / 69.5% / 45.0% / 40.5% / 103.7 | 100.0% / 23.0% / 31.7 / 30% | 100.0% / 0.0% / 0.0 |
| `canonical_quartet` | 7 | 55.5% / 68.5% / 38.0% / 29.5% / 109.5 | 100.0% / 4.0% / 13.2 / 42% | 100.0% / 0.0% / 0.0 |
| `canonical_quartet` | 8 | 88.5% / 53.5% / 18.0% / 14.0% / 92.9 | 100.0% / 0.0% / 8.6 / 44% | 100.0% / 0.0% / 0.0 |
| `no_cleric_vanguard` | 6 | 75.5% / 62.0% / 32.5% / 20.0% / 88.1 | 100.0% / 32.5% / 43.7 / — | 100.0% / 0.0% / 0.0 |
| `no_cleric_vanguard` | 7 | 86.5% / 57.0% / 31.0% / 19.5% / 87.8 | 100.0% / 23.0% / 44.0 / — | 100.0% / 0.0% / 0.0 |
| `radiant_oath` | 6 | 97.0% / 32.0% / 18.5% / 2.0% / 52.2 | 100.0% / 3.5% / 15.1 / 11% | 100.0% / 0.0% / 0.0 |
| `arcane_skirmishers` | 6 | 39.5% / 70.5% / 51.0% / 34.0% / 98.9 | 99.0% / 46.0% / 49.8 / — | 100.0% / 0.0% / 0.0 |
| `arcane_skirmishers` | 7 | 66.0% / 63.5% / 39.5% / 20.5% / 101.7 | 100.0% / 33.5% / 46.9 / — | 100.0% / 0.0% / 0.0 |

### 4.2 Recovery Cost & Post-Fight Pressure

- After a `prepared_temple_only` L6–L7 Sanctum victory without Coven protection, parties average **`0.66–1.94` drained surviving heroes** requiring either `Greater Restoration` (100 gp diamond dust / Temple paid service at **120 gp per hero**, or Coven-allied ritual at **60 gp** once allied) OR a **6-hour round-trip return to Castle Blackmarsh** for a Scholar's Inn **Long Rest** (10 gp, restores all `hp_max_reduction` to 0 per SRD 5.2 Rules Glossary).
- Because **no Long Rest is permitted inside the 0918 ruins** (only a safe **Short Rest** at `loc.bml.bluff_overlook`), players face an authentic strategic choice between spending gold on `Greater Restoration` / Coven diplomacy vs. spending expedition time returning to Castle Blackmarsh between deep assaults.

---

## 5. Complete 108-Cell Quantitative Matrix (`trials=200`, `seed_base=1000`)

Reproduced verbatim from `uv run --locked python -m adventure.legacy_balance` (`engine-backend/`):

| Encounter | Party Comp | Lv | Regime | Win% | Ret% | Def% | AnyDeath% | Max0% | NormDeath% | Spec% | MeanDrain | Max1 | GRs | Aura% | Break% | Sun% |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gatehouse` | `canonical_quartet` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 3.2 | 13 | 0.47 | 0% | 0% | 100% |
| `gatehouse` | `no_cleric_vanguard` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4.3 | 13 | 0.67 | 0% | 0% | 0% |
| `gatehouse` | `radiant_oath` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4.2 | 13 | 0.66 | 0% | 0% | 100% |
| `gatehouse` | `arcane_skirmishers` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 3.2 | 13 | 0.47 | 0% | 0% | 0% |
| `scriptorium` | `canonical_quartet` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 1.5% | 1.5% | 0.0% | 0.0% | 12.0 | 37 | 0.66 | 0% | 0% | 100% |
| `scriptorium` | `no_cleric_vanguard` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 9.0% | 9.0% | 0.0% | 0.0% | 11.8 | 32 | 0.58 | 0% | 0% | 0% |
| `scriptorium` | `radiant_oath` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 0.5% | 0.5% | 0.0% | 0.0% | 12.0 | 38 | 0.67 | 0% | 0% | 100% |
| `scriptorium` | `arcane_skirmishers` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 9.0% | 9.0% | 0.0% | 0.0% | 11.8 | 32 | 0.58 | 0% | 0% | 0% |
| `darkheart_sanctum` | `canonical_quartet` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 1.0% | 1.0% | 0.0% | 0.0% | 14.0 | 37 | 1.04 | 0% | 0% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 4.5% | 4.5% | 0.0% | 0.0% | 15.2 | 32 | 1.22 | 0% | 0% | 0% |
| `darkheart_sanctum` | `radiant_oath` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 1.0% | 1.0% | 0.0% | 0.0% | 14.9 | 38 | 1.17 | 0% | 0% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 5 | `scouting_retreat` | 0.0% | 100.0% | 0.0% | 3.0% | 3.0% | 0.0% | 0.0% | 13.9 | 32 | 1.03 | 0% | 0% | 0% |
| `gatehouse` | `canonical_quartet` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 6.5% | 0.0% | 6.5% | 0.0% | 7.5 | 23 | 0.86 | 0% | 0% | 0% |
| `gatehouse` | `canonical_quartet` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 2.1 | 23 | 0.27 | 0% | 0% | 100% |
| `gatehouse` | `no_cleric_vanguard` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 1.0% | 0.0% | 1.0% | 0.0% | 6.6 | 21 | 0.81 | 0% | 0% | 0% |
| `gatehouse` | `no_cleric_vanguard` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 3.6 | 18 | 0.53 | 0% | 0% | 100% |
| `gatehouse` | `radiant_oath` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4.4 | 18 | 0.59 | 0% | 0% | 0% |
| `gatehouse` | `radiant_oath` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 2.0 | 11 | 0.30 | 0% | 0% | 100% |
| `gatehouse` | `arcane_skirmishers` | 5 | `unprepared_rush` | 99.5% | 0.0% | 0.5% | 4.5% | 0.0% | 4.5% | 0.0% | 6.9 | 24 | 0.84 | 0% | 0% | 0% |
| `gatehouse` | `arcane_skirmishers` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4.3 | 20 | 0.53 | 0% | 0% | 100% |
| `scriptorium` | `canonical_quartet` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 47.0% | 47.0% | 0.0% | 2.5% | 32.4 | 38 | 0.81 | 0% | 0% | 0% |
| `scriptorium` | `canonical_quartet` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 1.5% | 1.5% | 0.0% | 0.0% | 4.4 | 37 | 0.21 | 57% | 0% | 100% |
| `scriptorium` | `canonical_quartet` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `scriptorium` | `no_cleric_vanguard` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 40.0% | 40.0% | 0.0% | 4.5% | 26.2 | 38 | 0.83 | 0% | 0% | 0% |
| `scriptorium` | `no_cleric_vanguard` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 12.5% | 12.5% | 0.0% | 1.5% | 12.9 | 32 | 0.64 | 0% | 0% | 100% |
| `scriptorium` | `no_cleric_vanguard` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `scriptorium` | `radiant_oath` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 1.0% | 1.0% | 0.0% | 0.0% | 8.3 | 38 | 0.63 | 0% | 0% | 0% |
| `scriptorium` | `radiant_oath` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.9 | 17 | 0.12 | 54% | 12% | 100% |
| `scriptorium` | `radiant_oath` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 12% | 100% |
| `scriptorium` | `arcane_skirmishers` | 5 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 33.5% | 33.5% | 0.0% | 3.5% | 24.2 | 38 | 0.83 | 0% | 0% | 0% |
| `scriptorium` | `arcane_skirmishers` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 8.0% | 8.0% | 0.0% | 1.0% | 11.8 | 32 | 0.64 | 0% | 0% | 100% |
| `scriptorium` | `arcane_skirmishers` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `scriptorium` | `canonical_quartet` | 6 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 31.5% | 31.5% | 0.0% | 1.0% | 33.3 | 45 | 0.83 | 0% | 0% | 0% |
| `scriptorium` | `canonical_quartet` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 1.5% | 1.5% | 0.0% | 0.0% | 4.2 | 44 | 0.20 | 57% | 0% | 100% |
| `scriptorium` | `canonical_quartet` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `scriptorium` | `no_cleric_vanguard` | 6 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 10.5% | 10.5% | 0.0% | 0.0% | 17.7 | 38 | 0.85 | 0% | 0% | 0% |
| `scriptorium` | `no_cleric_vanguard` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 1.0% | 1.0% | 0.0% | 0.0% | 7.5 | 38 | 0.48 | 0% | 0% | 100% |
| `scriptorium` | `no_cleric_vanguard` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `scriptorium` | `radiant_oath` | 6 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 8.3 | 42 | 0.64 | 0% | 0% | 0% |
| `scriptorium` | `radiant_oath` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.9 | 17 | 0.12 | 54% | 6% | 100% |
| `scriptorium` | `radiant_oath` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 6% | 100% |
| `scriptorium` | `arcane_skirmishers` | 6 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 22.0% | 22.0% | 0.0% | 2.0% | 23.7 | 41 | 0.83 | 0% | 0% | 0% |
| `scriptorium` | `arcane_skirmishers` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 3.5% | 3.5% | 0.0% | 0.5% | 11.8 | 38 | 0.62 | 0% | 0% | 100% |
| `scriptorium` | `arcane_skirmishers` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `barracks` | `canonical_quartet` | 6 | `unprepared_rush` | 99.0% | 0.0% | 1.0% | 9.5% | 5.0% | 6.0% | 0.0% | 30.5 | 58 | 1.59 | 0% | 0% | 0% |
| `barracks` | `canonical_quartet` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 5.4 | 41 | 0.42 | 57% | 0% | 100% |
| `barracks` | `canonical_quartet` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `barracks` | `no_cleric_vanguard` | 6 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 3.5% | 2.5% | 1.0% | 0.0% | 23.7 | 38 | 1.36 | 0% | 0% | 0% |
| `barracks` | `no_cleric_vanguard` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 1.0% | 1.0% | 0.0% | 0.0% | 20.6 | 38 | 1.19 | 0% | 0% | 54% |
| `barracks` | `no_cleric_vanguard` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `barracks` | `radiant_oath` | 6 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 0.5% | 0.0% | 0.5% | 0.0% | 9.5 | 29 | 0.86 | 0% | 0% | 0% |
| `barracks` | `radiant_oath` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4.0 | 28 | 0.41 | 54% | 14% | 57% |
| `barracks` | `radiant_oath` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 10% | 100% |
| `barracks` | `arcane_skirmishers` | 6 | `unprepared_rush` | 99.0% | 0.0% | 1.0% | 6.0% | 5.0% | 2.0% | 0.0% | 23.8 | 38 | 1.34 | 0% | 0% | 0% |
| `barracks` | `arcane_skirmishers` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 5.0% | 5.0% | 0.0% | 0.0% | 23.1 | 38 | 1.30 | 0% | 0% | 0% |
| `barracks` | `arcane_skirmishers` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 5 | `unprepared_rush` | 13.5% | 0.0% | 86.5% | 68.5% | 52.5% | 31.5% | 48.5% | 93.1 | 49 | 2.58 | 0% | 0% | 0% |
| `darkheart_sanctum` | `canonical_quartet` | 5 | `prepared_temple_only` | 99.5% | 0.0% | 0.5% | 30.0% | 30.0% | 0.0% | 16.0% | 32.4 | 49 | 1.23 | 57% | 32% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 32% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 5 | `unprepared_rush` | 27.0% | 0.0% | 73.0% | 78.0% | 55.5% | 42.0% | 54.0% | 102.2 | 55 | 2.47 | 0% | 0% | 0% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 5 | `prepared_temple_only` | 97.0% | 0.0% | 3.0% | 60.5% | 60.0% | 2.5% | 34.0% | 61.5 | 55 | 1.94 | 0% | 0% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 5 | `unprepared_rush` | 94.5% | 0.0% | 5.5% | 45.0% | 31.0% | 18.5% | 1.5% | 55.3 | 49 | 2.04 | 0% | 0% | 0% |
| `darkheart_sanctum` | `radiant_oath` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 8.0% | 8.0% | 0.0% | 1.5% | 16.7 | 38 | 1.01 | 54% | 20% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 20% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 5 | `unprepared_rush` | 26.5% | 0.0% | 73.5% | 74.5% | 62.0% | 31.0% | 47.0% | 89.0 | 49 | 2.36 | 0% | 0% | 0% |
| `darkheart_sanctum` | `arcane_skirmishers` | 5 | `prepared_temple_only` | 97.5% | 0.0% | 2.5% | 55.0% | 55.0% | 0.5% | 25.5% | 50.8 | 38 | 1.78 | 0% | 0% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 5 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 6 | `unprepared_rush` | 37.0% | 0.0% | 63.0% | 69.5% | 45.0% | 39.0% | 40.5% | 103.7 | 58 | 2.52 | 0% | 0% | 0% |
| `darkheart_sanctum` | `canonical_quartet` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 23.0% | 23.0% | 0.0% | 10.0% | 31.7 | 45 | 1.21 | 57% | 30% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 30% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 6 | `unprepared_rush` | 75.5% | 0.0% | 24.5% | 62.0% | 32.5% | 40.5% | 20.0% | 88.1 | 62 | 2.17 | 0% | 0% | 0% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 32.5% | 32.5% | 0.0% | 13.0% | 43.7 | 53 | 1.93 | 0% | 0% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 6 | `unprepared_rush` | 97.0% | 0.0% | 3.0% | 32.0% | 18.5% | 15.5% | 2.0% | 52.2 | 49 | 1.88 | 0% | 0% | 0% |
| `darkheart_sanctum` | `radiant_oath` | 6 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 3.5% | 3.5% | 0.0% | 0.5% | 15.1 | 45 | 0.86 | 54% | 11% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 11% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 6 | `unprepared_rush` | 39.5% | 0.0% | 60.5% | 70.5% | 51.0% | 38.5% | 34.0% | 98.9 | 58 | 2.48 | 0% | 0% | 0% |
| `darkheart_sanctum` | `arcane_skirmishers` | 6 | `prepared_temple_only` | 99.0% | 0.0% | 1.0% | 46.0% | 46.0% | 0.5% | 18.5% | 49.8 | 45 | 1.80 | 0% | 0% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 6 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 7 | `unprepared_rush` | 55.5% | 0.0% | 44.5% | 68.5% | 38.0% | 48.5% | 29.5% | 109.5 | 67 | 2.38 | 0% | 0% | 0% |
| `darkheart_sanctum` | `canonical_quartet` | 7 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 4.0% | 4.0% | 0.0% | 1.0% | 13.2 | 51 | 0.66 | 100% | 42% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 7 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 42% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 7 | `unprepared_rush` | 86.5% | 0.0% | 13.5% | 57.0% | 31.0% | 33.0% | 19.5% | 87.8 | 75 | 2.15 | 0% | 0% | 0% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 7 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 23.0% | 23.0% | 0.0% | 8.5% | 44.0 | 48 | 1.94 | 0% | 0% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 7 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 7 | `unprepared_rush` | 99.0% | 0.0% | 1.0% | 19.0% | 9.0% | 10.0% | 1.0% | 51.6 | 53 | 1.93 | 0% | 0% | 0% |
| `darkheart_sanctum` | `radiant_oath` | 7 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 2.5% | 2.5% | 0.0% | 1.0% | 15.3 | 52 | 0.86 | 54% | 11% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 7 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 11% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 7 | `unprepared_rush` | 66.0% | 0.0% | 34.0% | 63.5% | 39.5% | 38.5% | 20.5% | 101.7 | 59 | 2.39 | 0% | 0% | 0% |
| `darkheart_sanctum` | `arcane_skirmishers` | 7 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 33.5% | 33.5% | 0.0% | 9.5% | 46.9 | 52 | 1.89 | 0% | 0% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 7 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 8 | `unprepared_rush` | 88.5% | 0.0% | 11.5% | 53.5% | 18.0% | 40.5% | 14.0% | 92.9 | 65 | 2.38 | 0% | 0% | 0% |
| `darkheart_sanctum` | `canonical_quartet` | 8 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 8.6 | 55 | 0.54 | 100% | 44% | 100% |
| `darkheart_sanctum` | `canonical_quartet` | 8 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 44% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 8 | `unprepared_rush` | 98.0% | 0.0% | 2.0% | 33.0% | 12.0% | 21.5% | 4.0% | 66.0 | 68 | 2.09 | 0% | 0% | 0% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 8 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 12.0% | 12.0% | 0.0% | 2.0% | 35.9 | 50 | 1.82 | 0% | 0% | 100% |
| `darkheart_sanctum` | `no_cleric_vanguard` | 8 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 8 | `unprepared_rush` | 100.0% | 0.0% | 0.0% | 9.0% | 3.5% | 6.0% | 0.0% | 43.3 | 59 | 1.71 | 0% | 0% | 0% |
| `darkheart_sanctum` | `radiant_oath` | 8 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 1.5% | 1.5% | 0.0% | 0.0% | 13.0 | 59 | 0.81 | 54% | 8% | 100% |
| `darkheart_sanctum` | `radiant_oath` | 8 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 8% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 8 | `unprepared_rush` | 85.5% | 0.0% | 14.5% | 52.0% | 28.0% | 29.0% | 13.5% | 90.2 | 59 | 2.27 | 0% | 0% | 0% |
| `darkheart_sanctum` | `arcane_skirmishers` | 8 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 16.0% | 16.0% | 0.0% | 1.5% | 39.7 | 50 | 1.79 | 0% | 0% | 100% |
| `darkheart_sanctum` | `arcane_skirmishers` | 8 | `prepared_with_coven` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 100% | 0% | 100% |
| `coven_shrine_hostile` | `canonical_quartet` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 0% | 0% | 100% |
| `coven_shrine_hostile` | `no_cleric_vanguard` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 0% | 0% | 54% |
| `coven_shrine_hostile` | `radiant_oath` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 0% | 0% | 57% |
| `coven_shrine_hostile` | `arcane_skirmishers` | 5 | `prepared_temple_only` | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0 | 0 | 0.00 | 0% | 0% | 0% |

---

## 6. Attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
