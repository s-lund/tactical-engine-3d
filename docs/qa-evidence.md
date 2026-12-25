# Computer-use evidence workflow

Use the repository's visualizer-playwright skill and **official Playwright MCP**
for manual acceptance. Start `scripts/qa.py --serve` using the root README command;
use only its printed disposable URLs. One browser/map operator at a time. Probe
both URLs with five-second HTTP timeouts, and verify ownership through the harness.
A cold compiler timeout is not permission to start another server: inspect the
owned log and retry the probe once compilation completes.

1. Define a named case, fixture/seed (or why randomness is irrelevant), expected
   result, viewport, yaw and zoom (or why the combat camera is inapplicable).
2. Navigate with official Playwright MCP, take an accessibility snapshot, and
   click semantic controls from that snapshot. Record attempted steps and their
   actual outcomes. API fixture setup is allowed, but label it as setup.
3. Read `/game/state` before/after without mutating it to compare HP/resources,
   location, targets or other case assertions with the visible outcome. Preserve
   the relevant browser request/response and console errors.
4. Take a PNG under the existing overwrite/pruned `tmp/visual-checks/` directory.
   **Read that PNG** and record concrete observations. Fix obvious presentation
   defects and repeat. A semantic snapshot alone cannot certify WebGL sprites.
5. Record the four evidence categories independently using
   `qa_report.record_evidence`: `hud_interaction`, `visual_inspection`,
   `canvas_visual`, and `pointer_hit_testing`. Each needs pass/fail/blocked plus
   concrete notes. Exploration can pass its HUD/still checks while canvas and
   pointer checks remain blocked because there is no combat canvas in the case.
   API actions cannot pass UI evidence. Accessible targeting does not pass mouse
   picking. A screenshot proves appearance only after explicit inspection; it
   never proves pointer coordinates hit a tile.
6. Finish the versioned report with `finish_report`; overall case status applies
   only to its declared assertions. Preserve useful regressions/findings in tests
   and `learnings/`, not endless PNG archives. Close the browser and create the
   printed stop file for owned-service cleanup.

For reproducible operator reports, import `new_report`, `record_evidence`, and
`finish_report` from `scripts/qa_report.py`. `new_report(ROOT, OUTPUT, port,
case="mcp-evidence")` creates a separate overwrite namespace from the automated
smoke. Set its expected/actual values, steps, requests/responses and screenshot
path from the actual tool outputs. Pass `driver="playwright_mcp"`; visual pass
also requires `inspected=True` and an existing PNG. The helper does not perform
the inspection or UI actions on the operator's behalf.

Fallback order remains the visualizer skill's: official MCP → tactical_skills
`run_playwright_test` → bounded repository scripts. Identify the actual driver in
the report; never label a fallback run as official MCP. The automated CI smoke
uses Playwright Python, certifies its HUD journey, and leaves visual/canvas/pointer
categories blocked until an operator supplies the corresponding evidence.
