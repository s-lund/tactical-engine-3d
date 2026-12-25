# Blackmarsh: Atacyl's Legacy (Slice 1) — Scene, State, Reward & Integration Contracts

Version: 1 (Phase 1 Standalone Development Contract)  
Date: 10 December 2026  
Worktree / Branch: `../tactical-engine-legacy` (`feat/blackmarsh-legacy`)  
Companions: [MANUSCRIPT.md](MANUSCRIPT.md) · [X2_BALANCE_REVIEW.md](X2_BALANCE_REVIEW.md) · [GRILL_DECISIONS.md](GRILL_DECISIONS.md)

---

## 1. Identity & Package Ownership

- **Campaign:** `blackmarsh` · **Package ID:** `blackmarsh_legacy_slice1` (development fixture `engine-backend/adventure/fixtures/development/blackmarsh_legacy_slice1.yaml`) · **Namespace prefix:** `bml`
- **Sites:**
  - `site.bml.conclave` — *"Sir Autse Darkheart's Conclave"* (`blackmarsh.hex.0918`, RTF L274–275)
  - `site.bml.coven_island` — *"Atacyl's Surviving Coven"* (`blackmarsh.hex.1214`, RTF L294–295)
- **Imported Hub Anchors (Read/Extend Only at Sequential Integration):**
  - `loc.bm.temple` (`actor.bm.mara`, Mara Venn — profile copied verbatim from `blackmarsh_opening`)
  - `loc.bmu.gate` (`actor.bmu.ilvaren`, Warden Ilvaren Sael — profile copied verbatim from `blackmarsh_undercastle`)
  - `loc.bm.inn` (Scholar's Inn — Long Rest anchor)
- **New Authored Actors:**
  - `actor.bml.darkheart` — Sir Autse Darkheart (`darkheart_wraith`, X1 CR 8, speaking)
  - `actor.bml.maren` — Elder Maren Vael (`coven_warlock`, X1 CR 4, speaking)
  - `actor.bml.corvin`, `actor.bml.selene` — Aging Coven elders (`cultist_fanatic`, CR 2)
  - `actor.bml.wraith_1`–`_2`, `actor.bml.wight_1`–`_4`, `actor.bml.specter_1`–`_5`, `actor.bml.skeleton_1`–`_6`, `actor.bml.zombie_1`–`_2`
- **Quests (Independent States):**
  - `quest.bml.conclave`: `unavailable | offered | active | partial | full | abandoned`
  - `quest.bml.coven`: `unavailable | met | allied | hostile_resolved`
  - `quest.bml.ledger`: `unavailable | active | delivered` (activates only on picking up `item.bml.conclave_ledger`)
  - `quest.bml.orders`: `unavailable | active | delivered` (activates only on picking up `item.bml.darkheart_orders`)
- **Typed Campaign Facts:**
  - `fact.bml.conclave_admitted` (bool) — commission accepted / bluff route open
  - `fact.bml.coven_intel` (bool) — Elder Maren's tactical briefing received (lowers Sanctum shutter DC 15 → 12)
  - `fact.bml.coven_ward_boon` (bool) — Elder Maren's Marsh-Ward Charm active for `0918` assault (consumed once used on Sanctum/Scriptorium)
  - `fact.bml.rumor13_refuted` (bool) — set when either Maren testifies OR Darkheart's orders are read; **strictly records Rumor 13 as FALSE**
  - `fact.bml.slice2_vault_hook` (bool) — set when Darkheart's orders are delivered to Warden Ilvaren (future Slice 2 deeper-undercastle hook; opens no Slice 2 location today)

---

## 2. Location Graph, Travel, Lighting & Rest Policy

All edges are bidirectional. Departure and retreat never trap a living party inside `0918` or `1214`.

| From | To | Cost (Rounds) | Gate / Requirement | Light | Rest Policy |
| --- | --- | ---: | --- | --- | --- |
| `loc.bmu.gate` | `loc.bml.bluff_overlook` | 1,800 (3 hr) | `fact.bml.conclave_admitted` | Exterior Bright | Short Rest only at Bluff; Long Rest at Castle Blackmarsh (`loc.bm.inn`) |
| `loc.bml.bluff_overlook` | `loc.bml.gatehouse` | 20 (2 min) | none | Dim (Bright if `shutter.bml.gatehouse` open) | None |
| `loc.bml.gatehouse` | `loc.bml.scriptorium` | 10 (1 min) | `encounter.bml.gatehouse` resolved | Dark (Bright if `shutter.bml.scriptorium` open) | None |
| `loc.bml.gatehouse` | `loc.bml.barracks` | 10 (1 min) | `encounter.bml.gatehouse` resolved | Dark | None |
| `loc.bml.barracks` | `loc.bml.sanctum` | 10 (1 min) | `encounter.bml.barracks` resolved | Dark (Bright if `shutter.bml.sanctum` open) | None |
| `loc.bm.temple` | `loc.bml.coven_landing` | 1,200 (2 hr) | `fact.bml.conclave_admitted` | Exterior Bright | None (return to town for Long Rest) |
| `loc.bml.coven_landing` | `loc.bml.coven_shrine` | 20 (2 min) | none | Dim | Short Rest only when `quest.bml.coven == allied` |

### Safe Retreat & Non-Pursuit Invariant (X2 Q3 Lock)
- Every `0918` encounter requires explicit confirmation after displaying its Life Drain / `Create Specter` warning; **no encounter auto-starts on arrival**.
- Pre-combat withdrawal back toward `loc.bml.bluff_overlook` is **always available**.
- In-combat ordered withdrawal retreats the party to `loc.bml.bluff_overlook`; conclave undead suffer `Sunlight Sensitivity` and **never pursue onto the sunlit bluff**.
- **No Long Rest** is permitted inside `0918` or `1214`. Parties clear `hp_max_reduction` via `Greater Restoration` (class cast, scroll, Temple 120 gp service, or allied Coven 60 gp ritual) or by returning to Castle Blackmarsh for a Long Rest.

---

## 3. Authored Operations (`engine-backend/adventure/legacy_operations.py`)

Implemented as clean, standalone, atomic state-transition handlers (pure Pydantic state + deterministic RNG, zero shared-file mutations):

1. **`operate_sun_shutter`** (`shutter.bml.gatehouse` DC 13, `shutter.bml.scriptorium` DC 14, `shutter.bml.sanctum` DC 15 [DC 12 with `fact.bml.coven_intel`]):
   - Selected living hero attempts STR (`Athletics`) or DEX (`Thieves' Tools` if carried) check, spending `10` rounds (1 min).
   - Success permanently opens that room's ceiling/portcullis shutter (`shutter_open = True`), flooding the tactical arena with natural daylight (`exterior_daylight` / `SunlightZone`) and imposing `Sunlight Sensitivity` Disadvantage on all Wraiths, Wights, and Specters inside.
   - Failure spends the 10 rounds without breaking the mechanism; hero may retry once per short rest or another hero may try, so no single failed check permanently locks sunlight access!
2. **`temple_counter_service`** (`loc.bm.temple`, Mara Venn):
   - **`restore_max_hp`**: **120 gp** per drained living hero → clears `hp_max_reduction = 0` and restores `hp_max` (works for **all party builds**, zero Cleric required!). Refuses atomically if hero has `hp_max_reduction == 0` or party lacks gold.
   - **`buy_counter_scroll`**: atomic gold + weight/capacity check against limited Temple stock:
     - `spell_scroll:daylight` (150 gp, qty 2)
     - `spell_scroll:death_ward` (300 gp, qty 2)
     - `spell_scroll:aura_of_life` (350 gp, qty 1)
     - `spell_scroll:greater_restoration` (400 gp, qty 2)
     - `spell_scroll:sunbeam` (500 gp, qty 1 — Wizard-legal sunlight!)
   - Discloses exact SRD 5.2 class-list eligibility upfront before purchase so players never buy an unusable scroll by mistake.
3. **`coven_parley_pact`** (`loc.bml.coven_shrine`, Elder Maren Vael):
   - Mutually exclusive with `encounter.bml.coven_shrine`.
   - Sets `quest.bml.coven = allied`, `fact.bml.coven_intel = True`, `fact.bml.coven_ward_boon = True`, `fact.bml.rumor13_refuted = True`, awards once-only `reward.bml.coven_parley` (**2,000 party XP**), and unlocks `coven_marsh_restoration` (**60 gp** paid `Greater Restoration` per drained hero).
4. **`trigger_coven_ward_boon`** (pre-combat toggle on `scriptorium`, `barracks`, or `sanctum`):
   - Consumes `fact.bml.coven_ward_boon` (once-only) to activate Elder Maren's Marsh-Ward Charm for that encounter (preventing Hit Point maximum reduction — verified in `X2_BALANCE_REVIEW.md` as the no-Cleric / no-Paladin diplomatic bridge).
5. **`retreat_to_bluff_overlook`** (from any `0918` room):
   - Atomically moves the party to `loc.bml.bluff_overlook`, clears active pursuit, preserves all spent resources, injuries, and `hp_max_reduction` (never refills HP or duplicates loot!).
6. **`settle_legacy_commission`** (`loc.bm.temple` Mara Venn & `loc.bmu.gate` Warden Ilvaren):
   - Full Purge (`encounter.bml.darkheart` resolved): `quest.bml.conclave = full`, **450 gp**, **4,000 party XP** (`reward.bml.conclave_commission`).
   - Partial Recon (`observation.bml.bluff_overlook` + at least one interior observation OR `fact.bml.coven_intel`): `quest.bml.conclave = partial`, **150 gp**, **1,500 party XP** (`reward.bml.conclave_commission`; once-only — prevents double payout, though Darkheart's orders & ledger deliveries remain separately claimable!).
   - Independent document deliveries to Warden Ilvaren: `item.bml.conclave_ledger` (**120 gp + 1,200 XP**), `item.bml.darkheart_orders` (**180 gp + 1,600 XP**, sets `fact.bml.rumor13_refuted = True` and `fact.bml.slice2_vault_hook = True`).

---

## 4. Complete Reward & XP Pacing Audit (`docs/equipment-rewards.md`)

| Source | Party XP | Gold (gp) | Consumables / Curated Stash | Once-Only Event ID |
| --- | ---: | ---: | --- | --- |
| `encounter.bml.gatehouse` | 1,200 | — | Physical skeleton/wight gear salvage | `reward.bml.gatehouse` |
| `encounter.bml.scriptorium` | 2,300 | — | — | `reward.bml.scriptorium` |
| `cache.bml.scriptorium` (Perception DC 14) | — | 140 | `Potion of Greater Healing` + 1 regional armory item | `reward.bml.scriptorium_cache` |
| `encounter.bml.barracks` | 3,200 | — | Physical wight gear salvage | `reward.bml.barracks` |
| `encounter.bml.darkheart` | 5,000 | — | — | `reward.bml.darkheart` |
| `cache.bml.sanctum` (War-Chest) | — | 360 | `Spell Scroll (Greater Restoration)` + 1 regional martial relic | `reward.bml.sanctum_cache` |
| `1214` Coven Parley **OR** Hostile Fight | 2,000 | 0 *(or 180 if looted)* | Marsh-Ward Charm *(or 2 scrolls if looted)* | `reward.bml.coven_resolution` *(shared lock!)* |
| Commission Full Settlement *(or Partial)* | 4,000 *(1,500)* | 450 *(150)* | — | `reward.bml.conclave_commission` |
| Conclave Ledger Delivery (Ilvaren) | 1,200 | 120 | — | `reward.bml.ledger_delivery` |
| Darkheart Orders Delivery (Ilvaren) | 1,600 | 180 | Sets Slice 2 vault hook | `reward.bml.orders_delivery` |
| **Total Full Route** | **20,500** | **1,250** *(1,430 hostile)* | Fits Q4 `15,000–22,000` XP window (`5,125 XP/hero`) | Zero repeatable payouts |

**Regional Armory Pool (`cache.bml.scriptorium` / `cache.bml.sanctum`):** Bounded to supported physical SRD 5.2 Bright Empire equipment (e.g., `+1` silvered/fine martial arms or breastplate/half-plate/shield/focus upgrades when integrated; grants no filler if party already exceeds pool). Living/allied Coven elders retain their gear.

---

## 5. Clean K1/K3 Interface Hooks (Decoupled from Borders Thread)

Defined as pure typed data classes in `adventure/legacy_operations.py` (`LegacyK1FactionHook`, `LegacyK3RouteHook`) so the sequential merge after Borders (`0407+`) requires zero rework:

- **K1 Faction / Knowledge Hooks:**
  - Read optional `blackmarsh.faction.rangers` standing (if allied with Blackoak Rangers, Mara/Ilvaren note Ranger scouting corroboration on the bluff trail; zero hard dependency — Slice 1 plays 100% standalone if Borders is not yet installed).
  - Emit `blackmarsh.rumor.13 -> disproved` (`fact.bml.rumor13_refuted`) and `blackmarsh.hex.0918 -> cleared` (`quest.bml.conclave == full`) for regional K1 state.
  - Emit `blackmarsh.hex.1214 -> allied | cleared` (`quest.bml.coven`).
- **K3 Regional Travel Hooks:**
  - Declare pure route descriptors: `0913 ↔ 0918` (`1,800` rounds / 3 hr dry ridge trail) and `0913 ↔ 1214` (`1,200` rounds / 2 hr marsh skiff). Ready to mount onto shared K3 travel planner when merged.

---

## Attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
