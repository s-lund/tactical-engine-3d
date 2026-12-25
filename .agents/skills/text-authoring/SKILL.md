---
name: text-authoring
description: >-
  Author or revise player-facing dialogue, narration, documents, endings and
  interface copy for the tactical engine using scene briefs, character profiles,
  reviewed text assets and deterministic validation. Use for new adventure prose
  or changes to existing displayed text. Excludes internal documentation and code
  comments; does not generate audio or implement localization.
---

# Text authoring

Read `docs/writing/guide.md` and `docs/text-authoring.md` from the repo root.
Follow `.agents/rules/text-authoring.md`. The working example is
`docs/writing/mill-pilot.md` plus `content/text/drowned_mill.yaml`.

## Authoring pass

1. Identify the consuming scene, source authority and every branch/revisit that
   can display the text. Reuse established character identities and terminology.
2. Write or update a scene brief: tone, viewpoint, facts to communicate, forbidden
   revelations, character knowledge/beliefs, outcomes, choices and length targets.
   Keep unresolved gameplay changes out of prose; use the existing Grill only
   for consequential unanswered adaptations, not already accepted decisions.
3. Assign a dedicated writing pass to a strong writing-capable model when
   available. Give it complete scenes and the brief, not isolated string fragments.
   Record actual model identity when exposed, inputs and revisions in the review
   record. Capability assignments do not themselves dispatch agents or authorize
   paid services. If only the current agent is available, perform an explicit
   writing pass and disclose the same-agent review; never imply an independent
   stronger model ran. Routine extraction/packaging need not consume that role.
4. Review separately for source/gameplay continuity and prose quality. Compare
   facts, clue timing, optional branches and effects; read the wording aloud as
   an editing exercise. A schema check cannot establish semantic fidelity.
5. Place final copy in the canonical catalog, with stable IDs, context, source,
   speaker profiles and per-line delivery where appropriate. Link through
   `{text_id: ...}` only in supported presentation slots. The runtime resolver
   does not execute metadata, expand variables or choose locales.
6. Record the review in `docs/writing/`. Use
   `uv run --project engine-backend --locked python scripts/text_assets.py --inspect <catalog>`
   to obtain the current fingerprints. Set `review.status: approved` and the
   corresponding `review.digest` only after completing the review. Never approve
   all changed hashes merely to clear CI. A changed profile requires reviewing
   every line that uses it.
7. Run `scripts/text_assets.py` via uv, relevant backend checks, root verification
   for implementation changes, and the visualizer-playwright skill for changed
   displayed wording. Check normal HUD wrapping, branch context and repeat visits.

## Migration and future work

New/changed text in supported adventure slots must use catalogs. Remove migrated
entries from `content/text/legacy-inline.json`; never add or update allowances to
hide new prose. Unchanged legacy text may remain during incremental migration.

For Python-generated messages or frontend labels not yet covered by a catalog
consumer, apply the writing guide and record the wording/continuity review in the
task's prompt or delivery record. Keep that limitation explicit; add a typed
consumer before claiming extraction. Do not introduce a generic evaluator or
translate gameplay conditions to presentation selectors. Extend text slots only
with a real consumer and tests; preserve mechanical fields and save identities.

Voice is preparation only: stable speaker identity, locale-specific accent and
pronunciation guidance, and line intention/emotion/delivery. Do not synthesize,
select a provider or add audio playback unless separately requested. Translation
is also future work; keep complete messages and source fingerprints, and defer
grammar-aware formatting and locale selection to an explicit implementation.
