# Exercise native fixture branches through their current owners

The [hosted backend shard](https://github.com/s-lund/tactical-engine/actions/runs/45117754419/job/137504370295)
rejected five test setups before reaching their reward or trap assertions. All
five reproduced locally on `d8d6f4a` in 28.82 seconds.

The milestone setup replaced the speculative `Work.state` after native
ownership had captured the original state graph. Creating the durable
campaign at the start lets its usual accept and travel actions establish the
active quest. The three terminal statuses come from authored transitions in
the synthetic package. Each case exercises the real payout, resume and
duplicate-claim guard. The complete BM30a runtime module passed 31 cases on
the repaired setup.

The undercastle fixture installed a `ScriptedRng` in a native transaction
that requires `random.Random` and a matching speculative RNG state. The
actual search discovers the needle. Seed 316 selects two natural 1s for the
existing Thieves' Tools check through the retained random generator. The
engine processes the trap and applies the result only to Shade. Rules:
Poisoned Needle and Tool Proficiency, `rules/SRD_CC_v5.2.pdf`. See `NOTICE`.

The combined local check passed 34 cases in 68.46 seconds, including the
complete milestone consumer module and three actual needle routes.

## Native combat and measured-entry fixtures

Four Native scene cases failed on the starting revision. The rollback
snapshot used a Native Unit serializer on the measured cabinet projection.
Whole-roster model equality covers the cabinet and excluded Unit resources
alongside the original clock, RNG and SQLite checks. The measured-entry
resume now verifies that the saved graph is restored after only the two
factory calls made during creation.

The extra-debit fixture called the arena directly with a stale copy of the
authored-object Program owner. Normal combat dispatch rebinds that owner.
Both refusal probes now use real combat dispatch and inject their invalid
input at the Native boundary. The debit case verifies that formation moved
Initiative from round zero to one with zero elapsed rounds before supplying
an extra round. The replay case supplies a forged receipt after the real
action observation. Each checks its exact refusal and rollback.

Seven targeted local cases passed in 57.22 seconds, including the four
reported failures, the forged replay case, formation timing, and recovery
from a persisted precombat checkpoint. [Hosted shard 4 baseline](https://github.com/s-lund/tactical-engine/actions/runs/45117754419/job/137504370206)
