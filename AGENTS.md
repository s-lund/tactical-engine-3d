# System Agents & Skills Configuration

Canonical root instructions. Scoped rules live in [engine-backend/AGENTS.md](engine-backend/AGENTS.md) and [map-visualizer/AGENTS.md](map-visualizer/AGENTS.md); shared client setup is in [docs/agent-tooling.md](docs/agent-tooling.md). Read `PLAN.md` before implementation. Use `uv` and Pydantic in the backend, and strict TypeScript in the frontend.

## Architecture boundaries

- **Backend (`engine-backend/`, Python/uv):** Source of truth for rules, grid/pathfinding, turns, deployment, saves, and adventures. Exposes REST routes (`main.py`, `models.py`) and stays independent of the visualizer so another engine client can plug in later.
- **Frontend (`map-visualizer/`, Next.js / React Three Fiber):** Dumb visualizer. Paints backend lists (`GameState`), sends player intents, keeps 90° isometric yaw local, and anchors tactical overlays on world XZ. Never invent frontend-only game state (reachability, occupancy, turns, paths, hit chance).
- **Status & locked contracts:** Do not rely on memory for shipped features—check generated [CAPABILITIES.md](CAPABILITIES.md) and [PLAN.md](PLAN.md) (catalog presence does not certify full player journeys). Locked subsystem contracts live in [docs/visualizer-invariants.md](docs/visualizer-invariants.md) and [docs/deployment-contract.md](docs/deployment-contract.md).

## Rules baseline: SRD 5.2

- **Single rules authority:** This project is *compatible with fifth edition / 5E compatible*. Combat, characters, monsters, and spells use **only** `rules/SRD_CC_v5.2.pdf` (index: [rules/engine-mapping.md](rules/engine-mapping.md))—never SRD 5.1, SRD 5.2.1, unlicensed books, or wiki memory. If memory and the PDF disagree, the PDF wins.
- **Citation & attribution:** Read the named PDF section and cite `section title + rules/SRD_CC_v5.2.pdf` in comments, tests, and `learnings/` per [rules/README.md](rules/README.md). Keep the verbatim CC-BY-4.0 notice in [NOTICE](NOTICE) and `StartupCredits.tsx`; add no other attribution to Wizards of the Coast LLC or its affiliates.
- **No trademarks:** Never name the product, HUD, copy, or repo "Dungeons & Dragons" or "D&D," and use no Wizards logos or trade dress (enforced by `scripts/check_invariants.py`).

## Repo map & core commands

| Path | Role |
|---|---|
| `engine-backend/` | FastAPI rules & session backend (`uv run --project engine-backend uvicorn main:app --reload --host 127.0.0.1 --port 8000`) |
| `map-visualizer/` | Next.js / R3F visualizer (`npm run dev` → `http://localhost:3000`) |
| `game-godot/` | Godot 4.7.2 client in 3D, being built (`game-godot/start.cmd`; state and tests in [PROGRESS.md](game-godot/PROGRESS.md)) |
| `assets/` & `assets_index.json` | Canonical sprites/portraits and rich manifest; sync copies & TS maps via `scripts/sync_assets.py --write` |
| `content/text/` | Reviewed player-facing text catalogs (`{text_id: ...}`, checked by `scripts/text_assets.py`) |
| `story/` | Adventure prose / module inputs for `story-to-game` |
| `rules/` & `NOTICE` | Pinned `SRD_CC_v5.2.pdf`, engine mapping, and required verbatim attribution |
| `scripts/` | Verification (`verify.py`), asset sync/validation, invariant checks, and QA harnesses |
| `.agents/`, `config/mcp.json`, `mcp-skills/` | Shared workflow rules, skills, MCP definitions, and `tactical_skills` server |

## Godot version

- **Same boundary as the browser client:** `game-godot/` paints the server's lists and sends choices; it works out no rule. The task is [prompts/1-game-to-godot.md](prompts/1-game-to-godot.md), the state [PROGRESS.md](game-godot/PROGRESS.md), the gaps [PARITY.md](game-godot/PARITY.md).
- **Models:** `python game-godot/tools/import_models.py [kind]` brings them in from `workshop-3d/`. A folder `game-godot/models/<kind>/` with `<kind>.glb` and `<kind>.json` is enough for a new one. `python game-godot/tools/import_bodies.py` makes `heroes/`, the bodies, faces, hair and clothes of the creator. `models/`, `sprites/`, `art/` and `heroes/` are made by scripts and not in Git; `assets/sprites` is only read.
- **Own server for tests:** never port 8000, never `engine-backend/data`. Browser and Godot never share a session.
- **Units:** players of the Godot version read metric. `game-godot/scripts/metric.gd` converts when a text is shown; rules, server, stored games and the browser client stay in feet and pounds.
- **Look at it:** `--headless` draws nothing. Take pictures from a window (`-- --play --shots <folder>`) and open every one.

## Workflow & skill router

Read the matching rule and skill before starting work in that domain:

| When the task involves… | Follow |
|---|---|
| Ambiguous mechanic, adaptation, or edge cases | [.agents/rules/grill.md](.agents/rules/grill.md) (clarify first via `tactical_skills.grill_user` or chat) |
| New sprite, prop, monster, character, or portrait | [.agents/skills/asset-creation/SKILL.md](.agents/skills/asset-creation/SKILL.md) |
| New spell, cantrip, class feature, area effect, or item ability | [.agents/rules/ability-creation.md](.agents/rules/ability-creation.md) + [.agents/skills/ability-creation/SKILL.md](.agents/skills/ability-creation/SKILL.md) |
| Turning a `story/` script, fixture, or module into a game | [.agents/rules/story-to-game.md](.agents/rules/story-to-game.md) + [.agents/skills/story-to-game/SKILL.md](.agents/skills/story-to-game/SKILL.md) |
| New or changed player-facing dialogue, narration, or UI copy | [.agents/rules/text-authoring.md](.agents/rules/text-authoring.md) + [.agents/skills/text-authoring/SKILL.md](.agents/skills/text-authoring/SKILL.md) |
| Any player-visible UI, HUD, camera, billboard, or sprite change | [.agents/rules/visualizer-playwright.md](.agents/rules/visualizer-playwright.md) + [.agents/skills/visualizer-playwright/SKILL.md](.agents/skills/visualizer-playwright/SKILL.md) |

**Operational guardrails:**
- **Never use `cursor-ide-browser`** (shared tab hangs on `:3000`). Use MCP server `playwright` (`@playwright/mcp`), falling back to `tactical_skills.run_playwright_test` or the repo screenshot scripts; always **read every captured PNG yourself** (R3F canvas is absent from a11y snapshots).
- **Single-agent visualizer lock:** at most one agent may edit `map-visualizer/` or screenshot `:3000` at a time.
- **MCP fallbacks:** use `tactical_skills` when connected; if absent, ask Grill questions directly in chat and use the screenshot fallback chain above.

## Verification & closeout

- **Iterate fast, verify thoroughly:** run `uv run --project engine-backend --locked python scripts/verify.py --changed` (or `--scope` / `--backend-suite`; see [docs/test-targeting.md](docs/test-targeting.md)) while working, then full `scripts/verify.py` before closing out implementation changes.
- **Closeout trail:** check off shipped items in `PLAN.md`, log non-trivial bug root causes in `learnings/`, and record reproducible core prompts in `prompts/`.
- **Hosted CI:** local `scripts/verify.py` + visual checks are always required; after an authorized push, verify the GitHub Actions **Verify** run for that exact commit (never cite an earlier commit's green run).
