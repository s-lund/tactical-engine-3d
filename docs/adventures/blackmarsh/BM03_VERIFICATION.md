# BM03 — manuscript checkpoint evidence

Scope: adapted manuscript v1, scene/state/reward contracts, 83 reviewed English
text assets, 22 independent-of-candidate expectations, frozen input manifest,
and code-grounded engine gaps. This is authoring delivery, not playable content.
No candidate IR, scenario registration, game-code change or art generation.

## Editorial and paper review

- Same Codex primary agent (GPT-6) wrote, then separately reviewed the work.
  [Briefs and review](../../writing/blackmarsh-opening.md) record the actual scope.
- Re-read primary RTF lines 139, 206, 220–248 and the existing source review.
  Original people, rooms, charter, supplies and reward amounts are labelled as
  additions; source uncertainty and the wider campaign remain intact.
- Read the pinned SRD PDF via local pypdf extraction for checks, advancement,
  Bandit, weapons and rests. Recorded the existing shortsword loadout as a
  variant rather than a falsely exact Bandit reference. No new ability implemented.
- Traced peaceful full report, combat alternative, partial report, refusal,
  abandonment, both supplies/survey settlement orders, failed checks, unlit
  store, overflow and revisits. Identified typed-state and consumer dependencies.
  These are paper traces, not runtime tests or balance certification.

## Local artifact checks

Passed on 26 September 2026:

- `scripts/text_assets.py --inspect blackmarsh_opening`, followed by completed
  editorial approval and `scripts/text_assets.py`: all 83 assets approved with
  current fingerprints; existing catalogs and legacy prose inventory pass.
- SHA-256/LF checks match all three frozen generation inputs and the separately
  withheld oracle. Twenty-two unique expectation IDs, eight location IDs and
  seven edge endpoints checked; explicit catalog references and local links pass.
- `scripts/intake_source.py ... --check --review .../coverage.json`: unchanged
  source extraction and all 143 anchors pass. Existing image/layout review flags
  remain explicit; the check does not reinterpret maps.
- Story-to-game `quick_validate.py`: passes. The settings guide now requires
  freezing referenced catalogs/contracts alongside the manuscript.
- Git whitespace/diff review completed for the changed authoring/workflow files.
  On publication, literal originals/extracted evidence retain their source
  whitespace under scoped Git attributes; authored code/prose remain checked.

Reproduce catalog and source checks with the repository's locked uv environment.
The freeze's documented normalization permits a direct independent hash check;
its manifest is not a generated runtime fixture. Local helper execution also
checked oracle structure and Markdown links; these are artifact checks, not
automated execution of the 22 scenario expectations.

The earlier root Verify result (1,176 passed, 3 skipped) belongs to BM01/BM02,
not a test of this manuscript. BM03 changes offline documentation and an unbound
catalog; no player-visible runtime change requires a new browser screenshot.
HUD/branch rendering checks remain BM07/BM08. No push or hosted CI run authorized.

## Freeze and next work

[opening-freeze.json](opening-freeze.json) hashes exactly the three generation
inputs plus the separately withheld oracle. Text hashes normalize line endings
to LF so Windows Git conversion does not invalidate unchanged wording. No other
normalization is allowed. Before BM04, compare those hashes using SHA-256 of
each file read as UTF-8 with universal newlines, then encoded as UTF-8.
Any substantive revision requires a new reviewed freeze version and retained
prior input; never edit the oracle to excuse a candidate omission.

BM05 first needs the typed candidate operations and semantic loader. Record its
schema/procedure version before five independent BM04 generations; do not give
generators the oracle or earlier candidates. The current agent has seen the
oracle and must not claim its own subsequent context-sharing generations are
independent blind trials. Use appropriately isolated generation contexts when
that step is authorized and supported.

Runtime/persistence, normal creator-to-picker journeys, resource balance,
map geography/art and actual HUD copy remain pending. Campaign scope extends
beyond level four; this opening's reward review reaches level two only.
