# Blackmarsh — Southern Frontier & Swamp Monolith (L6–10) — Locked Design Decisions

Date: 2026-12-27  
Authority: Grounded directly in the user's Southern Frontier & Swamp Monolith specification, existing accepted repo contracts (`AGENTS.md`, `SOURCE_REVIEW.md`, `docs/equipment-rewards.md`), and Schema-13 / `COMBAT_RULES_VERSION = 1` preservation.

## Locked Decisions

1. **Both Slices Delivered Together (6 Hexes, L6–10):**
   - **Slice 1 — Grand Kingdom Frontier & Grey Sea Smugglers (L6–8, 80,000 party XP):** `1518` Norbury Castle & Sir Dennis Langre (Hub), `1217` Hill Giant Steading, `1306` Smuggler Fishing Isles.
   - **Slice 2 — Black Marshes, Shelleater Coast & Full-Moon Monolith (L8–10, 120,000 party XP; 200,000 total):** `1014` Chimera Nesting Island, `1609` Shelleater Kobold Clans, `1709` Full-Moon Weretiger Monolith.
2. **Exact SRD 5.2 Stat Blocks & Transparent X1 Adaptations:**
   - Unmodified verbatim blocks from `rules/SRD_CC_v5.2.pdf`:
     - `Hill Giant` (CR 5, Huge `3×3`, AC 13, 105 HP, `Tree Club` +8 `3d8+5` Prone / `Trash Lob` +8 `2d10+5` Poisoned, p. 295)
     - `Weretiger` (CR 4, Large `2×2` tiger-humanoid hybrid per `Shape-Shift`, AC 12, 120 HP, `Scratch`/`Longbow`/`Bite` DC 13 CON curse, Bonus Action `Prowl`, p. 336)
     - `Chimera` (CR 6, Large `2×2`, AC 14, 114 HP, Fly 60, `Ram` Prone + Advantage `Bite` + `Fire Breath` 15-ft Cone DC 15 `7d8` Fire, p. 270; reused verbatim from `srd/creatures_dragon_mountain.py`)
     - `Kobold Warrior` (CR 1/8, Small `1×1` Dragon, AC 14, 7 HP, `Pack Tactics`, `Sunlight Sensitivity`, p. 299; reused verbatim from `srd/creatures_western_wilds.py`)
     - `Pirate Captain` (CR 6, AC 17, 84 HP, `Rapier` next-attack Advantage / `Pistol`, `Captain's Charm` DC 14, `Riposte` +3 AC, p. 311), `Pirate` (CR 1, AC 14, 33 HP, `Dagger` / `Enthralling Panache` DC 12, p. 311), and `Bandit Captain` (CR 2, AC 15, 52 HP, `Scimitar`/`Pistol`, `Parry` +2 AC, pp. 258–259).
   - Transparent X1 adaptations (`is_x1_adaptation=True`):
     - `shelleater_chief` (CR 3 coastal marsh Kobold Clan Chief on `Goblin Boss` p. 287 + `Kobold Warrior` p. 299 with Pack Tactics, Sunlight Sensitivity, Nimble Escape, barbed marsh spear & poisoned shell-darts).
     - `shelleater_trapmaster` (CR 1 coastal marsh Kobold Trap-Master on `Goblin Boss` p. 287 + `Kobold Warrior` p. 299).
     - `weretiger_rite_elder` (CR 6 veteran Tave Marsh monolith hybrid on `Weretiger` p. 336 preserving `Prowl` and DC 13 CON `Bite` curse).
3. **Cross-Arc Continuity & Shared Subsystem Reuse:**
   - Reuses `adventure/lunar_calendar.py` (28-day cycle driven strictly by committed campaign `elapsed_rounds`, `ROUNDS_PER_DAY = 14_400`, `FULL_MOON_CYCLE_DAYS = {14, 15}`) at `1709` Full-Moon Weretiger Monolith, including a dedicated full-moon scene plate (`weretiger_monolith_fullmoon_1709-v1.png`) and multi-race discovery (`elves, humans, halflings, dwarves, orcs, goblins, kobolds`, RTF L349).
   - Links `1709`'s black volcanic monolith directly to `1309` The Mountain That Fell (`fact.bmdm.1309_mountain_viz_and_ward` or local mineral assay → `fact.bmsf.1709_mountain_stone_link`).
   - Links `1518` Norbury Castle & Sir Dennis Langre directly to `1316` Jorvik / Lord Maracan (`fact.bm.1316.maracan_propaganda` from Borders Slice 2 + local Norbury dispatch audit → `fact.bmsf.1518_maracan_ulterior_agenda`).
   - Links `1306` Smuggler Fishing Isles directly to `1305` Muncaester (`faction.bm.ostrobards`), offering either a smuggler truce for swamp charts or reporting tax evasion to Duke Caedwine's excise & Norbury.
   - Syncs `1709` Lunar-Resonant Stone Viz (`+3` Viz) directly into the campaign's shared `VizLedger`.
4. **Large Source Forces & Bounded Tactical Encounters:**
   - Large populations (`1217` 8 hill giants, `1014` herd of chimerae, `1609` 325 Shelleater kobolds across 6 feuding clans) use K3 large-force abstractions and bounded tactical encounters (`2` Hill Giants, `2` Chimerae, `6` Shelleater ambush vanguard, `3` Weretigers), preserving 100% XP parity across combat and noncombat routes.
5. **Backward-Compatible Save & Art Architecture:**
   - Reuses existing `faction.bm.grand_kingdom`, `faction.bm.jorvik`, `faction.bm.ostrobards`, `faction.bm.rangers`, and `faction.bm.viz_club`; lazily seeds Southern Frontier K1 knowledge and K3 clocks/large forces only when `southern_frontier` is entered or already present so `10/10` historical SQLite baselines and `5/5` frozen `combat_rules_v1` fixtures stay 100% byte-identical at `COMBAT_RULES_VERSION = 1`.
   - `RegionalSnapshot` adds optional `southern_frontier` (shape `v5`) while preserving lossless `v4`/`v3`/`v2`/`v1` historical digest verification.
   - Because `kobold_warrior` already shipped a bespoke 4-pose sprite suite + portrait in Western Wilds, Southern Frontier reuses `kobold_warrior` for rank-and-file Shelleaters and ships **4 brand-new 4-pose sprite suites** (`hill_giant`, `weretiger`, `chimera` [simultaneously replacing Dragon Mountain's queued `griffon` stand-in!], and coastal shell-armored `shelleater_chief`), **6 new portraits**, and **8 new scenes/map** (**30 brand-new bespoke 2D assets**).
