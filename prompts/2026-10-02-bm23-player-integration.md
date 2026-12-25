# BM23 player registration and earned journeys

Core user prompts: **“BM23 next”** and, after the lost BM15 temporary database
was identified, **“Replay the earned BM08 quartet.”** No publication was asked
for. Baseline `d8c9f22`; primary Codex (GPT-6), same-agent implementation,
browser operation, writing and continuity/review passes. No subagent was used.

Applied story-to-game and visualizer-playwright; text-authoring applied to the
one API refusal line. Read the campaign/root plans, frozen contracts/import
results and BM22 presentation. Register the unchanged accepted BM21 revision-2
candidate after undercastle@3; keep its raw file/catalog/manuscript/evaluations
immutable. Require exact package fingerprints for the companion. Preserve
existing upgrade/join, pending-decision and recovery ownership.

Verify focused API/persistence/migration/presentation tests, then root Verify
with isolated browser cases. Genuine BM15-engine seeded compatibility saves
prove migration ordering; they do not prove an earned victory. Start the normal
journey from retained `tmp/bm08-accepted-data`, replay the first undercastle to
earned L3, then complete four lower encounters, seven charts, both writings and
four normal L4 confirmations. Use actual light, slots, potions, salvage, shops,
rests, defensive decisions and retreat; change no encounter/stat/reward to win.

QA invocation:

```powershell
uv run --project engine-backend --locked --group qa python scripts/qa.py --serve --serve-seconds 14400 --frontend-port 3046 --backend-port 8046 --seed-data tmp/bm08-accepted-data
```

Use official Playwright MCP. Set `page.bm08Backend` to the owned backend, evaluate
`scripts/qa_bm23_journey.js` to install `page.bm23`, and install the async function
in `scripts/qa_bm23_combat.js` as `page.bm23.turn`. These tools operate buttons,
selects and canvas; state/health reads are GET-only. They are operator helpers,
not a deterministic acceptance script. Pick formations/Alert/Turn Undead/healing
and retreats explicitly; separately operate passive Skip/End Turn branches and
stop when the all-down concession is offered. Review every resulting projection.

Restart the actual owned backend twice on the same data, then normal Resume;
compare all durable public fields while allowing new transport headers. Load
the drained named save from town into a distinct branch. Preserve the successful
L4 primary; separately prove terminal Specter defeat/restoration and hall Accept
defeat/confirmation. Load the BM08 Mill/Hollowbeck saves and return to the original
primary. Take and personally read screenshots at 1366×768, 1920×1080 and 3440×1440
and all four actual combat yaws. Investigate internal-token tool refusal through
the existing Acting hero selector, then review and inspect the corrected line.

Final verification:

```powershell
uv run --project engine-backend --locked --group qa python scripts/verify.py --browser
```

Result: 1,827 backend tests passed, three skipped, 894 images decoded, all eight
browser cases passed. Final implementation checks preceded documentation-only
closeout; helpers additionally received syntax/readback checks. Preserve final
earned data before stopping owned services. Update both roadmaps and retain X2,
C5 and I1/I3 boundaries; name BM24 as next. No commit, push or hosted result.

[Journey record](../docs/adventures/blackmarsh/BM23_PLAYER_JOURNEYS.md).

Publication follow-up, 2 October: **“commit, push and ci, please.”** Commit the
reviewed BM23 work, push normally, inspect Verify for that exact pushed commit,
fix any failures and report its commit, run URL and outcome in the handoff.
