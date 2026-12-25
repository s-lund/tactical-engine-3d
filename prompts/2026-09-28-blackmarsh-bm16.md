# Blackmarsh BM16 — reconciliation and next increment

## Request

"Start BM16 (reconcile and select the next increment) per
docs/adventures/blackmarsh/PLAN.md and the BM09 pattern. BM15 was published as
4bcc54f; hosted Verify run 36466252057 passed on attempt 2 … Read
BM15_PLAYER_JOURNEYS.md first. Ask me the grill questions before planning the next
increment, including the statue-trap finding."

## Approach

1. Read the BM15 record first, then the campaign plan, BM09 record and prompt,
   engine gaps, contract v2, the BM15 learning and prompt, source coverage and
   root C5.
2. Check hosted results with `gh run list` / `gh run view --attempt 1 --log-failed`.
   Confirm the statue's one-sided actions in run-01's `candidate.yaml`, the BM11
   package-upgrade refusal (`PackagePin`), the absence of exploration healing and
   the simplified Specter sheet.
3. Ask the grill in chat (`tactical_skills` failed to connect): statue response,
   next increment, import bar, exploration healing. The user chose the
   recommended option for all four.
4. Write the record, decompose BM17–BM24, record the BM19 grill and provisional
   image needs, apply two skill corrections backed by demonstrated failures, and
   update both plans.

Outputs: [BM16 record](../docs/adventures/blackmarsh/BM16_RECONCILIATION.md), updated
campaign/root plans, `story-to-game` SKILL.md and settings.md. Author and reviewer:
Claude (Opus 5.5), same agent; no independent review claimed. No images and no
subagents.

## Verification

Documentation only: `git diff --check`, local link check of changed files, agent
adapter drift (`scripts/sync_agent_config.py --check`) and the source coverage
render check. Before publication the user asked for root Verify
(`uv run --project engine-backend --locked --group qa python scripts/verify.py`,
without `--browser`; log `tmp/bm16-verify.log`). It passed: 1,653 backend tests,
3 skipped, 864/864 image decodes, and all freeze/source/text/asset/adapter/frontend
checks. Hosted Verify runs the browser cases.
