# Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9) — Locked Design Decisions

Date: 2026-12-27  
Authority: Grounded directly in the user's Greywoods, Stardell Falls & the Halfling Shire specification, existing accepted repo contracts (`AGENTS.md`, `SOURCE_REVIEW.md`, `docs/equipment-rewards.md`), and Schema-13 / `COMBAT_RULES_VERSION = 1` preservation.

## Locked Decisions

1. **Both Slices Delivered Together (6 Hexes, L5–9, `166,000` Party XP):**
   - **Slice 1 — The Halfling Shire & Retired Rangers (L5–7, `66,000` party XP):** `0610` Greenton & Sack Market (Hub), `0409` Strangeholms (Mayor Holbein Redleaf, tied to `0309`), `0608` Ashdown (Councilor Neera Dane & retired Rangers).
   - **Slice 2 — Greywoods, Stardell Falls & the Rednut Bend (L7–9, `100,000` party XP; `166,000` total):** `0804` Stardell Falls (King Nilal & Lady Aerindel, 40-ft Viz waterfall, twin shimmering grey-stone towers & rock-carved Silvanus temple behind the falls), `0605` Planar Fire Breach (closes `rumor.bm.03`), `0302` Rednut River Snake Dens.
2. **Exact Verbatim SRD 5.2 Stat Blocks (Zero Downscaling):**
   - `Fire Elemental` (CR 5, Large `2×2`, AC 13, 93 HP, Speed 50, B/P/S Resist, Fire/Poison/Condition Immunities, `Fire Aura` 10-ft `1d10` Fire + burning, `Fire Form`, `Water Susceptibility` `1d6` Cold, 2× `Burn` +6 `2d6+3` Fire + burning, pp. 281–282).
   - `Salamander` (CR 5, Large `2×2`, AC 15, 90 HP, Cold Vuln, Fire Immune, `Fire Aura` 5-ft `2d6` Fire, 2× `Flame Spear` +7 melee/20–60 ft returning or replace one with `Constrict` DC 15 STR `2d6+4` Bludgeoning + `2d6` Fire + Grappled escape DC 14 + Restrained, p. 318).
   - `Giant Constrictor Snake` (CR 2, Huge `3×3`, AC 12, 60 HP, Speed 30 / Swim 30, Blindsight 10, `Bite` +6 reach 10 ft `2d6+4` Piercing + `Constrict` DC 14 STR within 10 ft `2d8+4` Bludgeoning + Grappled escape DC 14, p. 347).
   - `Giant Venomous Snake` (CR 1/4, Medium `1×1`, AC 14, 11 HP, Speed 40 / Swim 40, `Bite` +6 reach 10 ft `1d4+4` Piercing + `1d8` Poison, p. 351).
   - `Swarm of Venomous Snakes` (CR 2, Medium `1×1`, AC 14, 36 HP, Speed 30 / Swim 30, B/P/S Resist, Swarm Immunities, `Bites` +6 `1d8+4` [`1d4+4` Bloodied] Piercing + `3d6` Poison, p. 359).
   - Reused unmodified SRD 5.2 blocks with zero duplication: `Ochre Jelly` (p. 309) & `Black Pudding` (pp. 262–263) from `srd/creatures_borders.py`; `Griffon` (p. 292) & `Hippogriff` (p. 295) from `srd/creatures_ostrobard.py`; `Bandit Captain` (pp. 258–259) & `Pirate` (p. 311) from `srd/creatures_southern_frontier.py`.
3. **Rumor Closure, Cross-Arc Continuity & Shared `VizLedger`:**
   - **Closes `rumor.bm.03` (TRUE)** at `0605` Planar Fire Breach (`fact.bmgw.0605_planar_fire_breach`).
   - **Closes `rumor.bm.04` (FALSE)** at `0804` Stardell Falls (explicitly refuted at King Nilal & Lady Aerindel's court; `cannot_verify_false_rumor` preserved).
   - **`0409` Strangeholms ↔ `0309` Ruined Wizard's Keep (`Borders` Slice 2) & `rumor.bm.01` (`Western Wilds`):** Reads `fact.bm.0309.ooze_spillover`, `fact.bm.0309.bright_empire_containment`, and `rumor.bm.01` without modifying foreign K1 knowledge group ownership; adds Mayor Holbein's Stardell Falls landscape painting commission (`0409` → `0804` → `0409`).
   - **`0608` Ashdown ↔ `0407` Blackoak Castle (`Borders`):** Reads `fact.bm.0407.rangers_multiracial_accord` and `faction.bm.rangers` standing for Councilor Neera Dane's hospitality and Ranger field gear.
   - **`0610` Greenton & Sack Market ↔ `0211` King Graptar (`Western Wilds`):** Reads `fact.bmww.0211_graptar_base` to reflect whether Graptar's Pendar threat to Newcombe Halflings has already been reported/resolved.
   - **`0804` Stardell Falls & `0605` Planar Fire Breach ↔ Shared `VizLedger`:** Grants up to `+5` Shared Viz (`+3` Stardell waterfall & Grey Ash-seed Viz pact + `+2` Planar Breach containment) synced bidirectionally with Castle Blackmarsh Viz Club and Oldan Hold.
4. **Large Forces & Bounded Encounters:**
   - `0605`'s 12 flame demons & 48 elven defenders use K3 large-force abstraction (`force.bm.0605.planar_flame_host`: 12) + hook-triggered wildfire clock (`clock.bm.0605.greywood_wildfire`) with a bounded 3-elemental breach vanguard (`2× Fire Elemental` + `1× Salamander`).
   - `0302`'s honeycombed Rednut River bend uses a bounded 5-foe river-bend encounter (`2× Huge Giant Constrictor Snake` + `2× Swarm of Venomous Snakes` + `1× Griffon` swooping for autumn rednuts).
   - 100% XP parity across combat and noncombat/diplomatic paths at every site.
5. **Backward-Compatible Save & Art Architecture:**
   - Adds lazily-seeded `faction.bm.newcombe_shire` ("Newcombe Halfling Shire — Greenton & Strangeholms") alongside reused `faction.bm.greywood_court`, `faction.bm.rangers`, `faction.bm.ostrobards`, and `faction.bm.viz_club`. All `10/10` immutable baseline SQLite saves and `5/5` `combat_rules_v1` fixtures stay 100% byte-identical at `CURRENT_SCHEMA = 13` and `COMBAT_RULES_VERSION = 1`.
   - `RegionalSnapshot` adds optional `greywoods_shire` (shape `v6`) with lossless `v5`/`v4`/`v3`/`v2`/`v1` historical digest verification.
   - Ships **29 brand-new bespoke 2D assets**: 3 monster 4-pose 8-dir sprite suites (`fire_elemental`, `giant_constrictor_snake`, `salamander` = 12 sheets / 96 frames), 8 standout `1536×1024` architectural/landscape scene paintings & regional map (including both `0804` Stardell Falls exterior and the Rock-Carved Temple of Silvanus behind the falls!), and 9 `384×512` CRPG portraits (`6` named NPCs + `3` monsters).
