# Backend-owned log_new heading

Date: 2026-08-21

## Player report

The explore HUD badge said **JUST NOW** for every latest log batch. Wren’s facts, room travel, and combat-start lines all wore the same label.

## Fix

- Backend field: `world.log_new_heading` (string or null) on the current `log_new` batch.
- Visualizer paints that heading; null/empty hides the badge. No client fallback to “Just now”.
- Mill kinds: NPC talk → `Information from {given name}`; discoveries → `You just learned`; travel → `You entered`; combat start → `The fight begins`.
- Perception contract (no mill caller, no extra unit): `{character} suddenly realizes` via `note_realization` / `suddenly_realizes_heading`.
- Travel that starts a fight skips the redundant room-name line so the batch is the combat note only.

## Policy

All-adventures rule in PLAN.md **Adventure presentation**. Future fixtures emit headings; they do not dump IR ids.
