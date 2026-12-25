# R4 status and verification audit — 10 September 2026

Scope: reconcile current capability and contributor status, preserve evidence
boundaries, and verify the working tree. This audit does not add gameplay rules
or repeat R3's full manual adventure playthroughs.

## Reconciled status

- PLAN now identifies R3 as accepted for supported behavior and labels older
  open-matrix notes as historical. Subsequent E2–E7 checks are focused evidence,
  not fresh certification of every adventure route.
- Champion Initiative/post-critical movement, creator mastery training, optional
  decisions and areas are reflected in the level-four and Initiative ledgers.
  Mastery advancement/replacement, Alert and remaining class/spell access stay
  pending. Existing historical test counts remain attached to their increments.
- Capability prose is maintained in `scripts/capabilities.py`, then regenerated.
  It explicitly calls Use/Skip implemented and records Champion/creator mastery.
- The importer generator shares the four implemented passive/context entries
  with the human-readable inventory. Expertise, Scholar, Deft Explorer and Jack
  of All Trades no longer appear mechanically absent. Unspecified import
  contexts still block for review; disabled, cosmetic and unresolved requirements
  retain their existing gates. A regression checks that distinction.
- CLAUDE links the canonical, case-correct AGENTS filename.

## Evidence

Starting revision: `7eca7e980c9bed84c6c6059a1697026abe4d027f`.
GitHub API inspection on 10 September confirmed **completed / success** for
[Verify run 34444930977](https://github.com/s-lund/tactical-engine/actions/runs/34444930977).
This is the later successful revision after the failed `ceaa72e` run and
playback/QA cleanup corrections; it certifies only its named commit.

Current working-tree checks passed, with the browser retry recorded separately:

- Root non-browser checks: **813 backend tests passed, 3 skipped** (one POSIX
  socket case and two POSIX process-group cases on Windows), plus one dependency
  deprecation warning. TypeScript, zero-warning lint, frontend assertion suites,
  asset manifests/mappings, all 772 image decodes, fixtures, generated inventories
  and skill mirrors passed. Log: `tmp/r4-verify.log`.
- The initial `scripts/verify.py --browser` invocation could not load Playwright's
  native `_greenlet` dependency under the sandbox. Two browser cases failed on
  that permission error; the run was interrupted during the third. This initial
  command is not reported as an uninterrupted green run.
- All five browser commands were then rerun with elevated dependency access on
  disposable ports 3061/8061 and isolated saves: Mill exploration, movement and
  settlement, Initiative ties/refresh/resume, shared potion and carrying capacity.
  All passed, with zero recorded console errors. Log: `tmp/r4-browser-retry.log`;
  individual reports: `tmp/visual-checks/qa-3061-{smoke,move-and-settle,initiative-ties,reliability-supplies,reliability-capacity}.json`.
- Manually opened all five corresponding PNGs: readable exploration controls,
  visible movement overlays/figures, selected Initiative actor, unavailable
  depleted potion and capacity collection feedback. This inspection is recorded
  here separately from the automated reports' unexercised visual-inspection field.
- Reviewed the diff, passed `git diff --check`, and resolved local document links.

Runs used the bundled Python runtime, existing backend dependencies and an
isolated pytest directory. No gameplay or visualizer code changed in this audit.

At verification time these changes were uncommitted and unpushed. No hosted result
is claimed for this audit's changes. Full manual adventure journeys were not rerun; their accepted routes
and temporal limits remain in [the R3 matrix](r3-acceptance.md).

R4's reconciliation and local verification are complete for this audit.
Verification and status maintenance remain obligations for future changes.
