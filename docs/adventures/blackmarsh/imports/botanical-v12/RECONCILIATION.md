# Botanical v12 Source-Only Acceptance Reconciliation

**Date:** 25 December 2026  
**HEAD evaluated:** `211c6536811501c530cc02384ac11bc43a574704` (tree `552bcb492ab02da67ad06a28f8bd404eb5ce6e28`; 34 pinned executable files — 32 byte-identical to BM33 plus current `engine-backend/adventure/loader.py` and `engine-backend/adventure/botanical_scene_declarations.py` — and all 3 dependency package pins verified via `check-freeze`)  
**Decision:** **REJECT all-five source-only admission gate (1/5 PASS, 4/5 REJECT).** Retain all five frozen v12 initial pairs byte-for-byte in `trials/procedure-v12/run-01`..`run-05` without repair, leave historical `botanical-v1`–`botanical-v11` completely untouched, and keep the published authored package (`docs/adventures/blackmarsh/imports/botanical-authored-v1/candidate.yaml`) as the registered runtime baseline.

**Milestone highlight:** **`run-03`** is the **first untouched source-only generated candidate in the Botanical v1–v12 series** to pass **100% of every gate** — strict Candidate8 CLI, 3-package composition, 14/14 public preflight audit, strict `validate_presentation(..., require_complete=True)`, both independent semantic reviews, all 5 live backend route suites (with zero shims), and 13/13 isolated normal-UI Playwright visual checkpoints across `1440×900`, `1920×1080`, and `1280×720` with `0` browser/HTTP errors.

---

## 1. Evidence Sources Reconciled

1. **Retention & transcript isolation audit:** All 5 fresh isolated `botanical_v12_generator` runs (`run-01`–`run-05`) completed with `0` forbidden tools, `0` forbidden reads, and `0` forbidden writes. All 10 frozen raw artifacts (`candidate.yaml` and `generation-report.md`) verified byte-for-byte identical against [retention.json](retention.json) before and after evaluation (`0` mismatches).
2. **Strict static validation, composition & public preflight audit:**
   - `scripts/adventure_candidates_v8.py static-validate --input-freeze --contract-freeze`: **5/5 PASS (exit 0)**.
   - Three-package `compose([blackmarsh_opening@1, blackmarsh_undercastle@3, blackmarsh_undercastle_l2@1, candidate])`: **5/5 PASS** (31 locations, 206 catalog assets, unique package fingerprints).
   - `scripts/audit_blackmarsh_botanical.py --input-freeze` (all 7 original v11 checks + all 7 locked v12 checks): **5/5 PASS — 14/14 checks on every run, 0 diagnostics** (confirming 100% adoption of every v12 preflight fix; `botanical-authored-v1` control passes 11/13 due to its known `reward.bmb.annex` `scene` shorthand and ambient Court agreement pattern).
3. **Presentation binding validation (`validate_presentation(..., require_complete=True)`):**
   - **`run-03`: PASS** (`asset.bmb.portrait.giant_spider` declares `visibility: dialogue`; all 9 asset requests map cleanly onto `engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json`).
   - **`run-01`, `run-02`, `run-04`, `run-05`: FAIL (`presentation_portrait_visibility`)** because all four set `visibility: revealed_interior` on their Giant Spider `role: portrait` asset request, whereas `engine-backend/adventure/district_presentation.py:242` enforces `request.visibility == 'dialogue'` unconditionally for every `role == 'portrait'` asset. (Counterfactually verified in memory that changing only portrait visibility to `dialogue` allows all 4 to pass `validate_presentation` cleanly, including `run-04`/`run-05`'s 11-asset declarations once duplicate `supplemental_assets` entries are omitted.)
4. **Sealed primary semantic review:** [primary-review-notes.md](primary-review-notes.md), sealed strictly before independent reviewer dispatch (`14,217` B, `SHA-256: 36aae6a2ae4ab4e846fc1ce5ff4b4fec175dc9edfbeeeaa85cbd940b97b9a2a9`). Verdict: **REJECT** (`run-03` PASS; `run-01`, `run-02`, `run-04`, `run-05` REJECT).
5. **Fresh independent read-only semantic review:** [independent-review.md](independent-review.md), produced by isolated read-only subagent `botanical_v12_independent_reviewer` (`4f219c1f-386c-41ed-b5c8-49d28fb23949`; `58,763` B, `SHA-256: 2e33610f856eca13f2873dbd45013781cf39e6f564aa52b2d64ab3e306aa5baf`; transcript audit: `176` `read_file` calls across `44` unique paths, `0` forbidden reads of `primary-review-notes.md`/`botanical-authored-v1`/`botanical-v11/*`/scratch files, `0` write/shell tools). Verdict: **REJECT** (`run-03` PASS; `run-01`, `run-02`, `run-04`, `run-05` REJECT).
6. **Live backend route suite across all 6 candidates (`botanical-authored-v1` positive control + `run-01`..`run-05`):** Executed on disposable copies of the genuine preserved BM23 accepted checkpoint (`fb77b4e6-be75-4ca7-8a5b-96bfec7a8d61`, revision 1053, 4×L4 quartet Ada/Ember/Dawn/Shade at 2,775 XP, 499 gp, clock 106,747). Tests strict unmodified `resume_campaign` first on every run, then runs all 5 route suites (full core 15,000 XP / 360 gp -> 6,525 XP each, `detour_after_repair`, `repair_after_detour`, earned L5, Annex 900 XP / 40 gp -> 6,750 XP each with `peaceful` variant, Annex Decline, Abandonment + post-abandonment access, carried Ledger `study_document`, Partial survey, manual save + true hard restart + branch load, Herbarium dark attack + combat + `409` interrupted recovery, Glasshouse passive defeat + `400` unconfirmed / confirmed `accept_defeat` precombat restore, and exact `text_id` checks). For `run-01`, `run-02`, `run-04`, `run-05`, after confirming strict `resume_campaign` fails with `400: presentation_portrait_visibility`, an explicitly labeled non-mutating in-memory portrait-visibility shim exercised the remaining gameplay suites without modifying any raw file.
7. **Isolated normal-UI Playwright visual verification (`run-03`, strict unmodified presentation):** Executed against dedicated non-default backend (`:8042`) and isolated Turbopack Next.js frontend (`:3042`) with a disposable copy of the BM23 accepted checkpoint and zero edits to repo registration or `:3000`/`:8000`. Exercised 13 end-to-end UI checkpoints across `1440×900`, `1920×1080`, and `1280×720` and personally inspected all 13 captured PNG screenshots (`tmp/visual-checks/v12_01`–`v12_12`).

---

## 2. Review Convergence & Resolution of Independent Open Questions

Both independent semantic reviews converged 100% on the overall **REJECT** verdict and every per-run verdict (`run-03` PASS; `run-01`, `run-02`, `run-04`, `run-05` REJECT) prior to live route execution. Combined static + live execution resolved all six open questions raised in [independent-review.md](independent-review.md) §5:

1. **Confirmed — `presentation_portrait_visibility` blocks live `resume_campaign` on 4/5 runs (`run-01`, `run-02`, `run-04`, `run-05`):**
   - Live `campaign_api.resume_campaign()` aborts immediately with `HTTP 400: presentation_portrait_visibility` on all four runs, and passes cleanly on `run-03` and `botanical-authored-v1`.
   - Root cause: v12's `AUTHORING_PREFLIGHT.md` added the `background` `map_layer`-to-`visibility` rule (`interior` -> `revealed_interior`) without stating `district_presentation.py:242`'s unconditional `role: portrait` -> `visibility: dialogue` invariant.
2. **Confirmed LIVE — `run-04` `on_talk` re-talk lockout (`400: quest_transition_rejected`):**
   - Both reviews independently caught `scene.bmb.gate_offer` and `scene.bmb.gate_annex_offer` combining `states: ['unavailable', 'offered']` with `on_talk: [transition_quest(from_states: ['unavailable'], to_state: 'offered')]`.
   - Live execution confirmed `run-04` aborts with `HTTP 400: quest_transition_rejected` on every re-talk to Warden Ilvaren Sael after refusal, failing 4 of 5 live route suites (`full_core_l5_annex_and_restart`, `repair_after_detour_and_glasshouse_texts`, `herbarium_interrupted_combat`, `glasshouse_passive_defeat`) and passing only `abandon_and_partial_survey` (which accepts on the first talk).
3. **Resolved — Independent Review Open Questions 1–6:**
   - **Q1 (`run-05` `loc.bmb.apron.rest.requires` cross-room `retained_web`):** Static Candidate8 CLI passes (`exit 0`), and `district_v8_operations.py:47-49` confirms the predicate evaluates `web.location == state.location` (`loc.bmb.apron`), making it vacuously `True` (a dead/misplaced cross-room guard; real binding-web rest refusal is engine-owned).
   - **Q2 (`run-04`/`run-05` `speaker: null` actions inside speaker scenes):** Static Candidate8 CLI passes (`exit 0`), and live execution passes on `run-05`.
   - **Q3 (`run-02`/`run-04`/`run-05` hardcoded `confirmation` on cabinet `damage_authored_object`):** Static Candidate8 CLI passes (`exit 0`); per `district.py:1213` (`confirmation = warning or action.confirmation`), this is a real UX/behavioral defect causing a spurious spider-alert confirmation prompt even after `encounter.bmb.herbarium` is resolved (`run-01` and `run-03` cleanly leave `confirmation: null`).
   - **Q4 (`run-04` `once: true` on `trigger: combat_resolved` callbacks):** Static Candidate8 CLI passes (`exit 0`).
   - **Q5 (Transitive `site.bm.castle` import in `run-01`/`run-03`/`run-05`):** Three-package composition passes identically (`31` locations, `206` catalog assets) across all 5 runs.
   - **Q6 (`run-03` strict presentation binding):** Confirmed **PASS** both statically (`validate_presentation(..., require_complete=True)`) and live (`campaign_api.resume_campaign` + all 5 backend route suites + 13/13 Playwright normal-UI checkpoints).
4. **Additional findings captured from independent review & visual inspection:**
   - Dark Herbarium resolved ambient scenes (`peaceful` / `combat_resolved`) in `run-01`, `run-02`, and `run-05` omit `carried_light` + `visual_witness: true`, allowing resolved prose to display alongside `bmb.herbarium.dark` on an unlit revisit (`run-03` and `run-04` properly gate them).
   - All five runs place `purchase_personal_supply` (`supply.bmb.rope`) in a `speaker: None, requires: always` scene at `loc.bmu.gate`, so `Buy rope for this hero (1 gold)` renders on Castle Gate before talking to Ilvaren (visually observed in `v12_01_gate_quiet_join.png`), and Ilvaren's composed dialogue displays both `Leave` (`undercastle@3`) and `Leave the conversation` (`v12_02_ilvaren_offer.png`), matching v11.

---

## 3. Complete Per-Run Matrix (Static, Semantic, and Live Engine Results)

| Gate / Live Check | `authored` (control) | `run-01` | `run-02` | `run-03` | `run-04` | `run-05` |
| --- | --- | --- | --- | --- | --- | --- |
| Strict Candidate8 CLI + 3-package compose | PASS | PASS | PASS | PASS | PASS | PASS |
| Public preflight (`audit_blackmarsh_botanical.py`) | 11/13 (baseline) | **14/14** | **14/14** | **14/14** | **14/14** | **14/14** |
| `validate_presentation(..., require_complete=True)` | PASS | **FAIL** (`presentation_portrait_visibility`) | **FAIL** (`presentation_portrait_visibility`) | **PASS** | **FAIL** (`presentation_portrait_visibility`) | **FAIL** (`presentation_portrait_visibility`) |
| Sealed primary / fresh independent review | — | REJECT / REJECT | REJECT / REJECT | **PASS / PASS** | REJECT / REJECT | REJECT / REJECT |
| Live strict `resume_campaign` (zero shim) | **PASS** | **FAIL** (`400: presentation_portrait_visibility`) | **FAIL** (`400: presentation_portrait_visibility`) | **PASS** | **FAIL** (`400: presentation_portrait_visibility`) | **FAIL** (`400: presentation_portrait_visibility`) |
| *Route coverage mode below* | *Strict (no shim)* | *In-memory portrait shim* | *In-memory portrait shim* | ***Strict (no shim)*** | *In-memory portrait shim* | *In-memory portrait shim* |
| Ilvaren offer -> refuse -> re-talk -> accept | PASS | PASS | PASS | **PASS** | **FAIL** (`400: quest_transition_rejected`) | PASS |
| `detour_after_repair` (live, 0 double XP) | PASS | PASS | PASS | **PASS** (also UI-verified) | blocked by Ilvaren re-talk | PASS |
| `repair_after_detour` (live, 0 double XP) | PASS | PASS | PASS | **PASS** | blocked by Ilvaren re-talk | PASS |
| `detour_hidden_after_learned` (live) | PASS | PASS | PASS | **PASS** (also UI-verified) | blocked by Ilvaren re-talk | PASS |
| `damage_cabinet_hidden_after_unlock` (live) | PASS | PASS | PASS | **PASS** (also UI-verified) | blocked by Ilvaren re-talk | PASS |
| Glasshouse exact `neutral` + `unrepaired` + `repaired` | PASS | PASS | PASS | **PASS** (also UI-verified) | blocked by Ilvaren re-talk | PASS |
| `sample_doc_readable_before_pickup` (live) | PASS | PASS | PASS | **PASS** | blocked by Ilvaren re-talk | PASS |
| `court_guardian_talk_when_ready` (live) | ambient design | PASS | PASS | **PASS** | blocked by Ilvaren re-talk | PASS |
| `herbarium_attack_available_in_dark` (live) | YES | YES | YES | **YES** (also UI-verified) | blocked by Ilvaren re-talk | YES |
| Core full route (15,000 XP / 360 gp -> 6,525 XP) | PASS | PASS | PASS | **PASS** | **FAIL** (`quest_transition_rejected`) | PASS |
| Earned L5 + full Annex (900 XP / 40 gp -> 6,750 XP, `peaceful`) | PASS (`scene`) | PASS (`peaceful`) | PASS (`peaceful`) | **PASS** (`peaceful`) | **FAIL** (`quest_transition_rejected`) | PASS (`peaceful`) |
| Annex Decline + Abandonment + Partial survey | PASS | PASS | PASS | **PASS** | Abandon/Partial PASS; Decline blocked | PASS |
| Manual save + true restart + branch load | PASS | PASS | PASS | **PASS** (also UI-verified) | blocked by Ilvaren re-talk | PASS |
| Herbarium combat (4 enemy events) + `409` interrupted recovery | PASS | PASS | PASS | **PASS** (also UI-verified) | **FAIL** (`quest_transition_rejected`) | PASS |
| Glasshouse passive defeat (`400` unconfirmed, 58 steps) + restore | PASS | PASS | PASS | **PASS** | **FAIL** (`quest_transition_rejected`) | PASS |
| Dynamic cabinet noise confirmation (`confirmation: null`) | PASS | PASS | WARN (static) | **PASS** | WARN (static) | WARN (static) |
| Dark Herbarium resolved scene light/witness gating | PASS | WARN (unlit) | WARN (unlit) | **PASS** | PASS | WARN (unlit) |
| **Final Per-Run Admission Verdict** | **Baseline** | **REJECT** | **REJECT** | **PASS** | **REJECT** | **REJECT** |

---

## 4. Normal-UI Playwright & Visual Verification Record (`run-03`, Strict Presentation)

`run-03` was exercised end-to-end through the **normal browser UI** (`tmp/v12-next-3042` on `:3042` + isolated `serve_v12_run03.py` on `:8042`, disposable copy of `tmp/bm23-accepted-data`, strict unmodified `validate_presentation(..., require_complete=True)`, zero repo/registration edits, zero portrait shim). Every single captured PNG under `tmp/visual-checks/` was opened and visually inspected:

| # | Normal-UI Checkpoint | Viewport | Outcome & Visual Inspection |
| --- | --- | --- | --- |
| 1 | Resume genuine BM23 revision-1053 expedition -> quiet join at Castle Gate | `1440×900` | **PASS** (`v12_01_gate_quiet_join.png`): 4×L4 quartet at `2775 XP`, `499 gp`, Day 8, Botanical dwellings map hidden before offer. *(Visual note: `Buy rope for this hero (1 gold)` renders in Gate explore panel before offer.)* |
| 2 | Talk to Warden Ilvaren Sael -> Offer | `1440×900` | **PASS** (`v12_02_ilvaren_offer.png`): Full survey + partial terms prose, `Botanical dwellings` map button revealed, `Accept`/`Decline` buttons clean. *(Visual note: composed `Leave` + `Leave the conversation` both shown.)* |
| 3 | `Decline for now` -> re-talk -> `Accept the survey commission` -> Buy Rope for Dawn (1 gp) | `1440×900` | **PASS** (`v12_03_gate_admitted.png`): Refusal preserves offer; re-talk accepts cleanly; `498 gp`. |
| 4 | Harbor -> Dax -> Trade -> buy Iron Spikes for Dawn -> Gate -> Raised Apron (3h) | `1440×900` | **PASS** (`v12_04_apron_map.png`): `496 gp`, painted Apron arrival art and Dwellings map with only `Raised apron` revealed. |
| 5 | Path Fork -> Dawn repairs west span (real roll + retry prep) | `1440×900` | **PASS** (`v12_05_fork_repaired.png`): `3375 XP` each (+600 XP), art switched to repaired plank span (`path_fork-repaired-v1.png`), repair narration in `JUST NOW`, both post-repair `Scout the far bank and return (2 minutes)` actions visible. |
| 6 | Click `Survey the dry eastern circuit (10 minutes)` AFTER repair (`detour_after_repair`) | `1440×900` | **PASS — v11 BLOCKER FIXED** (`v12_06_detour_after_repair_success.png`): Clean detour narration in `JUST NOW`, **zero `reward_already_claimed` error banner**, XP unchanged at `3375 XP`, and detour button cleanly removed. |
| 7 | `Menu` -> `Save game` -> save `v12-run03-fork-save` | `1440×900` | **PASS** (`v12_07_manual_save.png`): Emerald status confirmation rendered cleanly. |
| 8 | True hard backend process kill & restart -> reload browser -> Resume -> Enter Herbarium in DARK | `1440×900` | **PASS** (`v12_08a_herbarium_dark.png`): Persisted Fork state survived true OS-level process restart; dark Herbarium cleanly masks both room painting and map thumbnail black while keeping `Engage the herbarium spiders` and `Room map` available. |
| 9 | Light torch (`Supplies & rest` + `Equipment & carried items` Ada flail/torch) -> take cabinet key -> unlock cabinet | `1440×900` | **PASS** (`v12_08b_herbarium_lit_cabinet.png`): Painted Herbarium art unmasked (`herbarium-v1.png`), additive lit/gallery/ledger/spider narration clean, cabinet opened, and `Strike the locked cabinet` vanished. |
| 10 | Click `Engage the herbarium spiders` -> `Confirm` -> 3D Combat arena | `1440×900` | **PASS** (`v12_09_herbarium_combat.png`): Measured 15×15 R3F Herbarium arena renders cleanly with elevated northern gallery, solid `(5,10)` wooden cabinet, southern amber 3×3 formation, 4 heroes with torch glow, and 2 Large Giant Spiders (`giant_spider_natural`). |
| 11 | Hard-restart backend mid-combat -> `Restore precombat checkpoint` -> `Menu` -> `Load game` -> `Load v12-run03-fork-save` -> Cross repaired west span to Glasshouse | `1920×1080` | **PASS** (`v12_10_glasshouse_repaired_1920.png`): Clean precombat recovery and branch load; 1920×1080 Glasshouse shows painted art, **both** Awakened Tree portraits (`Western glasshouse alder`, `Eastern glasshouse alder`), and all three additive paragraphs (`bmb.glasshouse.neutral` + `bmb.glasshouse.unresolved` + `bmb.fork.repaired`) plus both post-repair scouts. |
| 12 | Inspect boundary -> Talk to `Western glasshouse alder` -> Agree -> Chart -> Return Gate -> Partial Settlement | `1920×1080` | **PASS** (`v12_11_gate_partial_1920.png`): `536 gp` (+40 gp), `3800 XP` across all four heroes (+225 Glasshouse + 200 Partial), crisp partial settlement summary in `JUST NOW`. |
| 13 | Desktop compact viewport layout check at Castle Gate | `1280×720` | **PASS** (`v12_12_gate_1280.png`): Clean three-column desktop fit with legible copy and zero clipped controls. |

- **Browser health:** **`0` console errors, `0` uncaught page errors, `0` failed network requests (`>= 400`).**

---

## 5. Required Public Packet & Audit Additions for a Fresh v13 Cycle

Without exposing any private withheld expectation file, only **four focused additions** to the public preflight and `scripts/audit_blackmarsh_botanical.py` are needed before dispatching a fresh v13 five-run cycle:

1. **Enforce `role: portrait` -> `visibility: dialogue` (`presentation_portrait_visibility`):** Explicitly document in `AUTHORING_PREFLIGHT.md` and check in `scripts/audit_blackmarsh_botanical.py` that **every** `role: portrait` asset request must declare `visibility: dialogue` — including non-speaking interior creatures (`actor.bmb.spider_1`, `actor.bmb.spider_2`) — matching `district_presentation.py:242`.
2. **Enforce strict `on_talk` quest-transition guard separation:** Document and audit that any scene carrying `on_talk: [transition_quest(from_states: ['unavailable'], ...)]` must restrict `scene.requires` strictly to `states: ['unavailable']` (never `['unavailable', 'offered']`), so refusal, deferral, or dialogue dismissal followed by re-talk never crashes with `quest_transition_rejected`.
3. **Audit dynamic cabinet noise preview & valid rest guards:** Document and check that cabinet `damage_authored_object` leaves `confirmation: null` (letting `district.py:1207-1213` display `bmb.confirmation.cabinet.noise` only while `encounter.bmb.herbarium == 'unresolved'`) and that `loc.bmb.apron.rest.requires` does not include cross-room `retained_web` predicates (which evaluate vacuously at `loc.bmb.apron`).
4. **Gate dark Herbarium resolved ambient scenes on light + visual witness (and align asset-set scope):** Check that `scene.bmb.herbarium` `peaceful` and `combat_resolved` ambient scenes require `carried_light` + `visual_witness: true`, and optionally clarify the 9-asset request convention (leaving `fork`/`east_walk` backgrounds to presentation `supplemental_assets`) and Ilvaren-scoped `supply.bmb.rope` placement for strict quiet-join cleanliness.

---

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
