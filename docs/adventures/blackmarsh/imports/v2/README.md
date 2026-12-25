# BM04 procedure revision 2 — independent imports

The second trial uses the unchanged BM03 opening/contracts/catalog and candidate
v1 schema/validator with revised generic authoring guidance. The
[procedure freeze](procedure-freeze.json) and [seven-file packet](packet/manifest.json)
were checked before generation. The oracle, implementation, tests, first trial,
evaluations and parent conversation are excluded from every generator context.

Five runs are authorized. Each inherits the primary model/reasoning settings
without overrides and uses `fork_turns=none`; exact effective serving model and
effort are unavailable. This is fresh-context isolation and an explicit read
scope on a shared filesystem, not OS isolation. Each generator writes only its
own candidate/report. The oracle-aware primary agent retains and evaluates each
raw output afterward. No corrected copy counts as an independent run.

All five raw candidates pass validation and the bounded authoring reviews:
**BM04 is complete for this reviewed adaptation.** See [results](RESULTS.md),
the [separate semantic review](independent-review.md) and [local verification](VERIFICATION.md).
Run records retain prompts, actual launch requests, settings availability, hashes,
raw outputs, validation and 22 mapped expectation cases per run. No raw output
was corrected; no runtime behavior is certified.

| Run | Raw candidate | Validation | Per-case evaluation |
| --- | --- | --- | --- |
| 01 | [YAML](run-01/candidate.yaml) | [CLI](run-01/validation.json) | [22 cases](run-01/evaluation.json) |
| 02 | [YAML](run-02/candidate.yaml) | [CLI](run-02/validation.json) | [22 cases](run-02/evaluation.json) |
| 03 | [YAML](run-03/candidate.yaml) | [CLI](run-03/validation.json) | [22 cases](run-03/evaluation.json) |
| 04 | [YAML](run-04/candidate.yaml) | [CLI](run-04/validation.json) | [22 cases](run-04/evaluation.json) |
| 05 | [YAML](run-05/candidate.yaml) | [CLI](run-05/validation.json) | [22 cases](run-05/evaluation.json) |

The original [v1 trial](../v1/RESULTS.md) remains failed and unchanged. No evidence
from it can replace a passing run in this set. Runtime, persistence, maps and UI
remain BM05b–BM08. This is local work after published BM05a `dd15c96`; its hosted
CI result does not certify these later artifacts.
