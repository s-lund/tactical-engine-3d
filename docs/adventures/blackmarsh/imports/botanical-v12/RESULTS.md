# Botanical v12 source-only import checkpoint

25 December 2026. The frozen [public input list](generation-inputs.json),
[v12 authoring preflight](packet/AUTHORING_PREFLIGHT.md), and
[validation contract](validator-contract.json) pin 44 ordered text inputs,
the SRD 5.2 PDF, and the three released dependency packages (`blackmarsh_opening@1`,
`blackmarsh_undercastle@3`, `blackmarsh_undercastle_l2@1`). Five fresh isolated
subagent contexts (`procedure-v12`, `run-01`–`run-05`) worked strictly from the
frozen public packet with zero forbidden reads/tools/writes. All five first final
pairs are retained byte for byte in [retention.json](retention.json). The
independent expectations remained outside the supplied packet.

| Initial | Strict CLI & compose | Public preflight (14 checks) | Presentation binding (`require_complete=True`) | Sealed primary / independent review | Full live backend routes + save/reload + loss | Final verdict |
| --- | --- | --- | --- | --- | --- | --- |
| [01](trials/procedure-v12/run-01/candidate.yaml) | Passed | **14/14** | **Failed** (`presentation_portrait_visibility`) | REJECT / REJECT | Strict resume **fails** (`400: presentation_portrait_visibility`); 5/5 route suites pass under non-mutating portrait shim (unlit resolved Herbarium prose warning) | **REJECT** |
| [02](trials/procedure-v12/run-02/candidate.yaml) | Passed | **14/14** | **Failed** (`presentation_portrait_visibility`) | REJECT / REJECT | Strict resume **fails** (`400: presentation_portrait_visibility`); 5/5 route suites pass under non-mutating portrait shim (static cabinet noise confirmation & unlit resolved Herbarium warnings) | **REJECT** |
| [03](trials/procedure-v12/run-03/candidate.yaml) | Passed | **14/14** | **Passed** | **PASS / PASS** | **Strict resume + 5/5 live route suites PASS (zero shim)** + **13/13 isolated normal-UI Playwright checkpoints PASS** (`1440×900`, `1920×1080`, `1280×720`, `0` errors) | **PASS** |
| [04](trials/procedure-v12/run-04/candidate.yaml) | Passed | **14/14** | **Failed** (`presentation_portrait_visibility`) | REJECT / REJECT | Strict resume **fails** (`400: presentation_portrait_visibility`); under shim **fails 4/5 route suites** (`400: quest_transition_rejected` on Ilvaren re-talk after refusal) | **REJECT** |
| [05](trials/procedure-v12/run-05/candidate.yaml) | Passed | **14/14** | **Failed** (`presentation_portrait_visibility`) | REJECT / REJECT | Strict resume **fails** (`400: presentation_portrait_visibility`); 5/5 route suites pass under non-mutating portrait shim (vacuous cross-room `retained_web` in `apron.rest.requires`, static cabinet confirmation, unlit resolved Herbarium) | **REJECT** |

All 10 frozen artifacts in [retention.json](retention.json) were re-verified
byte-identical after evaluation (`0` mismatches), and historical trials
`botanical-v1`–`botanical-v11` remain completely untouched.

## Acceptance verdict (25 December 2026): REJECTED (1/5 PASS — `run-03` first end-to-end source-only pass)

The all-five source-only admission gate is **rejected** (`1/5` pass, `4/5` fail).
Both the sealed [primary semantic review](primary-review-notes.md) (`SHA-256: 36aae6a2ae4ab4e846fc1ce5ff4b4fec175dc9edfbeeeaa85cbd940b97b9a2a9`)
and the fresh read-only [independent semantic review](independent-review.md)
(`SHA-256: 2e33610f856eca13f2873dbd45013781cf39e6f564aa52b2d64ab3e306aa5baf`,
`176` reads across `44` unique paths, `0` forbidden accesses) converged 100% on
the gate and per-run verdicts before live testing, and live execution confirmed
every finding:

- **All 7 v12 public preflight fixes landed 5/5:** Every run passed `14/14`
  public preflight checks (`scripts/audit_blackmarsh_botanical.py --input-freeze`)
  with `0` diagnostics, eliminating v11's universal `reward_already_claimed`
  lock on `detour_after_repair` and `repair_after_detour`, `loc.bmb.annex`
  `map_layer` mismatch, unguarded detour/cabinet actions, neutral-base
  suppression, `reward.bmb.annex` shorthand ambiguity, Court ready-speaker
  contradictions, dark Herbarium attack light-gating, and carried-only
  `sample_record` errors.
- **First full end-to-end source-only pass (`run-03`):** Untouched `run-03`
  passed strict Candidate8 CLI, 3-package composition, 14/14 public audit,
  strict `validate_presentation(..., require_complete=True)`, both semantic
  reviews, all 5 live backend route suites on the preserved BM23 accepted
  checkpoint with zero shims (`6,525 XP` core / `+360 gp`, earned L5, `6,750 XP`
  Annex / `+40 gp` with `peaceful` variant, Annex Decline, Abandonment, Partial
  survey, `detour_after_repair`, `repair_after_detour`, save/restart/branch load,
  Herbarium combat + `409` recovery, Glasshouse passive defeat + `400`/restore),
  and 13/13 isolated normal-UI Playwright checkpoints across `1440×900`,
  `1920×1080`, and `1280×720` with all 13 PNGs visually inspected and `0` errors.
- **Remaining shared blocker across 4/5 initials (`run-01`, `run-02`, `run-04`, `run-05`):**
  All four declared `visibility: revealed_interior` on their Giant Spider
  `role: portrait` asset request instead of `visibility: dialogue`. Because
  `engine-backend/adventure/district_presentation.py:242` enforces
  `request.visibility == 'dialogue'` unconditionally for every `role == 'portrait'`
  request, all four fail `validate_presentation(..., require_complete=True)` and
  abort live `campaign_api.resume_campaign` with `400: presentation_portrait_visibility`.
- **Run-specific defects:** `run-04` merges `[unavailable, offered]` on
  `scene.bmb.gate_offer` and `scene.bmb.gate_annex_offer` with an `on_talk`
  transition from `['unavailable']`, crashing every re-talk to Ilvaren after
  refusal/deferral/dismissal with `400: quest_transition_rejected` (reproduced
  live across 4/5 suites); `run-05` adds a vacuous cross-room `retained_web`
  predicate to `loc.bmb.apron.rest.requires`; `run-02`, `run-04`, and `run-05`
  hardcode static `confirmation` on cabinet `damage_authored_object`; and
  `run-01`, `run-02`, and `run-05` omit light/witness guards on resolved
  Herbarium ambient scenes.

The published authored Botanical Dwellings package (`botanical-authored-v1`)
remains the registered runtime baseline pending a fresh v13 five-run cycle
incorporating the four concise additions documented in
[RECONCILIATION.md](RECONCILIATION.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
