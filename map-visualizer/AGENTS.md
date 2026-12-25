<!-- BEGIN:nextjs-agent-rules -->

# This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

## Tactical Engine Frontend Rules

- **Dumb visualizer:** paint backend state (`GameState`) and send player intents (`POST /game/action`, character/save/meta routes). Never invent frontend-only game state (reachability, occupancy, turns, paths, hit chance, or rules math).
- **Locked rendering, picking & portrait invariants:** read [docs/visualizer-invariants.md](../docs/visualizer-invariants.md) before modifying billboards, overlays, camera yaw, ground picking, or portraits. Key rules (no `THREE.Sprite`, no `camera.quaternion`, no per-tile `onPointerOver`, `STAND_NUDGE_SCALE = 0.5`, `FOOT_CENTER_V = 15/256`) are enforced by `eslint.config.mjs` and `lib/occlusion.test.ts`.
- **Assets & manifests:** never edit `map-visualizer/public/assets/` or `lib/generated-assets.ts` directly. Update root `assets/` and `assets_index.json`, then run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`.
- **Single-agent edit lock:** at most one agent may edit `map-visualizer/` or screenshot `:3000` at a time to avoid Fast Refresh storms and port conflicts.
- **Visual check (mandatory):** after any player-visible change, follow `../.agents/rules/visualizer-playwright.md` and `../.agents/skills/visualizer-playwright/SKILL.md`. Use Playwright MCP server `playwright` (never `cursor-ide-browser`), read every captured PNG yourself, and fix visible defects before reporting done.
- **Verification:** run `uv run --project engine-backend --locked python scripts/verify.py --scope frontend` (or `--changed`) for `next typegen`, strict `tsc --noEmit`, zero-warning ESLint, and `lib/*.test.ts` assertions.

