# Botanical v11 Source-Only Acceptance Reconciliation

**Date:** 5 December 2026  
**HEAD evaluated:** `5e5ee47` (BM33 validator baseline `deadea10dfb9bcfa119a46d454f8340a7ae7b5cb`; 33/34 pinned files byte-identical, with `engine-backend/adventure/loader.py` updated in standalone W2 commit `1e58700`)  
**Decision:** **REJECT all-five source-only admission gate.** Retain all five frozen v11 initial pairs byte-for-byte in `trials/local-r2/run-01`..`run-05` without repair. Keep the published authored package (`docs/adventures/blackmarsh/imports/botanical-authored-v1/candidate.yaml`) as the registered runtime baseline.

---

## 1. Evidence Sources Reconciled

1. **Retention & static/composition verification:** All 10 frozen files (`run-01`..`run-05` `candidate.yaml` and `generation-report.md`) verified byte-for-byte against [retention.json](retention.json). Native `Candidate.model_validate` + `validate_candidate_v8`, three-package `compose([opening@1, undercastle@3, lower-works@1, candidate])` (31 locations, 206 catalog assets), and `scripts/audit_blackmarsh_botanical.py` (7/7 public preflight checks) passed 5/5.
2. **Presentation binding validation (`validate_presentation(..., require_complete=True)`):** Mapping each run's 9 asset request IDs by `(role, subjects)` onto `engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json` passed on `run-02`, `run-03`, `run-04`, and `run-05`, and **failed on `run-01`** with `presentation_background_visibility`.
3. **Sealed primary semantic review:** [primary-review-notes.md](primary-review-notes.md), sealed before launching the independent reviewer (`SHA-256: df93a1dd3c77d394a16fabcb536d9317f1540ca96684b6a06dec96d373a28c21`). Verdict: **REJECT**.
4. **Fresh independent semantic review:** [independent-review.md](independent-review.md), conducted by a fresh read-only reviewer subagent (`SHA-256: 80e34ebce2251f583f07dc1902b2e9dcbed260e275d753f886e65730749d3ed4`) reading only the frozen public packet, withheld expectations, raw v11 pairs, and read-only consumer contracts (no access to primary review notes, `botanical-authored-v1`, or scratch logs). Verdict: **REJECT** (`run-01`, `run-03`, `run-04`, `run-05` REJECT; `run-02` CONDITIONAL pending live check of `_DistrictSessionBase._preflight` and `DistrictDocumentStudyMixin`).
5. **Live backend route suite across all 6 candidates (`botanical-authored-v1` positive control + `run-01`..`run-05`):** Executed on disposable copies of the genuine preserved BM23 accepted checkpoint (`tmp/bm23-accepted-data`, campaign `fb77b4e6-be75-4ca7-8a5b-96bfec7a8d61`, revision 1053, 4×L4 quartet Ada/Ember/Dawn/Shade at 2,775 XP, 499 gp, clock 106,747). Covers full core success (15,000 party XP / 360 gp -> 6,525 XP each), earned L5 advancement, full Annex (900 party XP / 40 gp -> 6,750 XP each), Annex Decline branch, detour-after-repair, repair-after-detour, Abandonment + post-abandonment access, withdrawal, carried Ledger study, Partial survey (200 XP each / 40 gp), manual save + simulated restart reload + branch load, Herbarium dark attack + interrupted-combat recovery (`409` -> `recover_interrupted=True`), Glasshouse passive terminal defeat (`accept_defeat(confirmed=True)` -> precombat checkpoint restore), and exact `text_id` checks.
6. **Isolated normal-UI Playwright playtest + visual inspection (`run-02`):** Executed against dedicated non-default backend (`:8041`) and Next.js frontend (`:3041`) wired to a disposable copy of `tmp/bm23-accepted-data` and `run-02` with remapped presentation bindings (production registration untouched). Exercised 13 end-to-end UI checkpoints across `1440×900` and `1920×1080` and visually inspected all 12 captured PNG screenshots.

---

## 2. Review Convergence & Live Runtime Resolution of Open Questions

Both independent semantic reviews converged on **REJECT** before live route execution. Live execution resolved every remaining question raised in [independent-review.md](independent-review.md):

1. **Resolved — Safe Access repeat-claim lock (`reward.bmb.safe_access`) is a confirmed LIVE BLOCKER across ALL FIVE v11 initials (including `run-02`):**
   - Neither `DistrictV7OperationsMixin` nor `DistrictV8OperationsMixin` suppresses duplicate `claim_reward` effects; both delegate to `_DistrictSessionBase._preflight()` (`engine-backend/adventure/district.py:585`), which raises `IntentError("reward_already_claimed")`.
   - Because all five v11 initials declare a single `attempt_repair` per bank and a single `survey_detour` per detour endpoint unconditionally claiming `reward.bmb.safe_access`, **all five fail live on both `detour_after_repair` and `repair_after_detour`** with `HTTP 400: reward_already_claimed`.
   - By contrast, the positive control `botanical-authored-v1` (which splits `.first` on `fact.bmb.safe_access == false` and `.after_access`/`.after_repair` on `fact.bmb.safe_access == true`) **passes both** routes cleanly.
   - This converts the independent reviewer's `CONDITIONAL` verdict on `run-02` into a confirmed **REJECT**, and was also reproduced visibly in the normal browser UI (`v11_06_detour_after_repair_alert.png` displays a red `reward_already_claimed` error banner on clicking `Survey the dry eastern circuit (10 minutes)` after repairing the span).
2. **Resolved — Portable document room locality (`DistrictDocumentStudyMixin`) PASSES live on all five runs:**
   - `engine-backend/adventure/district_document_study.py:25` enforces `definition.location == state.location == doc.location` when `source.status == "available"`.
   - Live check at `loc.bmu.gate` confirmed neither `document.bmb.ledger` nor `document.bmb.sample_record` leaks before visiting its room on any candidate (`6/6 PASS`).
3. **Nuance recorded — `reward.bmb.annex` variant naming (`scene` vs `peaceful`/`combat`) and Court speaker scenes:**
   - `run-03` and `run-04` declare a single `scene` variant on `reward.bmb.annex`, matching the shorthand in `BOTANICAL_CONTRACTS.md` (line 338) and `botanical-authored-v1`, whereas `run-01`, `run-02`, and `run-05` declare distinct `peaceful` and `combat` variants matching `authoring-guide-candidate-v8.md` and the independent expectation set. Even setting this ambiguity aside, `run-03` and `run-04` each fail multiple unambiguous public-source checks (`detour_after_repair`, `repair_after_detour`, unguarded `survey_detour`, plus `run-03` replacing `bmb.glasshouse.neutral` and `run-04` light-gating ordinary Herbarium attack).
   - At `loc.bmb.court`, `run-01`..`run-04` keep both Awakened Tree guardians talkable when ready (`court_guardian_talk_when_ready: PASS`). `botanical-authored-v1` intentionally routes `action.bmb.court.agree` through an ambient scene with requirements-only guardian scenes. `run-05` mixes the two patterns contradictorily by attaching `action.bmb.court_agree` (requiring both method and samples) to `scene.bmb.court_speaker.1/.2` (requiring at least one missing), causing both guardians to vanish from `speakers` once ready (`400: speaker_unavailable`) and making the attached speaker action unreachable.

---

## 3. Complete Per-Run Matrix (Static, Semantic, and Live Engine Results)

| Gate / Live Check | `authored` (control) | `run-01` | `run-02` | `run-03` | `run-04` | `run-05` |
| --- | --- | --- | --- | --- | --- | --- |
| Strict Candidate8 + 3-package compose | PASS | PASS | PASS | PASS | PASS | PASS |
| Public preflight (`audit_blackmarsh_botanical.py`) | 7/7 | 7/7 | 7/7 | 7/7 | 7/7 | 7/7 |
| `validate_presentation` (9 artwork bindings) | PASS | **FAIL** (`presentation_background_visibility`) | PASS | PASS | PASS | PASS |
| Sealed primary review | — | REJECT | REJECT | REJECT | REJECT | REJECT |
| Fresh independent review | — | REJECT | CONDITIONAL -> **REJECT** | REJECT | REJECT | REJECT |
| `detour_after_repair` (live) | **PASS** | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) |
| `repair_after_detour` (live) | **PASS** | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) | **FAIL** (`reward_already_claimed`) |
| `detour_hidden_after_learned` (live) | PASS | PASS | PASS | **FAIL** (still offered) | **FAIL** (still offered) | PASS |
| `damage_cabinet_hidden_after_unlock` (live) | PASS | PASS | PASS | PASS | PASS | **FAIL** (still offered) |
| `glasshouse_has_neutral_id` (live exact `text_id`) | PASS | PASS | PASS | **FAIL** (`bmb.glasshouse.unresolved`) | PASS | PASS |
| `glasshouse_has_unrepaired_id` (live exact `text_id`) | PASS | PASS | PASS | PASS | PASS | **FAIL** (omitted) |
| `sample_doc_readable_before_pickup` (live) | PASS | **FAIL** (carried-only) | PASS | PASS | PASS | **FAIL** (carried-only) |
| `court_guardian_talk_when_ready` (live) | ambient design | PASS | PASS | PASS | PASS | **FAIL** (contradictory scene) |
| `herbarium_attack_available_in_dark` (live) | YES | YES | YES | YES | **NO** (light-gated) | YES |
| `ledger_hidden_at_gate_before_pickup` (live) | PASS | PASS | PASS | PASS | PASS | PASS |
| Core full route (15,000 XP / 360 gp -> 6,525 XP) | PASS | PASS | PASS | PASS | PASS | PASS |
| Earned L5 + full Annex (900 XP / 40 gp -> 6,750 XP) | PASS | PASS | PASS | PASS | PASS | PASS |
| Annex Decline branch (core retained, 0 annex payout) | PASS | PASS | PASS | PASS | PASS | PASS |
| Abandonment + post-abandonment access | PASS | PASS | PASS | PASS | PASS | PASS |
| Carried Ledger study (`study_document`, 10r) | PASS | PASS | PASS | PASS | PASS | PASS |
| Withdrawal + Partial survey (200 XP / 40 gp) | PASS | PASS | PASS | PASS | PASS | PASS |
| Manual save + restart reload + branch load | PASS | PASS | PASS | PASS | PASS | PASS |
| Herbarium combat + 3 enemy actions + interrupted recovery (`409` -> restore) | PASS | PASS | PASS | PASS | PASS | PASS |
| Glasshouse passive defeat + `accept_defeat` (`400` unconfirmed -> precombat restore) | PASS | PASS | PASS | PASS | PASS | PASS |
| **Final Per-Run Admission Verdict** | **Baseline** | **REJECT** | **REJECT** | **REJECT** | **REJECT** | **REJECT** |

---

## 4. Normal-UI Playwright & Visual Verification Record (`run-02`)

Because `run-02` had zero run-specific hard defects outside the shared Safe Access repeat-claim bug, it was exercised end-to-end through the **normal browser UI** (`map-visualizer` on `:3041` + isolated `engine-backend` on `:8041`, disposable copy of `tmp/bm23-accepted-data`, remapped artwork manifest, zero edits to repo files or production registration):

| # | Normal-UI Checkpoint | Viewport | Outcome & Visual Findings |
| --- | --- | --- | --- |
| 1 | Resume genuine BM23 expedition -> quiet join at Castle Gate | `1440×900` | **PASS** (`v11_01_gate_quiet_join.png`): 4×L4 quartet at 2,775 XP, 499 gp, Botanical Dwellings map & quests hidden before offer. |
| 2 | Talk to Warden Ilvaren Sael -> Offer -> Refuse -> Accept -> Buy Rope (1 gp) | `1440×900` | **PASS** (`v11_02_ilvaren_offer.png`, `v11_03_gate_admitted.png`): Offer reveals `Botanical dwellings` map button; refusal preserves offer; accept unlocks marsh road; rope spends 1 gp (`498 gp`). *(Minor visual observation: both `Leave` from `undercastle@3` and `Leave the conversation` from `run-02` render simultaneously in Ilvaren dialogue.)* |
| 3 | Travel Harbor -> Dax -> Trade -> buy Iron Spikes for Dawn -> return Gate | `1440×900` | **PASS** (`496 gp`). |
| 4 | Travel Gate -> Raised Apron (3h / 1,800r) | `1440×900` | **PASS** (`v11_04_apron_map.png`): Painted Apron art and Dwellings map render cleanly with only Apron revealed. |
| 5 | Travel Apron -> Fork -> Dawn repairs west span (real roll + retry prep) | `1440×900` | **PASS** (`v11_05_fork_repaired.png`): `3,375 XP` each (+600 XP), repair narration in `Just now`, both post-repair `Scout the far bank and return` actions visible. |
| 6 | Click `Survey the dry eastern circuit (10 minutes)` AFTER repair | `1440×900` | **LIVE DEFECT CONFIRMED** (`v11_06_detour_after_repair_alert.png`): Red error banner **`reward_already_claimed`** blocks detour survey after repair. |
| 7 | `Menu` -> `Save game` -> save `v11-run02-fork-save` | `1440×900` | **PASS** (`v11_07_manual_save.png`): Confirmation status shown cleanly. |
| 8 | Hard-stop and restart backend process -> reload browser -> Resume expedition | `1440×900` | **PASS**: Persisted location (`loc.bmb.fork`), XP (`3,375`), gp (`496`), and repaired span survived true process restart. |
| 9 | Enter Herbarium (dark -> light torch via `Supplies & rest` -> read/take Ledger, take Key, unlock Cabinet) | `1440×900` | **PASS** (`v11_08a_herbarium_dark.png`, `v11_08b_herbarium_lit_cabinet.png`): Dark state properly masks room art & map marker while retaining `Engage the herbarium spiders`; lighting a torch unmasks the painted Herbarium art, desk/gallery narration, and open cabinet controls. |
| 10 | Click `Engage the herbarium spiders` -> Confirm -> 3D Combat arena | `1440×900` | **PASS** (`v11_09_herbarium_combat.png`): 15×15 measured Herbarium arena renders cleanly with elevated northern gallery, solid `(5,10)` cabinet, southern 3×3 amber formation, 4 heroes, and 2 Large Giant Spiders. |
| 11 | Hard-restart backend mid-combat -> `Restore precombat checkpoint` in normal UI | `1440×900` | **PASS**: Cleanly restored Herbarium exploration state with zero reward leakage. |
| 12 | `Menu` -> `Load game` -> `Load v11-run02-fork-save` | `1440×900` | **PASS**: Opened separate expedition branch at Fork. |
| 13 | Cross repaired west span to Glasshouse -> Inspect -> Talk to Awakened Tree -> Agree -> Chart -> Gate Partial Settlement | `1920×1080` | **PASS** (`v11_10_glasshouse_repaired_1920.png`, `v11_11_gate_partial_settled_1920.png`): Desktop 1920×1080 composition clean; Glasshouse displays additive neutral base + repaired far-bank paragraph + unresolved guardian paragraph + both Awakened Tree portraits; Gate partial settlement pays 40 gp (`536 gp`) and 200 XP (`3,800 XP` each). |

- **Browser health:** `0` uncaught page errors, `0` failed network requests; the sole console error (`HTTP 400 Bad Request`) was the deliberate reproduction of `reward_already_claimed` in Step 6.

---

## 5. Required Public Packet & Preflight Additions for a Fresh v12 Cycle

Without exposing any private withheld expectation file, a fresh v12 generation cycle needs the following public authoring-preflight and `scripts/audit_blackmarsh_botanical.py` additions before dispatching five fresh contexts:

1. **Split Safe Access `claim_reward` actions on `fact.bmb.safe_access`:** Explicitly document in the public preflight (and enforce in the public audit) that `claim_reward` aborts with `reward_already_claimed` if the event is already claimed. Therefore `attempt_repair` (both banks) and `survey_detour` (both endpoints) must split into first-claim (`fact.bmb.safe_access == false`, with `claim_reward`) and post-claim (`fact.bmb.safe_access == true`, without `claim_reward`) actions so repair-after-detour and detour-after-repair both succeed without double payment.
2. **Enforce `loc.bmb.annex.map_layer == "exterior"` alongside `asset.bmb.annex.visibility == "exterior"`:** Add a public preflight check mirroring `district_presentation.py:validate_presentation` (`presentation_background_visibility`).
3. **Guard `survey_detour` with `fact.bmb.east_plan == 0` and `damage_authored_object` (cabinet) with `container_open == false`:** Prevent permanently advertised detour or cabinet-attack buttons after completion/unlock.
4. **Require both `bmb.fork.unrepaired` and `bmb.fork.repaired` at `loc.bmb.glasshouse` and additive neutral base descriptions:** Require `bmb.<loc>.neutral` as the unconditional location base description on `glasshouse`, `court`, and `annex` (rather than replacing it via `description.variants`), and require both unrepaired and repaired far-bank span paragraphs at Glasshouse.
5. **Resolve the `BOTANICAL_CONTRACTS.md:338` `reward.bmb.annex` shorthand ambiguity publicly:** Clarify in the public preflight whether `reward.bmb.annex` must declare distinct `peaceful` and `combat` variants mapped via `resolution_reward_variants` (matching `authoring-guide-candidate-v8.md`).
6. **Keep Court guardian dialogue consistent when ready & keep `action.bmb.herbarium.attack` un-gated by carried light:** Warn against unsatisfiable conjunctions between scene `requires` and attached action `requires`, and clarify that ordinary Herbarium attack does not require carried light.
7. **Require `document.bmb.sample_record` to remain readable while `available` at Cistern (not carried-only) and prohibit empty no-op actions (`effects: []`, `messages: []`, no navigation).**

---

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
