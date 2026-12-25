# Reliability next slice

User: “please look at the plan.md — What should be developed next?”

Accepted proposal (“Go for it”): finish damaged-save handling, prove saved-party continuity across both adventures, and cover unproven routes before Initiative.

Implementation brief: preserve damaged files while listing healthy saves; use disposable QA services and normal UI actions for creator, party, combat, loot, equipment, checkpoints and adventure transfer; compare read-only durable resources; fix reproduced faults with focused regressions; keep R3 open for the untested matrix.

Driver: official Playwright MCP; `scripts/qa.py --serve` on 3031/8031; bounded rounds via `scripts/qa_reliability_combat.js`. Gameplay outcomes were not forced. A previously recorded checkpoint was restored verbatim into disposable storage to replay the Hollowbeck settlement defect after the fix; this creates a normal party branch on load. Test fixtures are separate from full-route claims.
