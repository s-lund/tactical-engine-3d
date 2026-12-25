# Prompt Log — Botanical v11 Source-Only Acceptance

**Date:** 5 December 2026

## User Request

> Botanical v11 source-only acceptance (next Blackmarsh milestone): All 5 frozen v11 initials passed strict validation, 3-package composition, public preflight, 114 source declarations, and partial survey/resume (RESULTS.md). Still needed before admitting a v11 candidate over the authored baseline:
> - Complete independent semantic review across all 5 initials.
> - Run full success, alternative, and loss routes with save/reload and normal UI.

## Core Execution & Review Prompts

1. **Freeze, static, presentation, and sealed primary review:**
   - Verified all 10 frozen files (`trials/local-r2/run-01`..`run-05` `candidate.yaml` & `generation-report.md`) against `retention.json`, re-ran `scripts/audit_blackmarsh_botanical.py`, strict Candidate8 validation, three-package composition, and `validate_presentation(..., require_complete=True)` with remapped artwork bindings.
   - Completed and sealed [primary-review-notes.md](../docs/adventures/blackmarsh/imports/botanical-v11/primary-review-notes.md) (`SHA-256: df93a1dd3c77d394a16fabcb536d9317f1540ca96684b6a06dec96d373a28c21`) before dispatching the independent reviewer.

2. **Fresh independent semantic review (subagent `ebf8047a-02bc-459f-89ba-03a6af827b2e`, role `Independent Semantic Reviewer`):**
   - Enforced strict information boundary: read ONLY `generation-inputs.json`, public packet files (`BOTANICAL.md`, `BOTANICAL_CONTRACTS.md`, `BOTANICAL_AUTHORING_V3.md`..`V7.md`, `BOTANICAL_SUPPORT_V1.md`, `authoring-guide-candidate-v8*.md`, `AUTHORING_PREFLIGHT.md`), withheld expectations (`botanical-expectations-v2.json`, `botanical-expectations-v3.json`), the five untouched raw v11 pairs, and read-only consumer contracts (`district.py`, `district_v8_operations.py`, `district_presentation.py`, `botanical_operations.py`). Excluded `primary-review-notes.md`, `botanical-authored-v1`, and all scratch files.
   - Saved verbatim report to [independent-review.md](../docs/adventures/blackmarsh/imports/botanical-v11/independent-review.md) (`SHA-256: 80e34ebce2251f583f07dc1902b2e9dcbed260e275d753f886e65730749d3ed4`).

3. **Full live backend route suite + isolated normal-UI Playwright verification:**
   - Exercised success, alternative, save/reload, restart, branch-load, Herbarium combat/interrupted-recovery, Glasshouse passive defeat (`accept_defeat`), and exact `text_id` checks across `botanical-authored-v1` (positive control) and all five v11 initials on disposable copies of `tmp/bm23-accepted-data`.
   - Exercised 13 normal-UI checkpoints on `run-02` over dedicated isolated ports (`:8041` / `:3041`) across `1440×900` and `1920×1080`, capturing and visually inspecting all 12 PNG screenshots.

4. **Reconciliation & documentation:**
   - Recorded final **REJECT** decision on the v11 all-five gate in [RECONCILIATION.md](../docs/adventures/blackmarsh/imports/botanical-v11/RECONCILIATION.md), updated [RESULTS.md](../docs/adventures/blackmarsh/imports/botanical-v11/RESULTS.md), [docs/adventures/blackmarsh/PLAN.md](../docs/adventures/blackmarsh/PLAN.md), and root [PLAN.md](../PLAN.md), leaving `botanical-authored-v1` as the registered baseline and specifying exact v12 public preflight additions.
