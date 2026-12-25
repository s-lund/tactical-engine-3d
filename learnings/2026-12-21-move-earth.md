# Move Earth (TKT-107)

## Contract recorded before implementation

- **pdf** — Spell Descriptions → Move Earth, rules/SRD_CC_v5.2.pdf p. 151.
  Druid, Sorcerer and Wizard level 6 Transmutation spell, selected through
  ordinary preparation. One action and one legal slot on commitment, V/S/M
  (miniature shovel), no separate use limit, ritual, attack, save or damage.
  Concentration lasts up to 1,200 rounds. Each change completes after 100
  rounds, when the caster may choose another area without another slot.
  Range 120 ft, up to 40 ft per side, vertical change at most half the
  longest side. Plants travel with soil. Rock and buildings can shift.
  Completed changes persist. Interrupted work has no partial effect.
- **user** — Use named raise, lower, trench, wall, pillar and level presets.
  Only authored dirt, sand, clay and clearly earthen outdoor areas qualify.
  Leave stone intact. Shift structures and collapse only unstable ones
  that lose support. A1 in docs/c5-l4-l6-spell-adaptations.md bounds world
  changes to authored locations and arenas on the shared campaign clock.
- **common-sense** — Use move_earth for the ability and icon, existing
  spell controls and backend area preview, grid targeting at five feet per
  square, native terrain layers and logs. No projectile or creature target.
  Rejected choices and cancellation spend nothing.

## Verification & polish notes (2026-12-21)

- **Slot check:** `resolve_move_earth` now uses `has_l4_l6_slot(caster, 6)` so
  higher-rank slots remain legal per SRD 5.2.
- **LOS / visibility refresh:** `tick_move_earth` calls
  `session._refresh_visibility()` immediately after `complete_change` and
  `session._refresh_area_projection()`, so undermining and collapsing an
  occluding unstable structure (such as `cracked_menhir`) updates `has_clear_ray`,
  `observer_sees_target`, `visible_cells`, and `visible_unit_ids` on the same tick
  (`test_collapsing_occluding_structure_restores_los_and_refreshes_visibility`).
- **Live Playwright visual check (`1280x720`, isolated ports `8098`/`3098`,
  disposable `ENGINE_DATA_DIR`):** Verified `prepare_earth_sorcerer` ("Terra",
  level 11 Sorcerer) in `docs/visual/move_earth/move_earth_tray.png` (custom
  `move_earth.png` 256×256 HTTP 200, 1 6th-level slot left) and
  `docs/visual/move_earth/move_earth_result.png` (after casting on `(6, 6)` and
  selecting `Raise`: 0 6th-level slots left, action spent, 1,200-round
  Concentration badge + overhead icon, and log entry `"Terra starts reshaping
  the ground at (6, 6). Raise takes 100 rounds."`, with 0 console/page/HTTP
  errors).
