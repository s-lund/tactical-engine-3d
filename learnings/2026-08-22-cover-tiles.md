# Cover tile presentation

Date: 2026-08-22

## Source of truth

The bandit arena already emits `GameState.cover_tiles`. The visualizer passes that backend list through to `GridTiles`; it does not infer cover from grain sacks, bushes, occupancy, or line of sight.

## Overlay stack

The cover fill is resolved after reachable/deployment and before water/elevation, so a reachable tile remains cyan and cover does not replace deployment amber. Cover gets its own violet fill (`#6d28d9`) and lavender rim (`#c4b5fd`). Selection and attack-target rims remain authoritative over the cover rim.

The fill and rim meshes use the existing tile centers and ground-plane XZ coordinates. Camera yaw is presentation-only, so Q/E rotation does not require a second cover mapping.

## Scope boundary

This is presentation only. Cover degrees and their mechanics remain unimplemented; see `PLAN.md` and `rules/engine-mapping.md` (`Making an Attack → Cover` in `rules/SRD_CC_v5.2.pdf`).
