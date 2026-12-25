# Blackmarsh BM24 — reconciliation and next progression plan

User request, 2 October 2026: **“please work on bm24”**, after asking whether the
whole campaign's player levels and story were already planned. Baseline:
`b778f1a34c0ca0c9ad9e8fbf5fca601e60549278`.

Working brief: read the campaign/root plans, current capabilities, BM16–BM23
evidence, affected code and learnings, the source ledger and pinned SRD. Reconcile
the exact published commits with hosted Verify. Carry the Life Drain finding
forward without retuning frozen content. Identify a source-grounded next district
and decompose C5's first higher-level increment before dependent registration.
Keep source coverage, authoring, backend checks and normal-player evidence distinct.

Applied [story-to-game skill](../.agents/skills/story-to-game/SKILL.md) and its
settings/planning/acceptance references. Roles A/B/C are responsibilities;
no subagents, image generations or player-facing writing were commissioned.

`tactical_skills` is absent from the session catalog. Four direct Grill questions:

1. Which next district: botanical dwellings 0814 (recommended), Darkheart 0918,
   or further undercastle?
2. Level-five roster: the existing Champion/Draconic/Life/Thief quartet
   (recommended), or all ten accepted classes?
3. XP pacing: next full route earns level five (recommended), or progression
   spread across districts?
4. Wider story: connected optional arcs with planned level ranges (recommended),
   or one main storyline with a defined ending?

After asking where to answer, the user received the four recommendations again
in chat and replied **“all 4: yes”**. Recorded all four as accepted, finalized
[BM24](../docs/adventures/blackmarsh/BM24_RECONCILIATION.md), selected BM25's
botanical/C5 contracts as the next task, and added a source-grounded optional-arc
outline. Later level bands are provisional authoring targets, not source levels,
accepted balance or a final campaign cap. Roles/review remain same-agent.

Evidence commands: `gh run list --workflow Verify` plus exact-commit lookup and
selected failed-run logs; code/source reads; fresh `pypdf` extraction of
`rules/SRD_CC_v5.2.pdf` through the existing locked uv environment. The extract is
local `tmp/bm24-srd.txt`. Documentation checks use local link existence, source
line anchors and `git diff --check`: 290 local links and their source-line anchors
passed; the new documents have no trailing whitespace. Historical BM23 tests
are cited as historical results; no new game tests or player journeys are claimed.

No push is authorized by this BM24 request. Hosted results certify their named
earlier commits; the completed BM24 plan remains local. Next: BM25's reviewed
botanical district and quartet level-five contracts, before gameplay implementation.
