# An undocumented validator rule failed a blind import (BM21)

**Symptom.** The single BM21 level-two import failed the unchanged v5 CLI with
`$.locations[0].initially_known: interior requires visit discovery in this
profile`. Every route and fight check stopped at load, and no negative probe was
isolated. With that one field flipped, a diagnostic copy passed all 51 checks
and all 20 probes.

The fresh independent reviewer, reading the same packet, also accepted the
field.

**Root cause.** The rule lives only in code: `candidate_validation.py` (v1),
inherited by v2 to v5. It is stated in no format document, no authoring guide
and not in the schema. The schema shows only `default: false`. The level-two
contract says "the public lower-works map shows the broken stair only". A
faithful generator reasonably encoded that sentence as `initially_known: true`
on the descent. In this engine the public map is a presentation binding (BM22),
not discovery state. The BM20 development fixture got it right only because its
author knew the validator.

**Why the preflight missed it.** Every driver was preflighted against the
evaluator's own fixture, which can never surface a rule the evaluator already
follows. A preflight proves the drivers work; it does not prove that the packet
states every rule the validator enforces.

**Fix and practice.**

- Before freezing a generator packet, list every semantic rule in the
  validators it will meet (search for `error(` in each version's validation
  module) and check that a packet file states each one. A rule enforced but not
  stated is a packet defect, whether or not the fixture passes.
- Contract prose about what a map shows belongs to presentation, unless the
  contract names the discovery field. Say so explicitly in contracts.
- Keep the failed output unrepaired. A one-field diagnostic copy, clearly
  labelled and never gate evidence, separates a single defect from a broken
  candidate.

Evidence: `docs/adventures/blackmarsh/imports/undercastle-l2/RESULTS.md`.
