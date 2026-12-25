# Five maintenance items

## Semantic import comparison

The old CLI compared ID/reference sets. A candidate could keep every ID while
changing travel, prerequisites, thresholds, encounter counts, costs, effects,
rewards or outcomes and still pass. The CLI now recursively compares mechanics
and unknown fields with exact-path diagnostics. Only explicitly listed narrative
string/null fields are ignored. Known root declaration tables align by unique ID;
ordered lists and duplicate entries do not collapse. Negative regressions include
both real fixtures with changed rewards and unchanged IDs. This is equivalence
checking, not source interpretation or solvability certification.

## Reports and smoke selector

Reports previously began after services started, and browser/screenshot failures
could prevent useful output or obscure the primary error. `qa_report.py` now owns
versioned atomic JSON, provenance, untracked hashes, expected/actual values,
camera/seed applicability and separate artifact errors. Setup failure is blocked;
journey failure is fail. A fresh run removes its stale screenshot. Successful
gameplay with incomplete required evidence cannot pass.

The first smoke run found an existing selector ambiguity: exact room text matched
the visible HUD label and a site-map SVG title. Visibility filtering preserves the
semantic text assertion while excluding the hidden title. The failed report
correctly recorded expected Mill Loft versus actual Mill Floor, no console errors,
requests/responses, and an inspectable screenshot. This was a test selector issue,
not a failed travel action. The new demo regression also had a `grid_width` typo;
corrected to the existing `GameState.width` field.

## Inventory and maintained tooling

The opening AGENTS capability list still labeled several shipped systems absent.
It now points to CAPABILITIES.md, generated from 120 catalog entries plus the
action schema. Root verification rejects stale generated output and drift in all
four canonical skill mirrors. Narrative boundary notes identify the limits of
catalog availability and distinguish checkpoint XP from portable-character XP.

No maintained runtime, build or verification entry point consumes the three
JavaScript files under src; its new README labels the historical prototype.
`.cursor/skills` remains canonical and `.agents/skills` generated. The only
pre-existing visualizer mirror difference was the phrase Cursor versus Codex IDE
browser; canonical wording was retained. MCP grill now returns pending questions
without reading/writing its stdin/stdout transport. Discovery preserves rich
metadata and emits only a scratch candidate. Screenshot fallback has bounded
probe, launch, navigation, settling and capture times and accepts the isolated URL.

## Computer-use evidence workflow (fifth completed item)

`docs/qa-evidence.md` specifies the official-MCP procedure and independent HUD,
visual, combat-canvas and pointer evidence categories. `record_evidence` rejects
API-only UI certification; visual pass requires an existing PNG and explicit
inspection. Passing HUD evidence leaves pointer coverage unchanged. The automated
smoke identifies its Playwright Python driver and certifies only its own HUD case.

Exercised the workflow with official Playwright MCP on disposable ports 3031/8031:
snapshot Credits → click Continue → snapshot Mill Floor → read backend → click
Climb up to the Mill Loft → snapshot and read backend → screenshot and Read PNG.
The browser request was `world / travel:loc.loft` and returned HTTP 200. Console
inspection reported zero errors/warnings. The PNG shows an empty loft, Mill Loft
title, highlighted site node 2, return-travel button and arrival log; backend
mode/location agree. The cold frontend's first five-second probe timed out while
compiling; the owned service then answered 200 without starting another process.

Report `tmp/visual-checks/qa-3031-mcp-evidence.json` records HUD and visual inspection
as pass, combat-canvas and pointer hit-testing as blocked/not exercised. No API
mutation substituted for those UI steps. The browser closed and the owned stop
file shut down both services. This completes the workflow item, not Priority 3
combat or mouse-picking acceptance.

## Additional incremental module boundary

Moved 66 demo/placement methods unchanged into `DemoSetupMixin` in game_demos.py.
Shared unit creation and the pine fallback live in game_setup.py, avoiding an
import cycle. Existing GameSession methods and REST/query dispatch still work.
Gameplay state and resolution remain backend-owned. This completes the first
independent extraction; further playback, ability, and adventure-hook modules are
explicit follow-ups rather than a broad rewrite in this change.

122 full demo-state comparisons (61 parameterless demos at seeds 17 and 91) match
the original in-class arrangement. The first cross-process snapshot attempt also
confirmed the already documented RNG gap: deployment constructs its own RNG.
The equivalence probe controls that RNG in test code only. Production deterministic
fixtures remain pending. Maintained tests cover asset/demo roster preservation,
ability dispatch, selection/resources, and unknown-demo no-op behavior.

Final verification: `uv run --project engine-backend --locked python scripts/verify.py --browser`
passes: 409 backend tests, asset manifests, generated inventory, all skill mirrors,
fresh TypeScript, zero-warning ESLint, four frontend assertion suites and isolated
Chromium smoke. After adding the final failed-visual-evidence guard, the full
backend suite passed again with **410 tests**. The final PNG was inspected: Mill Loft title, selected site node,
return-travel button and arrival log agree with read-only backend state. No full
combat/canvas-picking or Priority 3 journey certification is claimed. Hosted CI
still requires a push. The sandbox could not launch the configured uv interpreter;
the approved external run used the existing environment and disposable QA data.
