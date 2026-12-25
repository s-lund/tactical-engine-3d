# Sandbox settings and staged campaign builds

Read this when source is a setting/gazetteer, several related files, or the user
wants to build and improve the workflow in stages. Keep the ordinary adventure
path lightweight. A campaign source is not necessarily an executable adventure.

## Separate the artifacts

1. **Source evidence:** original files, versions/hashes, text/page/line anchors,
   maps, source statistics, rumors and statements of uncertainty. Preserve it.
2. **Reviewed adaptation:** source precedence and aliases; necessary rules
   conversions; authored missing interiors, encounters, choices and consequences.
   Label inferred connective details and original additions. False rumors remain
   beliefs; absent referenced publications are missing sources, not invitations
   to reconstruct them from memory.
3. **Executable package:** validated IR, reviewed text catalogs, actual runtime
   consumers and derived art. Neither a source ledger nor metadata is this package.
4. **Evidence:** source coverage/import fidelity, targeted correctness, normal
   journeys and visual review remain distinct. Current YAML is not automatically
   a source-matched golden.

Do not flatten populations, armies and political relationships into giant combat
encounters. Likewise, do not lower every threat to the current engine level cap.
Lock the opening party/area separately from campaign scope, and schedule needed
progression/mechanics before dependent later areas.

## Mixed source intake

Use the offline helper from repo root:

```text
uv run --project engine-backend --locked python scripts/intake_source.py story/<folder> --output docs/adventures/<id>/intake
```

It writes deterministic `sources.json` and extracted UTF-8 text using locked
development dependencies. It has no source-specific hex rules, LLM calls, OCR,
license inference, rules conversion or registration behavior. Text readers are
not game runtime dependencies. Source encoding and reader repairs are evidence;
never silently replace failed characters or treat a page number as a read map.

Inspect original maps/tables/layout even when text extraction succeeds. A map
with no text layer is not empty content. Record its review separately; do not
change the extractor's `review_required` status to pretend automation read it.

When a substantial source needs an anchored coverage ledger, use the Pydantic
`adventure.source_review.SourceReview` contract. `coverage.json` accounts for every
source document and identifies required content by stable ID, source digest,
line span, excerpt digest, scope and dependencies. Expected counts are a reviewed
omission check, not a semantic oracle. Use `scripts/render_source_review.py` for
the human table. The Blackmarsh record is an example, not a template for every
adventure's content, level range, location count or rules.

For root Verify participation, the integration directory's `source.json` declares
`source_directory` relative to the repo inside `story/`. Verify re-extracts without
writing and checks ledger anchors and rendered coverage. Originals must accompany
these records in any revision intended to reproduce the check.
Preserve original source bytes with scoped `-text` Git attributes when recording
raw hashes; otherwise autocrlf can invalidate them on another host. Generated
`intake/` files use the repository's LF attributes for byte-for-byte checks.

## Source maps and generated art

Separate reference geography from the painted image, UI labels and authoritative
gameplay routes. Use the source scale and coordinate system for identities;
printed label positions may be offset from their locations. Record differences
between regional, town and tactical scales. Review map topology and anchors before
accepting image generation. Keep hidden interiors out of public map backgrounds.
Commission only maps/scenes with actual consumers, under the selected art workflow.

## Adding a second district

Before authoring the next district, check how campaign saves pin package identity.
Blackmarsh's BM06 record pinned one package per campaign, so a new district could
not join an existing expedition without extra work. Plan these explicitly:

- the campaign's package set;
- typed cross-district facts, such as a recommendation earned elsewhere;
- versioned migration of existing autosaves and manual saves;
- refusal of saves that cannot be migrated, leaving the source untouched;
- upgrading an already pinned package. Corrections after play are expected;
  Blackmarsh's BM11 pins refused every package upgrade, so the first fix to a
  registered district needed its own migration (BM16). When a version is
  retired, keep it readable to every path that reads existing records (resume,
  recovery, manual-save replay, each migration's pin resolution) and never edit
  its pinned catalog or bindings. Add new text as a supplement instead: BM17's
  join step at first resolved old pins only against the new version (learning
  2026-09-29).

Prefer a district that the source already connects to delivered consequences and
that fits current progression. Record the alternatives you rejected and why.

## Resume without losing the campaign

Use `docs/adventures/<id>/PLAN.md` as the continuation record. Record:

- Accepted user choices, whole-campaign intent, current bounded milestone and
  what constitutes that milestone's completion.
- Source coverage and dependency gaps, linking root roadmap items and verified
  consumers; retain deferred source content instead of quietly omitting it.
- Tasks with roles A/B/C, dependencies, actual deliverables and evidence.
- Last completed checkpoint, exact next task, tests actually run, current
  limitations and pending evidence. Preserve source/candidate/contract versions.

On continuation, verify the record against the current tree and resume the first
unfinished task. Do not re-grill settled preferences or regenerate accepted art
without a changed requirement. Planning records are not extra approval gates.
When the user requested staged delivery, a completed milestone is a useful
handoff; report the next stage without calling the entire campaign complete.

For five-run evaluation, freeze the **actual input** and independent expectations.
When the adaptation references a text catalog or a separate behavior contract,
include those exact versions in the frozen generation input. A manuscript-only
hash cannot freeze a scene whose choices or wording live elsewhere. Keep the
expectation set outside generation input and record its own digest. Before
freezing, trace settlements and return visits: independently resolved requests,
item delivery, time costs and conditional descriptions often expose missing
consumers that a location/actor inventory cannot detect.
If the input is an authored adaptation, certify imports of that adaptation only.
Keep original-source extraction, rules adaptation and authored gameplay additions
separately reviewable. A successful curated district does not certify importing
an arbitrary campaign from a single prompt.

Improve the skill only from demonstrated workflow failures: record the failure,
fix a reusable boundary, and add a behavior test when it prevents recurrence.
Keep campaign lore and one-off creative decisions in the campaign record.
