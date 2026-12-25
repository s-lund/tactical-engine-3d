# Reserve combat sight cost

An earned attempt to walk six squares with Dawn reached the application's request timeout. The backend trace spent much of the walk inside the complete Program fingerprint, called from Fog Cloud sight queries for each observer and target at each forecast step.

The Reserve supplies authored geometry for its combat map. Its actual Native combat frame has no measured-room Source. The Fog observation now uses that exact combat frame for one synchronous visibility calculation. Full Program proofs guard the observation's boundaries. Storage, combat frame, grid, roster, round and RNG checks guard each reuse of the actual Fog query. The historical reader continues to build rays from its existing source registry.

The earned Reserve arrival at revision 1093 supplied the read-only input. Normal backend encounter and initiative actions recreated revision 1097 with Dawn at `(11, 18)`. The two guarded runs of the six-square discovery path took 25.375 and 24.828 seconds, with 28 full Program checks each. The fresh scalar run took 103.438 seconds and 280 checks. All three returned the same path and kept Dawn's starting position, the elapsed clock, and the RNG state. These timings cover the discovery path inside the backend. Ordinary move transport and playback have separate acceptance evidence.

Seven focused tests exercise parity, a real typed Fog ray and stale combat input rejection. Root static verification passed with `scripts/verify.py --without-backend`.

Fog Cloud p133 and Vision and Light p11, [SRD 5.2](../rules/SRD_CC_v5.2.pdf). See [NOTICE](../NOTICE).
