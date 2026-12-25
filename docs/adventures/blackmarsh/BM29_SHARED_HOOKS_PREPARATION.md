# BM29 shared combat hooks

Coordinator-owned backend integration preparation, 3 October 2026. The
independently green World3a, Arena b51a12c, six-operation8208985, Aid46554f3 and
creature ca9e2c6 sources are explicit preparation dependencies. This branch
starts from released integration eb4e84e and carries their unchanged reviewed
files. It is not a player-registered botanical package.

The ordinary DistrictSession encounter transaction now dispatches a real
candidate-v6 encounter to its exact builder. Game reset clears retained
botanical context; declared walls enter actual occupancy and movement layers.
Shared weapon confirmation, targeting and AI checks receive retained geometry
and use the approved complete-footprint/support-height distance and actual
weapon reach. Exact block lookups include v6 with the old fallback retained.
Actual individual-turn start calls the printed Spider recharge once. Existing
typed weapon damage owns Bite's Poison rider, including doubled critical dice;
there is no second poison save or HP event.

Meaningful own checks passed83 cases in2.93s: three real accept/travel/start
transactions, current height/range refusal before spend/RNG, full-footprint
Bite/Slam and native damage, current reset/walls, real turn-start recharge and
all38 Arena/geometry plus32 creature checks. The first three transaction tests
changed a defensive state copy instead of using the real entry controls;
that fixture mistake was corrected to actual accept/travel/start. No runtime
implementation or check was weakened to hide it.

Source: Awakened Tree p257, Giant Spider pp350–351, Limited Usage/Recharge p254,
Creature Size/Space p16, rules/SRD_CC_v5.2.pdf; root NOTICE. G1's original
measured distance is authored engine geometry. No pending sight-point decision
is inferred.

Independent reviewer `/root/bm25q` accepted the actual eight-file scope, read
its consumers, copied all 1,571 frozen source files and passed 89 independent
checks in 5.32s. All copied/source hashes remained unchanged. Review artifact
`tmp/bm25q/native-review-v1/source-review.json` has raw SHA256
`7df908bdab03a8e38df1b97e2edb534b6590a05f09cf7d2b90acb843305b431f`.
The actual full root command
`uv run --project engine-backend --locked --group qa python scripts/verify.py`
passed: 2,627 tests, three skips, 747.47s, maintained schema/freeze/text checks,
894 decoded images, TypeScript, zero-warning lint and frontend assertions.
Log `tmp/botanical/shared-hooks-root-verify.log` has raw SHA256
`e79df00a811f2af2afe1fde9c390fd6f1b2b70c6a7ea61f1d009955433f6bb3e`.
Exact-commit hosted publication remains required before integration.

Shared grounded navigation, retained physical link costs/playback, Web action
and same-ID contact/aftermath, final measured sight/areas/Fly, installed creature
assets and personally inspected maps are separate work. Existing generic path
planning is not claimed to implement the authored gallery links. No G2/G3/G4/G5,
runtime-route, persistence, visual or earned-quartet acceptance is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
