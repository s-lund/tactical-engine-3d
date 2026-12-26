# Botanical v12 Source-Only Acceptance — Root Causes & Engineering Learnings

**Date:** 25 December 2026

## Key Findings

1. **All 7 v12 public preflight clarifications and audit checks eliminated every v11 failure mode (5/5 adoption), producing our first clean end-to-end source-only pass (`run-03`):**
   - Every fresh v12 run (`run-01`–`run-05`) passed `14/14` checks in `scripts/audit_blackmarsh_botanical.py --input-freeze` with `0` diagnostics — fixing `detour_after_repair` and `repair_after_detour` (split `claim_reward(reward.bmb.safe_access)`), `loc.bmb.annex` `map_layer: exterior`, detour/cabinet completion guards, additive neutral bases + Glasshouse far-bank narration, `reward.bmb.annex` `peaceful`/`combat` variants, Court ready speakers, un-gated dark Herbarium attack, and pre-pickup `document.bmb.sample_record`.
   - Untouched `run-03` became the first source-only generated candidate in the Botanical v1–v12 series to pass every gate end-to-end without edits: strict Candidate8 CLI, 3-package composition, 14/14 audit, strict `validate_presentation(..., require_complete=True)`, both sealed primary and fresh independent semantic reviews, all 5 live backend route suites on the preserved BM23 accepted checkpoint (zero shim), and 13/13 isolated normal-UI Playwright checkpoints (`1440×900`, `1920×1080`, `1280×720`, `0` browser/HTTP errors).

2. **Documenting one presentation visibility rule without stating the sibling rule caused a 4/5 regression (`presentation_portrait_visibility`):**
   - In v11, all 5 runs happened to write `visibility: dialogue` on both portraits. In v12, adding the explicit `background` `map_layer`-to-`visibility` rule (`interior` -> `revealed_interior`) to `AUTHORING_PREFLIGHT.md` without also documenting `district_presentation.py:242`'s unconditional `role == 'portrait' -> visibility == 'dialogue'` invariant caused 4/5 fresh runs (`run-01`, `run-02`, `run-04`, `run-05`) to assign `visibility: revealed_interior` to the non-speaking interior Giant Spider portrait.
   - Because `validate_candidate_v8` does not check portrait visibility, all 4 passed static CLI and `14/14` public audit yet crashed live `campaign_api.resume_campaign` with `HTTP 400: presentation_portrait_visibility`.
   - Fix for v13: state `role: portrait -> visibility: dialogue` explicitly in `AUTHORING_PREFLIGHT.md` and check it directly in `scripts/audit_blackmarsh_botanical.py`.

3. **Fresh independent semantic review caught three subtle defects beyond the primary review:**
   - Both reviews independently caught `presentation_portrait_visibility` (4/5) and `run-04`'s catastrophic `on_talk` lockout (`scene.bmb.gate_offer` & `scene.bmb.gate_annex_offer` matching `[unavailable, offered]` while `on_talk` transitions from `['unavailable']`, verified live as `HTTP 400: quest_transition_rejected` on every re-talk after refusal).
   - The isolated read-only independent reviewer (`176` reads, `0` forbidden paths) additionally caught: (a) `run-05`'s vacuous cross-room `retained_web` guard in `loc.bmb.apron.rest.requires` (always `True` at `loc.bmb.apron` under `district_v8_operations.py:48`), (b) hardcoded static `confirmation` on cabinet `damage_authored_object` in `run-02`/`04`/`05` (overriding `district.py:1213`'s dynamic unresolved-only noise preview), and (c) unlit dark Herbarium resolved scenes in `run-01`/`02`/`05`.

4. **Isolated Next.js + Playwright verification beside a live `:3000`/`:8000` workspace:**
   - Running a second `next dev` directly inside `map-visualizer/` would collide on `.next/dev/lock` with an active `:3000` server. Staging a disposable copy under gitignored `tmp/v12-next-3042/` with uppercase `C:\` junctions to `node_modules` and `public`, setting `turbopack: { root: 'C:\\Users\\big10\\projects\\tactical-engine-3d' }` only inside that temp copy's `next.config.ts`, and waiting on `CampaignHUD`'s `Menu` button re-enable (`busy === false`) provided clean, zero-flake normal-UI Playwright visual checks on `:3042`/`:8042` without disturbing `:3000`/`:8000` or mutating `map-visualizer/`.

---

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
