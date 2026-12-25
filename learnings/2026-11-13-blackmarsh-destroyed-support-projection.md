# Settle destroyed support before deriving spatial projections

An actual cabinet-destruction regression exposed an ordering fault in the
authored-object damage consumer. It committed the retained object HP and then
requested a complete measured projection to read the object's Burning flag.
That projection checked every hero's current support. A hero still registered
on the newly destroyed cabinet correctly failed the live-support check before
the destruction callback could settle the fall.

The damage handler now copies HP and the Burning flag directly from the same
validated retained object record, then invokes the existing support-loss
consumer. The subsequent spatial reads see the completed fall. Geometry,
damage, fall settlement, source validation and movement budgets keep their
existing consumers.

Two older quiet-expiry diagnostics also opened a geometry owner without the
native elapsed transaction now required for retained timed sources. Their
speculative work is now enclosed in that actual transaction. The original
resource, support, HP, RNG and source-isolation assertions remain in place.

The three reproduced failures and all authored-object Burning and measured
object regressions passed together, 81 tests in 73.93 seconds. One intentional
corrupt Burning-record test emitted its existing Pydantic serialization warning.
The exact two changed source files matched their input hashes before and after
verification. Full combined-runtime verification and earned-player acceptance
remain open. GitHub Actions is waived by the user.

Rule context is **Breaking Objects** and **Falling** in
`rules/SRD_CC_v5.2.pdf`. The solid cabinet support is the accepted authored
geometry. Attribution is in [NOTICE](../NOTICE).
