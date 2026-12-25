# Prompt log: shared potion browser case flake

The root Verify step "Shared potion browser regression" (`scripts/qa.py --case
reliability-supplies`) failed on hosted run 36466252057 attempt 1 (commit 4bcc54f)
with `Timeout 30000ms exceeded while waiting for event "response"`. Attempt 2 passed,
and it passed locally twice. Read both earlier race learnings and the case, get the
failed attempt's log, find which wait is racy or slow on hosted runners, and fix it by
waiting on applied backend state rather than a single response event, without
weakening the assertions. Run the case several times plus root
`verify.py --browser`, write a learning, and follow AGENTS.md.
