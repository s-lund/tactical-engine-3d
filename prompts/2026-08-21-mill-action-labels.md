# Prompts — Mill explore action button copy

Date: 2026-08-21

## Task

Player-facing mill action buttons must be short normal English. Backend owns `WorldActionView.label`. Do not interpolate IR via/ids (`stair_down`, `ladder`, `passage_west`, `low_arch`, `interactable.drive_shaft`). Do not add a frontend via→English map. Do not commit. Do not start the parser, Part 5 lore, or arena tile textures.

## Register (locked)

Examples, adjust to fit: “Go down to the Grain Store.” “Climb up to the Mill Loft.” Omit the period if existing HUD buttons have none. Keep them short.

## Visual check

Playwright MCP `playwright` only. Mill Floor plus one other room. Read the PNG. If `stair_down` or “Go ladder to” is visible, fix and shot again.
