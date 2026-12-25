# X2 Encounter Lethality & Counterplay Balance Review — Blackmarsh: Rangers & Disputed Borders (L5–7)

Date: 11 December 2026  
Branch: `master`  
Harness: `engine-backend/adventure/borders_balance.py` · Tests: `engine-backend/tests/test_borders_x2_balance.py`  
Sample Size: **150 deterministic seeds per cell × 88 cells = 13,200 simulated SRD 5.2 encounters** (`seed_base=2000..2149`).  
Rules Authority: `rules/SRD_CC_v5.2.pdf` exclusively (see repo-root `NOTICE`). Zero SRD 5.2 stat blocks were downscaled.

---

## 1. Executive Summary & X2 Verdict

**Verdict: PASS (Bounded X2 Contract Satisfied — Zero Downscaling, Viable No-Fire/Acid & No-Mending Party Counterplay).**

1. **Six Trolls (`0702`) Unstaged vs. Staged Proof:** Facing all six unmodified SRD 5.2 **Trolls** (CR 5, p. 330: AC 15, HP 94, 3× Rend, 15 HP/turn Regeneration) simultaneously produces a **100.0% defeat rate in 2.1–2.3 rounds** across all four L5 party compositions — even when fully prepared with Fire/Acid. Staging the site via the canonical **2-mile cooking-smoke scouting window** (`RTF L204–205`, K3 `TravelApproachContext`) into bounded **2-Troll engagements** (`2+2+2`) preserves full SRD 5.2 lethality while creating a solvable tactical encounter.
2. **Fire/Acid Suppression & Loathsome Limbs Without Dedicated Casters:** Rushing the staged 2-Troll wagon pack (`troll_wagon_pack`, 3,600 SRD XP) blind without Fire/Acid preparation produces a **100.0% wipe** for `martial_no_fire_acid`, `radiant_divine_no_fire`, and even `canonical_quartet` (whenever the single AC 15 Sorcerer drops before burning both Trolls at 0 HP), with **6.8–10.1 Regeneration ticks** and **0.66–1.08 severed `Troll Limb` spawns** (`Loathsome Limbs`, 4/Day) per fight. Equipping mundane **Torches (1 cp)**, **Oil Flasks**, and **Alchemist's Fire** from **Doran's Ranger Stores (`0407`)** or the caravan cache — plus switching off Slashing damage once a Troll is Bloodied — lifts L5–L6 victory rates to **97.3%–100.0%** across **every** composition (including zero-Fire-caster `martial_no_fire_acid` at **100.0% L5 / 99.3% L6**), eliminating severed limbs (`0.00`) and keeping hero death rates at **0.0%–1.3%**.
3. **Critical Discovery — `0309` Black Pudding Nonmagical Bludgeoning Corrosion Tradeoff:**
   - Rushing `0309` (`ochre_jellies`, `black_pudding`) with default **Slashing** swords and **Lightning** spells triggers **2.48–3.35 Ochre Jelly Splits** and **1.86–1.97 Black Pudding Splits** (even though Slashing/Lightning deals 0 damage through Immunity!) plus **0.60–0.79 Dissolving Pseudopod armor corrosions** per fight.
   - Switching to **Bludgeoning melee** stops voluntary Slashing splits (`1.92 → 0.97–1.00`, Bloodied-only), **but** because Bludgeoning melee actually deals damage to a Black Pudding, nonmagical melee weapons still take **`2.03–2.81` cumulative `-1` Corrosive Form penalties** per fight (`0.0%` weapon destruction since fights finish before 5 hits).
   - *Verified counterplay paths preserved in runtime:* (a) Gatehouse acid-pitted blade clues warn players before the Great Hall; (b) **Ranged kiting (20-ft Ooze speed), Unarmed Monk strikes, Spell attacks, and Magical weapons** take **0.00 weapon corrosion** and **0.00 armor corrosion** (`radiant_divine_no_fire`, `arcane_skirmishers`); (c) **Doran's Stores (`0407`)** and **Jorvik Market (`1316`)** stock affordable `Mending` scrolls (`30 gp`) alongside party `Mending` cantrips (`district_w4.py`), guaranteeing even zero-caster martial parties can cleanly restore non-destroyed weapons and armor after `0309`.
4. **`0107` Sigrun's 3-Stage Bounded Skirmishes (`<= 5` enemies/stage):** Modeling the 115-brigand column as three bounded interventions (`sigrun_stage1_vanguard` → `sigrun_stage2_baggage` → `sigrun_stage3_command`, while Blackoak's Rangers engage the main force off-grid) scales cleanly across L6–L7: Stages 1 & 2 achieve **100.0% victory** (`0.0%` death when prepared), while Stage 3 (Gladiator Sigrun with **Parry +3 AC** & **Shield Bash DC 15 STR Prone** + 2 Warrior Veterans with **Parry +2 AC**) remains a genuine climax (**24.0%–95.3% blind at L6**) that rises to **82.0%–100.0% at L6** and **95.3%–100.0% at L7** (`0.0%–6.7%` death) when prepared through Stage 1+2 supply sabotage and Ranger coordination.
5. **`0912` Coastal Watch & `1316` Jorvik Hostile Branch:** `shore_scouts` (L5, 950 XP) yields **100.0% victory** (`0.0%` prepared deaths); optional hostile confrontation in `maracan_court` (L7 Gladiator + Knight + 2 Guards) yields **93.3%–100.0% prepared victory** alongside two full non-violent diplomatic paths (Envoy Briefing & Maracan Accord).

---

## 2. Tested L5–L7 Party Compositions (Including No-Fire/Acid & No-Mending Builds)

| Comp ID | Roster (All SRD 5.2 L5–L7) | Fire/Acid Caster? | `Mending` Cantrip? | Primary Counterplay vs. Trolls (`0702`) & Oozes (`0309`) |
| --- | --- | :---: | :---: | --- |
| `canonical_quartet` | Champion Fighter, Draconic Sorcerer, Life Cleric, Thief Rogue | **Yes** (Sorcerer) | **Yes** (Cleric/Sorcerer) | Sorcerer Fire spells + Cleric healing/`Mending`; Fighter backup mace & Rogue bow vs. Oozes |
| `martial_no_fire_acid` | Berserker Barbarian, Champion Fighter, Hunter Ranger, Thief Rogue | **No** | **No** | Mundane **Torches / Oil / Alchemist's Fire** (`0407` Doran's Stores) for Trolls; Fighter/Ranger/Rogue bows + Barbarian maul + Jorvik `Mending` scroll (`30 gp`) for Oozes |
| `radiant_divine_no_fire` | Devotion Paladin, Life Cleric, Lore Bard, Open Hand Monk | **No** | **Yes** (Cleric/Bard) | Mundane **Torches / Alchemist's Fire** for Trolls; Monk unarmed Force/Bludgeoning + Radiant/Psychic spells = **0.00 corrosion** vs. Oozes; Paladin L6 Aura of Protection vs. Shield Bash |
| `arcane_skirmishers` | Champion Fighter, Evoker Wizard, Land Druid, Hunter Ranger | **Yes** (Wizard/Druid) | **Yes** (Wizard/Druid) | Wizard/Druid Fire spells for Trolls; Wizard avoids Lightning on Oozes (switches to Fire/Force) + Fighter bow = **0.00 corrosion** |

---

## 3. Borders Encounter Rosters & Bounded Force Caps

| Encounter ID | Locale | Exact SRD 5.2 Roster | Raw SRD XP | Tactical Enemy Cap | Intended Level |
| --- | --- | --- | ---: | ---: | --- |
| `troll_six_unprepared` *(control)* | `0702` | 6× Troll (CR 5, p. 330) | 10,800 | 6 *(unstaged control)* | TPK proof |
| `troll_wagon_pack` | `0702` | 2× Troll (CR 5, p. 330) | 3,600 | 2 (+ severed Limbs) | L5–L6 |
| `shore_scouts` | `0912` | 1× Warrior Veteran, 2× Scout, 2× Bandit | 950 | 5 | L5 |
| `ochre_jellies` | `0309` | 2× Ochre Jelly (CR 2, p. 309) | 900 | 2 (+ Splits) | L6 |
| `black_pudding` | `0309` | 1× Black Pudding (CR 4, pp. 262–263) | 1,100 | 1 (+ Splits) | L6 |
| `sigrun_stage1_vanguard` | `0107` | 1× Bandit Captain, 2× Scout, 2× Bandit | 700 | 5 | L6 |
| `sigrun_stage2_baggage` | `0107` | 1× Warrior Veteran, 1× Bandit Captain, 2× Tough | 1,250 | 4 | L6 |
| `sigrun_stage3_command` | `0107` | 1× Gladiator (Sigrun), 2× Warrior Veteran | 3,200 | 3 | L6–L7 |
| `maracan_court` | `1316` | 1× Gladiator (Maracan), 1× Knight, 2× Guard | 2,550 | 4 | L7 (optional) |

---

## 4. Key Regime Highlights (150 Seeds Each, `seed_base=2000`)

### 4.1 `0702` Trolls — Unstaged 6-Troll Control vs. Staged 2-Troll Pack

| Party Comp | Lv | Unstaged 6 Trolls (Prep Win% / Rnds) | Staged 2 Trolls Blind (Win% / Regens / Limbs / Death%) | Staged 2 Trolls Prepared (Win% / Regens / Limbs / Death%) |
| --- | ---: | --- | --- | --- |
| `canonical_quartet` | 5 | 0.0% / 2.1 | 0.0% / 6.8 / 0.66 / 22.7% | **97.3%** / 1.3 / 0.00 / 0.7% |
| `martial_no_fire_acid` | 5 | 0.0% / 2.3 | 0.0% / 9.1 / 0.83 / 26.0% | **100.0%** / 2.1 / 0.00 / 0.7% |
| `radiant_divine_no_fire` | 5 | 0.0% / 2.2 | 0.0% / 9.2 / 0.71 / 10.0% | **98.7%** / 3.2 / 0.00 / 0.0% |
| `arcane_skirmishers` | 5 | 0.0% / 2.2 | 42.0% / 5.1 / 0.91 / 20.0% | **100.0%** / 0.5 / 0.00 / 0.0% |
| `canonical_quartet` | 6 | — | 0.0% / 8.0 / 0.68 / 32.0% | **100.0%** / 1.3 / 0.00 / 1.3% |
| `martial_no_fire_acid` | 6 | — | 0.0% / 10.1 / 0.82 / 26.0% | **99.3%** / 2.1 / 0.00 / 0.0% |
| `radiant_divine_no_fire` | 6 | — | 0.0% / 10.1 / 0.67 / 12.7% | **99.3%** / 3.1 / 0.00 / 0.0% |
| `arcane_skirmishers` | 6 | — | 50.7% / 5.8 / 1.08 / 19.3% | **100.0%** / 0.4 / 0.00 / 0.7% |

### 4.2 `0309` Ooze Split & Black Pudding Corrosive Gear Pressure (L6)

| Party Comp | Encounter | Blind (Win% / Rnds / Splits / WpnCor / ArmCor) | Prepared Tactical (Win% / Rnds / Splits / WpnCor / ArmCor / Dest%) |
| --- | --- | --- | --- |
| `canonical_quartet` | `ochre_jellies` | 100.0% / 3.2 / 2.67 / 0.00 / 0.00 | **100.0%** / 2.1 / **1.42** / 0.00 / 0.00 / 0.0% |
| `martial_no_fire_acid` | `ochre_jellies` | 100.0% / 3.7 / 3.24 / 0.00 / 0.00 | **100.0%** / 2.0 / **1.89** / 0.00 / 0.00 / 0.0% |
| `radiant_divine_no_fire` | `ochre_jellies` | 100.0% / 2.8 / 2.48 / 0.00 / 0.00 | **100.0%** / 2.0 / **1.94** / 0.00 / 0.00 / 0.0% |
| `arcane_skirmishers` | `ochre_jellies` | 100.0% / 3.9 / 3.35 / 0.00 / 0.00 | **100.0%** / 2.0 / **1.69** / 0.00 / 0.00 / 0.0% |
| `canonical_quartet` | `black_pudding` | 100.0% / 2.1 / 1.92 / 0.00 / 0.00 | **100.0%** / 1.5 / **0.97** / 2.81 *(mendable)* / **0.00** / 0.0% |
| `martial_no_fire_acid` | `black_pudding` | 100.0% / 2.4 / 1.91 / 0.00 / 0.79 | **100.0%** / 1.1 / **1.00** / 2.03 *(mendable)* / **0.00** / 0.0% |
| `radiant_divine_no_fire` | `black_pudding` | 100.0% / 2.0 / 1.86 / 0.00 / 0.60 | **100.0%** / 1.3 / **1.00** / **0.00** / **0.00** / 0.0% |
| `arcane_skirmishers` | `black_pudding` | 100.0% / 2.6 / 1.97 / 0.00 / 0.01 | **100.0%** / 1.3 / **0.97** / **0.00** / **0.00** / 0.0% |

### 4.3 `0107` Sigrun's Command Tent (`sigrun_stage3_command`, L6 → L7)

| Party Comp | Lv | Unprepared Blind (Win% / Death% / Rnds) | Prepared Stage 1+2 Sabotage (Win% / Death% / Rnds) |
| --- | ---: | --- | --- |
| `canonical_quartet` | 6 | 24.0% / 52.0% / 8.4 | **82.0%** / 12.7% / 7.1 |
| `martial_no_fire_acid` | 6 | 95.3% / 11.3% / 6.0 | **100.0%** / 2.7% / 5.7 |
| `radiant_divine_no_fire` | 6 | 94.7% / 8.7% / 6.8 | **93.3%** / 5.3% / 7.2 |
| `arcane_skirmishers` | 6 | 68.7% / 32.7% / 8.2 | **96.0%** / 4.0% / 6.6 |
| `canonical_quartet` | 7 | 50.0% / 54.7% / 8.9 | **95.3%** / 6.7% / 6.7 |
| `martial_no_fire_acid` | 7 | 99.3% / 8.0% / 5.6 | **100.0%** / 0.0% / 5.5 |
| `radiant_divine_no_fire` | 7 | 97.3% / 8.0% / 6.9 | **98.0%** / 3.3% / 7.1 |
| `arcane_skirmishers` | 7 | 84.7% / 27.3% / 8.2 | **98.0%** / 2.7% / 6.4 |

---

## 5. Verified Tactical & Design Mitigations (Zero SRD Stat Nerfs)

1. **Doran's Ranger Stores (`0407`) & Caravan Strongbox (`0702`):** Always stock mundane Fire/Acid supplies (`alchemists_fire`, `oil_flask`, torches) and `trail_rations_3d` so non-caster parties (`martial_no_fire_acid`, `radiant_divine_no_fire`) can reliably suppress Troll Regeneration without requiring a Wizard or Sorcerer.
2. **2-Mile Smoke Scouting Window (`0702`):** Enforced via K3 `TravelApproachContext` on `leg.bm.0407_to_0702`, preventing blind 6-Troll ambushes and allowing pre-combat preparation and staging (`2+2+2`, plus driving off the final carrion pair for 2,400 XP).
3. **Gatehouse Corrosion Clues & `Mending` Access (`0309` / `1316`):** Pre-combat warnings in `loc.bmb2.keep_portico` flag pitted blades before `loc.bmb2.keep_great_hall`; `district_w4.py`'s `Mending` cantrip and Jorvik Market's `scroll_mending` (30 gp) restore non-destroyed corroded weapons and armor cleanly.
4. **Sigrun 3-Stage Progression & Fail-Forward Palisade Defense (`0107`):** Completing Stage 1 (Vanguard) and Stage 2 (Supply Train) disrupts Sigrun's command tent without shrinking any stat block; if the 3-day `clock.bm.0107.sigrun_march` expires, the arc fails forward cleanly into `resolve_blackoak_palisade_defense`.

---

Reproduce verbatim via:
```powershell
uv run --directory engine-backend --locked python -m adventure.borders_balance
uv run --project engine-backend --locked pytest engine-backend/tests/test_borders_x2_balance.py
```

Blackmarsh source: Robert S. Conley, CC BY 4.0; [source credit and decisions](../SOURCE_REVIEW.md).  
Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
