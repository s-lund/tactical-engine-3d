# Reproducible fixtures and generated assets

This completes ten scoped tasks from PLAN.md's deterministic-fixture, asset-integrity,
module-boundary and supported-rules-inventory entries. Broader gameplay and complete
journey acceptance entries remain separate.

1. Existing demos share `engine-backend/demo_catalog.py`: 85 query aliases and their
   actual placement methods. `docs/qa-fixtures.md` is generated and checked for drift.
2. `GameSession` passes its injected RNG to warband, skeleton, shrub and fallback
   footprint placement as well as dice. Identical seeds and action sequences reproduce
   the battlefield. Repeated resets advance the RNG; create a new seeded session to
   restart a case. Scripted dice keep predetermined rolls separate from stable placement.
3. Four test-only cases record seeds and independently written expected outcomes:
   deployment, one-tile movement/settlement, Dash spending, and Action Surge setup.
4. Combat QA fixes the viewport to 1440×1000, device scale 1, yaw 0 and zoom 24.
   `?yaw=` accepts integer quarter turns, normalized to 0–3; existing `?zoom=` clamps
   camera zoom. Each browser smoke inspects all four yaws through normal HUD buttons.
5. The canvas publishes `data-scene-ready`, asset errors/count, playback kind/ID,
   yaw and zoom after the layered render pass. Readiness requires two stable frames
   after state/camera changes, no active texture loads or loader errors,
   committed visible-unit sprites and no pending Suspense asset boundaries. It is
   rendering evidence, not a claim that an HTTP action has completed or a sprite is
   artistically correct. Wait for the relevant action response as well as idle playback.
6. `python scripts/sync_assets.py --write` copies indexed source files and the rich
   manifest to public assets. It validates the complete input before writing, uses
   atomic per-file replacement, preserves metadata and never deletes unindexed files.
   Default mode reports drift without modifying anything.
7. The same command generates all frontend asset tables from `frontend_bindings`
   metadata, including idle/poses, portraits, items, locations, projectiles and ground.
   Bindings retain existing aliases and URL query versions. Edit the rich root manifest,
   not `generated-assets.ts`. `asset_mapping_types.json` specifies table types only.
8. `node scripts/decode_assets.cjs` fully decodes every indexed source/public image
   with locked Next/Sharp dependencies. Header checks alone cannot detect truncated
   pixel data. Decoding does not certify directional art or visual pose quality.
9. `game_playback.py` owns pending-event types, queue insertion/activation, IDs and
   public playback conversion. GameSession retains combat resolution, movement costs,
   settlement actions and world handoff. Existing imports of pending types stay valid.
10. `docs/import-capabilities.json` exposes exact curated creature/item references,
    all 120 ability statuses, limitations and the canonical rules source. Generate with
    `python scripts/import_capabilities.py --write`. Check a proposed import with
    `--requirements path/to/requirements.json`, containing `creatures`, `items` and
    `abilities` string lists. Unknown, disabled and cosmetic requirements produce a
    blocking report and nonzero exit; no similar-name substitution is performed.

## Commands

Use the project's Python environment (`uv run --project engine-backend --locked python`)
for the Python commands above. The maintained baseline includes all new gates:

```text
uv run --project engine-backend --locked --group qa python scripts/verify.py --browser
uv run --project engine-backend --locked --group qa python scripts/qa.py --case move-and-settle
uv run --project engine-backend --locked --group qa python scripts/qa.py --case action-surge-demo
uv run --project engine-backend --locked --group qa python scripts/qa.py --serve --case deployment-south
```

`--case` exists only in the isolated harness; production `main:app` does not register
the `/_qa/cases` endpoints or named-init override. The serve command prints dedicated
ports and a stop file. Official Playwright MCP remains the visual inspection driver.
The automated combat run captures four screenshot milestones, request/response bodies,
seed, camera, read-only backend state and console failures. A successful automated run
leaves visual inspection unclaimed until an operator actually reads the PNGs.

Seeds reproduce random choices for the locked runtime and matching code revision;
they are not promised to remain identical after RNG algorithms or game code change.
Keep the revision and dependency lockfiles alongside failure reports.

SRD-derived inventory data points to the required notice in [NOTICE](../NOTICE).
