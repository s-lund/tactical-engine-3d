# Blackmarsh — Vasan Succession & Coastal Conflict (L6–10): Scene, Clock, Reward & Integration Contracts

Version: `1` (11 December 2026 — Phase 1 Standalone Development Contract)

Worktree / Branch: `c:\Users\big10\projects\tactical-engine-vasan` (`feat/blackmarsh-vasan`)

Companions: [`MANUSCRIPT.md`](MANUSCRIPT.md) · [`GRILL_DECISIONS.md`](GRILL_DECISIONS.md) · [`X2_BALANCE_REVIEW.md`](X2_BALANCE_REVIEW.md)

---

## 1. Identity & Package Ownership

- **Campaign:** `blackmarsh` · **Namespace:** `bmv`
- **Development Packages:**
  - **Slice 1:** `blackmarsh_vasan_slice1` (v1) — `engine-backend/adventure/fixtures/development/blackmarsh_vasan_slice1.yaml`
  - **Slice 2:** `blackmarsh_vasan_slice2` (v1) — `engine-backend/adventure/fixtures/development/blackmarsh_vasan_slice2.yaml`
- **Canonical Hex Keys & Provenance Aliases:**
  - `site.bmv.ysby` → `blackmarsh.hex.2411` (`2411` Ysby, RTF L388–391)
  - `site.bmv.tavis_shrine` → `blackmarsh.hex.1515` (`1515` Tavis's Shrine to Mannann, RTF L332–333)
  - `site.bmv.kostbera_hut` → `blackmarsh.hex.2707` (`2707` Kostbera's Seeress Hut, RTF L412–413)
  - `site.bmv.crab_island` → `blackmarsh.hex.2706` (`2706` Giant-Crab Hunting Island, RTF L410–411)
  - `site.bmv.supply_cove` → `blackmarsh.hex.2015` (`2015` Vasan Supply Guards, RTF L365–366)
  - `site.bmv.egil_anchorage` → `blackmarsh.hex.1406` (`1406` Egil Longhair's Fleet, RTF L324–325)
  - `site.bmv.taldane` → `blackmarsh.hex.2505` (`2505` Castle Taldane, alias `Castle Taldene`, RTF L394–399)
  - `site.bmv.gamla` → `blackmarsh.hex.2509` (`2509` Gamla, PDF alias `2508`, RTF L400–403)
  - `site.bmv.daretop` → `blackmarsh.hex.2704` (`2704` Daretop, RTF L406–409)

---

## 2. K3 Coastal Travel Legs, Trigger-on-Hook Clocks & Rest Policy

All coastal travel uses `adventure.k3_travel.TravelLegSpec` (`mode="coastal_charter"` or `"overland_wilderness"`). **No ship-to-ship naval combat engine is introduced.** Every `clock` starts `dormant` (`trigger_mode="hook_triggered"`) and ticks strictly on committed action/travel/rest rounds (`ROUNDS_PER_HOUR = 600`, `ROUNDS_PER_LONG_REST = 4_800`, `ROUNDS_PER_DAY = 14_400`).

| Leg ID | Route | Mode | Hexes | Rounds | Cost / Notes |
| --- | --- | --- | ---: | ---: | --- |
| `leg.bmv.0913_to_2411` | `loc.bm.harbor` ↔ `loc.bmv.ysby_harbor` | `coastal_charter` | 15 | 7,200 (12 hr) | 15 gp charter; 1 day rations; optional entry |
| `leg.bmv.2411_to_1515` | `loc.bmv.ysby_harbor` ↔ `loc.bmv.tavis_shrine` | `coastal_charter` | 10 | 4,800 (8 hr) | 10 gp skiff; 1 day rations; safe rescue waters |
| `leg.bmv.2411_to_2707` | `loc.bmv.ysby_harbor` ↔ `loc.bmv.kostbera_hut` | `coastal_charter` | 5 | 2,400 (4 hr) | 5 gp skiff; 1 day rations |
| `leg.bmv.2411_to_2706` | `loc.bmv.ysby_harbor` ↔ `loc.bmv.crab_island` | `coastal_charter` | 6 | 2,400 (4 hr) | 5 gp skiff; tidal shoal watch |
| `leg.bmv.1515_to_2015` | `loc.bmv.tavis_shrine` ↔ `loc.bmv.supply_cove` | `coastal_charter` | 5 | 2,400 (4 hr) | 5 gp skiff; distant shingle smoke/mast scouting |
| `leg.bmv.2015_to_1406` | `loc.bmv.supply_cove` ↔ `loc.bmv.egil_anchorage` | `coastal_charter` | 11 | 4,800 (8 hr) | 10 gp; guarded reefs (`force.bm.1406.egil_fleet`) |
| `leg.bmv.2411_to_2509` | `loc.bmv.ysby_harbor` ↔ `loc.bmv.gamla_thingstead` | `overland_wilderness` | 2 | 2,400 (4 hr) | Swamp causeway; 1 day rations |
| `leg.bmv.2509_to_2505` | `loc.bmv.gamla_thingstead` ↔ `loc.bmv.taldane_hall` | `coastal_charter` | 4 | 2,400 (4 hr) | 5 gp skiff; 1 day rations |
| `leg.bmv.2505_to_2704` | `loc.bmv.taldane_hall` ↔ `loc.bmv.daretop_hall` | `coastal_charter` | 2 | 1,800 (3 hr) | 5 gp skiff; grain-barge lane |
| `leg.bmv.taldane_to_moot` | `loc.bmv.taldane_hall` ↔ `loc.bmv.thingstead_council` | `coastal_charter` | 1 | 600 (1 hr) | Free local longboat |

### Trigger-on-Hook Clocks (`hook_triggered`)
1. **`clock.bm.1406.sunrise_raid`:** Base deadline `21,600` rounds (36 hr / next dawn tide after discovery), stages `(7,200, 14,400)` (`longships_rowing`, `dawn_squall_forming`). Activated **only** by Tavis's survivor briefing (`1515`), Kostbera's Red Tide omen (`2707`), or scouting `2015`. Sabotaging `2015` guards/stores extends deadline (`+1,800` rounds/stage) via `apply_sunrise_clock_extension`. If expired before resolution, Egil conducts a costly dawn shore raid and withdraws (`outcome="sunrise_raid_executed"` — fail-forward, never dead-ending Slice 2).
2. **`clock.bm.2704.daretop_succession`:** Base deadline `28,800` rounds (48 hr), stages `(14,400, 21,600)` (`kalfvald_faltering`, `hamdir_musters_kin`). Activated **only** by visiting `loc.bmv.daretop_hall` or reading Kostbera's Failing Heart omen (`2707`). If stabilized via medical/Tavis aid before expiry, `kalfvald_alive` remains `True`; if expired unattended, Kalfvald passes quietly of old heart strain (`kalfvald_alive=False`), shifting Daretop to Hamdir (`hamdir_loyal_to_ragnar=False`).

### Rest Policy & No-Cleric Parity
- **Fortified Long Rests:** `loc.bmv.ysby_harbor` (free/10 gp harbor beds), `loc.bmv.tavis_shrine` (`1515`), and peaceful `loc.bmv.taldane_hall` / `loc.bmv.gamla_thingstead` / `loc.bmv.daretop_hall`.
- **Wilderness / Hostile:** `2015`, `1406`, `2706`, `2707` use strict SRD 5.2 `k3_travel.resolve_wilderness_camp` (`Tiny Hut` blocks non-magical night ambushes; `Rope Trick` blocks Short Rest interrupts; `Alarm` prevents `party_surprised`; `Goodberry`/`Create Food and Water` satisfy daily rations).
- **Tavis (`1515`) Counter-Aid:** Paid shrine `Lesser Restoration` / wound-tending (`40 gp`) + limited coastal scrolls (`daylight` 150 gp, `lesser_restoration` 100 gp, `revivify` 300 gp) with upfront SRD 5.2 class-list eligibility checks.

---

## 3. Atomic Runtime Operations (`engine-backend/adventure/vasan_operations.py`)

1. **`consult_kostbera_omen`** (`2707`, consumes `2` rations or `20 gp` supplies): Reveals one deterministic omen (`red_tide_1406`, `failing_heart_2704`, or `severed_seal_2505`), triggers relevant dormant hook/clock, awards once-only `reward.bmv.kostbera_omens` (**8,000 XP**) on first reading. Refuses atomically without food or gp.
2. **`tavis_shrine_service`** (`1515`, Clr8 Tavis): Offers `briefing` (`reward.bmv.tavis_rescue_intel`: **8,000 XP / 150 gp**, activates `clock.bm.1406.sunrise_raid` & verifies `fact.bm.1406.egil_dawn_raid`), `restore` (**40 gp** party healing/restoration), or `buy_scroll` (atomic gp & SRD class-list eligibility check).
3. **`resolve_crab_island_trial`** (`2706`, Giant Crabs): Resolves `combat` OR `drive_off_sport` (`Athletics`/`Animal Handling` vs DC 14), awarding shared once-only `reward.bmv.crab_shoals` (**14,000 XP / 300 gp** + `+15` `faction.bm.vasans`), plus optional Perception DC 14 check on `cache.bmv.crab_wreck`.
4. **`sabotage_or_clear_supply_cove`** (`2015`, 10 Supply Guards): Resolves `combat`, `stealth_sabotage`, or `bluff_deter`, sharing once-only `reward.bmv.supply_cove` (**16,000 XP / 250 gp**). Sets `supply_guards_broken` / `provisions_burned`, advances `force.bm.1406.egil_fleet` stage 1 (`supply_or_signal_sabotage`), and extends `clock.bm.1406.sunrise_raid`.
5. **`resolve_egil_fleet_stage`** (`1406`, Egil Longhair): Resolves Stage 2 `vanguard` (`reward.bmv.egil_fleet_stage2`: **12,000 XP**) and Stage 3 `command` via `combat`, `holmgang_yield` (Egil yields at `<= 25%` HP, survives!), or `truce_withdrawal` (when `2015` sabotaged + warning relayed) (`reward.bmv.egil_command`: **16,000 XP / 500 gp**; fail-forward `sunrise_raid_executed`: **10,000 XP / 200 gp**).
6. **`resolve_signet_ring_hook`** (Additive `0913` Castle Blackmarsh Jeweler Hook, Q2): `inquire` -> sets `fact.bm.2505.signet_at_jeweler`; `redeem` (**250 gp**, or **125 gp** with Persuasion DC 15) -> grants `item.bmv.ragnar_signet_ring` + `reward.bmv.signet_inquiry` (**14,000 XP**). Refuses atomically if gp insufficient or already redeemed.
7. **`deliver_signet_to_ragnar`** (`2505` Castle Taldane): Hands over `item.bmv.ragnar_signet_ring` -> sets `ragnar_sober = True`, clears `ragnar_drunken_stupor`, boosts Ragnar's standing (`+15` `faction.bm.vasans`), awards `reward.bmv.taldane_audience` (**16,000 XP / 300 gp**). (If party skips signet ring, investigating Taldane audience still awards `reward.bmv.taldane_audience` cleanly!)
8. **`resolve_daretop_crisis`** (`2704` Daretop): Supports `stabilize_kalfvald` (keeps `kalfvald_alive=True`, pledges `grain_pledge="taldane"`), `back_hamdir` (`grain_pledge="gamla"` or `"neutral"`), `duel_hamdir` (`holmgang_yield` or `combat`), or `broker_daretop_compact` (`grain_pledge="accord"`), awarding shared once-only `reward.bmv.daretop_grain_crisis` (**26,000 XP / 450 gp**).
9. **`resolve_gamla_reckoning`** (`2509` Gamla): Supports `holmgang_yield` vs `chief_yngvar` (`Ftr12`, non-lethal at `<= 42 HP`), `combat`, or `thingstead_parley` (using Daretop leverage / Egil prestige), awarding shared once-only `reward.bmv.gamla_reckoning` (**32,000 XP / 600 gp**).
10. **`settle_vasan_succession`** (`loc.bmv.thingstead_council`): Commits durable political state (`ragnar_retained` | `yngvar_ascendant` | `daretop_accord` | `contested_standoff`), enforces consistency with persistent `ragnar_alive`, `yngvar_alive`, `kalfvald_alive`, `hamdir_alive`, `grain_pledge`, awards once-only `reward.bmv.succession_settlement` (**32,000 XP / 850 gp**, or **18,000 XP / 350 gp** for `contested_standoff`), and emits Schema-13 K1 witness reports.

---

## 4. Complete Reward, Equipment & XP Pacing Audit (`docs/equipment-rewards.md`)

### Slice 1 Full Route (**80,000 Party XP** = `20,000/hero`, L6 [14k] → L8 [34k]; **1,200 gp**)
| Event ID | Path Parity | Party XP | Party GP | Notes / Once-Only Lock |
| --- | --- | ---: | ---: | --- |
| `reward.bmv.ysby_briefing` | Harbor briefing (`2411`) | 6,000 | 0 | `rumor.bm.08` heard; Bjarni charter open |
| `reward.bmv.tavis_rescue_intel` | Sea-shrine debrief (`1515`) | 8,000 | 150 | Activates `1406` clock; verifies `fact.bm.1406.egil_dawn_raid` |
| `reward.bmv.kostbera_omens` | Driftwood-fire omen (`2707`) | 8,000 | 0 | Costs 2 rations or 20 gp provisions |
| `reward.bmv.crab_shoals` | Combat OR Sport drive-off (`2706`) | 14,000 | 300 | Plus optional Perception DC 14 `cache.bmv.crab_wreck` |
| `reward.bmv.supply_cove` | Combat OR Stealth sabotage OR Bluff (`2015`) | 16,000 | 250 | Shared lock; weakens `1406` fleet & extends dawn clock |
| `reward.bmv.egil_fleet_stage2` | Vanguard skirmish OR Stealth (`1406`) | 12,000 | 0 | Stage 2 of `force.bm.1406.egil_fleet` |
| `reward.bmv.egil_command` | Combat OR Holmgang OR Truce (`1406`) | 16,000 | 500 | Fail-forward expired raid: 10,000 XP / 200 gp |

### Slice 2 Full Route (**120,000 Party XP** = `30,000/hero`, L8 [34k] → L10 [64k]; **2,200 gp**)
| Event ID | Path Parity | Party XP | Party GP | Notes / Once-Only Lock |
| --- | --- | ---: | ---: | --- |
| `reward.bmv.signet_inquiry` | `0913` Jeweler OR Taldane archive (`2505`) | 14,000 | 0 | Recovering real ring costs 250 gp (125 gp Persuasion) |
| `reward.bmv.taldane_audience` | Signet delivery OR Hall audience (`2505`) | 16,000 | 300 | Shared lock; optional `cache.bmv.taldane_armory` (DC 15) |
| `reward.bmv.daretop_grain_crisis` | Medical aid OR Hamdir pact OR Duel (`2704`) | 26,000 | 450 | Sets persistent `kalfvald_alive` & `grain_pledge` |
| `reward.bmv.gamla_reckoning` | Holmgang OR Thingstead parley OR Combat (`2509`) | 32,000 | 600 | Yngvar (`Ftr12`) yields cleanly in holmgang (`<= 42 HP`) |
| `reward.bmv.succession_settlement` | Ragnar / Yngvar / Accord (or Contested) | 32,000 *(18,000)* | 850 *(350)* | Commits durable outcome; never forces single winner |

- **Total Full Arc (L6→L10):** `80,000 + 120,000 =` **200,000 party XP** (`50,000 XP/hero`), **3,400 gp**.
- **Equipment Compliance (`gear.py` & `docs/equipment-rewards.md`):**
  - Regional cache `cache.bmv.crab_wreck` (`2706`, DC 14 Perception): pool `["chain_mail", "longsword", "longbow", "shield"]`.
  - Regional cache `cache.bmv.taldane_armory` (`2505`, DC 15 Perception): pool `["greatsword", "chain_mail", "healers_kit", "javelin"]`.
  - Slain humanoids drop only exact SRD recoverable gear (`greataxe`, `hide_armor`/`leather`, `chain_shirt`, `spear`, `chain_mail`, `shield`, `longsword`, `handaxe`, `javelin`, `greatsword`); surrendered/yielded NPCs in holmgang or parley **retain all gear**.

---

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
