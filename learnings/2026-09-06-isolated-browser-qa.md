# Isolated browser QA and smoke

## Ownership and lifecycle

`scripts/qa.py` reserves a frontend/backend port pair (3031/8031 by default),
refuses the live defaults and occupied ports, and holds an exclusively created
operator lease. Frontend source/public assets and ENGINE_DATA_DIR are disposable.
Only installed node_modules is linked. A QA-only ASGI wrapper permits the
dedicated frontend origin; production main:app and its CORS policy are unchanged.

Both services advertise a per-run ownership token. HTTP probes have a five-second
timeout and a bounded readiness deadline. A mismatch fails before browser work.
The automated browser blocks requests to other localhost ports. Cleanup acts
only on process handles/PIDs created by this run, removes the dependency link
without traversing it, and deletes the temporary copy/data/lease. No port-based
process killing or live-service restart is used.

Manual `--serve` mode prints URLs, PIDs, and a stop-file path, with a default
15-minute maximum. Creating the stop file provides graceful shutdown even from
tools whose interrupt force-kills the process. A forced external kill can leave
scratch/lease files; the harness refuses takeover rather than guessing ownership.

## Findings

The first source copy beneath node_modules passed non-browser typegen but failed
webpack alias resolution for @/components and @/lib. Browser source now resides
in `tmp/tactical-qa-*`, with only the dependency directory linked. No application
alias or rendering behavior needed changing. Public files are copied so QA does
not mutate live static assets.

An initial tool interrupt killed the process tree without executing Python's
finally blocks. The bounded serve lifetime and explicit stop-file signal avoid
that during normal manual QA. The subsequent manual and automated runs both
confirmed that ports, data/copy directories, and the lease disappear on exit.

## Verification

The full command passed:

```sh
uv run --project engine-backend --group qa --locked python scripts/verify.py --browser
```

343 backend tests passed, including seven new port/ownership guards. Asset
validation, fresh route types, uncached TypeScript, zero-warning lint, all three
frontend assertion suites, and the browser smoke passed.

Official Playwright MCP opened the dedicated Mill demo, clicked Continue and
Climb up to the Mill Loft. The inspected `qa-3031-mcp.png` shows the empty loft
still, readable HUD, party portraits, site-map highlight, and return action.
A read-only backend GET confirmed explore / Mill Loft. The independent automated
smoke repeats the same semantic actions at 1400x900 and checks the location plus
browser errors. Its `qa-3031-smoke.png` was also read and inspected. Browser
console/page errors were empty. This travel path requires no dice rolls.

Artifacts overwrite `tmp/visual-checks/qa-3031-*`: screenshot, service logs,
pass/fail report, steps, relevant requests/responses, backend snapshots, and
revision/diff context. QA pins Playwright 1.62.0 in an optional dependency group.
CI installs Chromium with OS dependencies and uploads evidence for seven days.
The hosted Linux workflow has not run; local evidence is from Windows.

These checks certify isolated service lifecycle and the short exploration smoke.
Seeded map fixtures, explicit texture/playback readiness, combat/canvas picking,
saved-character journeys, and comprehensive failure-case reports remain their
own roadmap items. Unrelated concurrent gameplay/art edits remain uncommitted.
