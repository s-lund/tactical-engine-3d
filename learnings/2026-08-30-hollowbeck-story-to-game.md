# Hollowbeck fixture 002 + story-to-game

Date: 2026-08-30

## What shipped

Second playable adventure *The Hollowbeck Digging* plus a story-to-game skill. Seam stays prose → hand-fed IR → deterministic runtime. Parser harness (extract + structural diff + mill-bleed) is tested; five-run LLM ingest is an agent procedure and does **not** replace golden YAML.

## Design notes

- **Catalog:** `GET /game/adventures` and `GET /meta/scenarios` both return sandbox + mill + Hollowbeck. Credits Continue opens the picker. `?adventure=` / `?check=` skip it.
- **Mill isolation:** mill-only branches stay behind `_is_mill()` / encounter ids. Hollowbeck must not mention eleven crossings.
- **srd_ref:** exact PDF names (`Skeleton`, `Zombie`, `Ghoul`, `Specter`, `Swarm of Rats`, `Cultist`, `Cultist Fanatic`). Typos raise `UnresolvedSrdRef`.
- **Clock HUD:** backend `clock_day` only (1–6 from elapsed half-days). Visualizer paints `Day N`.
- **Arenas:** spec-driven grids; mill dogs/bandits/Kessel loaders unchanged. Bystanders skip `_living("ai")`. Specter uses `hover_z`. Destroying M6 lanterns sets `arena_dark`.
- **XP:** required path 3775 party XP (3725 ±50). No-kill 250 is skipped so the band holds. L2 at mine located (cap 2 until settle). L3 HP/slots at Bettan settle so Vale is fought at 2. No fake subclass.
- **Dialogue:** IR `line` is player-facing speech. Mill Wren still uses `_INTENT_LINE`. Never paint raw intent ids (`states_terms`) or mill quest titles on Hollowbeck.
- **Items:** Potion of Healing 2d4+2 Bonus (Equipment + Potions of Healing, SRD 5.2). Wand of Magic Missiles 1 charge = L1 MM, 7 charges, dawn 1d6+1, last-charge 1-in-20 destroy.
- **Assets:** PIL stills per room. Combatant sheets are tinted from existing 8-dir sources (zombie/ghoul from skeleton, specter from mage, rats from dog, cultists from bandit/fighter). True unique burial-clothes commissions remain on PLAN.

## Verify

`uv run pytest` in `engine-backend` (mill + `test_hollowbeck_*` + `test_l2_features` + `test_story_ingest`). Visualizer: picker at `/`, tavern at `/?adventure=hollowbeck`, mill deep link still skips picker.
