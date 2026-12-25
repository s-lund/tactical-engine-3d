# Story-to-game workflow review

The skill already covered W6 regional party-fit caches, reliable keys, physical
salvage and authored traversal, but its completion loop still required only a
picker/hub/one-arena check. It lacked an adventure-specific dependency plan and
later F2–F5 access, resource and normal-journey lessons. Its runtime reference also
encouraged fixture-ID hooks and treated runtime YAML as an unchanged parser golden.

Updated the canonical `.cursor/skills/story-to-game/` entrypoint and references:

- `planning.md`: per-adventure `docs/adventures/<id>/PLAN.md`, source/capability
  coverage, mixed-content ownership/identity boundaries, A/B/C capability-based
  task assignments, dependencies, bounded handoffs and evidence. Assignments
  describe future work; they do not automatically launch agents or image jobs.
- `SKILL.md`: party/build-specific acquisition and activation, shared-stock vs
  bearer ownership, spent-resource continuity, explicit check/light/reaction
  consumers, and mandatory planning/acceptance reference routing.
- `acceptance.md`: solvability vs graph reachability, independent salvage oracle,
  earned-level normal UI routes, isolated restart/save comparisons, separate
  seeded/import/visual/journey/hosted claims and retained limitations.
- `parser.md` / `reference.md`: independent source expectations and retained five
  imports, historical goldens vs adapted runtime packages, source anchors/PDF
  extraction limits, reusable consumers instead of new story-ID branches.

Evidence used: root PLAN.md (W6/W7, W1–W4, I1–I4, K1–K4, R3, F2–F6),
[equipment contract](../docs/equipment-rewards.md),
[reward access](../docs/f2-adventure-rewards.md),
[authored spell boundaries](../docs/f3-class-spell-paths.md),
[normal journeys](../docs/f5-journeys.md), and learnings from
[equipment ownership](2026-09-08-equipment-rewards.md),
[independent UI/salvage checks](2026-09-14-w7-ui-acceptance-oracles.md),
[lighting and check semantics](2026-09-16-f4-adventure-lighting.md), and
[asset identity/reuse](2026-09-06-adventure-unique-assets.md).

This is an authoring-workflow correction, not delivery of generic importing,
strict IR validation, utility reactions or shared-campaign runtime. No new rules
or gameplay behavior were implemented. Historical art instructions and test
totals were not copied as current acceptance claims.

Local verification: skill-creator `quick_validate.py` passed; `scripts/sync_skills.py`
generated the `.agents` mirror and its comparison passed; local Markdown link
targets and `git diff --check` passed. Reviewed the planning-only, new-source and
mixed-content paths for consistent scope/dependencies. No runtime/browser tests
were needed for this documentation-only change. No push or hosted CI evidence.
