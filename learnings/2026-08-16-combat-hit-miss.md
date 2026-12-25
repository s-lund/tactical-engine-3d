# Combat playback and half-MP melee (2026-08-16)

## Decision

Backend resolves melee (cost `movement_max / 2`, hitchance `clamp(50 + attack - defense, 5, 95)`, d100). The visualizer plays a `kind: "combat"` playback on the same queue as walks: same attack pose on hit or miss, defend on miss, hit on connect. Sounds differ. Pose sheets ship for the current roster (fighter, mage, cleric, goblin loadouts, skeleton). Missing sheets still keep idle and use a world-XZ lunge / red recoil / brace scale.

## Combat cell vs idle bbox

Idle check is tight (center x ±3, height ±4) because the silhouette is a planted figure. Combat poses extend a weapon, so `check_sheet.py --pose attack|defend|hit` allows a looser opaque bbox (center x ±10, height ±12, top ±8) while the **foot pad stays 15px**. Wide lunges still fail: the stitcher width-limits, the figure shrinks below target height, and the pose looks like it is sitting in the cell. Regen **compact planted** strikes that are taller than they are wide. Keep the spear/staff near the body on North so bbox center does not drift.

## Why a unified queue

Attacks of opportunity (later) must splice a combat beat into a walk. Separate combat timers would not compose. `settle_move` / `settle_combat` advance the same `_playback_queue`. HP applies when the combat playback becomes current; `hp <= 0` units stay until `settle_combat` so the hit pose can play.

## Visual

`strike_tiles` are a backend subset of reachability (leftover MP still pays for a swing). Inner cyan rim, not a second hover model. Attackable enemy tiles use a warm ring and ground-plane picking so tall billboards do not steal the click.
