# All-down stable-party recovery UX (Drowned Mill & Hollowbeck) — 2026-11-24

## Grill decisions (user-approved)

1. **Concession outcome:** Confirming `Accept defeat…` in Drowned Mill or Hollowbeck rewinds directly to the precombat exploration checkpoint (matching Blackmarsh's `Accept defeat`), **and** `Menu → Load game` (including legacy `import-party`) is permitted while every hero in an active `WorldSession` combat is at 0 HP.
2. **Trigger predicate:** Available whenever every hero in `WorldSession` combat is at 0 HP (and no `pending_decision` is active). SRD 5.2 death saving throws and stabilization rules (`rules/SRD_CC_v5.2.pdf`; see `NOTICE`) remain unchanged; players may still keep ending turns.
3. **Scope:** Drowned Mill and Hollowbeck (`WorldSession`) only. Standalone sandbox remains unchanged; Blackmarsh's normal three-package campaign already supplies campaign-scoped `Accept defeat`, and frozen BM12 v2 contract behavior (`test_opening_fights_never_offer_accept_defeat`) is untouched.

## Changes

- **Backend (`engine-backend/models.py`, `game.py`, `adventure/world.py`, `party_api.py`, `main.py`):**
  - Added `AcceptDefeatOffer` on `GameState` and `AcceptDefeatAction` in `GameAction`.
  - `WorldSession` captures an in-memory precombat checkpoint `(WorldSnapshot, rng state, party CharacterRecord copies)` before exploration actions that enter combat (and as a fallback inside `_start_combat`) and clears it on `_restore` / `_finish_combat`.
  - Added `WorldSession.party_all_down_in_combat()`, `WorldSession.can_accept_defeat()`, and `WorldSession._accept_defeat()` (requires `confirmed=True`, refuses while any hero has `hp > 0` or a `pending_decision` is open, restores exact precombat state/RNG/records without setting `flag.party_wiped` or `quest_failed`, and autosaves the restored exploration checkpoint via `_game_action`).
  - `require_exploration(allow_all_down_recovery=True)` permits `POST /saves/{id}/load`, `load_party_save`, and `POST /saves/{id}/import-party` only while every hero in `WorldSession` combat is at 0 HP. Standing mid-combat loads, `POST /saves`, `POST /game/start`, and `POST /parties/{id}/adventures` remain rejected (`409`).
  - `GameSession.apply()` rejects `AcceptDefeatAction` in standalone sandbox mode.
- **Frontend (`map-visualizer/lib/types.ts`, `map-visualizer/app/page.tsx`):**
  - Unified the `<section aria-label="Defeat">` confirmation banner to support both Blackmarsh campaign `accept_defeat` and `WorldSession` `state.accept_defeat` (two-step `Accept defeat…` → `Confirm` / `Cancel`, disabled during active playback/pending requests, reset on `End Turn`, `Menu`, and play entry).
  - Adjusted width (`min(24rem, calc(100%-2rem))`) and non-campaign top offset (`top-4`) after live `1280×720` Playwright inspection caught a slight left-edge overlap with the selected-unit status card.
- **Tests (`engine-backend/tests/test_world_all_down_recovery.py`):**
  - Covers standing/partial-down refusal, unconfirmed refusal, pending-decision refusal, exact precombat snapshot + RNG restoration, uncleared encounter re-entry, unchanged death-save turns and 1-HP recovery clearing the offer, standalone sandbox refusal, and REST API `409` standing vs `200` all-down `Load game` and `Accept defeat` persistence.

## Player-facing copy review (same-agent writing/editorial pass)

Reviewed by the implementing agent against `docs/writing/guide.md` (no independent reviewer claimed; UI/Python strings not yet backed by a generic catalog consumer):
- Reused Blackmarsh's approved concession label (`Accept defeat…`) and confirmation (`Accept defeat? This fight ends as a loss, and the party returns to where it stood before the fight began. Everything since then is undone.`) for exact consistency across adventures.
- Banner prompt for Drowned Mill / Hollowbeck truthfully distinguishes whether a save is available: `"Every hero is down. You may keep ending turns, open Menu to load a save, or concede this fight."` (when `state.save_id || saves.length > 0`) vs `"Every hero is down. You may keep ending turns, or concede this fight."` (debug sessions with no saves). Confirmed clear, concise, non-deceptive, and cleanly wrapped at both `1440×900` and `1280×720`.
