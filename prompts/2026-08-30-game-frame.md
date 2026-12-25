# Game frame: menu, characters, saves

Date: 2026-08-30

- After Credits, show a backend-owned main menu: load a saved adventure, create a character, or start a new game (scenario + party of 1–4 stored heroes).
- Persist characters and explore checkpoints as JSON on the engine (`engine-backend/data/`). No React-local stats. No SQLite. No mid-combat save.
- SRD 5.2 character creator: catalogs from Character Creation / Origins / Classes / Equipment in `rules/SRD_CC_v5.2.pdf`. Visualizer is a form; `GET /meta/character-options` owns the lists.
- Reuse existing combatant kinds until sprite commission. Keep `?check=` / `POST /game/init` sandbox quartet unchanged.
- Mill loot stays on `WorldSession.inventory`. Update PLAN.md Party & characters honestly.
- Pytest + Playwright. Credits remain the first screen (NOTICE).
