# Known enemies cannot trigger new flight discovery

The earned Herbarium Reserve Fly request exceeded 120 seconds. Three browser
backend samples showed C5's discovery loop invoking full battle visibility at
every flight waypoint. Both living trees were already visible at the origin.
SupportFlight delegates into this loop when its actual scene owner is absent;
its separate guarded support-body discovery path remains unchanged.

After the unchanged initial `_visibility`, return the identical route when all
current `controller == 'ai' and not dead` identities are already known. This is
exactly the original later-discovery filter: zero HP is deliberately not added
as a filter. If any matching identity is unknown, the existing loop still
probes every waypoint, stops at first new living AI, logs and restores the
original position/movement mode/altitude even on failure. Geometry legality,
route acquisition, movement costs, OA events, support kernels and outgoing
projection retain their original owners. No visibility cache is introduced.
Vision/Light and Fly, `rules/SRD_CC_v5.2.pdf`; see NOTICE. No new rule or source
geometry adaptation is added.

Local evidence against base 1d7bd5d13a919d78dd15627b760430a09258dd5c:

- 37 focused tests passed in 54.82s: 9 new discovery cases, complete existing flight
 consumers and 2 actual paid support/body/ceiling/diagonal guards. Receipt:
 `coordinator/flight-known-discovery-22nov-v1/{pytest.log,junit.xml}`.
- Actual initial sight test uses a paid selected Fly source and genuine legal
 route, and checks unchanged units/resources/ledger/RNG. Controlled unseen
 tests cover later discovery, never-seen, dead-vs-zero HP identity and initial/
 waypoint error propagation/restoration.
- Private matched two-edge measured discovery stage: visibility calls 3 to 1,
 elapsed 0.0214203s→0.0067287s. Actual movement plus settlement 1.6044284s→1.5055338s.
 Exact complete projected and settled JSON, all Units/resources, movement
 ledgers, runtime UUIDs and RNG matched the exact original function at 1d7bd5d.
 Fixture Initiative order is explicitly diagnostic; full action projection
 uses real rolled count/roll metadata. This is not earned/browser performance
 acceptance. Receipt: `coordinator/flight-known-discovery-parity-22nov-v2`.

No live preview, replay input or browser was used. Root must integrate, verify
the combined tree and rerun the actual earned flight. Hosted Verify for the
published revision is reported in the handoff; Actions was restored on 22 November.

The coordinator's combined visibility and flight run passed 108 cases across
four test modules. The development receipt matched 126 LF-normalized text
files, eight raw binaries and all 15 historical freeze-release entries.
