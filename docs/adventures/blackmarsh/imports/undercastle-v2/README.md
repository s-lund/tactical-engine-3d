# BM13 correction-and-retest evidence, revision 2

This independent five-run set was explicitly authorized on 27 September 2026.
The original failed set remains at [../undercastle](../undercastle/RESULTS.md).
No original candidate, source freeze, contract freeze or procedure was edited.

The new [source contract](../../UNDERCASTLE_CONTRACTS_V2.md),
[procedure](../../IMPORT_PROCEDURE_UNDERCASTLE_V2.md) and
[integration plan](../../BM13_REVISION_2.md) record scope. The packet contains
ten files. Sources, oracle, schema, validation/runtime and evaluator drivers were
sealed before launch. The oracle and implementation are excluded from generators.

Each run retains its exact instruction, launch request, model/settings limits,
candidate/report hashes, raw YAML, validation result, indexed worksheet, runtime
outcomes and negative probes. Each fresh generation sees only its packet and its
own output directory. The agents share a filesystem; this is scoped access, not
OS isolation, and no claim of different-model diversity is made.

Before freezing, 72 targeted backend tests passed, including unchanged v2
regressions. The revised 70-check evaluation harness was exercised on a separate
hand-authored development adapter: 69 initially passed; the restart comparison
used JSON list order for sets, was corrected to typed state equality, and that
check passed. These are development results, not raw-import acceptance.

Generation and evaluation status is recorded in [RESULTS.md](RESULTS.md). The five-run
gate remains all-five, with no replacement candidates or mixed-version passes.
BM14 art, BM15 registration and normal-player journeys remain outside this cycle.
