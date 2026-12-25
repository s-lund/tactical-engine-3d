# Known-enemy flight discovery short-circuit

From exact base 1d7bd5d13a919d78dd15627b760430a09258dd5c, address the real
Herbarium flight stack: `_flight_discovery_route` repeats full `_visibility`
for each waypoint although both living trees are visible at origin. Preserve
its exact initial visibility read and original `controller == 'ai' and not dead`
discovery predicate. If every matching identity is already known, return the
identical validated route. Any unseen living identity retains the original
waypoint loop, truncation, log and finally restoration. Do not change geometry,
movement/Reaction costs, support wrappers, visibility or ownership guards.

Verify actual paid Fly route preservation; unseen discovery/never-seen behavior;
zero-HP not-dead, dead identity and original visibility errors. Run existing
flight consumers and paid support/geometry guards. Compare exact old/new full
movement projection, settlement, Unit resources, ledger, UUIDs and RNG in an
isolated diagnostic fixture. No live preview/browser. Commit/push the exact
scope, then inspect GitHub Actions Verify for that exact revision; Actions was
restored by the user on 22 November 2026. Root reviews/integrates separately.
