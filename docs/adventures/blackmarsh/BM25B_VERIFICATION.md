# BM25b — design verification and handoff

Date: 2 October 2026. Worker: Codex `/root/bm25b`, inherited session model;
no extra model or nested worker was dispatched. The same worker performed the
source read, design writing and a separate paper continuity/editing pass.
The coordinating Codex agent is the separate reviewer before G1/publication;
its disposition is recorded below when received. This task authors internal
design and scene briefs, not final playable text or catalog approvals.

## Scope and ownership

Read [execution prompt](../../../prompts/2026-10-02-blackmarsh-parallel-execution.md),
[parallel plan](PARALLEL_PLAN.md), [campaign plan](PLAN.md),
[BM24 decisions](BM24_RECONCILIATION.md), [root roadmap](../../../PLAN.md),
[source review](SOURCE_REVIEW.md), [coverage](SOURCE_COVERAGE.md), literal 0814,
source intake/hash records, original standalone region/town maps, pinned SRD
entries, relevant current candidate/resolver/arena/resource consumers,
[reward policy](../../equipment-rewards.md), story-to-game/settings/planning/
acceptance rules and text-authoring skill/rules/guide/scope.

Assigned checkout:
`C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/bm25b`.
Branch `codex/blackmarsh-bm25b`; accepted-base candidate
`810f991f981831af879e77e3f38ea51b57c7561c`. The coordinator verifies the planning
commit's hosted result before releasing worker outputs. Each shell command
explicitly used the assigned checkout. No root checkout file, runtime code,
catalog/oracle, asset manifest, image commission or visualizer was changed.

Write allowlist: [design](BOTANICAL_DESIGN.md), this record,
[task prompt](../../../prompts/2026-10-02-blackmarsh-bm25b.md), optional task
learning and ignored `tmp/bm25b/`. BM25c/d contracts/manuscript/catalog/oracle
remain dependency-bound work, not implicitly released by this design.

## Source, rules and paper review

- Literal 0814 contains only abandoned research homes, sunk stone/dry paths,
  worn sections, later creatures and reports of strange plants/unfinished
  experiments. Older booklet p.12 agrees. Named rooms/actors/encounters,
  measurements, procedures, commission/rewards and the annex are additions.
- Rendered original standalone regional/town PDFs with `pdftoppm`; personally
  read both PNGs. Region: 0814 southwest of 0913 in the marsh, five-mile hexes.
  Town: forty-foot hexes. No interior/tactical coordinates were inferred.
- Freshly extracted the pinned `rules/SRD_CC_v5.2.pdf` through `pypdf` into
  ignored scratch: 361 pages, 1,398,808 extracted characters. Read exact
  Awakened Plants/Awakened Tree p.257, Giant Spider pp.350–351, Creature Size
  and Space, Climbing/Jumping/Long Jump/Falling, Thief Second-Story Work,
  Experience Points, encounter difficulty and relevant rest/resource boundaries.
- Audited both rich asset indexes: 447 entries and equal mappings. Existing
  tree sheets are scenery; no actual Giant Spider/Awakened Tree combat set or
  botanical scenes/maps are indexed. Ilvaren/gate/town/quartet assets can be
  reused. No speculative commissions occurred.
- Paper graph has reliable bidirectional return/detour paths; broken-span
  responses exist at both ends. Reliable records/key/manual controls are not
  hidden behind one-shot Perception, missing class/tool or random success.
  Insufficient jumping distance refuses; five-foot permitted jumps have no
  invented extra check. Optional quiet failure alerts the existing spiders;
  capacity/selection/stale/cancellation refusals do not partially spend.
- Recomputed core awards: 2,200 scene XP + 12,800 authored objective XP =
  15,000. Four BM23 heroes receive 3,750 each: 2,775 → 6,525, above the 6,500
  threshold. Partial survey maximum 12,600; example partial route 6,000.
  Mutually exclusive methods/settlements share claims. Annex 900 XP is
  outside the guaranteed floor and never replays dead/resolved core actors.
- Reviewed full peaceful, full combat, partial/refusal/abandonment, temporary
  withdrawal, optional failure, depleted tools/light/resources and defeat/
  recovery paths. Combat XP budgets are arithmetic only; printed reach,
  defenses, Restrained/Poison pressure and actual deaths remain to be tested.

## Actual local checks

The task's ignored check script audits its three deliverables' local links,
heading/line anchors, trailing whitespace, exact source hash consistency,
root/public manifest equality, reward arithmetic/partial caps, and required
accepted-decision/rules-notice strings. Final check result: **passed, 28 local links, four heading/line anchors, no trailing whitespace**, three original-source hashes matching intake, both 447-entry indexes equal, all stated reward/partial/route arithmetic checks passing, and required accepted-decision/NOTICE strings present. `git diff --check` passed. Allowlist review found only the three reserved documentation/prompt files. Source byte hashes are checked against intake; historical
coverage/extracts/freezes are not rewritten to clear validation.

Documentation-only scope requires these diff/link/paper checks; no new game
tests, root implementation verification or battle-map screenshots are claimed.
The required hosted Verify still runs for the exact pushed task commit.

## Separate review and publication

Separate coordinator source/PDF/rules/route/XP review accepted the design, conditional on four fixes completed before publication: explicit residence remains for the outdoor-plot observations; temporary out-and-back hero scouting with one persistent party location; explicit existing spike purchase and missing Rope supply consumer; accidental Cyrillic character corrected. The reviewer retains G1 geometry, supply ownership/action durations, actual L5-confirmation annex admission and unknown-source web-contact mapping as next-contract work. This approves BM25b design only, not G1 or runtime.
Publication: worker will commit only the allowlist, push its branch, identify
Verify for that exact SHA, inspect/fix any failures, and return final branch,
SHA, run URL/conclusion and checks. The coordinator records that evidence in
its execution ledger; planning CI or a different SHA does not certify this
task. Pending CI is not a completed handoff.

## Integration needs

Integrate only after separate review and green exact-commit Verify. BM25c must
release G1 IDs/operations/geometry/briefs; BM25d supplies final reviewed copy
and frozen inputs/withheld expectations. BM26b/BM29a/b must implement actual
admission, creatures, footprint/Web/climb and route/resource/state consumers.
BM31a/b own art and sole-worker binding/inspection; BM30b/BM32b own real route,
persistence/earned-L5/annex/loss/legacy acceptance. This design closes none of
those runtime/import/visual/player gates and does not change legacy Life Drain.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
