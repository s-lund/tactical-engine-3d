# Botanical v11 Source-Only Acceptance — Root Causes & Engineering Learnings

**Date:** 5 December 2026

## Key Findings

1. **Public preflight and static validation are not enough when runtime effect preflight has strict once-only semantics:**
   - All five frozen v11 initials passed Candidate8 strict static validation, three-package composition, 7/7 public preflight checks, 114 selected declaration comparisons, and partial-survey entry/resume — yet **all five failed live** on `detour_after_repair` and `repair_after_detour` with `HTTP 400: reward_already_claimed`.
   - Root cause: `_DistrictSessionBase._preflight()` (`engine-backend/adventure/district.py:585`) rejects any `claim_reward` effect whose event is already in `state.claimed_rewards`, and neither `DistrictV7OperationsMixin` nor `DistrictV8OperationsMixin` suppresses duplicate status-preserving milestone claims. Because the public v11 preflight did not tell generators to split `attempt_repair` and `survey_detour` on `fact.bmb.safe_access == false/true`, every single generator emitted unconditional `claim_reward(reward.bmb.safe_access)` on all four actions.
   - Fix for v12: add this requirement to the v12 public preflight and `scripts/audit_blackmarsh_botanical.py` before dispatching fresh contexts. Never repair raw trial outputs.

2. **Presentation validation (`validate_presentation`) must be part of the public preflight:**
   - `run-01` passed `audit_blackmarsh_botanical.py`'s `outdoor_annex_art` check (which checked `asset.bmb.annex.visibility == "exterior"`) while leaving `loc.bmb.annex.map_layer == "interior"`. `district_presentation.py:validate_presentation` rejects that mismatch with `presentation_background_visibility`.
   - Fix for v12: check `loc.bmb.annex.map_layer == "exterior"` in the public preflight alongside the asset visibility check.

3. **Live playtesting + exact `text_id` checks caught subtle gaps that substring heuristics missed:**
   - Loose text-substring assertions initially masked `run-03`'s replacement of `bmb.glasshouse.neutral` (because `bmb.glasshouse.unresolved` shared the phrase `"low stone borders"`) and `run-05`'s omission of `bmb.fork.unrepaired` at Glasshouse (because `bmb.glasshouse.neutral` contained `"broken"`). Checking exact `description.id` and `paragraph.id` immediately caught both live.
   - Normal-UI Playwright verification on `run-02` also revealed that Ember's 559-round torch from BM23 expires during the 1,800-round marsh walk to Apron (properly triggering dark-room masking in Herbarium until a fresh torch is lit via `Supplies & rest`), and visually confirmed the raw `reward_already_claimed` error banner on `detour_after_repair` plus duplicate `Leave` / `Leave the conversation` buttons in Ilvaren's composed dialogue.

4. **Windows sandbox testing detail for in-process FastAPI checks:**
   - `TestClient(app)` hangs inside the Windows sandbox because `socket.socketpair()` blocks; calling `campaign_api` functions directly in-process with `session_runtime._current` and a disposable `JsonStore` exercises the exact production transaction, SQLite store, and manual-save code paths without sockets, while isolated non-default-port `uvicorn` + `next dev` + Chromium Playwright runs verify the full HTTP/WebGL/HUD stack outside the sandbox.

---

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
