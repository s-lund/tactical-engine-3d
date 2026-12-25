# Part 1 → Part 2 parser

Left of the IR is generative. This file is the agent procedure. CI keeps golden YAML + `validate_structure` — not five live model calls.

## Fixture references

| Fixture | Part 1 | Runtime YAML (verify source/golden version) |
| --- | --- | --- |
| 001 | `story/fixture-drowned-mill.md` | `engine-backend/adventure/fixtures/drowned_mill.yaml` |
| 002 | `story/fixture-hollowbeck.md` | `engine-backend/adventure/fixtures/hollowbeck.yaml` |

Extract Part 1 with `scripts/extract_part.py`. Do not read Part 2 while producing a candidate (except after the candidate exists, for the diff).

The runtime YAML may include accepted later adaptations (equipment rewards,
interactions, lighting) absent from original source/goldens. Freeze the evaluated
source, golden and versions before generation. Compare source-only ingestion to
its source-matched expectations, then apply documented integration adaptations
as a separate step. Do not infer that the current runtime file is an unchanged
source golden, silently update a golden to match a candidate, or hide mechanical
differences as narrative fill.

## Ordinary source and traceability

`extract_part.py` is for fixture headings; ordinary Markdown/GM documents do not
need artificial Part 1/2 sections. For PDF input, retain page anchors and inspect
tables/keyed maps/scans alongside extracted prose. Classify unresolved extraction
separately from interpretation or runtime gaps.

Before producing candidates, record independent expected locations/connections,
actors/items, clues/gates, costs, encounters, endings and source anchors. If no
golden exists, review these source-derived expectations first and use them as the
oracle; candidate self-equality or agreement among candidates is not correctness.
The structural diff helper needs two YAML files; it does not evaluate a prose
coverage ledger automatically. Record manual or additional semantic checks
explicitly. Track source → candidate IR IDs → corrections → integrated package
versions, with omissions, ambiguity, inferred prose and adaptations separated.

## Structural diff (ignore narrative fill)

Compared recursively: all mechanics and unknown fields, including graph edges,
prerequisites, clue/gate thresholds, encounter references/counts, costs, effects,
rewards, victory conditions and outcomes. Differences report exact paths.

Ignored only when string/null: `description_seed`, `description`, `hook`, `text`,
`note`, `intent`, `line`, `visibility_note`, `epilogue`, `difficulty_note`.
Nested objects under those keys still compare. Names are conservatively compared:
runtime code currently consumes some names, so they are not safe to ignore globally.
Known top-level ID declaration tables may reorder; ordered effects/outcomes and
nested lists retain order and duplicates. Scalars retain type (true is not 1).
Matching IDs or golden-self equality alone is not a passing import evaluation.

`scripts/structural_diff.py` exits 0 on pass. Fail on mill-bleed: Hollowbeck output must not contain “eleven crossings”.

## Five-run (agent, not CI)

When ingesting a new source or re-scoring a golden pair:

1. Produce IR YAML five independent times from source only (Part 1 for fixtures), without earlier candidates or golden answers as generation input. Retain all five candidates and generation inputs/model/settings/versions.
2. Each run: validate + structural diff vs the frozen source-matched golden, or check against the independent source expectations when no golden exists. Record failures and exact paths/source anchors; a shared defect across five runs is still a failure.
3. All five must pass. One fail = ingest is not ready; do not replace the hand-fed YAML the runtime uses.

Keep rejected candidates and corrections in the evidence record. After changing
the ingestion procedure, retain a new five-run set; do not relabel corrected copies
of one output as independent imports. Agent generation stays outside deterministic
CI. A separately authored playable package must be labelled as such and cannot
close I1–I4's source-only import acceptance. Full routes are also required under
[acceptance.md](acceptance.md).

## Fail loud

- Unresolvable `srd_ref` → stop, report the name, do not substitute.
- Missing required node type the source needs → extend schema, do not silently drop.
