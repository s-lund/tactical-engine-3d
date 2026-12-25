# Prompts — Drowned Mill fixture 001

Date: 2026-08-21

## Source

`story/fixture-drowned-mill.md` (Parts 0–6). Build order: feed Part 2 into the runtime by hand; do not start with the parser.

## Parent instruction (abridged)

Read everything in `story/`. Build what it describes end to end. Backend is source of truth (REST `/game/init`, `/game/state`, `/game/action`). Visualizer is dumb. SRD 5.2 for combat math. Do not invent a parallel game system. Do not git commit unless asked.

## Grill

tactical_skills MCP was not connected. The fixture specified ownership, victory, sluice solutions, and arena shapes. Implemented without waiting. Remaining gaps are listed in `learnings/2026-08-21-drowned-mill-runtime.md` (Cover math, derived sprites, parser).
