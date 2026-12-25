# Prompt log: combat log and Sneak Attack

## Implementation prompt (core)

Implement a visible combat log and SRD-aligned sneak attack. Grill already answered; do not re-grill; do not git commit.

Locked:

1. Combat log lives where the story log already lives. Combat lines a different text color from story/flavor.
2. Log attack resolution (d20, modifiers, vs AC, hit/miss), damage dice and total, spells, kills/downed, whether sneak applied (and extra dice), End Turn. Do not log movement.
3. Sneak Attack: 1d6 per odd rogue level from SRD 5.2. Positional trigger is user-locked: flank OR behind (facing). Still take once per turn, finesse or ranged weapon, and other un-overridden PDF constraints. Sandbox rogue is the elf rogue. Write the SRD vs sandbox deviation in PLAN.md.
4. Unbounded while the encounter runs. Clear on POST /game/init. Survives in-session GET /game/state.
5. Enemy attacks go in the same log.

Backend owns a structured `combat_log`. Visualizer is dumb. After HUD changes: Playwright MCP server `playwright` only; screenshot the log panel; Read the PNG.

Visualizer lock: another agent owns sprites / assets_index / map shots. Prefer HUD/story-log files and backend. Do not restart Next/uvicorn if they are already up.
