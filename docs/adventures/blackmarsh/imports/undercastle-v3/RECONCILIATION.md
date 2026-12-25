# Reconciliation and bounded acceptance

Primary worksheets were completed, timestamped and hashed before the fresh
independent review received its restricted inputs. The independent report was
then retained and hashed before comparison. Neither review was rewritten during
reconciliation. Both source reviews pass all five raw candidates; separately
retained CLI/composition, 360 frozen behavior checks and 75 isolated negative
probes also pass. **The all-five BM13 authoring/backend gate is satisfied.**
This is not complete execution of every oracle case or player acceptance.

## Agreement and limits

- The independent reviewer found no material authored source/mechanics violation.
  All entities, eight edges, fixed amounts, eight revised policies and 27 cases
  have actual raw paths in both reviews. Broad evidence anchors and differing
  scene/action organization are retained, not replaced with a common candidate.
- The independent reviewer deliberately ran no tests and correctly withholds a
  combined backend verdict. The primary's separate retained checks provide that
  bounded evidence; they do not retroactively become independent tests.
- BM-U27 is only partly expressible in YAML. The primary links candidate-specific
  API/save regressions for legacy autosave/manual joining, recovery and incompatible
  combat replay refusal. The independent raw-only limitation and every worksheet's
  `runtime_proven: false` remain. Full player save/restart journeys belong to BM15.
- First-offer scene timing in runs01/03 is a valid raw-only review limitation.
  Read-only reconciliation checked existing `DistrictSession.talk` and `_view` in
  [district.py](../../../../../engine-backend/adventure/district.py): talk commits
  offer transitions, then the view recomputes eligible scenes/actions from the
  resulting state. Retained admission checks use these raw candidates. This
  supplies backend support, not a normal-HUD first-conversation inspection.
- Living eligibility, atomicity, exact combat traits/AI, capacity, quality,
  persistence and checkpoints remain bounded by their actual tests. Synthetic
  settlements and seeded real fights are separately labeled. Imported Mara's
  ownership/profile compatibility passes composition; the reviewer did not read
  the opening's implementation. No unchanged primitive is certified universally.
- BM14 must supply art/bindings, entrance-only public map masking and dark-room
  presentation. Run04's pending map request uses `exterior`; others use
  `revealed_interior`. Neither encodes the actual mask. No map leak or completed
  masking is inferred. This cycle selects no integrated playable candidate.
- BM15 retains normal shop/rest/loot/document controls, physical one-click
  withdrawal, conditional force-label ellipsis, cross-district routes, balance
  and save/restart acceptance. Every Withdraw currently dismisses; only the paid
  return route moves the party. These are predeclared presentation boundaries,
  not newly waived failures.

## Frozen guidance and reporting

The independent reviewer separately found guide5's Fire-Breathing/Fire-Casting
name typo without reading the primary erratum. All five raws use the correct
source/schema identity. [The erratum](AUTHORING_ERRATUM.md), original guide and
packet remain intact. No alias, validator change, generator correction or raw
repair was used. Future guidance must use the correct source name.

Run04's abandoned variant pays zero and cannot repeat. Both reviews agree it is
source-compatible under the policy frozen before generation. Dark disarm checks
require unchanged state/RNG without an error-word assumption. Prior failed
assertions and invalid raws remain in their own evidence directories.

The frozen reporting helper had a stale ten-file isolation label. Final records
accurately say eleven and explain this reporting-only correction. The manifest
and exact launches always had eleven. No frozen helper was edited.

## Independent-review runtime provenance clarification

The reviewer requested runtime metadata after bundled Python lacked PyYAML. The
primary supplied only the known venv **executable** path. After report hashing,
the reviewer confirmed it inferred `Lib/site-packages` from that path using the
standard Windows venv layout, without listing the filesystem or reading another
file, then imported PyYAML through isolated bundled Python. Its retained phrase
“explicitly supplied venv Lib/site-packages path” is inaccurate. This correction
preserves the report instead of silently rewriting it. No source, primary finding,
validation or test feedback was supplied; the input boundary remains intact.
See [runtime assistance](review-runtime-assistance.json).

BM13 is complete within this scope. **BM14 is next.** Broader I1/I3 conversion
and BM15 player acceptance remain open. Local verification and evidence integrity
pass; the exact-commit hosted result is reported in the task completion.
