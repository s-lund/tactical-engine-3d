# Blackmarsh BM11 — campaign ownership across districts

## Prompt

The user started the BM11/BM12 thread with the section below the `---` line of
[the handoff](2026-09-27-blackmarsh-bm11-bm12-handoff.md), and asked that the
BM10 hosted CI result (`3c55c11`, not yet in the plan files) be recorded in the
Blackmarsh delivery record together with the BM11 update.

Core BM11 instruction (abridged from the handoff): a campaign owns an ordered set
of pinned package identities; an explicit, versioned migration adds a newly
registered district to existing BM06/BM08 autosaves and named manual saves
without rewriting the opening's pin; refused or corrupt migrations leave the
source untouched; combat/pending manual saves stay engine-version-bound; typed
cross-package extensions (harbor edges, temple actions, read-only survey
conditions) and campaign-owned facts; a package never writes another package's
state. Tests: old saves resume and join, true restart, stale writers/storage
faults, negative validation, legacy regressions.

## Decisions made during implementation (engine design, not re-grilled)

- Record schema 2 with an ordered `packages` pin list; schema 1 upgrades through
  an explicit payload migration that adds only the new `campaign_facts` field.
- Joining happens on create/resume/manual load only for registered districts and
  only at a quiet exploration checkpoint. Production registers no district until
  BM15, so live saves never pin the development fixture.
- A v2 package imports read/attach points (`extends`) and owns campaign facts it
  declares. Imported location names may be reused as exit labels (reviewed text
  owned by the dependency's catalog); no new prose was needed.
- Extension scenes may add choices without paragraphs; `on_talk` transitions
  model "chart becomes offered when the party first speaks to the warden".
- Legacy evidence uses genuine BM10-engine payloads generated in a separate
  worktree at `3c55c11`, not hand-imitated schema-1 JSON.

## New internal messages (not reviewed player copy)

These follow the existing campaign failure style (stable code plus a
preservation statement) and surface only as API error details:

- `campaign_package_missing: <package>; original save preserved`
- `campaign_package_mismatch: <package>; original save preserved`
- `district_join_refused: <reason>; original save preserved`
- `district_join_requires_exploration_checkpoint` (deferred join; never shown)
- `A migration may only append new pins and markers.` (store conflict)

No dialogue, narration, catalog text or interface copy changed. The frozen BM10
catalog is untouched. Writer/reviewer: Claude (Opus 5.5) primary agent; the
review was a separate same-agent pass.

## Verification

See [BM11_OWNERSHIP.md](../docs/adventures/blackmarsh/BM11_OWNERSHIP.md) and the
[Blackmarsh delivery record](../docs/adventures/blackmarsh/PLAN.md#delivery-and-resume-record)
for local and hosted Verify results.
