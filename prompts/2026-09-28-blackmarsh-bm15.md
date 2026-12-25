# BM15 player integration prompts and decisions

28 September 2026. User: "does BM15 have graphics generation in it?" (answer: no;
role A only, art was BM14), then "start BM15".

Primary agent read the Blackmarsh plan, BM08/BM09/BM11/BM12/BM14 records, the v2
undercastle contracts and BM13 reconciliation, then asked the grill in chat
(`tactical_skills` not connected):

1. Withdraw only dismisses in guarded rooms → **step back one room** (approved).
2. Balance findings → **record only; fix only enemy-AI defects** (approved).
3. Browser driver → user asked how Playwright was used before. Answer: the
   official MCP is registered per client (Cursor via `.cursor/mcp.json`); Claude
   Code had none. BM15 used Python Playwright through a persistent driver and
   added a generated `.mcp.json`.
4. Publish → **commit, push and check CI** (approved).
5. Frozen player layer (found during implementation) → **recorded player-layer
   release** (approved).

Implementation order: register run-01 with bindings; composed presentation;
withdraw policy; HUD controls; freeze release check; QA `--seed-data`; journeys
against a copy of the retained BM08 data; fix D1–D9 as found, restarting QA or
hot-copying the frontend into the QA copy; second true restart with the fixes.

No images were generated. No subagents were used. Evidence and limits:
[BM15 record](../docs/adventures/blackmarsh/BM15_PLAYER_JOURNEYS.md).
