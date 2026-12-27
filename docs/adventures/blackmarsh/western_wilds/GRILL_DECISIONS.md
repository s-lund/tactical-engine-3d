# Blackmarsh — Western Wilds & Oldan Hold (L6–11) — Locked Design Decisions

Date: 2026-12-27  
Authority: User authorized proceeding autonomously with reasonable recommendations (`2026-12-27`). Existing accepted repo contracts (`AGENTS.md`, `SOURCE_REVIEW.md`, `docs/equipment-rewards.md`, Schema-13 & `combat_rules_v1` preservation) remain locked without re-grill.

## Locked Decisions

1. **Both Slices Delivered Together (9 Hexes, L6–11):**
   - **Slice 1 — Pendar Rim & the Enchanted Lake (L6–8, 80,000 party XP):** `0217` Oldan Hold (Hub), `0318` Boar Hunting Valley, `0211` King Graptar's Pendar Base, `0413` Cruk's Kobolds & the Glowing Sword of Law, `0415` Three Nixie Sisters, `0515` Lake King's Court.
   - **Slice 2 — Viz Forges, Gorge Ruins & Black Dragon Fen (L8–11, 204,000 party XP; 284,000 total):** `0105` Daur Anthar (Abandoned Dwarven Viz-Forge & Earth Elemental), `0616` Ruchill Burn Conclave (50-ft Bridged Gorge), `0214` Black Dragon Mother & Child Fen.
2. **Exact SRD 5.2 Stat Blocks & Transparent X1 Adaptations:**
   - Unmodified verbatim blocks from `rules/SRD_CC_v5.2.pdf`: `Young Black Dragon` (CR 7, p. 261), `Adult Black Dragon` (CR 14, p. 261), `Earth Elemental` (CR 5, pp. 279–280), `Hobgoblin Warrior` (CR 1/2, pp. 295–296), `Hobgoblin Captain` (CR 3, p. 296), `Goblin Warrior` (CR 1/4, p. 287), `Goblin Boss` (CR 1, p. 287), `Kobold Warrior` (CR 1/8, p. 299), `Giant Boar` (CR 2, p. 346), and reused `Gargoyle` (CR 2, p. 283).
   - Transparent X1 adaptations (`is_x1_adaptation=True`):
     - `king_graptar` (CR 5 Hobgoblin Warlord on `Hobgoblin Captain` p. 296 wielding `+1 Warhammer` + `Aura of Authority`).
     - `high_chief_cruk` (CR 3 Kobold High Chief on `Goblin Boss` p. 287 + `Kobold Warrior` p. 299).
     - `kobold_subchief` (CR 1 Kobold Sub-Chief on `Goblin Boss` p. 287 per source *"six other chiefs of the tribe (treat as goblins)"*).
     - `nixie` (CR 2 Aquatic Fey on `Dryad` p. 279 + `Sea Hag` p. 319 with `Amphibious`, `Magic Resistance`, `Charm Monster` DC 14).
     - `lake_king` (CR 6 Aquatic Fey Ruler on `Dryad` p. 279 + `Green Hag` p. 292 + `Mage` p. 302 with `Amphibious`, `Magic Resistance`, `Charm Monster` DC 15).
     - `daur_anthar_earth_guardian` (CR 8 Viz-veined 12 HD colossus on `Earth Elemental` p. 279 preserving `Thunder` vulnerability, `Earth Glide`, and `Rock Launch` Prone).
     - `white_mountain_tusker_alpha` (CR 4 elder bull on `Giant Boar` p. 346 preserving `Bloodied Fury` and 20-ft Charge `Gore`).
3. **Source Discrepancies & Epistemic Truth Locks:**
   - `0515` Lake King daughters' location corrected from typo `(see 0515)` to **`0415`** (`SOURCE_REVIEW.md` L73).
   - `0217` canonical name locked as **`Oldan Hold`** (`SOURCE_REVIEW.md` L69), retaining `Olden Hold` as source alias.
   - `rumor.bm.01` (Strangeholm Sword of Law) = **`false`** (refuted at `0413`).
   - `rumor.bm.02` (Goblins in Pendar Mountains) = **`true`** (verified at `0211`).
   - `rumor.bm.11` (Three maidens bestow treasure) = **`false`** (refuted at `0415`).
   - `rumor.bm.16` (Oldan Hold annual Explorers' Banquet) = **`true`** (verified at `0217`).
   - `rumor.bm.19` (Bright Empire conclaves south of Black Marshes) = **`true`** (verified at `0616`).
   - `rumor.bm.07` (Lord Mazardan Viz offer) = **`partial`** (actual price `200 gp/Viz` via `adventure/viz_economy.py`).
4. **Large Source Forces & Lethal Apex Safety:**
   - Large populations (`0211` 150 goblins + 12 guards, `0413` 190 kobolds, `0515` 80 nixies, `0318` 4d4 boars) use K3 large-force abstractions and bounded tactical vanguards (`<= 6` foes), never instant-TPK mobs.
   - `0214` Black Dragon Mother (`Adult Black Dragon`, CR 14) & Child (`Young Black Dragon`, CR 7) offer safe recon, noncombat deer-kill distraction / tribute accord, isolated Young Black Dragon battle, warned Adult Mother battle, and explicitly warned voluntary apex battle against both together.
5. **Backward-Compatible Faction & Save Architecture:**
   - Adds `faction.bm.northern_company` via `BLACKMARSH_WESTERN_WILDS_FACTIONS` / `BLACKMARSH_ALL_FACTIONS`, lazily seeded into `State.k1_factions` when Western Wilds is entered or already present so `10/10` historical SQLite baselines and `5/5` frozen `combat_rules_v1` fixtures stay 100% green at `COMBAT_RULES_VERSION = 1`.
   - `RegionalSnapshot` adds optional `western_wilds` (shape `v4`) while preserving `v3`/`v2`/`v1` historical digest verification in `campaign_manual_saves.py` and `campaign_live_checkpoint.py`.
   - Shared `VizLedger` syncs seamlessly between Smoking Bay and Western Wilds so Viz harvested in Smoking Bay, Daur Anthar (`0105`), Ruchill Burn (`0616`), or Lake King's Court (`0515`) can be traded directly to Lord Mazardan at `0217` Oldan Hold (200 gp/Viz) or invested into Dwarven Viz-forged commissions (100 gp/Viz).
