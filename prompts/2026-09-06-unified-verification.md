# Unified verification and CI

User accepted the next PLAN.md item: “go for it”, following the proposal to add
Priority 2's unified verification command and CI.

Provide a documented root command running backend pytest, frontend type/lint
checks, the existing assertion suites, and asset-manifest validation. Wire the
same command into CI. Keep generated frontend output and backend data disposable.
Fix failures found by the gate without changing gameplay or visual behavior.
Keep browser smoke explicitly pending its isolated harness, and record actual
local verification separately from unexecuted hosted CI.
