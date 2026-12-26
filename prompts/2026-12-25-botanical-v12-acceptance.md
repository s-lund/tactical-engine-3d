# Prompt Record — Botanical v12 Source-Only Import Gate (I1/I3)

**Date:** 25 December 2026  
**Outcome:** All 7 v12 public preflight clarifications and audit checks shipped (`scripts/audit_blackmarsh_botanical.py`, `docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md`), frozen packet verified, 5 fresh isolated source-only runs (`run-01`–`run-05`) generated and retained byte-for-byte (`0` forbidden accesses), dual independent reviews + full live backend route suite + isolated Playwright visual verification (`run-03`, `13/13` PNGs inspected, `0` errors) completed. Gate verdict: **REJECT (1/5 PASS — `run-03` is the first end-to-end untouched source-only pass; 4/5 fail `presentation_portrait_visibility`, plus `run-04` Ilvaren `on_talk` re-talk lockout).**

## Core Prompt

> Botanical v12 Source-Only Import Gate (I1/I3) — zero-ambiguity, end-to-end package:
> 1. Implement all 7 public preflight clarifications and `scripts/audit_blackmarsh_botanical.py` checks locked in `docs/adventures/blackmarsh/imports/botanical-v11/RECONCILIATION.md` §5, and freeze the v12 packet (leaving `botanical-v1`–`botanical-v11` untouched).
> 2. Run 5 fresh, isolated source-only imports via subagents (`run-01`–`run-05`), preserving every raw output byte-for-byte in `retention.json` with transcript access audits.
> 3. Run strict Candidate8 validation, 3-package composition, presentation binding checks (`validate_presentation(..., require_complete=True)`), a sealed primary review, and a fresh independent read-only subagent review against the withheld expectations (`botanical-expectations-v2.json`, `botanical-expectations-v3.json`).
> 4. Execute the full live backend route suite across all 5 runs (`detour_after_repair`, `repair_after_detour`, earned L5, Annex, restarts, interrupted combat, passive defeat) plus isolated Playwright visual verification with every PNG inspected, and write `docs/adventures/blackmarsh/imports/botanical-v12/RESULTS.md` and `RECONCILIATION.md`.
> 5. Bonus if finished early: start I1/I2 (traceable Markdown intake on a short openly licensed third adventure).

## Artifacts Produced

- [scripts/audit_blackmarsh_botanical.py](../scripts/audit_blackmarsh_botanical.py) (14 checks: 7 v11 + 7 v12)
- [docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md](../docs/adventures/blackmarsh/imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md)
- [docs/adventures/blackmarsh/imports/botanical-v12/generation-inputs.json](../docs/adventures/blackmarsh/imports/botanical-v12/generation-inputs.json)
- [docs/adventures/blackmarsh/imports/botanical-v12/validator-contract.json](../docs/adventures/blackmarsh/imports/botanical-v12/validator-contract.json)
- [docs/adventures/blackmarsh/imports/botanical-v12/procedure-v12.json](../docs/adventures/blackmarsh/imports/botanical-v12/procedure-v12.json)
- [docs/adventures/blackmarsh/imports/botanical-v12/freeze-receipt.json](../docs/adventures/blackmarsh/imports/botanical-v12/freeze-receipt.json)
- [docs/adventures/blackmarsh/imports/botanical-v12/retention.json](../docs/adventures/blackmarsh/imports/botanical-v12/retention.json)
- [docs/adventures/blackmarsh/imports/botanical-v12/primary-review-notes.md](../docs/adventures/blackmarsh/imports/botanical-v12/primary-review-notes.md) (`SHA-256: 36aae6a2ae4ab4e846fc1ce5ff4b4fec175dc9edfbeeeaa85cbd940b97b9a2a9`)
- [docs/adventures/blackmarsh/imports/botanical-v12/independent-review.md](../docs/adventures/blackmarsh/imports/botanical-v12/independent-review.md) (`SHA-256: 2e33610f856eca13f2873dbd45013781cf39e6f564aa52b2d64ab3e306aa5baf`)
- [docs/adventures/blackmarsh/imports/botanical-v12/RECONCILIATION.md](../docs/adventures/blackmarsh/imports/botanical-v12/RECONCILIATION.md)
- [docs/adventures/blackmarsh/imports/botanical-v12/RESULTS.md](../docs/adventures/blackmarsh/imports/botanical-v12/RESULTS.md)
- [learnings/2026-12-25-botanical-v12-acceptance.md](../learnings/2026-12-25-botanical-v12-acceptance.md)

---

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
