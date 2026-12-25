# Blackmarsh BM09 — reconciliation and next district

## Request

"finish BM09?" If any part needs image creation, state that clearly at the end
so that an image-capable model can take that work.

## Approach

1. Read the campaign plan, BM01–BM08 records, root PLAN.md, the post-BM08 prompts
   and learnings, the story-to-game skill and the source's candidate locales.
2. Check the claims against the tree at `bbde172`. Use `gh run list` for hosted
   results of the two post-BM08 commits. Verify the current code limits
   (`adventure/campaign.py` pins one package; the district runtime has no
   lock/trap consumer; `srd_ref.py` covers seven curated creatures, whose art is
   indexed).
3. Correct out-of-date CI statements. Apply only skill edits backed by a
   demonstrated failure.
4. Select the next district, record the rejected alternatives, and decompose it
   into BM10–BM16 with A/B/C roles, dependencies and acceptance. Record the grill
   questions that must be answered before BM10 writing begins.

Outputs: [BM09 record](../docs/adventures/blackmarsh/BM09_RECONCILIATION.md), updated
campaign and root plans, three skill corrections. Author and reviewer: Claude
(Opus 5.5), same agent; no independent review is claimed.

## Verification

Documentation only. Checked local links and whitespace (`git diff --check`), agent
adapter drift (`scripts/sync_agent_config.py`) and the source coverage render
check. No gameplay tests were rerun because no code changed.
