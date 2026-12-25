# Actual grounded botanical navigation and native asset bindings

Actual implementer and visual reviewer: coordinator `/root`. The mechanics
contracts and grounded graph were authored by BM25a and reviewed separately by
the coordinator. This step continues exact-green native hooks
`1198483673ffd64a97b2788c2d9ff040c4f904ac`
([Verify](https://github.com/s-lund/tactical-engine/actions/runs/37129219488))
with the unchanged accepted graph from
`c2db0156fc4ff9b2327b273ea5f71341bce30d38`
([Verify attempt2](https://github.com/s-lund/tactical-engine/actions/runs/37126998340/attempts/2)).
The final consumer publication and combined integration have separate checks.

## Actual consumers

The real Game now uses the source-owned grounded graph for selected reachability,
ordinary and optional movement, retained route validation, cancellation, movement
costs and native enemy chase. Current full footprints, supports, authored links,
occupancy, Difficult Terrain, speed and movement budget are read again before a
beat commits. An interrupted route stops at its last legal retained point; it
does not silently choose another path. Forced displacement spends no movement
and cannot use the authored vertical climb links. Optional feature movement
spends its source-owned award while preserving ordinary movement.

Native Opportunity Attack boundaries use full-footprint/support distance and
each printed weapon reach, including the Tree's ten-foot reach. Existing seen
and concealment authority remains in use. This does not certify the separately
pending gallery sight-height rule or airborne visibility/contact semantics.

Source references: Movement pp13–16, Climbing pp178–179, Speed p188, Giant Spider
and Awakened Tree in [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf).
Authored supports, link geometry and accepted collision heights are engine
adaptations, not SRD creature size rules. See the reviewed
[navigation contract](BM29A_NAVIGATION_VERIFICATION.md) and [NOTICE](../../../NOTICE).

## Public native art

The existing reviewed natural Spider/Tree source packages are connected through
both rich asset indexes, the generated frontend asset table and ten exact public
copies: idle/attack/defend/hit sheets and one matching portrait per creature.
No raster artwork, source species catalog or fixed billboard geometry changed.
The existing downed rendering uses the agreed idle fallback and a downed label.
The native kinds remain backend-owned; no frontend gameplay calculations were
added. An initial actual preview exposed `Could not load undefined` because the
native public bindings were absent. Installing those bindings fixed the crash.

## Verification actually performed

Twelve new actual intent/settlement cases cover the ordinary fighter gallery
cost of five squares, Thief cost of three, no preview/RNG/resource spending,
unlisted shortcut refusal, current terrain/restraint/budget rejection, retained
last-free-prefix behavior, stale cancellation, optional source-owned Withdraw,
Large Spider full-footprint chase, Huge Tree reach crossing and forced movement.
The final focused suite passed **79 tests in8.12s**, including the existing graph,
native shared hooks and Fighter consumer cases. Earlier invalid diagnostic
fixture setup and action-name errors were corrected in the probes; engine
rules/checks were not weakened. Asset validation passed after synchronization.

The sole coordinator used one isolated maintained QA pair at3042/8042 and the
official Playwright MCP. All data were disposable and all initial placement,
held pose and downed states were explicitly diagnostic fixtures. The coordinator
read the actual PNGs for both native creatures at four camera yaws; held attack,
defend and hit poses; matching local Inspect portraits; existing downed fallback;
and1366×768,1920×1080 and3440×1440 layouts. Feet, footprint overlays, identity,
portraits and alpha edges showed no obvious errors. Inspected PNGs are retained
under the integration checkout's ignored `tmp/visual-checks/bm29-*.png`.

An actual revisioned API move queued the fighter's declared gallery route.
Reloading the ordinary visualizer resumed and settled its playback: position
(3,2), movement1/6, Action/Bonus Action still ready, no remaining playback. This
checks actual refresh/settlement, not an initial player tile-click journey.
Canvas pointer events exercised actual local Inspect hit testing; Inspect is
presentation and is not a fabricated backend intent. Services ended at their
bounded QA lifetime. A later optional probe used an incorrect relative endpoint;
it supplied no movement or acceptance evidence and did not change source.

The first final root run retained five QA-adapter failures (new cases reached an
old fighter-1 assumption), the stale generated fixture catalog and frontend
type failures (the native kinds were absent in this branch's UnitKind union).
The run otherwise had2,676 backend passes/three skips. The new fixture adapter
now explicitly verifies its actual native cases, the catalog is regenerated,
and the frontend union paints the already declared backend kinds. An initial
adapter probe guessed footprint_width; the actual Unit uses footprint_w/h and
the check was corrected. No game rule or maintained test was weakened.

Corrected self-contained root verification **passed**: 2,681 backend tests passed,
three skipped in 1,017.34s; all 914 images decoded; source, schema, freeze,
inventory and fixture checks passed, as did fresh Next types, strict TypeScript,
zero-warning lint and all eight frontend assertion suites. The retained log is
`tmp/botanical/navigation-consumers-root-verify-attempt2.log` in this checkout.
The reliability/native fixture suite separately passed 166 tests in 32.91s.
Own commit/push and exact-head hosted Verify remain pending. No older green
commit certifies these new consumer/public-binding changes.

## Remaining gates

Measured Fly/source clocks/falling, height-aware Web and spell contacts, gallery
sight, actual admitted botanical package/world operations, process restart and
the earned-player journey are separate unfinished consumers. These diagnostics
do not close G2, G3, G4 or BM33, and synthetic class levels/resources are not
earned progression. The four accepted BM24 decisions and retained BM23 source
data remain unchanged.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”)
by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD
5.2 is licensed under the Creative Commons Attribution 4.0 International License,
available at https://creativecommons.org/licenses/by/4.0/legalcode.
