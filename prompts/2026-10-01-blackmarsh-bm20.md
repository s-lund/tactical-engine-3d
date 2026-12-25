# Blackmarsh BM20 — level-two consumers and candidate contract v5

## Request

"BM20 next / when you are done, test, commit, push and ci." Scope: the BM20 row
in docs/adventures/blackmarsh/PLAN.md and BM16_RECONCILIATION.md, with the
requirements in UNDERCASTLE_L2_CONTRACTS.md and ENGINE_GAPS.md (BM19 rows).

## Approach

1. Read the BM20 scope, the level-two contracts, the BM19 engine gaps, the
   frozen v2–v4 contracts, composition, the district runtime, the monster
   registry and the persistence code; extracted SRD 5.2 Specter, Wight, Poisoned
   Darts, Hit Point Maximum of 0, Temporary Hit Points and Long Rest from
   `rules/SRD_CC_v5.2.pdf`.
2. Grill in chat (`tactical_skills` failed to connect). The user chose the
   recommended option each time: a recorded BM20 release plus contract v5;
   Life Drain lowers the maximum by the full damage taken (after resistance,
   including Temporary HP, uncapped); melee-drain AI for the Wight and Specter;
   backend-only drain visibility until BM22.
3. Contract v5 (models, projection-based validator, composition checks, schema,
   CLI, format document), then the runtime consumers, then the creatures and
   drain, then record schema 4. A hand-authored development fixture (emitter
   script) proves every element; tests cover contract negatives, every paper
   route, exact traits with real seeded fights, persistence and the chain.

Author and reviewer: Claude (Opus 5.5), same agent; no independent review
claimed. No subagents, images or art. Record:
[BM20](../docs/adventures/blackmarsh/BM20_CONSUMERS.md).

## Verification

`tests/test_bm20_contract.py`, `test_bm20_routes.py`, `test_bm20_creatures.py`,
`test_bm20_persistence.py`; root Verify (`uv run --project engine-backend
--locked --group qa python scripts/verify.py`, log `tmp/bm20-verify.log`); the
exact-commit hosted Verify run is reported in the publication handoff.
