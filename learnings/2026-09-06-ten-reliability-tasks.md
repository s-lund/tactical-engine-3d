# Ten reliability tasks

## Root causes and fixes

- Session dice used an injected RNG while warband placement created fresh RNGs and
  shrub/fallback placement used module-level randomness. All placement now receives
  the session RNG; fallback candidate ordering is explicit. Scripted dice expose
  deterministic placement methods without consuming the scripted combat rolls.
- Frontend asset tables referenced 29 existing source assets absent from the rich
  manifest. Added those records and migrated the existing table bindings verbatim
  into metadata. Generated tables preserve current URLs, aliases and cache versions.
- Image-header validation accepted files without decodable pixel data. The new Sharp
  gate fully decodes both copies, and a truncated-image regression proves rejection.
- A first readiness probe subscribed React to Drei loader progress. Texture loading
  during sibling Suspense rendering emitted a cross-component setState warning.
  The probe now polls the loader store after rendering and publishes DOM attributes
  without a React subscription. Standard DOM methods also avoid hook-value mutation.
- Reading the first screenshot exposed a second race: a completed network load did
  not imply React had committed its suspended sprite meshes. Readiness now requires
  every visible backend unit's sprite mesh and no pending asset boundaries, followed
  by stable rendered frames. The first screenshot now includes all 22 fixture sprites.

## Boundaries

Playback extraction moves queue transport only; combat resolution and settlement
semantics remain on GameSession. Catalog and importer metadata distinguish curated
references, bounded resolvers, disabled entries and presentation-only feedback.
No new mechanics, art, save policy or adventure content is introduced.

The local original Python launcher/native browser DLLs required execution outside
the sandbox for Playwright. Backend checks can also run with the bundled interpreter
and existing package path; scratch test data must stay in a writable workspace path.

Validation results and commands are recorded in PLAN.md and docs/reliability-batch.md.

Official Playwright MCP on isolated ports 3031/8031: Credits Continue, four `e`
camera rotations/screenshots, inspected PNGs, 22 mounted sprites, no pending assets,
zoom 24 and zero browser console errors. Evidence: `tmp/visual-checks/qa-batch-final-yaw0.png`
through `yaw3.png`. Observed sprites, portraits, deployment tiles and scenery remain
present and aligned at every yaw. This is an idle map check, not every combat pose.

Final maintained command: `uv run --project engine-backend --locked --group qa python scripts/verify.py --browser`.
Result: **PASS** — 516 backend tests, fresh TypeScript, zero-warning ESLint, five
frontend assertion suites, manifest/generation checks, 692 full image decodes,
fixture/importer/capability inventories, skill mirrors, exploration smoke and seeded
pointer-movement smoke. The seeded browser report has no console errors and verifies
normal movement plus automatic settlement with one MP spent. Its first and final
PNG were inspected: sprites are present before interaction, and the settled fighter
shows 5/6 movement with backend reachable overlays. Reports remain in
`tmp/visual-checks/qa-3031-smoke.json` and `qa-3031-move-and-settle.json`.
Hosted CI execution awaits a push; the local complete verification command passed.
