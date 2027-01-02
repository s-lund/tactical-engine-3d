# Tactical Engine

Python owns the game state and rules; the Next.js visualizer renders state and
sends player intents. See [PLAN.md](PLAN.md) for implemented slices and remaining
work, and [AGENTS.md](AGENTS.md) for contributor constraints.
The generated [capability inventory](CAPABILITIES.md) distinguishes implemented,
disabled, and presentation-only catalog entries and lists current player intents.

The [focused quartet release record](docs/f6-release-evidence.md) links the exact
supported builds, completed routes, validation and remaining limits for Drowned
Mill and Hollowbeck. In particular, an all-down party with stable survivors may
require a backend restart before loading its last exploration checkpoint; full
class/species coverage and live combat disk saves remain outside that boundary.

## Setup

Use Node.js 24, Python 3.12, and uv (CI uses uv 0.9.7). From the repository root:

```sh
uv sync --project engine-backend --locked --python 3.12
npm ci --prefix map-visualizer
```

## Verify

One command from the repository root, on Windows or Linux:

```sh
uv run --project engine-backend --locked python scripts/verify.py
```

It runs backend pytest, asset-manifest validation and full pixel decoding, generated
asset-copy/mapping drift checks, deterministic fixture and importer inventories, fresh Next route type
generation, uncached TypeScript checking, ESLint with zero permitted warnings,
the generated capability inventory, shared agent configuration adapters, and the existing
frontend assertion suites (including API, scores, occlusion and QA camera input). Each stage prints
its result and duration; failures produce a nonzero exit status and a final
list of failed stages. Independent checks continue after a failure. Each
subprocess has a ten-minute timeout; the CI job has a twenty-minute limit.

Backend checks receive a disposable `ENGINE_DATA_DIR`. Frontend type generation
and assertion compilation use a temporary source copy under
`map-visualizer/node_modules/.cache/`, removed on exit. No servers are started,
no live `.next` output is reused or overwritten, and no player saves are used.
Lint reads the actual frontend source. Dependencies must be installed first.

The asset gate checks matching rich manifests, safe relative paths, indexed pose
references, source/public file existence and identical bytes, image-header
dimensions for declared frames, and portrait aspect ratios. It recognizes PNG
and JPEG contents, including legacy JPEGs with `.png` filenames. A separate locked
Sharp gate fully decodes both copies. Neither certifies appearance; map screenshots
remain a visual check. Verification never regenerates or overwrites the rich manifest.
To derive public copies and frontend mappings after an intentional manifest edit,
run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`.
See [fixture and asset workflow](docs/reliability-batch.md) and the generated
[importer rules inventory](docs/import-capabilities.json).

[GitHub Actions](.github/workflows/verify.yml) installs locked dependencies and
runs `scripts/verify.py --browser` on pushes and pull requests. A hosted CI run is required
to confirm the Linux environment after pushing the complete change set.

CI means continuous integration: GitHub starts a fresh Linux runner, checks out
the pushed commit, installs the locked dependencies, and executes our verification
script. Local tests give fast feedback while editing; CI checks that the committed
project also works outside the developer's Windows setup, without untracked local
files or installed tools hiding missing dependencies. It also records a shared
result for each revision. This workflow tests the project; it does not deploy it.

For future changes: run relevant checks locally, commit and push when authorized,
then inspect the **Verify** result for that exact commit on the repository's
[Actions page](https://github.com/s-lund/tactical-engine/actions). Fix failures
before reporting hosted verification as passed. New behaviors need appropriate
tests added to the suite; CI only checks what the suite covers. Full player
journeys and visual inspection remain separate acceptance work.

For the same checks plus the isolated browser smoke used in CI:

```sh
uv sync --project engine-backend --locked --group qa
uv run --project engine-backend --group qa --locked playwright install chromium
uv run --project engine-backend --group qa --locked python scripts/verify.py --browser
```

Linux CI installs Chromium's OS dependencies with `playwright install --with-deps
chromium`. The optional `qa` dependency group pins Playwright 1.62.0. The smoke
opens the existing Drowned Mill demo, dismisses Credits, and travels from Mill
Floor to Mill Loft through HUD controls. It checks the backend result and browser
errors. A second seeded combat smoke checks four camera yaws, loading readiness,
Fighter selection, a ground-plane tile click and automatic movement settlement.
An Initiative regression also confirms formation, reorders tied heroes, refreshes,
resumes the current adventure, and ends the active turn. These cover bounded
exploration, movement and Initiative recovery, not saved-character creation,
combat completion or the complete Priority 3 acceptance journeys.

For repeatable manual journey comparisons, load `scripts/qa_reliability_journey.js`
with official Playwright MCP after setting `page.reliabilityBackend` to the
disposable backend URL. `page.r3.world(id)` clicks a backend-listed action;
`page.r3.checkpoint(label)` saves and loads through the UI and compares complete
resource records, party, advancement, inventory, equipment, flags, quests, XP and
money. `scripts/qa_reliability_combat.js` plays one Initiative turn through HUD
buttons and ground targeting, including formation/tie confirmation. These helpers
do not grant resources, remove enemies or certify an unplayed route. Export their
evidence with `page.r3.exportEvidence(absoluteOutputPath)` and inspect screenshots
separately. The `reliability-healing` named fixture checks healing-log accuracy.

## Isolated browser QA

Run only the smoke, or start services for one manual Playwright MCP operator:

```sh
uv run --project engine-backend --group qa --locked python scripts/qa.py
uv run --project engine-backend --group qa --locked python scripts/qa.py --serve
uv run --project engine-backend --group qa --locked python scripts/qa.py --case move-and-settle
```

The harness reserves ports **3031 / 8031** by default; override with
`--frontend-port` and `--backend-port`. It refuses occupied ports and the live
defaults 3000/8000. An exclusive lease prevents competing operators for a port
pair, and readiness probes verify per-run service ownership tokens with five-second
HTTP timeouts. No service is killed or reused based on its port.

The frontend is copied into disposable `tmp/tactical-qa-*` source space with its
API URL set to the dedicated backend. Only installed dependencies are linked;
public assets are copied. A QA-only ASGI wrapper permits that frontend's origin;
production CORS is unchanged. Saves use a fresh disposable data directory.
Automated browser requests to other local ports are blocked before transmission.

`--serve` prints URLs, owned PIDs, and a `stop_file` path. Create that empty file
to shut down gracefully from another terminal. It also stops after 15 minutes
(override `--serve-seconds`) or a normal Ctrl+C. The harness terminates its own
process trees, removes the dependency link, and deletes disposable data/source.
If an external tool forcibly kills the harness, inspect its printed PIDs before
manually removing its stale lease in `map-visualizer/node_modules/.cache/`;
the harness deliberately does not take over an existing lease.

Service logs, screenshot, request/response evidence, revision/diff, and pass/fail
report overwrite `tmp/visual-checks/qa-<frontend-port>-*`. CI uploads these for
seven days, including failed runs. Screenshots require human/agent inspection;
the smoke does not certify the bitmap appearance automatically.
The repeatable [computer-use evidence workflow](docs/qa-evidence.md) uses official
Playwright MCP and records HUD interaction, screenshot inspection, combat-canvas
appearance, and pointer hit-testing separately. API-only checks cannot certify
UI actions; a passed exploration case does not certify mouse tile picking.

Reports use schema version 1 and distinguish **pass**, **fail** (a journey or
evidence check failed), and **blocked** (setup/browser startup prevented the case).
Even startup failure writes the report. Each report includes fixture/seed or an
explicit nonrandom reason, viewport, camera values or an exploration-only reason,
expected/actual state, attempted/completed steps, relevant game requests/responses,
console errors, revision, binary working diff and its hash, and untracked file
hashes. A failed screenshot is recorded separately so it cannot hide the original
failure; stale screenshots are removed before a new case. JSON uses atomic
replacement. Keep useful regressions in tracked tests and `learnings/`.

## Maintained tooling

`engine-backend/` and `map-visualizer/` are the running applications. `src/` is an
unreferenced historical prototype, labeled in its README. Debug placement is in
`engine-backend/game_demos.py`; its methods remain available on `GameSession`.

Shared instructions live in `AGENTS.md`, workflow rules in `.agents/rules/`,
and skills in `.agents/skills/`. MCP definitions live in `config/mcp.json`.
Only thin client adapters are generated; see [agent tooling](docs/agent-tooling.md)
for the layout, client setup, and validation commands. Refresh the inventory with
`uv run --project engine-backend --locked python scripts/capabilities.py --write`.

The MCP server (`uv run --project mcp-skills python mcp-skills/server.py` from the
root, or the configured server command) returns grill questions for chat; a tool
response is not an answer or approval. Its screenshot fallback has a five-second
HTTP probe, bounded launch/navigation/screenshot timeouts and at most ten seconds
of optional settling. Pass the isolated QA URL printed by `scripts/qa.py --serve`.
Prefer official Playwright MCP and inspect the resulting PNG. Asset discovery
writes only a scratch candidate while retaining rich metadata; review and merge
both maintained manifests explicitly.

Adventure candidate comparison uses
`.agents/skills/story-to-game/scripts/structural_diff.py candidate.yaml golden.yaml`.
It reports changed paths for mechanics, including costs/rewards/gates/travel;
matching IDs alone cannot pass. Only the documented narrative string/null keys
are ignored. Top-level ID declarations can be reordered; nested lists retain
order and duplicates. This checks equivalence, not solvability or source fidelity.

## Start the game

In one terminal from the repository root:

```sh
uv run --project engine-backend uvicorn main:app --app-dir engine-backend --reload --host 127.0.0.1 --port 8000
```

In another:

```sh
npm run dev --prefix map-visualizer
```

Open [the visualizer](http://localhost:3000). Default local character records and
saves live in `engine-backend/data/`. `ENGINE_DATA_DIR` overrides that location;
`NEXT_PUBLIC_API_BASE` overrides the frontend's backend URL. Dedicated browser
QA must supply both overrides and separate ports.

## Godot version

A second client in 3D for the same rules server, built with Godot 4.7.2 in `game-godot/`.
The browser version above remains in the repository as reference until retired by the owner.

```sh
game-godot\start.cmd
```

It starts an isolated rules server of its own on a free localhost port and stops it when
the window closes. Models, sprites, art, and 3D hero bodies are not tracked in Git;
these scripts build or import them from `workshop-3d/` and `assets/`:

```sh
python game-godot/tools/import_models.py
python game-godot/tools/import_art.py
python game-godot/tools/import_bodies.py
python game-godot/tools/scenery/build.py --placement
godot --headless --path game-godot --import
```

The [scenery build](prompts/2026-12-30-regional-scenery.md) uses the workshop Python environment.
Open `game-godot\placements.cmd` to inspect the nine live layouts in disposable encounters.

A new 3D model is a folder `game-godot/models/<kind>/` with `<kind>.glb` and `<kind>.json`.
No folder, or `"show": "sprite"` in the card, draws the reference sprite instead.

Steps 1–9 are complete, with mouse and keyboard-only play and metric display units:
startup credits, main menu, character creator (with 3D body, face, hair, beard, and colors
for human, elf, and dwarf; 3D equipped armor, weapon sets, lit torches, and dropped props),
party management, sandbox and all 100 demonstrations, saving/loading (including mid-fight
autosave checkpoints and pre-combat recovery), both standalone adventures (*The Drowned Mill*
and *Hollowbeck* with leveling and cross-adventure party transfer), and the full *Blackmarsh*
campaign (districts, trade, rest, room map, and all 12/12 regional arcs). A standalone
packed trial can be built with `python game-godot/tools/pack.py <folder outside repo> --godot <Godot>`.
Remaining for Step 10: the signed Windows installer, final credits/rights sign-off
([RIGHTS.md](game-godot/RIGHTS.md)), and package size/compression decisions.
[PROGRESS.md](game-godot/PROGRESS.md) records full status and tests, and
[PARITY.md](game-godot/PARITY.md) tracks every browser component and API function.

## Rules attribution

This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
