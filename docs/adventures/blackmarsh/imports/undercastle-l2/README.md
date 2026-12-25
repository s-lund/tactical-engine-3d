# BM21 level-two import evidence

One fresh-context raw import of the lower works under the frozen
[procedure](../../IMPORT_PROCEDURE_UNDERCASTLE_L2.md) (BM16 decision 3). The
content inputs ([freeze](../../undercastle-l2-freeze.json)), the withheld oracle
and candidate contract v5 ([freeze](../../candidate-contract-v5-freeze.json))
are unchanged. Before generation BM21 added the generated
[`@3` extension surface](../../undercastle-extension-surface.json), the procedure
and these drivers, all frozen in [procedure-freeze.json](procedure-freeze.json).

| File | Role |
| --- | --- |
| `harness.py` | Loads `run-NN` (or the development fixture for preflight) with empty bindings; resolves intents by reviewed label. |
| `routes.py` | 45 route checks, each naming its oracle case. |
| `fights.py` | 6 real-fight, persistence and migration checks. |
| `negative_probes.py` | 20 mutations validation or composition must refuse. |
| `evaluate_raw.py` | Hashes the raw output, then runs the unchanged v5 CLI and indexes it. |
| `run_checks.py` | Runs a suite and retains its outcomes, failures included. |
| `map_evaluation.py` | Maps the oracle to the candidate's indexed paths. |
| `prepare_packet.py`, `seal_review.py` | One-time freeze, packet and launch; sealing the primary review before the independent one. |

Preflight ran every driver against the BM20 development fixture before the
seal (45 + 6 checks and 20 rejected probes). The fixture is never a generator
input or an import pass. See [RESULTS.md](RESULTS.md) for the outcome.

Rules: `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../../../../../NOTICE).
