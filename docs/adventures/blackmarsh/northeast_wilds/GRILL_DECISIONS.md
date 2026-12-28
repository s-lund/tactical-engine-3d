# Blackmarsh — Northeast Wilds & Crimson Hills (L7–11) — Locked Design Decisions

Date: 2026-12-28  
Authority: Grounded directly in the user's Northeast Wilds & Crimson Hills specification, existing accepted repo contracts (`AGENTS.md`, `SOURCE_REVIEW.md`, `docs/equipment-rewards.md`), and Schema-13 / `COMBAT_RULES_VERSION = 1` preservation.

## Locked Decisions

1. **Both Slices Delivered Together (Final 4 Original Keyed Hexes, L7–11, `248,000` Party XP):**
   - **Slice 1 — Crimson Hills Ravine & Pixie Canopy (L7–9, `100,000` party XP):** `2306` Berserkers Surrounded by Orcs (Hub & Outfitter, closes `rumor.bm.18` FALSE), `2203` Pixie Village (85 tree-platform pixies, Fey social/trickery contrast).
   - **Slice 2 — Cursed Black-Stone Castle & Giant Ant Warrens (L9–11, `148,000` party XP; `248,000` total):** `2201` Cursed Black-Stone Castle (reuses `adventure/lunar_calendar.py`, ties to `1807` Raven & `1309`/`1709` black stone), `2401` Giant Ant Warrens & Buried 10'×10'×10' Cube (300 giant ants, exact 1-in-20 ant-egg Viz yield, unopened star-fallen cube door).
   - **`1213` Witch Hill & Ramat stays strictly locked** as an absent external-module dependency (*The Ruins of Ramat*) per `SOURCE_REVIEW.md` L77 — zero reconstruction.
2. **Exact Verbatim SRD 5.2 Stat Blocks & One Transparent X1 Adaptation:**
   - Unmodified verbatim blocks from `rules/SRD_CC_v5.2.pdf`:
     - `Sprite` (CR 1/4, Tiny `1×1` Fey, AC 15, 10 HP, Fly 40, `Needle Sword`, `Enchanting Bow` Charmed, `Heart Sight`, `Invisibility`, p. 326) — canonical SRD 5.2 tiny winged woodland fey (`SRD_CC_v5.2.pdf` prints `Sprite`, not `Pixie`).
     - `Treant` (CR 9, Huge `3×3` Plant, AC 16, 138 HP, Fire Vulnerability, B/P Resistance, `Slam` 2× `3d6+6`, `Hail of Bark` 180 ft `4d10+6`, p. 330).
     - `Ghost` (CR 4, Medium `1×1` Undead, AC 11, 45 HP, Fly 40 hover, `Incorporeal Movement`, 2× `Withering Touch` `3d10+3` Necrotic, `Horrific Visage` 60-ft cone DC 13 WIS `2d6+3` Psychic + Frightened + 24h immunity, pp. 284–285).
     - `Ankheg` (CR 2, Large `2×2` Monstrosity, AC 14, 45 HP, Burrow 10, Tremorsense 60, `Bite` +5 `2d6+3` Slashing + `1d6` Acid + Grapple DC 13 [Advantage vs Grappled], `Acid Spray` Recharge 6 30×5-ft Line DC 12 DEX `4d6` Acid, p. 256).
     - `Giant Scorpion` (CR 3, Large `2×2` Beast, AC 15, 52 HP, Blindsight 60, 2× `Claw` Grapple DC 13 + `Sting` `1d8+3` Piercing + `2d10` Poison, p. 350).
     - `Stone Golem` (CR 10, Large `2×2` Construct, AC 18, 220 HP, Poison/Psychic/Condition Immunities, `Immutable Form`, `Magic Resistance`, 2× `Slam` `2d8+6` Bludgeoning + `2d8` Force or `Force Bolt` 120 ft `4d10` Force, Bonus `Slow` Recharge 5–6 DC 17 WIS, p. 327).
     - Reused verbatim unmodified blocks with zero duplication: `ORC_BRUISER` (Tough Boss CR 4, p. 329), `ORC_BERSERKER` (Berserker CR 2, p. 260), `ORC_GUARD_VETERAN` (Warrior Veteran CR 3, p. 334), and `GLADIATOR` (CR 5, p. 286 + Orc species p. 86) from `srd/creatures_raven.py`; `WRAITH` (CR 5, pp. 339–340) from `srd/creatures_legacy.py`; `WIGHT` (CR 3, p. 338) from `srd/monsters_v5.py`.
   - Transparent X1 adaptation (`is_x1_adaptation=True`):
     - `giant_ant_queen` (CR 6, Huge `3×3` Monstrosity grounded verbatim on `Ankheg` p. 256 + `Giant Scorpion` p. 350 + `Bulette` p. 269: AC 16, 133 HP `14d10+56`, Burrow 20, Tremorsense 60, 2× `Mandible Crush` +8 `2d8+5` Slashing + `1d8` Acid + Grapple DC 15, `Formic Acid Spray` Recharge 5–6 30×5-ft Line DC 15 DEX `6d6` Acid).
3. **Final Rumor Closure, Lunar Calendar, Cross-Arc Links & 5-Way `VizLedger`:**
   - **Closes `rumor.bm.18` (FALSE)** at `2306` Crimson Hills Ravine (`refuted_false`; `cannot_verify_false_rumor` strictly enforced), bringing Blackmarsh to **20/20 rumors wired**.
   - **Preserves Raven `rv:obs_2306`:** Keeps `campaign_arcs_raven.py` / `raven_operations.py` 100% intact for existing Raven tests and Godot parity while `northeast_wilds` owns the full live rescue/skirmish at `2306` and reads cross-arc Raven Bloodcrusher alliance (`force.bmr.bloodcrushers_2207`) and Vasan standing (`faction.bm.vasans`).
   - **Reuses `adventure/lunar_calendar.py` at `2201`:** Uses the exact committed-round 28-day lunation (`offset_days = 11`) with live Daylight ↔ Full-Moon scene art, narration, and portrait swapping plus Raven (`1807`) century-old reoccupation logs and `1309`/`1709` black-stone comparison.
   - **5-Way Bidirectional `VizLedger` Sync:** Grants `+2` Viz at `2201` Full-Moon Curse hearth, exact **1-in-20 ant-egg Viz (`60 eggs → +3 Viz`)** at `2401` Queen's Chamber, and `+2` Viz at `2401` Buried 10'×10'×10' Cube threshold (`+7` Shared Viz total), synced bidirectionally across `smoking_bay` ↔ `western_wilds` ↔ `southern_frontier` ↔ `greywoods_shire` ↔ `northeast_wilds`.
   - **Reviewed Adaptation Disclosure (`SOURCE_REVIEW.md` L78):** The buried 10'×10'×10' cube's threshold door mechanism (either noncombat resonance assay leaving the seal intact OR unlatching the door and defeating its star-fallen `Stone Golem` threshold sentinel) and `2201`'s Full-Moon curse banishment are explicitly labeled deterministic adaptations with zero inert metadata claims; the cube's deeper pre-Shattering cosmic purpose remains an acknowledged setting mystery.
4. **Backward-Compatible Save & Art Architecture:**
   - Reuses canonical existing factions (`faction.bm.vasans`, `faction.bm.ostrobards`, `faction.bm.raven`, `faction.bm.rangers`, `faction.bm.greywood_court`, `faction.bm.viz_club`); lazily seeds Northeast Wilds K1 knowledge and K3 clocks/large forces only when `northeast_wilds` is entered or already present so `10/10` historical SQLite baselines and `5/5` frozen `combat_rules_v1` fixtures stay 100% byte-identical at `CURRENT_SCHEMA = 13` and `COMBAT_RULES_VERSION = 1`.
   - `RegionalSnapshot` adds optional `northeast_wilds` (canonical shape `v7`) while preserving lossless `v6`/`v5`/`v4`/`v3`/`v2`/`v1` historical digest verification.
   - Ships **37 brand-new bespoke 2D assets** (zero stand-ins): `5` 4-pose 8-dir `2048×256` sprite suites (`pixie_sprite`, `treant`, `cursed_ghost`, `giant_ant`, `stone_golem` = `20` sheets / `160` frames), `8` `1536×1024` scene paintings & regional parchment map (3 live scene-variant swaps), and `9` `384×512` portraits (`4` named NPCs + `5` monsters).
