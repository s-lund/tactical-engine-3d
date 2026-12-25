# AI chase was ending stacked on another creature

Date: 2026-09-05. Cite Playing the Game → Playing on a Grid / Moving around Other Creatures in `rules/SRD_CC_v5.2.pdf`. Legal: repo-root `NOTICE`.

Supersedes the chase half of `learnings/2026-08-09-occupied-tiles-and-chase.md` (occupied tiles used to be fully impassable; they are now pass-through / no-stand).

## Bug

Hero movement already omitted creature cells from `reachable_tiles`, so a player click cannot finish stacked. Enemy chase did not use that fill. It took `cheapest_path` to a melee (or shot) tile, then truncated the prefix by remaining Speed.

Creature tiles are walkable (allies cost 1, enemy spaces Difficult Terrain). When Speed ran out on a creature cell, the prefix **ended there**. Typical sandbox case: a skeleton 6 squares behind a goblin on the same file, both chasing a hero. The skeleton’s 6-square walk landed on the goblin. If the goblin then also walked onto that same cell from another approach, both finished stacked.

## Fix

`chase_unit` / `chase_to_shot` now pick a destination from `dijkstra_reachable` (standable tiles only). If a melee/shot goal is in that set this turn, take the cheapest. Otherwise follow the cheapest full path but stop on the last standable prefix tile. Pass-through still works when Speed is enough to clear the body. Enemy-turn planning also refuses a dest that is occupied after earlier AI walks in the same side.

Tests: `engine-backend/tests/test_ai_occupancy.py`.
