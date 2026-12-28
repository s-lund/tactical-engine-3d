# Blackmarsh — Atacyl's Legacy (L5–8) Integration Plan

Status: **Integrated on `master` (11 December 2026)** — shared SRD 5.2 combat hooks, Schema-13 K1/K3 bridge, `/legacy/slice1/*` API, 47 approved text assets, 21,600-trial X2 report, 6 scenes, 3 portraits, and `darkheart_wraith` (`?check=darkheart_wraith`) synced & live-Playwright verified; see [Section 7 — Done vs. Missing](#7-current-status-snapshot-11-december-2026-done-vs-missing) and [INTEGRATION_HANDOFF.md](INTEGRATION_HANDOFF.md).  
Date: 11 December 2026  
Worktree / Branch: Merged from `feat/blackmarsh-legacy` into `master` (`4272b41c`), integrated on `master` (`9c10b587`)  
Author / Reviewer: Primary agent (same-agent reconnaissance and planning review; no independent reviewer claimed yet).

## 1. Scope, Baseline & Parallel Isolation

This arc develops the **Atacyl's Legacy (provisional L5–8)** chapter of the staged Blackmarsh campaign, anchored on three original-source locations from Robert S. Conley's *Blackmarsh*:

1. **`blackmarsh.hex.0918` — Sir Autse Darkheart's Conclave** ([RTF L274–275](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L274)): ruined Bright Empire wizards' conclave on a lake bluff occupied by Sir Autse Darkheart (legacy `Ftr12`, transformed into a wraith and Atacyl's former second-in-command) and his undead garrison of skeletons, zombies, wights, and lesser wraiths.
2. **`blackmarsh.hex.1214` — Atacyl's Surviving Coven** ([RTF L294–295](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L294)): marsh island held by the few aging survivors of the warlock coven that raised Atacyl as a vampire a century ago, half of whom Atacyl slaughtered upon waking.
3. **`blackmarsh.hex.0913` / `blackmarsh.town.01` — Deeper Undercastle (Slice 2)** ([RTF L228–237](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L228)): unexplored lower levels beneath Castle Blackmarsh beyond `loc.bmu2.workroom`'s blocked stair. **Explicitly deferred to Slice 2** so Slice 1 remains cleanly bounded and testable.

### Authority, Attribution & Strict Locks

- **Setting source authority:** `story/Blackmarsh/Blackmarsh_Ver_11.rtf` (SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`), Robert S. Conley / Bat in the Attic Games (copyright 2011), licensed under CC BY 4.0 per [SOURCE_REVIEW.md](../SOURCE_REVIEW.md). Original files and `intake/` remain unchanged.
- **Rules authority:** `rules/SRD_CC_v5.2.pdf` exclusively (see repo-root `NOTICE`). Never use SRD 5.1, SRD 5.2.1, unlicensed books, or memory. No Wizards trademarks.
- **STRICT SOURCE LOCK — Rumor 13 ([RTF L139](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L139)):** *"Actayl Oathbinder survived the clearing of the lighthouse and is now in Jorvik raising an army (F)."* Rumor 13 **stays false**. Atacyl Oathbinder was destroyed forty years ago and must **never** be authored as alive, secretly surviving, or returned in 0918, 1214, or Slice 2. Historical ambiguity ("supposedly", L232) remains reported history only.
- **No Downscaling Lock:** Per [BM24_RECONCILIATION.md](../BM24_RECONCILIATION.md) and [BM33_INTEGRATION_REHEARSAL.md](../BM33_INTEGRATION_REHEARSAL.md), Darkheart and his Wraiths must **not** be downscaled to fit L4 combat. Higher-level threats keep their true danger; investigation, scouting, parley, preparation, and safe withdrawal let L5–6 parties engage meaningfully before L6–8 direct confrontation.

### Already-Shipped Engine Foundation (Do Not Rebuild)

Verified directly in code at baseline `82e53080` (`PLAN.md`, `CAPABILITIES.md`, `srd/c5_*.py`, `game_c5_*.py`, `srd/drain.py`, `srd/monsters.py`, `srd/monsters_v5.py`):

- **L1–L12 progression** across all 12 SRD 5.2 classes & 9 species (`adventure/progression.py`: L5 = 6,500 XP, L6 = 14,000 XP, L7 = 23,000 XP, L8 = 34,000 XP).
- **Counter-undead & recovery spells already shipped:** `Turn Undead` + L5 `Sear Undead` (`srd/c5_cleric.py`, `game_c5_casters.py`), `Daylight` (L3, creates real 60-ft sunlight sphere per SRD 5.2 p. 122, `game_c5_l3.py`), `Dispel Magic` (L3, `game_c5_l3.py`), `Revivify` (L3, `game_c5_revivify.py`), `Death Ward` (L4, `game_c5_l4_l6.py`), `Aura of Life` (L4, `game_c5_l4_l6.py`), `Greater Restoration` (L5, restores `hp_max_reduction`, `game_c5_l4_l6.py`), `Sunbeam` (L6, 60-ft line + 30-ft sunlight mote, `game_c5_l4_l6.py`), and playable `Spell Scrolls` (`srd/c5_scrolls.py`, `game_c5_scrolls.py`).
- **Existing exact SRD 5.2 monsters:** `Skeleton` (p. 322), `Zombie` (p. 340), `Ghoul` (p. 285), `Cultist` & `Cultist Fanatic` (p. 275), `Specter` (p. 324), `Wight` (p. 338).
- **Existing persistent HP max reduction:** `srd/drain.py` (`reduce_hp_max`, `restore_hp_max`, death at `hp_max == 0`).

### Engine Gaps Identified for Standalone Proof & Sequential Integration

Reconnaissance of `game_c5_revivify.py`, `game_monsters.py`, and `game_c5_l4_l6.py` found three specific mechanical gaps to handle cleanly in our standalone modules now and wire at the Integration Handoff Gate:

1. **`Aura of Life` vs. Monster `Life Drain`:** `game_c5_l4_l6.py` checks `_aura_of_life_protects(target)` for `Harm` (L2660) and applies Necrotic resistance in `_l4_l6_hurt` (L239), but `game_c5_revivify.py:_native_reduce_hp_max` (L144) does not yet block HP max reduction when protected by `Aura of Life`, nor does `game_monsters.py` route monster Necrotic damage through `_aura_of_life_protects`.
2. **`Sunlight Sensitivity` in Active `Daylight` / `Sunbeam`:** `SPECTER` and `WIGHT` already store `traits=('sunlight_sensitivity',)` in `srd/monsters_v5.py` (with underground arenas previously ignoring it), and `Daylight` / `Sunbeam` create sunlight areas, but `game_monsters.py` / `srd/attack.py` do not yet enforce Disadvantage on attack rolls and ability checks for creatures with `sunlight_sensitivity` inside sunlight zones or open-bluff daylight.
3. **Wraith `Create Specter` & `Death Ward` vs. HP-Max-0 Interaction:** `Create Specter` (SRD 5.2 p. 340) requires corpse timing (`≤ 1 minute`, already tracked by `NativeCorpseStamp` in `game_c5_revivify.py`) and an explicit spawn cap (max 7) plus X2 policy; `Death Ward` (SRD 5.2 p. 122) vs. `Life Drain` killing via `hp_max == 0` requires an explicit, SRD-cited resolution rule.

### Parallel Isolation Boundaries (CRITICAL)

Two other threads are concurrently active (Botanical Dwellings `0814` polish holding the single-agent `map-visualizer/` lock; Rangers & Disputed Borders `0407+` owning shared K1/K3 regional modules).

- **Do NOT touch in Phase 1:** `map-visualizer/**`, `assets_index.json`, `map-visualizer/public/**`, `scripts/sync_assets.py --write`, `PLAN.md`, `docs/adventures/blackmarsh/PLAN.md`, `engine-backend/campaign_packages.py`, `campaign_state.py`, `campaign_manual_saves.py`, `campaign_api.py`, `models.py`, `adventure/district.py`, `district_services.py`, `district_w4.py`, any K1/K3 regional foundation modules, or any frozen historical files (`candidate.py`–`candidate_v8*.py`, `v1`–`v11` imports, existing `blackmarsh_opening` / `undercastle` / `lower_works` / `botanical` fixtures/catalogs).
- **Exclusive write scope:**
  - `docs/adventures/blackmarsh/legacy/**`
  - `docs/writing/blackmarsh-legacy*.md`
  - `content/text/blackmarsh_legacy*.yaml`
  - `engine-backend/srd/creatures_legacy.py`
  - `engine-backend/adventure/legacy_balance.py`
  - `engine-backend/adventure/legacy_operations.py`
  - `engine-backend/adventure/fixtures/development/blackmarsh_legacy_*.yaml`
  - `engine-backend/tests/test_creatures_legacy.py`, `test_legacy_x2_balance.py`, `test_legacy_*.py`
  - `assets/scenes/blackmarsh_legacy/**` (with local `proposed-bindings.json`)
  - `assets/sprites/enemies/{wraith,darkheart_wraith,coven_warlock}/**` and `assets/sprites/portraits/{wraith,darkheart_wraith,coven_warlock}/**`
- **Dedicated non-default ports/temp:** Isolated `ENGINE_DATA_DIR`, `pytest --basetemp`, and ports `8098`/`3098` if any local server is ever run. Never touch `:8000` or `:3000`. Never trigger GitHub Actions before `2027-01-01` (use `[skip ci]`).

---

## 2. Source Coverage: Facts vs. Authored Additions

| Source Anchor | Literal Source Facts | Authored Additions (Proposed Slice 1 / Slice 2) | Slice / Status |
| --- | --- | --- | --- |
| `blackmarsh.hex.0918` ([RTF L274–275](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L274)) | Bright Empire wizards' conclave ruins on a bluff overlooking a lake; abandoned after the empire's fall; now occupied by Sir Autse Darkheart (legacy `Ftr12`, transformed into a wraith, Atacyl's former second-in-command after Atacyl's failed attempt on Castle Blackmarsh); crawling with skeletons, zombies, wights, and lesser wraiths under Darkheart's command. | Specific bluff trail, open-air lake terrace (daylight/retreat anchor), shattered gatehouse, vaulted cloister/scriptorium, ossuary court, and Darkheart's war-sanctum; specific tactical rosters; scouting/retreat mechanics; recoverable Bright Empire records & martial relics; optional commission from Castle Blackmarsh / Temple of Thor. | **Slice 1 (Core)** — pending Grill |
| `blackmarsh.hex.1214` ([RTF L294–295](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L294)) | Marsh island home to a coven of warlocks established a century ago after Castle Blackmarsh fell; fleeing magic-users brought Atacyl's body here and oversaw his vampire resurrection; Atacyl slaughtered half the coven before fleeing into the bogs; only a few aging members remain, struggling to survive. | Marsh-island landing and weathered reed-sanctuary; 2–3 named aging elders (e.g., an elder warlock speaker + surviving attendant) who dread Darkheart's growing hold over the southern bluffs; parley/intel/countermeasure trade (ward scroll, anti-wraith briefing, eyewitness proof that Atacyl was mad and truly destroyed) **or** optional hostile conflict. | **Slice 1 (Optional hook — Grill Q1)** |
| `blackmarsh.rumor.13` ([RTF L139](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L139)) | *"Actayl Oathbinder survived the clearing of the lighthouse and is now in Jorvik raising an army (F)."* | Referenced only as a **disproved rumor / false belief** if mentioned by townsfolk or elders; recovered evidence confirms Darkheart holds 0918 on his own remnant authority, never Atacyl's return. | **Strict Lock (False)** |
| `blackmarsh.rumor.19` ([RTF L145](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L145)) | *"Most of the magic-users from the time of the Bright Empire lived in conclaves south of the Black Marshes. Their ruined homes are dangerous but many remain untouched (T)."* | True regional framing explaining why 0918's bluff conclave still holds intact Bright Empire wards, libraries, and stonework. | **Slice 1 Context** |
| `blackmarsh.hex.0913` & `blackmarsh.town.01` ([RTF L228–237](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L228)) | Atacyl's castle experiments left unexplored lower levels; elves hold the castle to keep former allies out; mind-control helmet is only a rumor; Temple of Thor (`03`) and Rangers (`0407`) recommend parties. | **Slice 2 (Deferred):** Deeper undercastle vault beyond `loc.bmu2.workroom`. In Slice 1, Darkheart's war-sanctum may contain an authored dispatch/key note pointing back toward sealed lower vaults beneath 0913 (future Slice 2 hook only; never confirms helmet or Atacyl survival). | **Slice 2 (Deferred)** |
| Town contacts (`0913`) & Rangers (`0407`) | Mara Venn (Temple of Thor, `blackmarsh_opening`), Warden Ilvaren Sael (Castle Gate, `blackmarsh_undercastle`), Blackmarsh Rangers (`blackmarsh.faction.rangers`, L170–178). | Slice 1 entry hook (Grill Q4) + clean K1/K3 handoff interface note so Borders thread's Ranger reputation/travel hooks can optionally plug in during sequential integration without coupling code today. | **Slice 1 Hook + K1/K3 Interface** |

---

## 3. Exact SRD 5.2 Creature & X1 Conversion Plan

All stat blocks derive **strictly** from `rules/SRD_CC_v5.2.pdf` (read directly via `pypdf` during reconnaissance).

### 3.1 Exact Unmodified SRD 5.2 Stat Blocks

| Creature | SRD 5.2 Citation | CR / XP | Key Mechanics & Role | Module |
| --- | --- | --- | --- | --- |
| **Skeleton** | Monsters → Skeleton (p. 322) | CR 1/4 (50 XP) | Shortsword / Shortbow, Bludgeoning vulnerability | Existing `srd/monsters.py` |
| **Zombie** | Monsters → Zombie (p. 340) | CR 1/4 (50 XP) | Undead Fortitude | Existing `srd/monsters.py` |
| **Specter** | Monsters → Specter (p. 324) | CR 1 (200 XP) | Fly 50 (hover), Incorporeal Movement, Sunlight Sensitivity, Life Drain (+4, 2d6 Necrotic + max HP reduction). Used for "lesser wraiths" / `Create Specter` spawns. | Existing `srd/monsters_v5.py` |
| **Wight** | Monsters → Wight (p. 338) | CR 3 (700 XP) | Multiattack (2× Necrotic Sword/Bow, 1 replaceable with DC 13 CON Life Drain 1d8+2), Sunlight Sensitivity. Darkheart's field lieutenants. | Existing `srd/monsters_v5.py` |
| **Cultist Fanatic** | Monsters → Cultist Fanatic (p. 275) | CR 2 (450 XP) | Pact Blade, Command, Hold Person, Spiritual Weapon. Optional junior Coven acolyte. | Existing `srd/monsters.py` |
| **Wraith** *(NEW)* | Monsters → Wraith (pp. 339–340) | CR 5 (1,800 XP; PB +3) | AC 13, HP 67 (`9d8+27`), Speed 5 ft., Fly 60 ft. (hover); STR 6, DEX 16, CON 16, INT 12, WIS 14, CHA 15; Resist Acid/B/Cold/Fire/P/S; Immune Necrotic/Poison + 9 conditions; Darkvision 60 ft.; **Incorporeal Movement** (1d10 Force ending in object); **Sunlight Sensitivity**; **Life Drain** (+6 melee, 5 ft, `4d8+3` [avg 21] Necrotic + equal HP max reduction, **no save**); **Create Specter** (Action, Humanoid corpse within 10 ft dead ≤ 1 min, max 7). | **New `srd/creatures_legacy.py`** |
| **Mage** *(NEW)* | Monsters → Mage (p. 302) | CR 6 (2,300 XP; PB +3) | AC 15, HP 81 (`18d8`), INT 17 (Save +6), WIS 12 (Save +4); Multiattack 3× Arcane Burst (+6, `3d8+3` Force); DC 14 Spellcasting (Fireball L4 2/Day, Invisibility 2/Day, Cone of Cold 1/Day, Fly 1/Day); Bonus Misty Step (3/Day); Reaction Protective Magic (Counterspell/Shield 3/Day). Reference baseline for 1214 Coven elder if hostile. | **New `srd/creatures_legacy.py`** |

### 3.2 X1 Reviewed Adaptations (Not in SRD 5.2 — Require Grill Sign-Off)

1. **Sir Autse Darkheart (`Ftr12` Wraith Commander — 0918):**
   - *Why X1 adaptation is required:* `rules/SRD_CC_v5.2.pdf` contains **no Death Knight, Warlord, or Wraith Lord** block. The only SRD 5.2 Undead above CR 5 are `Vampire` (CR 13, p. 332), `Mummy Lord` (CR 15, p. 306), and `Lich` (CR 21, p. 301). SRD 5.2 martial Humanoid references are `Warrior Veteran` (CR 3, p. 334: Multiattack 2, Parry +2), `Knight` [printed under duplicate heading on p. 299] (CR 3: Plate AC 18, Frightened immunity, Multiattack 2, Parry +2), and `Gladiator` (CR 5, p. 286: HP 112, AC 16, Multiattack 3, Parry +3).
   - *Design invariant:* Darkheart must **retain** exact SRD 5.2 Wraith traits (`Incorporeal Movement`, `Sunlight Sensitivity`, `Create Specter`, Necrotic/Poison immunity, Wraith resistances, Fly 60 ft hover) AND express his legacy `Ftr12` martial commander stature for L6–8 **without** turning into unfair double-Life-Drain spam or downscaling to L4.
   - *Grill options (Q2):*
     - **Option A (Recommended):** **CR 8 Wraith Martial Commander (3,900 XP, PB +3)** — SRD 5.2 Wraith chassis elevated with spectral armor/martial mastery: AC 16, HP 127 (`15d8 + 60`), proficient STR/CON/WIS saves, **Multiattack** (two *Spectral Greatsword* attacks [+7, `2d6+4` Slashing + `1d8` Necrotic], OR one *Spectral Greatsword* + one *Life Drain* [+7, `4d8+3` Necrotic + HP max reduction] — explicitly capping Life Drain to once per turn), **Parry** Reaction (+3 AC vs one melee hit, modeled on SRD Gladiator p. 286), and **Commander's Order** Bonus Action (Recharge 5–6 or 1/turn: one allied undead within 30 ft immediately moves up to half speed or makes one weapon attack as a Reaction).
     - **Option B:** **CR 9–10 Legendary Wraith Commander (5,000–5,900 XP, PB +4)** — AC 17, HP ~153–170, same Multiattack (capped at 1 Life Drain/turn) + Parry + **Legendary Resistance (2/Day)** + **Legendary Actions (2/round: Spectral Stride, Blade Strike, Rally Retinue)** — strictly tuned as a capstone L7–8 boss where L5–6 parties scout and retreat.
     - **Option C:** **CR 7 Wraith Captain + Retinue Focus (2,900 XP, PB +3)** — lighter boss chassis (AC 15, HP ~105, Multiattack 1 Blade + 1 Life Drain, Parry +2), placing more of the encounter budget into his Wight lieutenants and Wraith flankers.

2. **Aging Coven Warlock (1214, if included in Slice 1):**
   - Source explicitly describes *"a coven of warlocks... only a few aging members remain"* who have *"struggled to survive"* (L294–295).
   - Built transparently on SRD 5.2 `Cultist Fanatic` (CR 2, p. 275) + `Mage` (CR 6, p. 302) / SRD 5.2 Warlock spells already in engine (`Eldritch Blast`, `Hex`, `Hellish Rebuke`, `Hold Person`, `Dispel Magic`, `Counterspell`, `Dimension Door`), scaled cleanly to **CR 4 (1,100 XP, HP ~58–65, fragile elder caster)** for the Coven speaker if provoked into combat, alongside 1–2 `Cultist Fanatic` / `Cultist` attendants (or exact SRD `Mage` CR 6 for the Coven Matron). Primary role is social parley/lore/countermeasure trade, not a mandatory dungeon grind.

---

## 4. X2 Life Drain, Escape & Recovery Risk Model

From `BM33_IMPORT_BALANCE_FOLLOWUP.md` and `rules/SRD_CC_v5.2.pdf` (pp. 17, 37, 111, 122, 137, 159, 166, 339–340):

- **Quantitative lethality baseline:** One SRD 5.2 Wraith hits at `+6` for `4d8 + 3` (mean **21.0**, crit mean **39.0**) Necrotic damage and reduces Hit Point maximum by the exact damage taken **with no saving throw**. Against an L5–6 hero (32–62 HP max), two hits (or one critical hit on a caster) kills instantly at `HP max = 0` — blocking ordinary healing and `Revivify` (unless max HP is restored first) and opening the corpse to `Create Specter` within 1 minute.
- **Counter-play tools already shipped in the engine:**
  - `Daylight` (L3 — Cleric, Druid, Paladin, Ranger, Sorcerer; or Uncommon L3 Spell Scroll): 60-ft sunlight sphere, 1 hr, NO concentration → imposes **Disadvantage** on Wraith/Wight/Specter attacks (`Sunlight Sensitivity`), slashing crit chance from `5%` to `0.25%` and mean Life Drain per round by ~40–55%.
  - `Turn Undead` + `Sear Undead` (L5 Cleric): controls undead retinue and deals `(Wis mod)d8` Radiant without breaking turn.
  - `Aura of Life` (L4 — Cleric 7, Paladin 13, or Rare L4 Scroll): 30-ft Emanation granting **Necrotic Resistance** AND **total immunity to HP max reduction**.
  - `Death Ward` (L4 — Cleric 7, Paladin 13, or Rare L4 Scroll): prevents dropping to 0 HP once (requires explicit X2 ruling on `hp_max == 0`).
  - `Greater Restoration` (L5 — Cleric/Bard/Druid 9, or Rare L5 Scroll, or Temple/Coven service): clears all HP max reduction immediately.
  - `Sunbeam` (L6 — Cleric/Druid/Sorcerer/Wizard 11, or Very Rare Scroll): 6d8 Radiant + Blinded + 30-ft sunlight mote.
- **Planned `adventure/legacy_balance.py` probe matrix (Phase 1):**
  - Deterministic seeded Monte Carlo harness testing **at least 4 distinct L5–L8 party compositions**:
    1. Continuing canonical quartet (`Champion Fighter`, `Draconic Sorcerer`, `Life Cleric`, `Thief Rogue`) at L5, L6, L7, L8
    2. **No-Cleric martial/arcane party** (`Berserker Barbarian`, `Evoker Wizard`, `Hunter Ranger`, `Open Hand Monk`) using Scrolls / Daylight / Coven aid / retreat
    3. **Paladin/Bard/Warlock/Druid party** (`Devotion Paladin`, `Lore Bard`, `Fiend Warlock`, `Land Druid`)
    4. **Cleric + Paladin radiant-specialist party** (`Devotion Paladin`, `Life Cleric`, `Evoker Wizard`, `Thief Rogue`)
  - Four tactical regimes per party: **Scouting & Retreat**, **Unprepared Rush** (no sunlight/wards), **Prepared Counter-Play** (`Daylight` + `Turn/Sear Undead` + `Death Ward` / `Aura of Life` / `Scrolls` / `Dispel Magic`), and **Post-Drain Recovery** (`Greater Restoration` / `Long Rest` withdrawal loop).

---

## 5. Asset Reuse vs. New Commissions (Source-Only Staging)

Audited directly against `assets_index.json` (read-only):

### 5.1 Reusable Indexed Art (Zero New Commissions Needed)

| Role | Existing Indexed Asset Key | Complete Poses? | Notes |
| --- | --- | --- | --- |
| Skeleton guards/archers | `skeleton` (`sprites/enemies/skeletons/no_armor_sword/*`) & `burial_skeleton` | Yes (4/5 poses + portraits) | Reuse directly for 0918 outer garrison. |
| Zombie rank-and-file | `zombie` (`sprites/enemies/undead/zombie/*`) | Yes (5 poses + portrait) | Reuse directly for 0918 courtyard/ossuary. |
| Wight lieutenants | `wight` (`sprites/enemies/undead/wight/*`) | Yes (5 poses + portrait) | Reuse directly for Darkheart's officers. |
| Lesser wraiths / Create Specter spawns | `specter` (`sprites/enemies/undead/specter/*`) | Yes (5 poses + portrait) | Reuse directly for Specters & spawned spirits. |
| Coven junior attendants (if needed) | `cultist` & `cultist_fanatic` (`sprites/enemies/cultists/*`) | Yes (5 poses + portraits) | Reuse directly; distinct elder gets new `coven_warlock`. |
| Town contacts | Existing portraits for Mara Venn & Warden Ilvaren Sael | Yes | Reuse verbatim; never modify existing portraits. |

### 5.2 Genuinely New Source-Only Art (Exclusive Subdirectories + Local `proposed-bindings.json`)

All staged assets remain **source-only** in Phase 1 (NO edits to `assets_index.json` or `map-visualizer/public/`):

1. **New Combatant Sprites** (full `asset-creation` contract: `idle`, `attack`, `defend`, `hit` 8-dir `2048×256` RGBA binary-alpha sheets + `384×512` 3:4 portrait bust + contact-sheet pixel verification via `check_sheet.py`):
   - `assets/sprites/enemies/wraith/` + `assets/sprites/portraits/wraith/wraith_portrait.png` (SRD 5.2 Wraith — hooded tattered shroud, elongated spectral claws, distinct darker/heavier silhouette than `specter`)
   - `assets/sprites/enemies/darkheart_wraith/` + `assets/sprites/portraits/darkheart_wraith/darkheart_wraith_portrait.png` (Sir Autse Darkheart — spectral armored knight-commander wraith in corroded helm/plate with spectral greatsword & tattered campaign cloak)
   - `assets/sprites/enemies/coven_warlock/` + `assets/sprites/portraits/coven_warlock/coven_warlock_portrait.png` *(if 1214 is included in Slice 1)* — aging marsh-warlock elder in salt-stained dark wool cloak with gnarled bone-fetish staff
2. **New Slice 1 Environment Paintings** (`1536×1024` opaque RGB PNGs → `assets/scenes/blackmarsh_legacy/` + `proposed-bindings.json`):
   - `bluff_overlook-v1.png` — 0918 open-air lake bluff landing & retreat anchor (daylight exterior)
   - `conclave_gatehouse-v1.png` — 0918 shattered Bright Empire gatehouse & outer courtyard
   - `ruined_scriptorium-v1.png` — 0918 collapsed vaulted cloister & scriptorium (skylight aperture / interior)
   - `darkheart_sanctum-v1.png` — 0918 Darkheart's inner vaulted war-hall & Bright Empire banner alcoves
   - `conclave_map-v1.png` — 0918 exterior-first bluff site schematic (progressive interior disclosure)
   - *(If 1214 is included in Slice 1):* `coven_island_shrine-v1.png` — 1214 marsh-island reed landing & weathered elders' stone hut

---

## 6. Division of Labor, Dependencies & Handoff Gate

Capability labels: **A** = strong reasoning / rules / writing / review; **B** = bounded tests / packaging / checks; **C** = image generation & pixel QA. (Single-agent execution discloses same-agent review.)

| Task ID | Status | Deliverable / Exclusive Files | Role | Depends On | Acceptance Evidence |
| --- | --- | --- | --- | --- | --- |
| **L0** | **Done** | Reconnaissance + `docs/adventures/blackmarsh/legacy/PLAN.md` | A | Grounding docs + SRD 5.2 PDF | Plan complete; source facts separated; SRD pages verified; worktree isolated. |
| **L1** | **Done** | Grill decisions recorded in `docs/adventures/blackmarsh/legacy/GRILL_DECISIONS.md` | A + User | L0 | All 4 recommended options approved by user (Slice 1 = 0918+1214; Darkheart X1 CR 8; strict X2 Life Drain/escape/recovery; tiered L5→L6–7, 20,500 party XP). |
| **L2** | **Done** | Exact SRD 5.2 Wraith, Mage, Darkheart commander, Coven blocks in `engine-backend/srd/creatures_legacy.py` + `tests/test_creatures_legacy.py` | A | L1 | 8/8 pytest passing against exact `rules/SRD_CC_v5.2.pdf` citations. |
| **L3** | **Done** | Seeded X2 Monte Carlo harness `engine-backend/adventure/legacy_balance.py`, `tests/test_legacy_x2_balance.py`, and report `docs/adventures/blackmarsh/legacy/X2_BALANCE_REVIEW.md` | A / B | L2 | 21,600 trials (200 seeds × 108 scenarios) across 4 party comps (incl. 2 no-Cleric builds); 9/9 balance tests passing. |
| **L4** | **Done** | Slice 1 manuscript, contracts, expectations (`docs/adventures/blackmarsh/legacy/*.md`), writing review (`docs/writing/blackmarsh-legacy.md`), reviewed text catalog (`content/text/blackmarsh_legacy.yaml`), `adventure/legacy_operations.py`, development YAML (`adventure/fixtures/development/blackmarsh_legacy_slice1.yaml`), and isolated backend tests (`tests/test_legacy_*.py`) | A | L1, L2, L3 | `scripts/text_assets.py` PASS (47 reviewed assets); `scripts/check_invariants.py` PASS; operations & route tests passing. |
| **L5** | **Done** | Environment paintings (`assets/scenes/blackmarsh_legacy/**`), portraits (`assets/sprites/portraits/**`), and all 3 Slice 1 combatant sprite packages (`assets/sprites/enemies/{darkheart_wraith,wraith,coven_warlock}/**`) + `proposed-bindings.json` + `catalog.json` + `tests/test_legacy_staged_assets.py` | C + A | L1, L4 | 6/6 scenes (`1536×1024` RGB), 3/3 portraits (`384×512` RGB), and all 12 combatant pose sheets (`darkheart_wraith`, `wraith`, `coven_warlock` × `idle`/`attack`/`defend`/`hit`, 96 raw frames) complete, `check_sheet.py` PASS, contact sheets + `1_SW`/`7_SE` visually inspected, and SHA-256 verified. |
| **L6** | **Done** | **Integration Handoff Gate** (`docs/adventures/blackmarsh/legacy/INTEGRATION_HANDOFF.md`) | A | L2–L5 | All targeted pytest, X2 balance, text-asset, invariant, and staged-asset checks green; complete sequential integration checklist for shared combat wiring, Schema-13 saves, K1/K3 hooks, `assets_index.json` sync, and mandatory live Playwright playtest once visualizer lock releases. |
| **L7** | **Done (Core Integrated on `master`)** | **Sequential Integration on `master` (`4272b41c` + `9c10b587`)**: shared SRD 5.2 combat hooks (`game_c5_revivify.py`, `game.py`, `combat.py`, `game_monsters.py`), Schema-13 K1/K3 bridge (`k1_factions.py`, `k3_travel.py`), `/legacy/slice1/*` FastAPI router (`legacy_api.py`, `main.py`), synced 6 scenes + 3 portraits + `darkheart_wraith` (`assets_index.json`, `UnitKind`, `?check=darkheart_wraith`) | A + B | L6 + Borders Schema-13 | All 304/304 backend test files verified (`5,156` + `529` across shards + `50/50` post-edit Legacy suite), `scripts/verify.py --without-backend` PASS (`1,402/1,402` decodes), live HTTP `/legacy/slice1/*` + 13/13 asset HTTP 200 playtest PASS, live Playwright `?check=darkheart_wraith` 4 yaws + `attack`/`defend`/`hit` poses inspected via `read_file` (0 console/network errors). |
| **L8** | **Done (Slice 1 Complete; Slice 2 Deferred)** | Darkheart live HUD hover-card portrait check, normal campaign-picker registration (`campaign_packages.optional_arc_packages()` / `campaign_arcs.py`) + visualizer Legacy UI (`RegionalArcPanels.tsx`) + earned L5→L8 live Playwright playthrough + **`wraith` & `coven_warlock` 4-pose 8-dir sprite packages, `UnitKind`/`?check=` wiring & live Playwright Check B/C** all **COMPLETE**; only deferred Slice 2 (`0913` deeper Undercastle) remains open | C + A | L7 | See Section 7 Done vs. Missing checklist below. |

---

## 7. Current Status Snapshot (11 December 2026): Done vs. Missing

### Done (Integrated & Verified on `master`)
- [x] **Exact SRD 5.2 & X1 Creature Blocks (`engine-backend/srd/creatures_legacy.py`):** Exact SRD 5.2 `WRAITH` (CR 5, pp. 339–340) and `MAGE` (CR 6, p. 302), X1-reviewed `DARKHEART_WRAITH` (CR 8 martial commander: AC 16, HP 127, capped 1 Life Drain/turn, `Parry` +3 AC, `Commander's Order`, never downscaled) and `COVEN_WARLOCK` (CR 4), plus pure SRD resolvers (`SunlightZone`, `extract_sunlight_zones_from_units`, `sunlight_sensitivity_disadvantage`, `incorporeal_object_damage`, `resolve_life_drain`, `check_create_specter`, `resolve_parry`, `check_commanders_order`, `validate_multiattack_choice`, `apply_legacy_block`), all cited to `rules/SRD_CC_v5.2.pdf`.
- [x] **Shared SRD 5.2 Live Combat Engine Hooks:**
  - `engine-backend/game_c5_revivify.py:_native_reduce_hp_max` + `engine-backend/game.py:_hurt` honor live `_aura_of_life_protects(unit)` (blocking `hp_max` reduction and granting Necrotic resistance against Wraith/Specter/Wight/Darkheart hits, SRD 5.2 p. 111).
  - `engine-backend/combat.py:_attack_roll_flags` enforces live `Sunlight Sensitivity` Disadvantage (for both `attack_roll_preview` and `resolve_unit_attack`) across `Daylight` (`AreaEffect`), `Sunbeam` (`conditions`/`spell_modifiers` 30-ft mote), and opened `0918` sun-shutters (`in_sunlight`), guarded by `if attacker.stat_block:` for zero overhead on non-stat-block units.
  - `engine-backend/game_monsters.py` + `engine-backend/game.py` wire `LEGACY_BY_ID` via `block_for_any`, Darkheart `Parry` (+3 AC melee Reaction), `Commander's Order` Bonus Action, capped-1-drain Multiattack, and Wraith `Create Specter` (Action, Humanoid corpse `≤ 10` rounds, max 7).
- [x] **Quantitative X2 Life Drain & Escape Balance Report (`adventure/legacy_balance.py`, `X2_BALANCE_REVIEW.md`):** 21,600 deterministic seeded combat trials (200 seeds × 108 scenarios across 4 L5–L8 party compositions — including 2 no-Cleric builds — × 4 tactical regimes) verifying safe Bluff Overlook sunlit retreat, operable `0918` sun-shutters, `1214` Coven Marsh-Ward Charm, Temple/Coven restoration, and strict SRD 5.2 Spell Scroll class-list eligibility.
- [x] **Schema-13 K1/K3 Integration & Live FastAPI Router:**
  - Extended `adventure/k1_factions.py` (`BLACKMARSH_LEGACY_KNOWLEDGE`, `BLACKMARSH_ALL_KNOWLEDGE`, `LEGACY_WITNESS_REPORTS`, keeping `rumor.bm.13` strictly `false` and filing Rangers/Temple/Greywood witness reports) and `adventure/k3_travel.py` (`BLACKMARSH_LEGACY_LEGS`, `BLACKMARSH_ALL_LEGS`).
  - Added `sync_legacy_to_schema13_k1` and `LegacySlice1Session` (`adventure/legacy_operations.py` with Schema-13 round-trip, Schema-12 migration, per-hero sun-shutter Short-Rest cooldowns, and atomic drain/TPK guards).
  - Mounted live REST endpoints in `engine-backend/legacy_api.py` & `main.py` (`/legacy/slice1/start`, `/state`, `/action`, `/bindings`, `/presentation`).
- [x] **Slice 1 Narrative, Contracts, Validated Manifests & Reviewed Text Catalog:** `GRILL_DECISIONS.md`, `MANUSCRIPT.md`, `CONTRACTS.md`, `EXPECTATIONS.json`, `docs/writing/blackmarsh-legacy.md`, **47** SHA-256-approved English text assets (`content/text/blackmarsh_legacy.yaml`), development fixture (`adventure/fixtures/development/blackmarsh_legacy_slice1.yaml`), and Pydantic-validated `proposed_bindings.json` (`Bindings`) & `proposed_presentation.json` (`Presentation`).
- [x] **Indexed, Synced & Visually Verified Art (`assets_index.json`, `map-visualizer/lib/generated-assets.ts`, `map-visualizer/public/assets/`):**
  - **Sir Autse Darkheart (`darkheart_wraith`):** 4/4 `2048×256` RGBA binary-alpha sheets (`idle`, `attack`, `defend`, `hit`, 32 frames, all 4 `check_sheet.py` PASS + contact sheets inspected) + `384×512` 3:4 HUD portrait + `catalog.json`, wired into `UnitKind` (`models.py`, `map-visualizer/lib/types.ts`) and `?check=darkheart_wraith` (`game_demos.py`, `demo_catalog.py`, `docs/qa-fixtures.md`). Live Playwright visual verification passed across all 4 isometric yaws (`yaw0..yaw3`), `attack`/`defend`/`hit` poses, and live HUD hover-card portrait (`HP 127/127`, 0 console/network errors).
  - **Conclave Wraith (`wraith`):** 4/4 `2048×256` RGBA binary-alpha sheets (`idle`, `attack`, `defend`, `hit`, 32 frames, all 4 `check_sheet.py` PASS + contact sheets & `1_SW`/`7_SE` inspected) + `384×512` 3:4 HUD portrait (bound under both `PORTRAITS` and `NPC_PORTRAITS`) + `catalog.json`, wired into `UnitKind`, `?check=wraith`, and live `0918` campaign spawns. Live isolated Playwright Check B (4 camera yaws + 3 poses) & Check C (`Inspecting Wraith — HP 67/67`, `384×512` portrait, 0 console/HTTP/broken-image errors) passed.
  - **Elder Maren Vael / Coven Warlock (`coven_warlock`):** 4/4 `2048×256` RGBA binary-alpha sheets (`idle`, `attack`, `defend`, `hit`, 32 frames with strict right-hand bone-fetish staff handedness across all 8 angles, all 4 `check_sheet.py` PASS + contact sheets & `1_SW`/`7_SE` inspected) + `384×512` 3:4 HUD portrait (bound under both `PORTRAITS` and `NPC_PORTRAITS`) + `catalog.json`, wired into `UnitKind`, `?check=coven_warlock`, and live `1214` campaign spawns. Live isolated Playwright Check B (4 camera yaws + 3 poses) & Check C (`Inspecting Elder Maren Vael — HP 65/65`, `384×512` portrait, 0 console/HTTP/broken-image errors) passed.
  - **6 Slice 1 Scene/Map Paintings (`1536×1024` RGB):** `bluff_overlook-v1.png`, `conclave_gatehouse-v1.png`, `ruined_scriptorium-v1.png`, `darkheart_sanctum-v1.png`, `conclave_map-v1.png`, `coven_island_shrine-v1.png` (all 6 inspected via `read_file` & verified HTTP 200 on live `:3000`).
  - **3 HUD Portraits (`384×512` RGB):** `darkheart_wraith`, `wraith`, and `coven_warlock` (`PORTRAITS` + `NPC_PORTRAITS`), all 3 inspected via `read_file` & verified live in HUD cards.
- [x] **Darkheart Live HUD Hover-Card Portrait Verified:** Captured and visually inspected live interactive Playwright right-click inspection on `?check=darkheart_wraith` confirming the 3:4 `darkheart_wraith_portrait.png` and `HP 127 / 127` render cleanly inside the live HUD card (0 console/HTTP errors).
- [x] **Normal Campaign Registration & Painted-CRPG Visualizer Legacy UI (`campaign_packages.py`, `campaign_arcs.py`, `game_c5_l4_l6.py`, `map-visualizer/components/RegionalArcPanels.tsx`, `CampaignHUD.tsx`):** Registered `blackmarsh_legacy_slice1` via `optional_arc_packages()` (preserving frozen `registered_districts()`), mounted `loc.bm.temple` (Mara Venn commission, counter-undead scrolls, Greater Restoration) & `loc.bmu.gate` (Warden Ilvaren debrief & Rumor 13 refutation) hub hooks into Castle Blackmarsh, wired 1214 Coven Marsh-Ward Charm into live `_aura_of_life_protects` (blocking Life Drain max-HP loss and granting Necrotic resistance in live 3D Sanctum combat), and rendered all 6 scenes + 3 portraits, `0918` sun-shutter controls/cooldowns, Coven parley, and Bluff Overlook retreat cleanly in the normal UI (`tests/test_campaign_regional_arcs.py`).
- [x] **Earned L5→L8 Normal-UI Campaign Playtest & Full Local Verification:** Isolated Playwright playtest (`:8096`/`:3096`, disposable `ENGINE_DATA_DIR`) verified `loc.bm.temple` hub hooks & Daylight scroll purchase → `1214` Coven parley & Marsh-Ward Charm → `0918` Bluff Overlook & Gatehouse sun-shutter opening → live 3D Gatehouse combat (confirming live `Sunlight Sensitivity` Disadvantage roll & Bluff Overlook retreat banner) → live 3D Sir Autse Darkheart Sanctum battle with Coven Marsh-Ward active (`hp_max = 127`, zero max-HP drain under active ward) → Warden Ilvaren turn-in & `rumor.bm.13 = refuted_false` → true backend restart + manual-save branch reload (`1440×900` & `1280×720`, all PNGs visually inspected, `overflowX=0`, 0 console/HTTP/health errors). Post-fix local verification passed `218/218` targeted backend tests and `scripts/verify.py --without-backend` (`1,402/1,402` image decodes, `17/17` freezes, TS, ESLint 0 warnings, invariants).

### Missing / Open Follow-Ups
- [x] **Slice 2 — Deeper Undercastle (`0913`):** Fulfilled on 28 December 2026 via the dedicated **Castle Blackmarsh Intrigue & Deeper Undercastle (`castle_intrigue`, L6–10)** arc ([`docs/adventures/blackmarsh/castle_intrigue/PLAN.md`](../castle_intrigue/PLAN.md)), which deciphers `fact.bm.0913.deep_vault_tally`, unseals the rubble-blocked stair behind `loc.bmu2.workroom` into Atacyl's Construct Gallery, Sunken Blood-Scriptorium, and Sealed Viz Crucible, keeps `rumor.bm.13` strictly `false` and the mind-control helmet unconfirmed (empty velvet plinth under a shattered glass bell), and preserves frozen `LegacyArcPayload` (`blackmarsh_legacy_slice1`) untouched.
- [ ] **Optional Local Cleanup:** Prune obsolete merged local worktree `../tactical-engine-legacy` (`feat/blackmarsh-legacy`) once no longer needed for reference.

---

## Attribution

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; supplied Blackmarsh manuscript, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). All authored locations, encounters, NPCs, dialogues, X1 stat adaptations, and new artwork are original adaptations of that setting.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
