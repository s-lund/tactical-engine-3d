# Text authoring foundation

Accepted scope, 26 September 2026: give player-facing writing a canonical home,
stable identity, creative brief and recorded review. Prepare for eventual voice
and translation with metadata only. No speech provider, audio generation,
playback, language picker or runtime model calls are part of this increment.

## Delivery plan

- Implement strict Pydantic text catalogs, review fingerprints and a loader that
  resolves references only in supported presentation fields before IR validation.
- Pilot Wren's three dialogue nodes, the Mill Floor description and both Kessel
  completion vignettes. Preserve dialogue options, knowledge, conditions and effects.
- Publish the writing guide, scene brief, character profiles and dedicated skill;
  route AGENTS.md and story/ability/art workflows to that skill when they author text.
- Add catalog validation to root verification; freeze remaining inline adventure
  prose in a migration inventory so new or edited prose goes through the workflow.
- Verify negative cases, existing adventure routes and checkpoint compatibility;
  inspect the pilot in the ordinary HUD; commit, push and inspect exact-commit CI.

This is an incremental extraction. Other fixture prose, Python messages and
frontend labels remain migration work. W3 is not complete. Existing source
adventure manuscripts are provenance, not alternative runtime text catalogs.

## Authoring and runtime contract

`content/text/<catalog>.yaml` is the editable text source. The fixture declares
`text_catalog: <catalog>` and uses `{text_id: mill.wren.intro}` in a supported
presentation field. The backend resolves references before Pydantic IR validation.
It still returns the existing string API; no client-side game decisions, speech
state, new save fields or database migrations are introduced. Save history already
contains rendered log strings and remains historical; currently displayed scenes
use the current catalog. Future locale-switchable historical logs would need an
explicit versioned event migration, not an assumed benefit of this change.

`engine-backend/adventure/text_assets.py` defines the strict schema and allowed
paths. References in costs, effects, prerequisites, IDs or unknown nested fields
fail. Missing IDs, wrong kinds, speaker mismatches, duplicate IDs/YAML keys and
unapproved/stale catalogs fail before play. No formatting/evaluation is performed.
Plain legacy fields continue to load; root verification checks their migration
inventory. Catalogs are English-only for now and may also hold label/message assets,
but there is no generic frontend or dynamic-message catalog consumer yet.

Each asset has kind, text, context, source and review. Dialogue additionally needs
a stable speaker ID and delivery. Character profiles describe baseline register,
cadence, locale-specific accent and pronunciation; lines describe intention,
emotion, intensity, addressee and direction. Profiles do not imply runtime emotion
or NPC behaviour. `narrator` is a distinct profile, not a fictional actor on the map.

`review.digest` is SHA-256 over normalized source content, context, locale, catalog
identity and the relevant speaker/delivery metadata. YAML formatting and approval
bookkeeping are excluded. Editing an input invalidates approval; stable text IDs
survive copy edits. `review.record` links the actual editorial/continuity record.
Fingerprints detect change, not literary quality or honesty of a review.

Commands from the repository root:

```sh
uv run --project engine-backend --locked python scripts/text_assets.py --inspect drowned_mill
uv run --project engine-backend --locked python scripts/text_assets.py
uv run --project engine-backend --locked python scripts/verify.py
```

The first command prints fingerprints, allowing drafts, and writes nothing.
After a real review, update only reviewed assets' approval fields. The check runs
in root Verify/CI and audits all catalog YAML plus all fixture YAML. The frozen
`legacy-inline.json` identifies existing nonempty supported inline fields and
their exact content hashes. New/edited fields fail until migrated; deleted or
migrated entries must be removed. Do not regenerate the allowance to make CI pass.

This is not a scanner for every human-readable literal in Python/TypeScript or
every loose IR extension. Workflow instructions govern those remaining consumers;
extend the explicit slot map with tested consumers rather than claiming complete
extraction. Runtime fallback dialogue and state/presence messages remain W3 work.

## Future voice and languages

No audio assets or APIs are introduced. When commissioned, recordings should be
derived from approved text and track source digest, locale, profile/delivery
digest, provider/model settings and their own artifact hash. Provider controls or
SSML belong in adapters, not canonical text. Re-record when relevant inputs change.
Casting/accent mappings may differ by locale. Subtitles stay canonical text;
explicit pronunciation overrides are separate from visible spelling.

Playback needs occurrence IDs distinct from text IDs, deduplication on state
refresh, queue/skip/replay/interruption rules and missing-audio fallback. Audio
completion must not silently gate game progression. Those features are not built.

Translations should share semantic IDs, store the source digest they translate,
have their own review/version and complete locale-specific messages. Decide plural,
gender, formatting, terminology, layout expansion and fallback policy when that
consumer is implemented. Do not stitch English fragments, auto-translate at
runtime or present an untranslated fallback as a reviewed translation.

## Validation evidence

26 September 2026:

- Root `scripts/verify.py` passed: **1,166 backend tests passed, 3 skipped**;
  reviewed catalogs, assets/818 image decodes, generated inventories/adapters,
  fresh frontend types, zero-warning lint and all frontend assertion suites passed.
- Negative cases cover missing/illegal references, wrong text kinds/speakers,
  duplicate IDs/YAML keys, unknown metadata, drafts and stale text/context/voice
  review. New or edited inline prose is rejected by the migration check.
- Wren food/promise/threat branches and checkpoint restoration passed. Existing
  conditional once-only ending/payment tests passed for both endings and all
  Wren help states. No save/API schema migration was needed.
- The semantic comparator reported no gameplay differences from the committed
  Mill fixture at `9ea87d7`. Its reference resolution also preserves the existing
  cross-adventure contamination check, covered by a new regression.
- Official Playwright MCP on isolated **3037/8037**, using disposable data:
  ordinary HUD talk/food/threat actions, source prose and all granted information
  inspected at 1440×1000 and 1280×720. Both endings were loaded through the normal
  save UI from explicitly seeded presentation checkpoints. Those ending checks
  are layout/consumer evidence, not earned full-adventure journeys.
- PNGs read and inspected: `tmp/visual-checks/text-floor.png`,
  `text-wren-intro.png`, `text-wren-trades.png`, `text-wren-refuses.png`,
  `text-ending-dead.png`, `text-ending-departed.png` (same directory, gitignored).
  Text wraps and remains accessible through the existing scrollable HUD.
- New skill validation, canonical adapter synchronization, local Markdown links
  and diff whitespace checks passed. Disposable services were stopped afterward.

Hosted Verify status and its exact pushed commit/run URL are reported in the
delivery handoff after pushing; local evidence is not a claim of hosted success.
This pilot does not certify a full migration, a new source importer or full
adventure journey acceptance.
