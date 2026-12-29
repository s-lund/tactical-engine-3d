# Regional Combat Downed-Hero Recovery & SRD 5.2 Victory/Rest Rules

Date: 26 December 2026.

## Symptom

1. **Downed heroes stayed unconscious forever after conceding or withdrawing from a regional fight.**
   Across all seven Blackmarsh regional arcs (`borders`, `legacy`, `raven`, `vasan`, `smoking_bay`, `ostrobard`, `dragon_mountain`), any hero who had dropped to 0 HP when a regional battle was conceded, withdrawn from, or lost came out at `1 HP` while still carrying `downed`, `incapacitated`, `prone`, `unconscious`, and the `zero_hp` status source. In subsequent fights they had no reachable tiles and no legal actions; a Long Rest at Castle Blackmarsh restored full HP without clearing consciousness, and if the entire party was down, Castle Blackmarsh refused Long Rest with `eligible_exploration_party_required`, softlocking the expedition.
2. **Won regional fights and camp/sanctuary rests mishandled 0-HP heroes inconsistently across regions.**
   - After a won regional fight, an unstable 0-HP hero stayed at 0 HP without an in-region healing or Medicine/Stabilize intent (`_require_ordinary_intent_compatible` blocks ordinary exploration healing inside an active region), so the next travel leg or camp rest called `services.elapse(...)` and ran unassisted Death Saving Throws every 6 seconds (~40.5% chance of silent death).
   - Regional rests in `campaign_arcs.py` checked `u.hp > 0` *after* `services.elapse(...)` instead of before, allowing a 0-HP hero who woke to 1 HP mid-rest after `1d4` hours to receive full Long Rest recovery (contradicting `district_services.rest()` and SRD 5.2).
   - `campaign_arcs_smoking_bay.py`, `campaign_arcs_ostrobard.py`, and `campaign_arcs_dragon_mountain.py` bypassed the 1-HP prerequisite by emitting `hero_updates[hid] = ArcHeroDelta(hp=u.hp_max)` for living 0-HP heroes on `long_rest`, and `adventure/legacy_operations.py` (`take_rest`) healed 0-HP heroes because `LegacyHeroState.is_living()` did not check `hp > 0`. Worse, `campaign_arcs_legacy.py` emitted `hero_updates` for every hero unconditionally, overwriting natural `1d4`-hour recovery back to `0 HP` after `services.elapse(...)`, and `_apply_resource_delta` never called `recover_consciousness` on `hero_updates`.

## Root Cause

- `engine-backend/campaign_arcs.py::_apply_resource_delta` updated `u.dead = False` and `u.hp = max(1, min(u.hp_max, 1))` inside the `recover_all_downed_to_1hp` branch without calling `srd.dying.recover_consciousness(u)` (as `game.py::_stand_up` does in combat) or `adventure.resources.stand_outside_combat(u)`.
- The same omission existed in `delta.hero_updates` (affecting shrine restoration such as Vasan's `tavis_restore`), and `recover_all_downed_to_1hp` ran *after* `services.elapse(...)`, which could tick death saves or flip `mode` to `defeated` during Raven's 1-round Hydra Cave withdrawal.
- If a hero had been drained to `hp_max == 0` (e.g., Life Drain), setting `hp = 1` without restoring at least `1` point of `hp_max` left `hp > hp_max`.
- Victory settlement in `_apply_combat_settlement_via_adapter` left surviving 0-HP heroes unstable even though regional arcs have no out-of-combat Medicine/Stabilize or healing command.
- `_apply_resource_delta` did not snapshot eligible rest participants (`u.hp > 0 and not u.dead`) before `services.elapse(...)`.

## SRD 5.2 Grounding & Decisions

- **Playing the Game -> Damage and Healing -> Dropping to 0 Hit Points** (Falling Unconscious, Death Saving Throws, Stabilizing a Character; pp. 17–18, `rules/SRD_CC_v5.2.pdf`):
  - A creature at 0 HP remains Unconscious until it regains any Hit Points; regaining any Hit Points ends the zero-HP Unconscious source and resets death save counters.
  - Winning combat does not heal a 0-HP hero. A Stable creature stays at 0 HP and Unconscious, stops making Death Saving Throws, and regains `1 Hit Point` after `1d4` hours.
- **Rules Glossary -> Unconscious (p. 191) & Prone (p. 186)**, `rules/SRD_CC_v5.2.pdf`:
  - Ending Unconscious leaves the creature Prone; outside combat, `adventure/resources.py::stand_outside_combat` clears Prone when a conscious hero can move (player decision recorded in [2026-09-30-prone-after-recovery.md](2026-09-30-prone-after-recovery.md)).
- **Rules Glossary -> Short Rest (p. 187) & Long Rest (p. 185)**, `rules/SRD_CC_v5.2.pdf`:
  - *"To start a Short Rest, you must have at least 1 Hit Point."*
  - *"To start a Long Rest, you must have at least 1 Hit Point."*
- **Approved regional adaptations (26 December 2026):**
  *Point 1 was replaced on 28 December 2026: after a victory they wake at 1 HP. See [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md).*
  1. On a **won** regional battle, surviving living 0-HP heroes stay at `0 HP` and Unconscious and are auto-stabilized (`srd.dying.stabilize`, rolling `1d4` hours) by their victorious allies so later travel or camp time cannot kill them with unassisted death saves. Truly dead heroes remain dead.
  2. All seven regional arcs follow strict SRD 5.2 rest eligibility matching Castle Blackmarsh (`adventure/district_services.py::rest`): rest participants (`hp > 0 and not dead`) are snapshotted *before* `services.elapse(...)`. A Stable 0-HP hero naturally wakes to `1 HP`, conscious and standing, after `1d4` hours during an 8-hour Long Rest (without receiving that rest's full HP/slot recovery) and can act in the next fight or benefit from the next rest.

## Fix

- `engine-backend/campaign_arcs.py`:
  - Added `_restore_conscious_state(unit)` calling `srd.dying.recover_consciousness(unit)` and `adventure.resources.stand_outside_combat(unit)` (preserving unrelated magical `sleep` sources).
  - Applied `delta.recover_all_downed_to_1hp` before `services.elapse(...)`, clearing `dead`, `death_round`, `death_cause = "unknown"`, and `st.native_corpse_stamps` (so revivals never trip `campaign_corpse_provenance`), ensuring `hp_max >= 1` (decrementing `hp_max_reduction` if drained to 0), syncing `records[hid]`, and calling `_restore_conscious_state(u)`.
  - Called `_restore_conscious_state(u)` when `delta.hero_updates` leaves a living hero with `hp > 0`, and `stand_outside_combat(u)` after `services.elapse(...)`.
  - Added `_stabilize_downed_party_on_victory(state, rng)` in `_apply_combat_settlement_via_adapter` when `won=True`.
  - Snapshotted `rest_participants` before `services.elapse(...)` so `rest_recovery` (`short` / `long`) applies only to heroes who started the rest with `hp >= 1`.
- `engine-backend/campaign_arcs_smoking_bay.py`, `campaign_arcs_ostrobard.py`, `campaign_arcs_dragon_mountain.py`: removed the 0-HP `hero_updates` full-heal bypass on `long_rest`.
- `engine-backend/adventure/legacy_operations.py` & `engine-backend/campaign_arcs_legacy.py`: skipped `h.hp <= 0` in `take_rest` (Short and Long Rest) and emitted `hero_updates` only for fields actually changed by the command so `services.elapse(...)` natural recovery is never overwritten back to `0 HP`.

## Verification

- Added `engine-backend/tests/test_regional_downed_recovery.py` (14 tests) covering Borders, Ostrobard, Raven (Hydra Cave 1-round retreat), Vasan (`tavis_restore`), Smoking Bay, Dragon Mountain, and Legacy: concede, withdraw, natural defeat, Castle Long Rest afterwards, verified Move + Action in the next fight, won-fight auto-stabilization, Short/Long Rest eligibility, and unrelated `sleep` preservation.
- Ran 120 targeted tests across 12 regional/dying/prone suites (all 120 passed), `scripts/check_invariants.py`, `scripts/text_assets.py`, and an isolated live HTTP API playtest on dedicated port `8096` with real enemy AI combat across Borders and Ostrobard.
- Ran `scripts/verify.py --changed` (272 backend files across 16 workers); the only failures were pre-existing on `132bf86` or worktree-only (`map-visualizer/node_modules` absent in the fresh worktree, missing git object `19d20985` in `test_campaign_arc_migration.py`, and pre-existing `test_c5_magic_jar.py` failures reproduced on clean `HEAD`).

## Rule

Any server path that raises a hero's HP from `0` to `>= 1` outside combat must clear zero-HP state through `srd.dying.recover_consciousness` (plus `stand_outside_combat` at exploration boundaries), and any rest implementation must snapshot the SRD 5.2 `>= 1 HP` participant set *before* elapsing rest duration.

This work includes material from the System Reference Document 5.2 ("SRD 5.2") by Wizards of the Coast LLC; see [NOTICE](../NOTICE).
