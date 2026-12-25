# Tactical Engine Backend Rules

- **Source of truth & engine independence:** `engine-backend/` owns all game state, grid/pathfinding math, Initiative, rules resolution, deployment, saves, and adventures. Expose state via REST (`main.py`, Pydantic models in `models.py`) and never import or couple runtime code to `map-visualizer/` (enforced by `scripts/check_invariants.py`).
- **Tooling:** use `uv` (`uv run --project engine-backend --locked ...`) and Pydantic models. Do not bypass the lockfile.
- **SRD 5.2 authority:** mechanical rules come exclusively from `rules/SRD_CC_v5.2.pdf` (index: `rules/engine-mapping.md`), never from memory, SRD 5.1, SRD 5.2.1, or wikis. Cite section title + `rules/SRD_CC_v5.2.pdf` in comments and tests. Never introduce D&D / Wizards trademarks outside the verbatim `NOTICE` attribution (enforced by `scripts/check_invariants.py`).
- **Subsystem contracts:**
  - Pre-combat formation & 3×3 zone math: [docs/deployment-contract.md](../docs/deployment-contract.md) (`deployment.py`, `game_deployment.py`).
  - Reviewed player-facing text catalogs (`content/text/`): `../.agents/rules/text-authoring.md` (`scripts/text_assets.py` enforces catalog integrity and blocks new inline prose).
  - Adventure IR / candidate ingestion: `../.agents/rules/story-to-game.md` (runtime consumes IR only; never improvise).
  - Abilities / spells / class features: `../.agents/rules/ability-creation.md`.
- **Targeted testing:** during iteration run `uv run --project engine-backend --locked python scripts/verify.py --changed` or `--backend-suite <suite>` (see [docs/test-targeting.md](../docs/test-targeting.md)). Run full `scripts/verify.py` before closing out implementation changes.
